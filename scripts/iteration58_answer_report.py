"""Prepare blinded review cards and consolidate Iteration 58 answer verification."""

import argparse
import json
from collections import Counter, defaultdict
from pathlib import Path

from iteration29_run import encode, read, save, sha
from iteration53_report import dist
from iteration58_answer_run import OUT, PIN, RUN, completion, inventory, preflight, require

P54 = Path("outputs/iteration54")
P55 = Path("outputs/iteration55")
CODES = {"quality": "CPWU", "grounding": "SMAU", "attribution": "SMAU", "outdated": "YNU"}


def baseline():
    plan, model, requests, controls = preflight()
    prior54 = read(P54 / "answer-results.json")
    prior55 = read(P55 / "formatting-answer-results.json")
    cards54 = {r["card"]: r for r in read(P54 / "blind-cards.json")}
    require(prior54["panel"] == plan["prior_panel_sha256"], "Prior grading panel differs.")
    by_case = {
        (case, x["request"]): x for case, arms in prior54["cases"].items()
        for x in arms.values()
    }
    probes55 = {x["request"]: x["probe"] for x in prior55["cases"].values()}
    panel = {}
    for candidate in plan["candidates"]:
        ref = candidate["controls"]
        case, key = candidate["case"], candidate["request_sha256"]
        prior = {
            "original": by_case[case, ref["original"]],
            "compact": by_case[case, ref["iteration53_compact"]],
            "iteration55": probes55[ref["iteration55_verified"]],
        }
        reference = cards54[prior["compact"]["card"]]
        results = {}
        for arm, grade in prior.items():
            metrics = measured(controls[key][arm])
            require(all(grade[k] == metrics[k] for k in ("answer", "input_tokens",
                                                        "output_tokens", "remote_ms")),
                    "Archived grade and exact receipt differ.")
            results[arm] = grade_fields(grade) | metrics
        panel[key] = {
            "case": case,
            "stratum": candidate["stratum"],
            "question": reference["question"],
            "expected": reference["expected"],
            "controls": ref,
            "results": results,
        }
    return panel, model, requests


def grade_fields(grade):
    require(
        all(grade[field] in allowed and len(grade[field]) == 1
            for field, allowed in CODES.items()) and isinstance(grade["note"], str),
        "A blind grade is invalid.",
    )
    return {k: grade[k] for k in (*CODES, "note")}


def measured(receipt):
    stats = receipt["stats"]
    return {
        "request_sha256": receipt["request_sha256"],
        "answer": receipt["answer"],
        "input_tokens": stats["input_tokens"],
        "output_tokens": stats["total_output_tokens"],
        "remote_ms": receipt["remote_ms"],
        "ttft_seconds": stats.get("time_to_first_token_seconds"),
        "generation_tokens_per_second": stats.get("tokens_per_second"),
    }


def cards(panel, model, requests):
    receipts = inventory(requests, model)
    available = {}
    for key in receipts:
        prior = panel[key]
        card = sha(encode(["iteration58-blind", key]))[:24]
        receipt = read(RUN / f"{key}.json")
        context = json.loads(requests[key]["input"])
        record = {
            "card": card,
            "question": prior["question"],
            "expected": prior["expected"],
            "answer": receipt["answer"],
            "memories": [
                {**message, "conversation": group["conversation"]}
                for group in context["history"] for message in group["messages"]
            ],
        }
        available[card] = (key, record, receipt)
    return available, receipts


def summarize(rows):
    comparisons = ("original", "compact", "iteration55")
    total = defaultdict(Counter)
    samples = defaultdict(lambda: defaultdict(list))
    changes = defaultdict(Counter)
    for row in rows:
        arms = row["results"]
        for name, arm in arms.items():
            t = total[name]
            t["complete"] += arm["quality"] == "C"
            t["partial"] += arm["quality"] == "P"
            t["wrong"] += arm["quality"] == "W"
            t["unanswered"] += arm["quality"] == "U"
            t["grounded_complete"] += arm["quality"] == "C" and arm["grounding"] == "S"
            t["unsupported_claims"] += arm["grounding"] == "M"
            t["outdated"] += arm["outdated"] == "Y"
            for field in ("grounding", "attribution"):
                t[f"{field}_{arm[field]}"] += 1
            for k in ("input_tokens", "output_tokens", "remote_ms", "ttft_seconds"):
                if arm[k] is not None:
                    samples[name][k].append(arm[k])
        for comparison in comparisons:
            old, new = arms[comparison], arms["refined"]
            pair = changes[comparison]
            for label, previous, current in (
                ("complete", old["quality"] == "C", new["quality"] == "C"),
                ("grounded_complete",
                 old["quality"] == "C" and old["grounding"] == "S",
                 new["quality"] == "C" and new["grounding"] == "S"),
                ("supported_attribution",
                 old["attribution"] == "S", new["attribution"] == "S"),
                ("unsupported", old["grounding"] == "M", new["grounding"] == "M"),
                ("outdated", old["outdated"] == "Y", new["outdated"] == "Y"),
            ):
                pair[f"{label}_gained"] += current and not previous
                pair[f"{label}_lost"] += previous and not current
                pair[f"{label}_preserved"] += previous and current
            for field in ("input_tokens", "output_tokens", "remote_ms", "ttft_seconds"):
                if new[field] is not None and old[field] is not None:
                    samples[f"refined_minus_{comparison}"][field].append(new[field] - old[field])
    return {
        "slots": len(rows),
        "unique_questions": len({r["case"] for r in rows}),
        "grades": total,
        "paired": changes,
        "measurements": {arm: {k: dist(v) | {"sum": sum(v), "n": len(v)}
                               for k, v in data.items()} for arm, data in samples.items()},
    }


def main(action):
    panel, model, requests = baseline()
    if action == "baseline":
        save(OUT / "formatting-control-results.json", {
            "panel_sha256": PIN,
            "slots": list(panel.values()),
            "unique_control_receipts": len({
                actual for p in panel.values() for actual in p["controls"].values()
            }),
        })
        print("Verified archived grades and performance for 36 control slots.")
        return
    available, receipts = cards(panel, model, requests)
    save(OUT / "formatting-blind-cards.json",
         [available[key][1] for key in sorted(available)])
    if action == "cards":
        print(f"{len(available)}/12 answers prepared for review.")
        return
    require(len(receipts) == 12 and read(RUN / "complete.json") == completion(receipts),
            "The twelve completed receipts are required for final grading.")
    grades = read(OUT / "formatting-blind-grades.json")
    require(grades.keys() == available.keys(), "Blind grades do not cover the frozen requests.")
    for card, (key, _, receipt) in available.items():
        panel[key]["results"]["refined"] = grade_fields(grades[card]) | measured(receipt)
    rows = list(panel.values())
    stratified = defaultdict(list)
    for row in rows:
        stratified[row["stratum"]].append(row)
    save(OUT / "formatting-answer-results.json", {
        "panel_sha256": PIN,
        "receipts": receipts,
        "total": summarize(rows),
        "strata": {k: summarize(v) for k, v in stratified.items()},
        "slots": rows,
    })
    print("Verified 12 graded answers and wrote paired answer results.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("baseline", "cards", "final"))
    main(parser.parse_args().action)
