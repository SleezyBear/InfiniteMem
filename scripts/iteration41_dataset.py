"""Build separate context, runtime-feature and evaluator tables for offline learning."""

import json
from collections import Counter, defaultdict
from itertools import product
from math import prod
from pathlib import Path

from iteration41_choices import CAP, SelectionContext, feature_row, operational_choices
from iteration41_expand import EXP
from iteration41_finalize import LABELS
from iteration41_prepare import OUT, stable_id

from llm_memory_lab.iteration8 import digest, read
from llm_memory_lab.iteration8_threshold_eval import source_cost
from llm_memory_lab.iteration9 import fixed
from llm_memory_lab.iteration10 import require

PACK = EXP / "dataset"
PROTECTED = frozenset({"essential", "essential_support", "useful_background"})
REMOVABLE = frozenset({"redundant_in_context", "irrelevant", "misleading"})


def prior_reviews():
    starts = read(Path("tests/fixtures/iteration21_annotations.json"))
    supplement = read(Path("tests/fixtures/iteration21_pooled_judgments.json"))
    return (
        {(r["family"], r["variant"]): r for r in starts},
        {tuple(r["case"]): r["judgments"] for r in supplement},
        read(EXP / "update-semantic-review.json"),
    )


def roles(ctx, reviews):
    case = ctx.case
    official = case["evaluation_only"]
    groups = [set(g) for g in official["groups"]]
    dependencies = [tuple(edge) for edge in official["dependencies"]]
    review = {}

    def add(key, label, reason, provenance):
        require(key in ctx.messages, "Annotation original is outside the pinned prefix")
        review[key] = {"label": label, "justification": reason, "provenance": provenance}

    if official["sessions"] is None:
        provenance = "authored_fixture" if case["track"] == "synthetic" else "release_evidence"
        for group in groups:
            for key in group:
                add(
                    key, "essential", "Registered source for a required evidence group.", provenance
                )
    for key in official["optional"]:
        add(
            key,
            "useful_background",
            "Scenario author annotated this as useful optional detail.",
            "authored_fixture",
        )
    for key in official["irrelevant"]:
        add(
            key,
            "irrelevant",
            "The authored scenario explicitly excludes this source.",
            "authored_fixture",
        )
    for _, parent in dependencies:
        add(
            parent,
            "essential_support",
            "The authored dependent turn requires this original.",
            "authored_fixture",
        )

    starts, supplementary, updates = reviews
    key = case["family"], case["variant"]
    if key in starts:
        known = starts[key]
        kinds = {
            "direct": "essential",
            "anchors": "useful_background",
            "separate": "misleading",
            "other": "irrelevant",
        }
        for name, label in kinds.items():
            for index in known[name]:
                mid = known["identity"][str(index)]
                require(ctx.sequence[mid] == index, "Earlier review source position changed")
                add(mid, label, known["rationale"], "iteration21_source_review")
        for value in supplementary.get(key, []):
            mid = value["identity"]
            require(ctx.sequence[mid] == value["sequence"], "Pooled source position changed")
            label = kinds.get(value["label"])
            if label:
                add(
                    mid,
                    label,
                    "Original turn explicitly judged in the pooled source review.",
                    "iteration21_pooled_review",
                )
    temporal = updates.get(case["case_id"])
    if temporal:
        old, new = temporal["original_ids"]
        a, z = temporal["roles"]
        for mid, code in ((old, a), (new, z)):
            label = LABELS[code]
            if mid == old and code == "M" and new in ctx.baseline:
                label = "useful_background"
            add(mid, label, temporal["rationale"], "iteration41_ai_temporal_review")
        if a == "S" and z == "E":
            dependencies.append((new, old))
    return review, groups, list(dict.fromkeys(dependencies))


def group_hits(keys, groups, sessions):
    represented = {sessions[key] for key in keys} if sessions is not None else set(keys)
    return {i for i, group in enumerate(groups) if represented & group}


def minimum_required(ctx, groups, dependencies, sessions):
    if not groups:
        return (
            {"status": "self_contained"}
            if ctx.case["track"] == "synthetic"
            else {"status": "no_registered_requirement"}
        )
    if sessions is not None or ctx.case["track"] != "synthetic":
        return {"status": "unresolved_without_reviewed_minimum"}
    if prod(map(len, groups)) > 4096:
        return {"status": "unresolved_alternative_sets"}
    witnesses = []
    for required in product(*groups):
        keys = set(required)
        prev = 0
        while len(keys) != prev:
            prev = len(keys)
            keys.update(parent for child, parent in dependencies if child in keys)
        size = (
            ctx.shell + sum(source_cost(ctx.messages[k])[0] for k in keys) + max(0, len(keys) - 1)
        )
        witnesses.append((size, ctx.ordered(keys)))
    chars, keys = min(witnesses)
    return {
        "status": "capacity_limited_for_required_evidence"
        if chars > CAP
        else "required_evidence_fits",
        "known_minimum_chars": chars,
        "witness_ids": keys,
        "witness_in_pool": set(keys) <= ctx.pool.keys(),
    }


def ideal_choices(ctx, review, groups, dependencies, sessions):
    """Reviewer-led candidate construction. Membership is still limited to the frozen pool."""
    base = ctx.baseline
    missing = set(range(len(groups))) - group_hits(base, groups, sessions)
    drops = {k for k in base if review.get(k, {}).get("label") in REMOVABLE}
    if not groups and ctx.case["track"] == "synthetic" and base and drops == base:
        yield "reviewer_no_memory", frozenset()
    offers = []
    for index in sorted(missing):
        for key in ctx.pool.keys() - base:
            if group_hits([key], groups, sessions) == {index} and key in review:
                offers.append(key)
    offers.extend(k for k in ctx.pool.keys() - base if review.get(k, {}).get("label") in PROTECTED)
    for key in ctx.useful_order(set(offers)):
        acquire = set(ctx.closured([key]))
        size_before = 0
        while len(acquire) != size_before:
            size_before = len(acquire)
            acquire.update(parent for child, parent in dependencies if child in acquire)
        if not acquire <= ctx.pool.keys():
            continue
        after = base | acquire
        for old in sorted(drops, key=lambda k: (-ctx.cost[k], ctx.sequence[k])):
            if ctx.size(after) <= CAP:
                break
            component = ctx.reply_components[old] & base
            if component <= drops and not component & acquire:
                after -= component
        if ctx.size(after) <= CAP:
            yield "reviewer_preserving_exchange", frozenset(after)


def label_choice(ctx, after, review, groups, dependencies, sessions):
    base = ctx.baseline
    removed, added = base - after, after - base
    before_hits, after_hits = (group_hits(k, groups, sessions) for k in (base, after))
    lost, gained = before_hits - after_hits, after_hits - before_hits
    explicit = {
        (key, ctx.messages[key].reply_to)
        for key in ctx.pool
        if ctx.messages[key].reply_to in ctx.messages
    }
    edges = set(dependencies) | explicit
    breaks = sorted(
        (child, parent)
        for child, parent in edges
        if child in after and parent not in after and (child not in base or parent in base)
    )
    known = {key: value["label"] for key, value in review.items()}
    unknown = {k for k in removed | added if known.get(k, "uncertain") == "uncertain"}
    useful_removed = {key for key in removed if known.get(key) in PROTECTED}
    useful_added = {key for key in added if known.get(key) in PROTECTED}
    contradiction = {key for key in added if known.get(key) == "misleading"}
    disposition, reason = "uncertain", "The changed originals include unjudged information."
    native = ctx.case["track"] == "synthetic"
    if before_hits == after_hits and after == base:
        sufficient = len(after_hits) == len(groups) and bool(groups)
        all_valuable = bool(base) and all(known.get(k) in PROTECTED for k in base)
        if (sufficient and all_valuable and native) or (native and not groups and not base):
            disposition, reason = "no_change", "Retain the already sufficient reviewed context."
        else:
            reason = "Keep is a candidate. Available annotations do not certify it as preferred."
    elif breaks:
        disposition, reason = "harmful", "Creates a broken authored or explicit reply dependency."
    elif lost and not unknown and sessions is None and native:
        disposition, reason = "harmful", "Drops at least one required authored evidence group."
    elif contradiction and not useful_added and not unknown:
        disposition, reason = "harmful", "Adds reviewed misleading information without useful gain."
    elif useful_removed and useful_added and not unknown:
        disposition, reason = "tradeoff", "Gains a reviewed useful original but loses another."
    elif useful_removed and not useful_added and not unknown:
        disposition, reason = "harmful", "Displaces reviewed useful information without a gain."
    elif not unknown and native and not groups and not after and base:
        disposition, reason = (
            "beneficial",
            "All removed material was irrelevant to a self-contained task.",
        )
    elif not unknown and (useful_added or (native and gained)) and not useful_removed and not lost:
        disposition, reason = "beneficial", "Adds reviewed useful evidence without a known loss."
    elif not unknown and not useful_removed and not useful_added and not (lost or gained):
        disposition, reason = (
            "neutral",
            "The changed material does not improve or damage the answer.",
        )
    return {
        "verdict": disposition,
        "rationale": reason,
        "unjudged_changed_ids": sorted(unknown),
        "registered_gains": sorted(gained),
        "registered_losses": sorted(lost),
        "useful_added": sorted(useful_added),
        "useful_removed": sorted(useful_removed),
        "new_dependencies_broken": breaks,
    }


def write_rows(path, rows):
    require(not path.exists(), f"Refusing to overwrite {path}")
    with path.open("x", encoding="utf-8", newline="\n") as stream:
        for row in rows:
            stream.write(json.dumps(row, separators=(",", ":"), ensure_ascii=False) + "\n")


def case_records(case, reviews):
    ctx = SelectionContext(case)
    session_map = case["evaluation_only"]["sessions"]
    review, groups, dependencies = roles(ctx, reviews)
    baseline_chars = ctx.size(ctx.baseline)
    require(baseline_chars == case["baseline_chars"] <= CAP, "Archived context changed")
    _, hash_before = ctx.context(ctx.baseline)
    choice_sets = defaultdict(set)
    for option, after in operational_choices(ctx):
        choice_sets[after].add(option)
    op_sets = set(choice_sets)
    for option, after in ideal_choices(ctx, review, groups, dependencies, session_map):
        choice_sets[after].add(option)
    context_records, features, targets = [], [], []
    for after, methods in choice_sets.items():
        _, hash_after = ctx.context(after)
        row = feature_row(ctx, after)
        pair = row["pair_id"]
        context_records.append(
            {
                "pair_id": pair,
                "case_id": case["case_id"],
                "before_ids": ctx.ordered(ctx.baseline),
                "after_ids": ctx.ordered(after),
                "before_sha256_prefix": hash_before,
                "after_sha256_prefix": hash_after,
            }
        )
        features.append(row)
        label = label_choice(ctx, after, review, groups, dependencies, session_map)
        targets.append(
            label
            | {
                "pair_id": pair,
                "case_id": case["case_id"],
                "origins": sorted(methods),
                "operational_candidate": after in op_sets,
                "definitive": label["verdict"] not in {"uncertain", "tradeoff"},
                "provenance": "deterministic audit against attributed source judgments",
            }
        )
    label_record = {
        "case_id": case["case_id"],
        "family": case["family"],
        "variant": case["variant"],
        "component": case["cluster"],
        "partition": case["partition"],
        "corpus": case["corpus"],
        "provenance": case["provenance"],
        "native_registered_groups": [sorted(g) for g in groups],
        "session_groups": session_map,
        "reviewed_dependencies": dependencies,
        "capacity": minimum_required(ctx, groups, dependencies, session_map),
        "source_labels": review,
    }
    originals = {
        "case_id": case["case_id"],
        "question": case["question"],
        "history": case["turns"],
        "history_id": stable_id("history", case["turns"]),
    }
    return originals, label_record, context_records, features, targets


def finish():
    PACK.mkdir(exist_ok=True)
    build_files = [EXP / f"{track}.json" for track in ("convomem", "conversational", "synthetic")]
    reviews = prior_reviews()
    outputs = [[], [], [], [], []]
    for path in build_files:
        for case in read(path):
            record = case_records(case, reviews)
            outputs[0].append(record[0])
            outputs[1].append(record[1])
            for index in range(2, 5):
                outputs[index].extend(record[index])
    originals, case_labels, contexts, features, targets = outputs
    require(len(originals) == 450, "Expansion did not match the frozen roster")
    partitions = defaultdict(set)
    for row in case_labels:
        partitions[row["partition"]].add(row["component"])
    require(not partitions["training"] & partitions["calibration"], "Component leakage")
    splits = read(EXP / "roster.json")["reserved"]
    require(
        not set(splits["set_a_components"]) & set.union(*partitions.values()),
        "The final reserve entered the development dataset",
    )
    readiness = {
        "questions": len(originals),
        "unique_history_prefixes": len({r["history_id"] for r in originals}),
        "component_counts": {name: len(groups) for name, groups in partitions.items()},
        "case_labels_by_partition": dict(Counter(r["partition"] for r in case_labels)),
        "role_counts": dict(
            Counter(
                label["label"] for row in case_labels for label in row["source_labels"].values()
            )
        ),
        "pair_labels": dict(Counter(x["verdict"] for x in targets)),
        "operational_pair_labels": dict(
            Counter(x["verdict"] for x in targets if x["operational_candidate"])
        ),
        "reviewer_candidate_labels": dict(
            Counter(
                x["verdict"]
                for x in targets
                if any(k.startswith("reviewer_") for k in x["origins"])
            )
        ),
        "definitive": sum(x["definitive"] for x in targets),
        "capacity": dict(Counter(r["capacity"]["status"] for r in case_labels)),
        "evaluation_status": "reserved metadata, no final-evaluation data labeled or generated",
    }
    for path, rows in zip(
        (
            "originals.jsonl",
            "case-targets.jsonl",
            "contexts.jsonl",
            "runtime-features.jsonl",
            "replacement-targets.jsonl",
        ),
        outputs,
        strict=True,
    ):
        write_rows(PACK / path, rows)
    fixed(PACK / "summary.json", readiness)
    source_files = [
        EXP / "roster.json",
        OUT / "annotations.json",
        EXP / "update-semantic-review.json",
        *build_files,
        Path(__file__),
    ]
    fixed(
        PACK / "provenance.json",
        {
            "inputs": {p.as_posix(): digest(p) for p in source_files},
            "files": {p.name: digest(p) for p in sorted(PACK.glob("*.jsonl"))},
            "final_reserved_components": splits,
        },
    )
    print(json.dumps(readiness, indent=2))


if __name__ == "__main__":
    finish()
