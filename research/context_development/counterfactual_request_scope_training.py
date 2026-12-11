"""Train existing selector weights on independently verified request metadata pairs."""

import argparse
from collections import Counter, defaultdict
from pathlib import Path
from time import perf_counter, process_time, time_ns

import psutil

from research.context_selection.data import digest, read

from .counterfactual_data import key, write_new
from .counterfactual_live import replay_saved_route
from .counterfactual_recency_training import fitting_source
from .counterfactual_request_first import FIT
from .counterfactual_request_scope_data import OUT
from .counterfactual_student import DirectNecessity, LinguisticBackbone
from .counterfactual_training import (
    Adam,
    FeatureCache,
    diagnostic,
    load_training_weights,
    material_signature,
    save_weights,
    train_epoch,
)
from .counterfactual_verified_scale import audited_pairs, load_roster, reason_to_exclude

ARM = "request_scope"
INITIAL = FIT / "matched-curve" / "epoch-01.json"
INITIAL_ARM = "published_requests"


def scope_results(encoder, model, cases, pairs):
    summary, records = diagnostic(encoder, {ARM: model}, cases)
    selection = {r["case_id"]: set(r["selected"][ARM]) for r in records}
    reference = {r["case_id"]: [set(ids) for ids in r["accepted_selections"]] for r in cases}
    categories = {r["case_id"]: r["distinction"] for r in cases}
    totals = defaultdict(Counter)
    for pair in pairs:
        a, b = pair["left"], pair["right"]
        first, second = selection[a], selection[b]
        counts = totals[categories[a]]
        counts["pairs"] += 1
        counts["different_selections"] += first != second
        counts["both_exact"] += first in reference[a] and second in reference[b]
    return {"cases": summary[ARM], "pairs": totals, "selections": records, "answering_calls": 0}


def schedule(size, saved_sources=None):
    verified, links, _, _, _ = load_roster(size)
    data = read(OUT / "native-scope-source.json")
    fit_path, dev_path = [OUT / f"native-scope-{s}.json" for s in ("fit", "development")]
    if digest(fit_path) != data["fit_sha256"] or digest(dev_path) != data["development_sha256"]:
        raise ValueError("The paired request roster changed")
    fit, dev = read(fit_path), read(dev_path)
    original_paths = [FIT / f"{stem}-fit.json" for stem in (
        "published-request", "published-alternative", "reviewed-open-conversation",
    )]
    originals = [fitting_source(p, p.with_name(p.stem + "-receipt.json")) for p in original_paths]
    extras = [row for part in originals for row in part["cases"]]
    stable = [row for part in originals for row in part["pairs"]]
    meeting_file = "meeting-scope-named-roles-fit.json"
    if (saved_sources is None and not (OUT / meeting_file).exists()) or (
        saved_sources is not None and meeting_file not in saved_sources
    ):
        meeting_file = "meeting-scope-fit.json"
    native_additions = ("fresh-requests-fit.json", "audited-natural-continuation-fit.json",
                        meeting_file, "verbatim-followup-fit.json",
                        "conversation-meaning-fit.json", "meeting-scope-supplement-fit.json",
                        "historical-reply-dependencies-fit.json",
                        "historical-reply-supplement-fit.json", "request-sufficiency-fit.json")
    request_edits = []
    reviewed_requests = []
    for filename in native_additions:
        path = OUT / filename
        if (saved_sources is None and path.exists()) or (
            saved_sources is not None and filename in saved_sources
        ):
            extra = fitting_source(path, path.with_name(path.stem + "-receipt.json"))
            for row in extra["cases"]:
                if ((filename == "verbatim-followup-fit.json" and row["synthetic"])
                        or row.get("request_origin") == "reviewed_reply_link_intervention"):
                    request_edits.append(row)
                elif filename in {"verbatim-followup-fit.json", "conversation-meaning-fit.json",
                                  "request-sufficiency-fit.json"}:
                    reviewed_requests.append(row)
                else:
                    extras.append(row)
            stable.extend(extra["pairs"])
            original_paths.append(path)
    added_interventions = []
    for filename in ("cross-scope-fit.json", "position-rehearsal.json", "local-scope-fit.json"):
        path = OUT / filename
        if (saved_sources is None and path.exists()) or (
            saved_sources is not None and filename in saved_sources
        ):
            counterfactual = fitting_source(path, path.with_name(path.stem + "-receipt.json"))
            added_interventions.extend(counterfactual["cases"])
            stable.extend(counterfactual["pairs"])
            original_paths.append(path)
    distinct = {}
    for row in verified + extras:
        distinct.setdefault(material_signature(row), row)
    for row in reviewed_requests:
        signature = material_signature(row)
        if signature in distinct:
            request_edits.append(row)
        else:
            distinct[signature] = row
    cases = [*distinct.values(), *fit["cases"], *added_interventions, *request_edits]
    excluded_sources = {source for row in dev["cases"] for source in row["source_dialogues"]}
    if any(excluded_sources.intersection(row["source_dialogues"]) for row in cases):
        raise ValueError("Development originals entered the training roster")
    if any(reason_to_exclude(row) for row in cases):
        raise ValueError("Invalid example in the request-scope training roster")
    approved, excluded = audited_pairs(cases, [*links, *stable, *fit["pairs"]])
    manifest = {
        "distinct_requests": len(distinct),
        "metadata_interventions": len(fit["cases"]) + len(added_interventions),
        "rehearsed_position_interventions": sum(
            bool(row.get("counterfactual_position")) for row in added_interventions
        ),
        "paired_comparisons": len(approved), "excluded_comparisons": excluded,
        "rehearsal_case_ids_sha256": key(*(row["case_id"] for row in verified)),
        "fit_case_ids_sha256": key(*(row["case_id"] for row in cases)),
        "additional_sources": {p.name: digest(p) for p in original_paths},
        "scope_fit_sha256": digest(fit_path), "scope_development_sha256": digest(dev_path),
        "request_metadata": True, "answering_calls": 0,
    }
    if request_edits:
        manifest["reviewed_request_interventions"] = len(request_edits)
    return cases, approved, dev, manifest


def epoch_progress(output, epoch, model, optimizer, request_metadata):
    previous = sorted(output.glob(f"progress-{epoch:02}-*/snapshot.json"))
    seen, losses = 0, None
    if previous:
        saved = read(previous[-1])
        seen, losses = saved["seen"], saved["losses"]
        load_training_weights(previous[-1], ARM, model)
        optimizer.restore(previous[-1].parent / "optimizer.npz", saved["optimizer_sha256"])

    def checkpoint(count, partial_losses):
        nonlocal seen
        if count - seen < 1024:
            return
        folder = output / f"progress-{epoch:02}-{count:05}"
        if folder.exists():
            folder.rename(folder.with_name(f"interrupted-{folder.name}-{time_ns()}"))
        folder.mkdir()
        weights = save_weights(folder / f"{ARM}-epoch-{epoch:02}.npz", model)
        optimizer_pin = optimizer.save(folder / "optimizer.npz")
        write_new(folder / "snapshot.json", {
            "epoch": epoch, "seen": count, "losses": partial_losses,
            "request_metadata": request_metadata,
            "weights_sha256": {ARM: weights}, "optimizer_sha256": optimizer_pin,
        })
        seen = count

    return seen, losses, checkpoint


def run(output, size, passes, parent, parent_arm, threads, live, metadata, comparison=None):
    output.mkdir(exist_ok=True)
    receipt_path = output / "run-plan.json"
    saved = read(receipt_path) if receipt_path.exists() else None
    source_plan = saved or (read(comparison / "run-plan.json") if comparison else None)
    saved_sources = source_plan["additional_sources"] if source_plan else None
    rows, pairs, dev, plan = schedule(size, saved_sources)
    plan["request_metadata"] = metadata
    # The two preliminary plans predate the additional position rehearsal.
    if saved is not None and "rehearsed_position_interventions" not in saved:
        plan.pop("rehearsed_position_interventions")
    plan.update(parent_sha256=digest(parent), parent_arm=parent_arm, threads=threads)
    if saved is not None:
        if saved != plan:
            raise ValueError("The resumed training roster or configuration changed")
    else:
        write_new(receipt_path, plan)
    encoder = LinguisticBackbone(threads=threads, request_metadata=metadata)
    cache = FeatureCache(encoder, output / "activations",
                         min(512 * 2**20, psutil.virtual_memory().available // 4), use_disk=False)
    model = DirectNecessity(encoder.gain)
    optimizer = Adam(model.weights)
    previous_steps = read(parent)["cumulative_updates"][parent_arm]
    finished = sorted(output.glob("epoch-??.json"))
    if finished:
        saved = read(finished[-1])
        load_training_weights(finished[-1], ARM, model)
        epoch = saved["epoch"]
        optimizer.restore(output / f"{ARM}-optimizer-{epoch:02}.npz", saved["optimizer_sha256"])
    else:
        load_training_weights(parent, parent_arm, model)
    initial = output / "scope-before.json"
    if not initial.exists() and not finished:
        write_new(initial, scope_results(encoder, model, dev["cases"], dev["pairs"]))
    for epoch in range(1, passes + 1):
        snapshot = output / f"epoch-{epoch:02}.json"
        if not snapshot.exists():
            if epoch > 1:
                load_training_weights(output / f"epoch-{epoch - 1:02}.json", ARM, model)
            weight_path = output / f"{ARM}-epoch-{epoch:02}.npz"
            optimizer_path = output / f"{ARM}-optimizer-{epoch:02}.npz"
            for path in (weight_path, optimizer_path):
                if path.exists():
                    path.rename(path.with_name(f"{path.name}.uncommitted-{time_ns()}"))
            wall, cpu = perf_counter(), process_time()
            seen, prior_losses, save_progress = epoch_progress(
                output, epoch, model, optimizer, metadata,
            )
            loss = train_epoch(cache, {ARM: model}, {ARM: optimizer}, rows, pairs, epoch + 61,
                               paired_arms=(ARM,), focus_by_arm={ARM: ("required", "optional")},
                               start_examples=seen, earlier_losses=prior_losses,
                               on_checkpoint=save_progress)
            record = {
                "epoch": epoch, "request_metadata": metadata,
                "optimization_updates": optimizer.steps,
                "cumulative_updates": {ARM: previous_steps + optimizer.steps},
                "training_loss": loss, "examples_per_pass": len(rows),
                "resumed_after_inputs": seen,
                "wall_seconds": perf_counter() - wall, "cpu_seconds": process_time() - cpu,
                "weights_sha256": {ARM: save_weights(weight_path, model)},
                "optimizer_sha256": optimizer.save(optimizer_path),
                "backbone_sha256": encoder.source_sha256, "answering_calls": 0,
            }
            write_new(snapshot, record)
            print(record, flush=True)
        metrics = output / f"scope-{epoch:02}.json"
        if not metrics.exists():
            load_training_weights(snapshot, ARM, model)
            result = scope_results(encoder, model, dev["cases"], dev["pairs"])
            write_new(metrics, result)
            print(result["cases"], dict(result["pairs"]), flush=True)
        if live:
            boards = ("development", "authored-development", "exposed",
                      "published-request-development", "fresh-open-development")
            if (OUT / "independent-natural-live-development.json").exists():
                boards += ("independent-natural-development",)
            for board in boards:
                target = output / f"{board}-epoch-{epoch:02}.json"
                if not target.exists():
                    replay_saved_route(target, output, epoch, 1, population=board, arms=(ARM,))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=OUT / "curve")
    parser.add_argument("--rehearsal", type=int, default=3000)
    parser.add_argument("--passes", type=int, default=1)
    parser.add_argument("--parent", type=Path, default=INITIAL)
    parser.add_argument("--parent-arm", default=INITIAL_ARM)
    parser.add_argument("--threads", type=int, default=4)
    parser.add_argument("--live", action="store_true")
    parser.add_argument("--metadata", choices=("prompt", "marked"), default="prompt")
    parser.add_argument("--comparison", type=Path)
    args = parser.parse_args()
    run(args.output, args.rehearsal, args.passes, args.parent, args.parent_arm, args.threads,
        args.live, args.metadata if args.metadata == "marked" else True, args.comparison)
