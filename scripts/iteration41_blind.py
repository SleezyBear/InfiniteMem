"""Prepare the larger pass's independent, condition-masked semantic review."""

import json
from collections import Counter

from iteration41_dataset import PACK
from iteration41_prepare import stable_id

from llm_memory_lab.iteration9 import fixed
from llm_memory_lab.iteration10 import require


def read_lines(name):
    with (PACK / name).open(encoding="utf-8") as stream:
        return [json.loads(line) for line in stream]


def cards():
    originals = {r["case_id"]: r for r in read_lines("originals.jsonl")}
    labels = {r["case_id"]: r for r in read_lines("case-targets.jsonl")}
    contexts = {r["pair_id"]: r for r in read_lines("contexts.jsonl")}
    pairs = [
        r
        for r in read_lines("replacement-targets.jsonl")
        if r["operational_candidate"]
        and contexts[r["pair_id"]]["before_ids"] != contexts[r["pair_id"]]["after_ids"]
    ]
    selected, used = [], Counter()
    # Ask for review across likely gains, losses and ground-truth-neutral
    # examples. The reviewers are not shown these sampling strata.
    for corpus, quota in (("convomem", 16), ("lufy", 7), ("rumba", 7), ("synthetic", 6)):
        section = [r for r in pairs if labels[r["case_id"]]["corpus"] == corpus]
        for i in range(quota):
            wanted = ("gain", "loss", "uncertain", "comparison")[i % 4]

            def order(row):
                case = labels[row["case_id"]]
                compound = (case["component"], case["partition"])
                if wanted == "gain":
                    match = bool(row["registered_gains"])
                elif wanted == "loss":
                    match = bool(row["registered_losses"])
                elif wanted == "uncertain":
                    match = row["verdict"] == "uncertain"
                else:
                    match = row["verdict"] in {"neutral", "tradeoff", "harmful", "beneficial"}
                return (
                    used[row["case_id"]],
                    not match,
                    used[compound],
                    stable_id("review-selection", row["pair_id"]),
                )

            chosen = min(section, key=order)
            selected.append(chosen)
            section.remove(chosen)
            used[chosen["case_id"]] += 1
            case = labels[chosen["case_id"]]
            used[case["component"], case["partition"]] += 1

    mapping, out = {}, []
    for row in selected:
        pair = row["pair_id"]
        src = originals[row["case_id"]]
        variants = contexts[pair]
        by_id = {m["id"]: m for m in src["history"]}
        stable = stable_id("iteration41-independent", pair)
        flip = bool(int(stable[0], 16) % 2)
        sides = [[by_id[key] for key in variants[f"{side}_ids"]] for side in ("before", "after")]
        out.append(
            {
                "card_id": stable,
                "question": src["question"]["text"],
                "left": sides[flip],
                "right": sides[not flip],
            }
        )
        mapping[stable] = {"pair_id": pair, "proposed_side": "left" if flip else "right"}
    require(len(out) == len(mapping) == 36, "Independent review scope differs")
    fixed(PACK / "blinded-expanded.json", sorted(out, key=lambda x: x["card_id"]))
    fixed(PACK / "blinded-expanded-key.json", mapping)


if __name__ == "__main__":
    cards()
