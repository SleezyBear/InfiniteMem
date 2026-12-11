"""Continue matched counterfactual training on a broader pinned fitting roster."""

import argparse
import shutil
from collections import Counter, defaultdict
from pathlib import Path
from time import perf_counter, process_time

import psutil

from research.context_selection.data import digest, read

from .counterfactual_data import DESTINATION, add_pair, key, write_new
from .counterfactual_live import replay_saved_route
from .counterfactual_student import DirectNecessity, LinguisticBackbone
from .counterfactual_training import (
    ARMS,
    Adam,
    FeatureCache,
    diagnostic,
    distinct_schedule,
    load_checked,
    load_training_weights,
    material_signature,
    planned_cases,
    save_weights,
    train_epoch,
)

DATA = DESTINATION / "diverse-scale-v3"
PARENT = DESTINATION / "direct-scope-pilot/epoch-01.json"
PARENT_ARM = "same_labels"
SCALING = DESTINATION / "curve-material-4000"


def swap_speaker_pairs(cases):
    """Change only actor assignments where both literal statements are verified."""
    groups = defaultdict(dict)
    for case in cases:
        if case["distinction"] not in {"preference", "experience"}:
            continue
        prompt = case["question"]["text"]
        speaker = "first" if "the first speaker" in prompt else "second"
        neutral = prompt.replace(f"the {speaker} speaker", "the specified speaker", 1)
        groups[case["source_dialogues"][0], neutral][speaker] = case
    counterfactuals = []
    comparisons = []
    for candidates in groups.values():
        if candidates.keys() != {"first", "second"}:
            continue
        first, second = candidates.values()
        if first["history"] != second["history"]:
            raise ValueError("Speaker swap requires identical original history")
        a, b = [case["required_facts"][0] for case in (first, second)]
        source = {m["id"]: m for m in first["history"]}
        if source[a]["role"] == source[b]["role"] or source[a]["text"] == source[b]["text"]:
            continue
        ids = {mid: "role-swap:" + mid for mid in source}
        history = [m | {"id": ids[mid], "role": "assistant" if m["role"] == "user" else "user",
                        "reply_to": ids.get(m.get("reply_to"))} for mid, m in source.items()]
        for base, original_id, new_id in ((first, a, b), (second, b, a)):
            identity = key("topical-role-swap", base["case_id"])
            swapped = base | {
                "case_id": identity, "question": base["question"] | {"id": identity + "-q"},
                "history": history, "accepted_selections": [[ids[new_id]]],
                "required_facts": [ids[new_id]], "verified_distractors": [ids[original_id]],
                "source_row": base["case_id"], "synthetic": True, "distinction": "speaker_swap",
                "literal_witnesses": [{
                    "original_id": ids[new_id], "quote": source[new_id]["text"],
                }],
            }
            if swapped["supporting_originals"]:
                raise ValueError("A role-swap seed must have standalone evidence")
            counterfactuals.append(swapped)
            add_pair(comparisons, base, swapped, "same_question_changed_speaker",
                     [(a, ids[a]), (b, ids[b])])
    return counterfactuals, comparisons


def load_plan(limit, *, exclude_unverified_causal_prompts=False):
    core, development, evidence = load_checked()
    support_path = DESTINATION / "support-counterfactual-supplement.json"
    support = read(support_path)
    support_receipt = read(DESTINATION / "support-counterfactual-supplement-receipt.json")
    topical_receipt = read(DATA / "topical-receipt.json")
    topical_fit, topical_dev = (DATA / f"topical-{split}.json" for split in ("fit", "development"))
    for path, pin in (
        (support_path, support_receipt["sha256"]), (topical_fit, topical_receipt["fit_sha256"]),
        (topical_dev, topical_receipt["development_sha256"]),
    ):
        if digest(path) != pin:
            raise ValueError(f"The verified source changed: {path}")
    diverse = read(topical_fit)
    new_development = read(topical_dev)["cases"]
    if {r["family"] for r in diverse["cases"]} & {r["family"] for r in new_development}:
        raise ValueError("A Topical-Chat article crossed fitting and development")
    flips, aligned = swap_speaker_pairs(diverse["cases"])
    pool = [*core["cases"], *support["cases"], *diverse["cases"], *flips]
    links = [*core["pairs"], *support["pairs"], *diverse["pairs"], *aligned]
    quarantine_path = SCALING / "fitting-label-quarantine-for-continuation.json"
    archive_roster = SCALING / "requests-4000/frozen-fit-roster.json"
    quarantine = read(quarantine_path)
    if quarantine["frozen_fit_roster_sha256"] != digest(archive_roster):
        raise ValueError("The archived supervision exclusion no longer matches its roster")
    excluded = {row["case_id"] for row in quarantine["excluded"]}
    causal_quarantine = {}
    if exclude_unverified_causal_prompts:
        # This checks provenance of offline annotations. The original compiler
        # could confuse the grounds for a reported event with grounds for saying it.
        markers = ("Why did the first speaker say, “", "Why did the second speaker say, “")
        causal_quarantine = {
            row["case_id"]: row["distinction"] for row in diverse["cases"]
            if any(marker in row["question"]["text"] for marker in markers)
        }
        excluded.update(causal_quarantine)
    observed = {}
    conflicts = set()
    for row in pool:
        previous = observed.setdefault(row["case_id"], row)
        if previous["history"] != row["history"] or previous["question"] != row["question"] or (
            material_signature(previous) != material_signature(row)
        ):
            conflicts.add(row["case_id"])
    excluded.update(conflicts)
    excluded_signatures = {material_signature(r) for r in pool if r["case_id"] in excluded}
    pool = [r for r in pool if material_signature(r) not in excluded_signatures]
    ids = {r["case_id"] for r in pool}
    edges = [e for e in links if {e["left"], e["right"]} <= ids]
    # Legacy support shares a few exact case IDs with the earlier cohort.
    pool = list({row["case_id"]: row for row in pool}.values())
    prefix = [cid for cid in read(archive_roster)["ids"] if cid in ids]
    ordered, edges = distinct_schedule(planned_cases(pool, edges), edges, prefix)
    selected = ordered[:limit]
    present = {r["case_id"] for r in selected}
    edges = [e for e in edges if {e["left"], e["right"]} <= present]
    manifest = {
        "requested_scale": limit, "available_verified_material_tasks": len(ordered),
        "materially_distinct_tasks": len(selected), "examples_retained_from_4000": len(prefix),
        "independent_families": len({r["family"] for r in selected}),
        "quarantined_source_ids": len(excluded), "new_duplicate_conflicts": len(conflicts),
        "new_development_requests": len(new_development),
        "new_development_article_families": len({r["family"] for r in new_development}),
        "sources": Counter(r["source_service"] for r in selected),
        "categories": Counter(r.get("distinction", r["source_service"]) for r in selected),
        "statuses": Counter(r["status"] for r in selected),
        "pairs": Counter(e["type"] for e in edges),
        "pairs_with_aligned_or_shared_originals": sum(
            bool(e.get("aligned") or e["present_in_both"]) for e in edges
        ),
        "source_pins": {str(p): digest(p) for p in (
            support_path, topical_fit, topical_dev, quarantine_path, archive_roster, PARENT,
        )} | {
            "earlier_fit": evidence["fit_sha256"],
            "earlier_development": evidence["development_sha256"],
        },
        "roster": [r["case_id"] for r in selected], "answering_calls": 0,
    }
    if exclude_unverified_causal_prompts:
        manifest["offline_supervision_quarantine"] = causal_quarantine
    return selected, edges, development, new_development, manifest


def evaluate_development(encoder, models, previous, topical):
    results = {}
    for name, roster in (("prior_162_full_history", previous), ("topical_full_history", topical)):
        scores, rows = diagnostic(encoder, models, roster)
        results[name] = {"results": scores, "cases": rows}
    return results


def noncausal_progress(results, topical, arm):
    references = {
        row["case_id"]: [set(option) for option in row["accepted_selections"]]
        for row in topical if row["distinction"] != "stated_reason"
    }
    exact = complete = 0
    for row in results["topical_full_history"]["cases"]:
        options = references.get(row["case_id"])
        if options is not None:
            chosen = set(row["selected"][arm])
            exact += chosen in options
            complete += any(option <= chosen for option in options)
    earlier = results["prior_162_full_history"]["results"][arm]
    return exact, complete, earlier["exact"], earlier["complete"]


def run(
    output, limit, threads, max_passes, plan_only, cache_frozen_features,
    *, exclude_unverified_causal_prompts=False,
):
    rows, edges, previous, topical, manifest = load_plan(
        limit, exclude_unverified_causal_prompts=exclude_unverified_causal_prompts,
    )
    large_fields = {"roster", "source_pins", "offline_supervision_quarantine"}
    print({k: v for k, v in manifest.items() if k not in large_fields}, flush=True)
    if plan_only:
        return
    audit_path = DATA / "topical-multiple-preference-audit.json"
    if audit_path.exists() and (
        read(audit_path)["fitting"]["input_sha256"] == digest(DATA / "topical-fit.json")
    ):
        raise ValueError(
            "The automatic Topical-Chat fitting labels have unresolved alternative originals. "
            "Use source-reviewed supervision for training."
        )
    if len(rows) < limit and (not exclude_unverified_causal_prompts or limit != 8000):
        raise ValueError(f"The frozen inputs support {len(rows)} verified requests toward {limit}")
    if cache_frozen_features and shutil.disk_usage(DATA).free < 32 * 2**30:
        raise ValueError("The stage activation cache requires sufficient workspace disk space")
    output.mkdir()
    write_new(output / "run-plan.json", manifest | {
        "optimizer": "Fresh matched Adam states on the changed data roster",
        "shared_focused_groups": ["required", "optional"],
        "maximum_passes": max_passes, "threads": threads,
        "disk_cache_for_exact_frozen_activations": cache_frozen_features,
        "convergence": (
            "Less than one percent paired source-loss change and stable exact and complete counts "
            "for two passes, after at least three passes. A causal quarantine uses the previous "
            "board and the non-causal subset of the new board for this convergence diagnostic."
        ),
    })
    backbone = LinguisticBackbone(threads=threads)
    cache_limit = min(384 * 2**20, psutil.virtual_memory().available // 4)
    encoder = FeatureCache(backbone, output / "frozen-activations", cache_limit,
                           use_disk=cache_frozen_features)
    models = {name: DirectNecessity(backbone.gain) for name in ARMS}
    for model in models.values():
        load_training_weights(PARENT, PARENT_ARM, model)
    optimizers = {name: Adam(model.weights) for name, model in models.items()}
    initial = evaluate_development(encoder, models, previous, topical)
    write_new(output / "development-initial.json", initial | {"answering_calls": 0})
    print({k: v["results"] for k, v in initial.items()}, flush=True)
    previous_updates = read(PARENT)["cumulative_updates"][PARENT_ARM]
    trajectory = []
    paired = "counterfactual"
    for epoch in range(1, max_passes + 1):
        wall, cpu = perf_counter(), process_time()
        losses = train_epoch(encoder, models, optimizers, rows, edges, 20 + epoch,
                             focus_by_arm=dict.fromkeys(ARMS, ("required", "optional")))
        memory = psutil.Process().memory_info()
        receipt = {
            "epoch": epoch, "distinct_trained_requests": len(rows),
            "optimization_updates": {name: opt.steps for name, opt in optimizers.items()},
            "cumulative_updates": {name: previous_updates + opt.steps
                                   for name, opt in optimizers.items()},
            "training_losses": losses, "wall_seconds": perf_counter() - wall,
            "cpu_seconds": process_time() - cpu,
            "training_peak_working_set_bytes": getattr(memory, "peak_wset", memory.rss),
            "weights_sha256": {name: save_weights(output / f"{name}-epoch-{epoch:02}.npz", model)
                               for name, model in models.items()},
            "optimizer_sha256": {name: opt.save(output / f"{name}-optimizer-{epoch:02}.npz")
                                 for name, opt in optimizers.items()},
            "answering_calls": 0,
        }
        write_new(output / f"epoch-{epoch:02}.json", receipt)
        print(receipt, flush=True)
        results = evaluate_development(encoder, models, previous, topical)
        write_new(output / f"development-{epoch:02}.json", results | {"answering_calls": 0})
        print({k: v["results"] for k, v in results.items()}, flush=True)
        for board in ("development", "exposed"):
            replay_saved_route(output / f"{board}-epoch-{epoch:02}-live-input-diagnostic.json",
                               output, epoch, 1, population=board, arms=ARMS)
        if exclude_unverified_causal_prompts:
            scores = noncausal_progress(results, topical, paired)
        else:
            topical_state = results["topical_full_history"]["results"][paired]
            scores = topical_state["exact"], topical_state["complete"]
        trajectory.append((losses[paired]["mean_source_loss"], *scores))
        if epoch >= 3 and all(
            abs(new[0] - old[0]) / max(old[0], 1e-9) < 0.01 and new[1:] == old[1:]
            for old, new in zip(trajectory[-3:-1], trajectory[-2:], strict=True)
        ):
            break
    write_new(output / "completion.json", {"completed_passes": epoch, "trajectory": trajectory,
                                           "answering_calls": 0})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=DATA / "curve-first-expanded-stage")
    parser.add_argument("--stage", type=int, choices=(8000, 12000), default=8000)
    parser.add_argument("--threads", type=int, default=4)
    parser.add_argument("--max-passes", type=int, default=8)
    parser.add_argument("--plan-only", action="store_true")
    parser.add_argument("--cache-frozen-features", action="store_true")
    parser.add_argument("--exclude-unverified-causal-prompts", action="store_true")
    args = parser.parse_args()
    if args.threads <= 0 or args.max_passes < 3:
        parser.error("Provide positive CPU threads and at least three convergence passes")
    run(args.output, args.stage, args.threads, args.max_passes, args.plan_only,
        args.cache_frozen_features,
        exclude_unverified_causal_prompts=args.exclude_unverified_causal_prompts)
