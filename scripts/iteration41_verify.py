"""Verify the completed dataset's original identities, exact sizes and split isolation."""

import json
from collections import Counter

from iteration41_release import RELEASE

from llm_memory_lab.iteration8 import digest, read
from llm_memory_lab.iteration8_threshold_eval import source_cost
from llm_memory_lab.iteration9 import fixed
from llm_memory_lab.iteration10 import require
from llm_memory_lab.memory import _serialize
from llm_memory_lab.store import Message


def rows(name):
    with (RELEASE / name).open(encoding="utf-8") as stream:
        return [json.loads(line) for line in stream]


def main():
    pins = read(RELEASE / "hashes.json")
    require(all(digest(RELEASE / name) == pin for name, pin in pins.items()), "Output pin changed")
    originals = {r["case_id"]: r for r in rows("originals.jsonl")}
    labels = {r["case_id"]: r for r in rows("case-targets.jsonl")}
    choices = {r["pair_id"]: r for r in rows("contexts.jsonl")}
    features = {r["pair_id"]: r for r in rows("runtime-features.jsonl")}
    all_labels = {r["pair_id"]: r for r in rows("all-decisions.jsonl")}
    require(choices.keys() == features.keys() == all_labels.keys(), "Incomplete pair join")
    require(originals.keys() == labels.keys(), "Incomplete case join")
    admitted = {}
    for split in ("training", "calibration"):
        accepted = rows(f"{split}-targets.jsonl")
        require(
            all(x["partition"] == split and x["definitive"] for x in accepted),
            "Unresolved or wrong-partition label entered learning inputs",
        )
        require(not set(admitted) & {x["pair_id"] for x in accepted}, "Pair split overlap")
        admitted.update({r["pair_id"]: r for r in accepted})
    require(
        admitted == {pair: r for pair, r in all_labels.items() if r["definitive"]},
        "Filtered targets differ from the audited set",
    )

    original_turns, original_sizes, original_order = {}, {}, {}
    for case, row in originals.items():
        messages = row["history"]
        original_turns[case] = {m["id"]: m for m in messages}
        original_order[case] = {m["id"]: i for i, m in enumerate(messages)}
        require(
            len(original_turns[case]) == len(messages)
            and labels[case]["source_labels"].keys() <= original_turns[case].keys(),
            "Missing or duplicate source identity",
        )
        if labels[case]["archived_compression"]:
            shell = len(_serialize(Message(**row["question"]), {})[1])
            original_sizes[case] = (
                shell,
                {m["id"]: source_cost(Message(**m))[0] for m in messages},
            )

    forbidden = {
        "verdict",
        "rationale",
        "label",
        "corpus",
        "registered_gains",
        "provenance",
        "independent_reviews",
        "native_registered_groups",
        "partition",
    }
    nonmissing = Counter()
    observations = 0
    for pair, row in choices.items():
        case = row["case_id"]
        feature = features[pair]
        label = all_labels[pair]
        order = original_order[case]
        require(
            case == feature["case_id"] == label["case_id"]
            and label["partition"] == labels[case]["partition"]
            and not forbidden & feature.keys(),
            "Feature labels leaked or pair identity differs",
        )
        shell, costs = original_sizes[case]
        for name in ("before", "after"):
            context = row[f"{name}_ids"]
            require(
                len(set(context)) == len(context)
                and context == sorted(context, key=order.__getitem__)
                and shell + max(0, len(context) - 1) + sum(costs[k] for k in context)
                == feature[f"{name}_chars"]
                <= 6000,
                "Context capacity, order or original identity differs",
            )
        before, after = (set(row[f"{side}_ids"]) for side in ("before", "after"))
        require(
            set(feature["added_ids"]) == after - before
            and set(feature["removed_ids"]) == before - after
            and set(feature["retained_ids"]) == before & after,
            "Runtime feature membership differs from context diff",
        )
        if label["verdict"] == "beneficial" and label["definitive"]:
            require(
                not any(
                    label.get(k)
                    for k in ("registered_losses", "useful_removed", "new_dependencies_broken")
                ),
                "A verified gain loses preservation checks",
            )
        for value in feature["added"] + feature["removed"]:
            require(not forbidden & value.keys(), "Turn feature leaked evaluator data")
            observations += 1
            for key in ("bm25", "semantic", "anchors", "fused"):
                if value.get(key) is not None:
                    nonmissing[key] += 1

    result = {
        "hashes_verified": len(pins),
        "original_cases_verified": len(originals),
        "exact_context_pairs_verified": len(choices),
        "definitive_targets_verified": len(admitted),
        "changed_turn_feature_occurrences": observations,
        "nonmissing_score_feature_occurrences": dict(nonmissing),
    }
    fixed(RELEASE.parent / "verification.json", result)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
