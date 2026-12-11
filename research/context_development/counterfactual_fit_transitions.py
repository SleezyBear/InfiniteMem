"""Check whether the new training loss improved decisions on its own fitting cases."""

from collections import Counter, defaultdict
from functools import lru_cache

import numpy as np

from research.context_selection.data import digest, read

from .counterfactual_data import key, write_new
from .counterfactual_scoped_supervision import OUTPUT
from .counterfactual_student import DirectNecessity, LinguisticBackbone
from .counterfactual_training import aligned_comparisons, load_training_weights, prepare
from .counterfactual_verified_scale import REPLY_ARMS, load_roster


def fitting_checks(rows, pairs):
    lookup = {row["case_id"]: row for row in rows}
    candidates = defaultdict(list)
    for edge in pairs:
        left, right = (lookup[edge[k]] for k in ("left", "right"))
        if left["status"] != "sufficient" or right["status"] != "sufficient":
            continue
        if left["history"] != right["history"]:
            continue
        if left["question"]["text"] == right["question"]["text"]:
            continue
        if not set(edge["present_in_both"]) & (
            set(edge["became_necessary"]) | set(edge["became_unnecessary"])
        ):
            continue
        candidates[left["source_service"]].append(edge)
    choices = []
    for source, edges in sorted(candidates.items()):
        families = set()
        ordered = sorted(
            edges, key=lambda e: key("fit-transition-diagnostic", e["left"], e["right"]),
        )
        for edge in ordered:
            family = lookup[edge["left"]]["family"]
            if family in families:
                continue
            families.add(family)
            choices.append((source, edge))
            if len(families) == 20:
                break
    return lookup, choices


def main():
    stage = OUTPUT / "curve-8000-decision-change"
    rows, edges, _, _, _ = load_roster(8000, reply_trial=True)
    receipt = read(stage / "run-plan.json")
    if set(receipt["case_ids"]) != {row["case_id"] for row in rows}:
        raise ValueError("The diagnostic fitting examples differ from the completed run")
    lookup, selected = fitting_checks(rows, edges)
    encoder = LinguisticBackbone(threads=1)
    models = {name: DirectNecessity(encoder.gain) for name in REPLY_ARMS}
    for name, model in models.items():
        load_training_weights(stage / "epoch-01.json", name, model)

    @lru_cache(maxsize=4)
    def evaluate(identity):
        features, _, _, ids = prepare(encoder, lookup[identity])
        return {name: model.forward(features)[0] for name, model in models.items()}, ids

    totals = defaultdict(Counter)
    for source, edge in selected:
        before, left = evaluate(edge["left"])
        after, right = evaluate(edge["right"])
        a, b, direction = aligned_comparisons(edge, left, right)
        active = direction != 0
        a, b, direction = a[active], b[active], direction[active]
        for name in models:
            previous, next_ = before[name][a], after[name][b]
            counters = totals[source, name]
            counters["pairs"] += 1
            counters["changed_originals"] += len(direction)
            counters["correct_score_movement"] += int(np.count_nonzero(
                (next_ - previous) * direction > 0,
            ))
            counters["correct_membership_change"] += int(np.count_nonzero(
                ((previous >= 0) == (direction < 0)) & ((next_ >= 0) == (direction > 0)),
            ))
    result = [{"source": source, "arm": name, **counters}
              for (source, name), counters in sorted(totals.items())]
    write_new(OUTPUT / "decision-change-fitting-audit.json", {
        "scope": "A fixed sample of fitting conversations included in the completed pass. "
        "This measures learning on seen sources.",
        "training_plan_sha256": digest(stage / "run-plan.json"),
        "training_checkpoint_receipt_sha256": digest(stage / "epoch-01.json"),
        "selected_pairs": [{k: edge[k] for k in ("left", "right")} for _, edge in selected],
        "results": result, "answering_calls": 0,
    })
    print(result, flush=True)


if __name__ == "__main__":
    main()
