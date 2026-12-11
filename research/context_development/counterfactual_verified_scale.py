"""Run matched capability training on the corrected source-supervision cohort."""

import argparse
from collections import Counter, defaultdict
from pathlib import Path
from time import perf_counter, process_time

import psutil

from research.context_selection.data import digest, read

from .counterfactual_data import DESTINATION, key, write_new
from .counterfactual_diverse_training import DATA, PARENT, PARENT_ARM, SCALING, evaluate_development
from .counterfactual_live import replay_saved_route
from .counterfactual_scoped_supervision import OUTPUT
from .counterfactual_student import DirectNecessity, LinguisticBackbone
from .counterfactual_training import (
    Adam,
    FeatureCache,
    distinct_schedule,
    load_checked,
    load_training_weights,
    material_signature,
    planned_cases,
    save_weights,
    train_epoch,
)

ARMS = ("conventional", "counterfactual", "counterfactual_boundary")
PAIRED = ARMS[1:]
REPLY_ARMS = ("counterfactual", "counterfactual_decision")


def reason_to_exclude(row):
    history = [m["id"] for m in row["history"]]
    options = [set(ids) for ids in row["accepted_selections"]]
    if not options or len(history) != len(set(history)):
        return "missing_selection_or_repeated_original"
    if any(not option <= set(history) for option in options):
        return "unknown_reference_original"
    if row["status"] == "no_history_needed" and options != [set()]:
        return "self_contained_with_a_history_target"
    necessary = set(row.get("supporting_originals", []))
    if not necessary <= set.intersection(*options):
        return "support_marked_necessary_in_only_some_alternatives"
    if set(row.get("verified_distractors", [])) & set.union(*options):
        return "an_accepted_original_is_also_marked_misleading"
    if any(a < b for a in options for b in options):
        return "nonminimal_alternative"
    return None


def audited_pairs(cases, comparisons):
    eligible = {case["case_id"]: case for case in cases}
    approved = []
    counts = Counter()
    for edge in comparisons:
        a = eligible.get(edge["left"])
        b = eligible.get(edge["right"])
        if a is None or b is None:
            counts["quarantined_endpoint"] += 1
            continue
        if a["family"] != b["family"]:
            counts["cross_family"] += 1
            continue
        ah = {m["id"]: m for m in a["history"]}
        bh = {m["id"]: m for m in b["history"]}
        la, rb = [set(ids) for ids in a["accepted_selections"]], [
            set(ids) for ids in b["accepted_selections"]
        ]
        removed, added = set(edge["became_unnecessary"]), set(edge["became_necessary"])
        misaligned = any(left not in ah or right not in bh
                         for left, right in edge.get("aligned", []))
        if (not removed <= set.intersection(*la) - set.union(*rb)
                or not added <= set.intersection(*rb) - set.union(*la)
                or misaligned):
            counts["unverified_label_change"] += 1
            continue
        if (edge["type"].startswith("same_question") and a["question"]["text"]
                != b["question"]["text"]):
            counts["changed_question_in_history_intervention"] += 1
            continue
        approved.append(edge)
    return approved, counts


def load_roster(size, *, reply_trial=False):
    core, earlier, core_receipt = load_checked()
    support_path = DESTINATION / "support-counterfactual-supplement.json"
    support_pin = read(DESTINATION / "support-counterfactual-supplement-receipt.json")["sha256"]
    reviewed = DATA / "source-reviewed-topical-pilot.json"
    source_receipt = read(OUTPUT / "source-receipt.json")
    paths = {part: OUTPUT / f"{part}.json" for part in ("fit", "development")}
    for path, signature in (
        (support_path, support_pin),
        *((p, source_receipt[f"{part}_sha256"]) for part, p in paths.items()),
    ):
        if digest(path) != signature:
            raise ValueError(f"Source verification receipt changed: {path}")
    support, old_reviewed, scored = [read(path) for path in (support_path, reviewed, paths["fit"])]
    archive = SCALING / "requests-4000/frozen-fit-roster.json"
    quarantine_path = SCALING / "fitting-label-quarantine-for-continuation.json"
    exclusions = read(quarantine_path)
    if exclusions["frozen_fit_roster_sha256"] != digest(archive):
        raise ValueError("The older fitted roster differs from its quarantine")
    parts = [core, support, old_reviewed, scored]
    extensions, extension_pins = [], {}
    if reply_trial:
        for name in ("reviewed-natural-fitting-supplement.json", "verified-exchange-fit.json"):
            path = OUTPUT / name
            data = read(path)
            source_hash = data.get("scoped_fit_sha256", data["source_sha256"])
            if source_hash != source_receipt["fit_sha256"]:
                raise ValueError("The additional training examples have a different source roster")
            parts.append(data)
            extensions.extend(data["cases"])
            extension_pins[name] = digest(path)
    pool = [row for part in parts for row in part["cases"]]
    found = {}
    quarantined = {item["case_id"]: "previous_review" for item in exclusions["excluded"]}
    for row in pool:
        cid = row["case_id"]
        if why := reason_to_exclude(row):
            quarantined[cid] = why
        old = found.setdefault(cid, row)
        if (old["question"] != row["question"] or old["history"] != row["history"]
                or material_signature(old) != material_signature(row)):
            quarantined[cid] = "conflicting_reused_identity"
    suspect = {material_signature(row) for row in pool if row["case_id"] in quarantined}
    pool = [row for cid, row in found.items() if cid not in quarantined
            and material_signature(row) not in suspect]
    eligible = {row["case_id"]: row for row in pool}
    all_pairs = [p for source in parts for p in source["pairs"]]
    links, rejected_pairs = audited_pairs(pool, all_pairs)
    # Keep the vetted former fitting roster and select additional independent
    # human dialogue families before adding repeated constructions per family.
    rules = {"direct_reason", "reply_dependency", "chronology"}
    priority = [cid for cid in read(archive)["ids"] if cid in eligible]
    priority.extend(r["case_id"] for r in extensions if r["case_id"] in eligible)
    priority.extend(r["case_id"] for r in old_reviewed["cases"] if r["case_id"] in eligible)
    priority.extend(r["case_id"] for r in scored["cases"]
                    if r["case_id"] in eligible and r["distinction"] in rules)
    by_source = defaultdict(list)
    for row in planned_cases(pool, links):
        by_source[row["source_service"]].append(row)
    topical = by_source.pop("Topical-Chat human dialogue")
    existing = [r for group in by_source.values() for r in group]
    priority.extend(r["case_id"] for r in existing)
    candidates = [*topical, *existing]
    schedule, pairs = distinct_schedule(candidates, links, priority)
    selected = schedule[:size]
    if len(selected) != size:
        raise ValueError(f"Only {len(selected)} distinct verified requests available")
    pairs, scheduled_rejections = audited_pairs(selected, pairs)
    old_scoped = read(DATA / "topical-development.json")
    old_sessions = {s for row in old_scoped["cases"] for s in row["source_dialogues"]}
    dev = [row for row in read(paths["development"])["cases"]
           if not (old_sessions & set(row["source_dialogues"]))]
    unseen_families = {row["family"] for row in dev}
    if {row["family"] for row in selected} & unseen_families:
        raise ValueError("A corrected development article crossed into fitting")
    buckets = defaultdict(list)
    for row in sorted(dev, key=lambda r: key("development-v4", r["case_id"])):
        buckets[row["family"]].append(row)
    dev = [group[level] for level in range(max(map(len, buckets.values())))
           for group in buckets.values() if len(group) > level][:192]
    plan = {
        "distinct_tasks": len(selected), "available_distinct_tasks": len(schedule),
        "independent_families": len({r["family"] for r in selected}),
        "sources": Counter(r["source_service"] for r in selected),
        "categories": Counter(r.get("distinction", r["source_service"]) for r in selected),
        "statuses": Counter(r["status"] for r in selected),
        "source_verification_pin": digest(OUTPUT / "source-receipt.json"),
        "earlier_fit_pin": core_receipt["fit_sha256"], "support_supplement_pin": support_pin,
        "manual_source_review_pin": digest(reviewed), "parent_checkpoint_pin": digest(PARENT),
        "supervision_quarantines": quarantined, "pair_audit": rejected_pairs,
        "scheduled_pair_audit": scheduled_rejections,
        "counterfactual_pairs": Counter(e["type"] for e in pairs),
        "case_ids": [r["case_id"] for r in selected],
        "arms": list(REPLY_ARMS if reply_trial else ARMS), "answering_calls": 0,
        "extension_pins": extension_pins,
    }
    return selected, pairs, earlier, dev, plan


def run(output, stage, passes, threads, plan_only, *, reply_trial=False):
    selected, pairs, earlier, dev, plan = load_roster(stage, reply_trial=reply_trial)
    arms = REPLY_ARMS if reply_trial else ARMS
    paired = REPLY_ARMS if reply_trial else PAIRED
    print({k: v for k, v in plan.items() if k not in {"case_ids", "supervision_quarantines"}},
          flush=True)
    if plan_only:
        return
    output.mkdir()
    write_new(output / "run-plan.json", plan | {
        "passes": passes, "threads": threads,
        "verified_change_requires_opposite_decisions": reply_trial,
    })
    write_new(output / "scoped-held-out-development.json", {"cases": dev, "answering_calls": 0})
    encoder = LinguisticBackbone(threads=threads)
    cache = FeatureCache(encoder, output, min(384 * 2**20, psutil.virtual_memory().available // 4),
                         use_disk=False)
    models = {name: DirectNecessity(encoder.gain) for name in arms}
    for model in models.values():
        load_training_weights(PARENT, PARENT_ARM, model)
    optimizers = {name: Adam(model.weights) for name, model in models.items()}
    before = evaluate_development(cache, models, earlier, dev)
    write_new(output / "development-initial.json", before)
    initial = read(PARENT)["cumulative_updates"][PARENT_ARM]
    for epoch in range(1, passes + 1):
        start, cpu = perf_counter(), process_time()
        loss = train_epoch(
            cache, models, optimizers, selected, pairs, 20 + epoch,
            paired_arms=paired, focus_by_arm=dict.fromkeys(arms, ("required", "optional")),
            boundary_arms=() if reply_trial else ("counterfactual_boundary",),
            changed_arms=("counterfactual_decision",) if reply_trial else (),
        )
        receipt = {
            "epoch": epoch, "distinct_trained_requests": len(selected),
            "optimization_updates": {arm: opt.steps for arm, opt in optimizers.items()},
            "cumulative_updates": {arm: initial + opt.steps for arm, opt in optimizers.items()},
            "wall_seconds": perf_counter() - start, "cpu_seconds": process_time() - cpu,
            "training_losses": loss, "answering_calls": 0,
            "weights_sha256": {arm: save_weights(output / f"{arm}-epoch-{epoch:02}.npz", model)
                               for arm, model in models.items()},
            "optimizer_sha256": {arm: opt.save(output / f"{arm}-optimizer-{epoch:02}.npz")
                                 for arm, opt in optimizers.items()},
        }
        write_new(output / f"epoch-{epoch:02}.json", receipt)
        print(receipt, flush=True)
        write_new(output / f"development-{epoch:02}.json",
                  evaluate_development(cache, models, earlier, dev) | {"answering_calls": 0})
        boards = ("development", "exposed", "authored-development") if reply_trial else (
            "development", "exposed"
        )
        for board in boards:
            replay_saved_route(output / f"{board}-epoch-{epoch:02}-live-input-diagnostic.json",
                               output, epoch, 1, population=board, arms=arms)
    write_new(output / "completion.json", {"completed_passes": passes, "answering_calls": 0})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=OUTPUT / "curve-8000")
    parser.add_argument("--stage", type=int, choices=(8000, 12000), default=8000)
    parser.add_argument("--passes", type=int, default=3)
    parser.add_argument("--threads", type=int, default=4)
    parser.add_argument("--plan-only", action="store_true")
    parser.add_argument("--reply-trial", action="store_true")
    args = parser.parse_args()
    if args.passes < 1 or args.threads < 1:
        parser.error("Provide positive passes and CPU thread count")
    run(args.output, args.stage, args.passes, args.threads, args.plan_only,
        reply_trial=args.reply_trial)
