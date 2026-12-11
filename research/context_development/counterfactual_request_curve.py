"""Compare published user requests with equal amounts of tightly phrased supervision."""

import argparse
from collections import Counter, defaultdict
from pathlib import Path
from time import perf_counter, process_time

import psutil

from research.context_selection.data import digest, read

from .counterfactual_data import key, write_new
from .counterfactual_diverse_training import PARENT, PARENT_ARM, evaluate_development
from .counterfactual_live import replay_saved_route
from .counterfactual_request_first import FIT
from .counterfactual_student import DirectNecessity, LinguisticBackbone
from .counterfactual_training import (
    Adam,
    FeatureCache,
    load_training_weights,
    material_signature,
    save_weights,
    train_epoch,
)
from .counterfactual_verified_scale import OUTPUT, audited_pairs, load_roster, reason_to_exclude

ARMS = ("tight_requests", "published_requests")


def case_type(row):
    return row["status"], min(map(len, row["accepted_selections"]))


def distribution(rows):
    return {
        "requests": len(rows),
        "conversation_families": len({r["family"] for r in rows}),
        "published_verbatim_requests": sum(
            r.get("request_origin") == "verbatim_published_user_turn" for r in rows
        ),
        "status": Counter(r["status"] for r in rows),
        "reference_sizes": Counter(case_type(r)[1] for r in rows),
        "history_lengths": Counter(len(r["history"]) for r in rows),
        "sources": Counter(r["source_service"] for r in rows),
    }


def schedule(base_size):
    fit = FIT / "published-request-fit.json"
    held = FIT / "published-request-development.json"
    archive_pin = read(FIT / "published-request-fit-receipt.json")
    if digest(fit) != archive_pin["sha256"] or digest(held) != archive_pin["development_sha256"]:
        raise ValueError("The verified published request rosters changed")
    vetted, edges, older, scoped, plan = load_roster(8000)
    previous = read(OUTPUT / "curve-8000" / "run-plan.json")
    if plan["case_ids"] != previous["case_ids"]:
        raise ValueError("The repaired 8,000 task roster changed")
    fitting, held_out = read(fit)["cases"], read(held)["cases"]
    held_dialogues = {sid for row in held_out for sid in row["source_dialogues"]}
    if any(held_dialogues.intersection(r["source_dialogues"]) for r in [*vetted, *fitting]):
        raise ValueError("A held-out published conversation crossed into fitting")
    ranked = sorted(vetted, key=lambda r: key("request-curve-sample", r["case_id"]))
    if not 0 < base_size < len(ranked) - len(fitting):
        raise ValueError("The rehearsal sample must leave enough comparable requests")
    options = defaultdict(list)
    for row in ranked:
        options[case_type(row)].append(row)
    control, consumed = [], set()
    for row in fitting:
        if why := reason_to_exclude(row):
            raise ValueError(f"Invalid source evidence set for {row['case_id']}: {why}")
        peers = [peer for peer in options[case_type(row)] if peer["case_id"] not in consumed]
        if not peers:
            raise ValueError(f"No comparable verified control remains for {case_type(row)}")
        matched = min(peers, key=lambda peer: (
            peer["source_service"] != row["source_service"],
            abs(len(peer["history"]) - len(row["history"])),
        ))
        control.append(matched)
        consumed.add(matched["case_id"])
    common = [r for r in ranked if r["case_id"] not in consumed][:base_size]
    common_edges, _ = audited_pairs(common, edges)
    arms = dict(zip(ARMS, (common + control, common + fitting), strict=True))
    for rows in arms.values():
        if len({material_signature(row) for row in rows}) != len(rows):
            raise ValueError("The training comparison would repeat a materially identical request")
    manifest = {
        "inputs": {"published_fit": digest(fit), "published_development": digest(held),
                   "repaired_roster": digest(OUTPUT / "curve-8000" / "run-plan.json"),
                   "starting_checkpoint": digest(PARENT)},
        "fitting": {arm: distribution(rows) for arm, rows in arms.items()},
        "comparison_additions": dict(zip(ARMS, map(distribution, (control, fitting)), strict=True)),
        "common_pairs": len(common_edges),
        "case_ids": {arm: [r["case_id"] for r in rows] for arm, rows in arms.items()},
        "starting_arm": PARENT_ARM,
        "answering_calls": 0,
    }
    return arms, common_edges, manifest, older, scoped


def run(output, base_size, passes, threads, *, plan_only=False):
    arms, edges, manifest, older, scoped = schedule(base_size)
    print({key: value for key, value in manifest.items() if key != "case_ids"}, flush=True)
    if plan_only:
        return
    output.mkdir()
    write_new(output / "run-plan.json", manifest | {"passes": passes, "threads": threads})
    encoder = LinguisticBackbone(threads=threads)
    cache = FeatureCache(encoder, output, min(384 * 2**20, psutil.virtual_memory().available // 4),
                         use_disk=False)
    models = {name: DirectNecessity(encoder.gain) for name in arms}
    for model in models.values():
        load_training_weights(PARENT, PARENT_ARM, model)
    optimizers = {name: Adam(model.weights) for name, model in models.items()}
    initial = read(PARENT)["cumulative_updates"][PARENT_ARM]
    for epoch in range(1, passes + 1):
        receipts = {}
        for arm, rows in arms.items():
            start, cpu = perf_counter(), process_time()
            print(f"Pass {epoch}: {arm}, {len(rows)} distinct verified requests", flush=True)
            model, optimizer = models[arm], optimizers[arm]
            before = {key: model.weights[key].copy() for key in ("native_left", "native_right")}
            loss = train_epoch(
                cache, {arm: model}, {arm: optimizer}, rows, edges, 40 + epoch,
                paired_arms=(arm,), focus_by_arm={arm: ("required", "optional")},
            )
            movements = {name: float(abs(model.weights[name] - value).max())
                         for name, value in before.items()}
            if not all(movements.values()):
                raise ValueError("The learned linguistic adaptation did not update")
            receipt = {
                "distinct_trained_requests": len(rows), "optimization_updates": optimizer.steps,
                "linguistic_weight_change_max": movements, "training_losses": loss[arm],
                "wall_seconds": perf_counter() - start, "cpu_seconds": process_time() - cpu,
                "weights_sha256": save_weights(output / f"{arm}-epoch-{epoch:02}.npz", model),
                "optimizer_sha256": optimizer.save(output / f"{arm}-optimizer-{epoch:02}.npz"),
                "answering_calls": 0,
            }
            receipts[arm] = receipt
            write_new(output / f"{arm}-epoch-{epoch:02}-receipt.json", receipt)
            print(receipt, flush=True)
        write_new(output / f"epoch-{epoch:02}.json", {
            "epoch": epoch, "arms": receipts, "backbone_sha256": encoder.source_sha256,
            "weights_sha256": {arm: row["weights_sha256"] for arm, row in receipts.items()},
            "cumulative_updates": {arm: initial + optimizers[arm].steps for arm in arms},
            "answering_calls": 0,
        })
        boards = ["authored-development", "exposed", "development"]
        if (FIT / "published-request-live-development.json").exists():
            boards.append("published-request-development")
        for board in boards:
            replay_saved_route(output / f"{board}-epoch-{epoch:02}.json", output, epoch, 1,
                               population=board, arms=ARMS)
        write_new(output / f"scoped-evidence-epoch-{epoch:02}.json",
                  evaluate_development(cache, models, older, scoped) | {"answering_calls": 0})
    write_new(output / "completion.json", {"completed_passes": passes, "answering_calls": 0})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=FIT / "matched-curve")
    parser.add_argument("--base-size", type=int, default=2000)
    parser.add_argument("--threads", type=int, default=4)
    parser.add_argument("--passes", type=int, default=1)
    parser.add_argument("--plan-only", action="store_true")
    args = parser.parse_args()
    if min(args.threads, args.passes) < 1:
        parser.error("Provide positive passes and CPU thread count")
    run(args.output, args.base_size, args.passes, args.threads, plan_only=args.plan_only)
