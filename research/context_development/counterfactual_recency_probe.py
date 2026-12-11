"""Measure learned selection when unseen unrelated originals change position."""

from collections import Counter, defaultdict

from llm_memory_lab.store import Message
from research.context_selection.data import digest, read

from .counterfactual_data import key, write_new
from .counterfactual_live import load_direct_models
from .counterfactual_recency_training import ARM, PARENT_ARM
from .counterfactual_request_first import FIT
from .counterfactual_training import direct_pick


def evaluate():
    first = FIT / "trained-recency-position-probe.json"
    workflows = FIT / "published-request-development.json"
    fresh = FIT / "fresh-open-development.json"
    plan = FIT / "recency-expanded" / "run-plan.json"
    already_used = {row["case_id"] for row in read(first)["rows"]}
    reports = read(fresh)["cases"]
    donors, = (row for row in reports if row["question"]["text"] == "Which one?")
    # These whole turns discuss presidents. Their subject is unrelated to the workflow offers.
    distractors = [Message(**donors["history"][i]) for i in (7, 9)]
    if set(read(plan)["distractor_originals"]) & {m.id for m in distractors}:
        raise ValueError("Fitting clips entered the fresh position diagnostic")
    cases = [r for r in read(workflows)["cases"]
             if r["distinction"] == "followup_to_named_offer" and r["case_id"] not in already_used]
    cases.sort(key=lambda r: key("new-position-test-family", r["case_id"]))
    totals, results, weight_pins = defaultdict(lambda: defaultdict(Counter)), [], {}
    for stage, arm in (("matched-curve", PARENT_ARM), ("recency-expanded", ARM)):
        encoder, models, pins = load_direct_models(FIT / stage, 1, 1, False, arms=(arm,))
        weight_pins.update(pins)
        model = models[arm]
        for row in cases:
            question = Message(**row["question"])
            history = [Message(**m) for m in row["history"]]
            refs = [set(option) for option in row["accepted_selections"]]
            distractor_ids = {m.id for m in distractors}
            for position, view in (("original", history), ("before", distractors + history),
                                   ("after", history + distractors)):
                logits, _ = model.forward(encoder.features(question, view))
                positions = direct_pick(logits)
                selection = [m.id for i, m in enumerate(view, 1) if i in positions]
                picked = set(selection)
                scores = {
                    "cases": 1, "exact": picked in refs,
                    "complete": any(option <= picked for option in refs),
                    "empty": not picked, "unrelated_selected": len(picked & distractor_ids),
                }
                totals[arm][position].update(scores)
                results.append({"case_id": row["case_id"], "model": arm, "position": position,
                                "selected": selection, "scores": scores})
    write_new(FIT / "fresh-position-comparison.json", {
        "scope": "Representation diagnostic. Identical prompt and original evidence in each pair.",
        "test_roster_sha256": digest(workflows), "fresh_distractor_source_sha256": digest(fresh),
        "earlier_position_probe_sha256": digest(first), "weights_sha256": weight_pins,
        "distractor_ids": [m.id for m in distractors], "results": totals, "records": results,
        "answering_calls": 0,
    })
    print({arm: {position: dict(row) for position, row in values.items()}
           for arm, values in totals.items()}, flush=True)


if __name__ == "__main__":
    evaluate()
