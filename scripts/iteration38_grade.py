"""Prepare the arm-blinded grounding review and summarize human answer grades."""

import argparse
import json
from collections import Counter
from math import ceil
from statistics import median

from iteration38_run import (
    ARMS,
    OUT,
    RUN,
    StopRun,
    encode,
    frozen,
    read,
    save,
    schedule,
    sha,
    valid,
)

LEVELS = ("wrong", "abstained", "partial", "complete")
FLAGS = ("grounded", "unsupported", "outdated", "useful_explanation", "useful_personalization")


def completed():
    inputs, _, pin = frozen()
    run, complete = read(RUN / "run.json"), read(RUN / "complete.json")
    groups = schedule(inputs, run["model"]["instance"])
    if (
        run["protocol"] != pin
        or complete["protocol"] != pin
        or complete["conditions"] != len(inputs) * len(ARMS)
        or set(complete["receipts"]) != set(groups)
    ):
        raise StopRun("Completed run does not match the frozen schedule.")
    receipts = {}
    for key, expected in complete["receipts"].items():
        path = RUN / f"{key}.json"
        if sha(path.read_bytes()) != expected:
            raise StopRun("A completed answer receipt was changed.")
        row = read(path)
        valid(row, key, run["model"])
        receipts[key] = row
    rubrics = {x["id"]: x for x in read(OUT / "rubric.json")["cases"]}
    return inputs, rubrics, groups, receipts, complete


def card_id(key):
    return sha(encode(["iteration38-blind", key]))[:20]


def grounding(groups, receipts):
    cards = []
    for key, group in groups.items():
        payload = json.loads(group["request"]["input"])
        cards.append(
            {
                "card": card_id(key),
                "question": payload["question"],
                "history": payload["history"],
                "answer": receipts[key]["answer"],
            }
        )
    save(RUN / "blinded-grounding.json", sorted(cards, key=lambda x: x["card"]))


def distribution(values):
    ordered = sorted(values)
    return {
        "median": median(ordered),
        "p95": ordered[ceil(len(ordered) * 0.95) - 1],
        "max": ordered[-1],
    }


def validate_grades(grades, groups, receipts):
    if set(grades) != {card_id(k) for k in groups}:
        raise StopRun("Human grades must cover every unique blinded card.")
    for key, group in groups.items():
        g = grades[card_id(key)]
        payload = json.loads(group["request"]["input"])
        ids = {x["id"] for x in payload["history"]}
        if (
            g.get("answer_sha256") != sha(encode(receipts[key]["answer"]))
            or g.get("verdict") not in LEVELS
            or not all(isinstance(g.get(name), bool) for name in FLAGS)
            or not isinstance(g.get("source_ids"), list)
            or not set(g["source_ids"]) <= ids
            or not isinstance(g.get("note"), str)
            or not g["note"].strip()
        ):
            raise StopRun("A blinded grade differs from the answer or its supplied sources.")


def paired(rows, left, right):
    changes = Counter()
    for row in rows:
        a, b = row["conditions"][left], row["conditions"][right]
        before, after = [r["verdict"] == "complete" for r in (a, b)]
        changes.update(correct_gained=after and not before, correct_lost=before and not after)
        for flag in (*FLAGS, "uses_reviewed_background"):
            changes[f"{flag}_gained"] += b[flag] and not a[flag]
            changes[f"{flag}_lost"] += a[flag] and not b[flag]
    return changes


def summarize(inputs, rubric, groups, receipts, complete):
    grades = read(RUN / "human-grades.json")
    validate_grades(grades, groups, receipts)
    by_use = {
        (use["case"], use["arm"]): key for key, group in groups.items() for use in group["uses"]
    }
    rows = []
    for case in inputs:
        k = case["id"]
        review = rubric[k]
        background = set(case["arms"]["with_background"]) - set(case["arms"]["necessary"])
        conditions = {}
        for arm in ARMS:
            key = by_use[k, arm]
            grade, receipt = grades[card_id(key)], receipts[key]
            conditions[arm] = grade | {
                "uses_reviewed_background": bool(set(grade["source_ids"]) & background),
                "actual_input_tokens": receipt["stats"]["input_tokens"],
                "remote_ms": receipt["remote_ms"],
                "source_evidence": review["arm_evidence"][arm],
            }
        rows.append({"id": k, "stratum": review["stratum"], "conditions": conditions})
    cohorts = {"all": rows} | {
        name: [r for r in rows if r["stratum"] == name]
        for name in ("diagnostic", "fresh", "control")
    }
    cohorts["background_contrast"] = [
        row
        for row in rows
        if by_use[row["id"], "with_background"] != by_use[row["id"], "necessary"]
    ]
    tables = {}
    for name, cohort in cohorts.items():
        table = {}
        for arm in ARMS:
            results = [row["conditions"][arm] for row in cohort]
            table[arm] = {
                "verdicts": Counter(x["verdict"] for x in results),
                **{k: sum(x[k] for x in results) for k in (*FLAGS, "uses_reviewed_background")},
                "input_tokens": distribution(x["actual_input_tokens"] for x in results),
                "remote_ms": distribution(x["remote_ms"] for x in results),
            }
        table["paired"] = {
            f"{left}_to_{right}": paired(cohort, left, right)
            for left, right in (
                ("compression", "verified_connections"),
                ("compression", "necessary"),
                ("compression", "with_background"),
                ("necessary", "with_background"),
            )
        }
        tables[name] = table
    save(
        RUN / "graded-results.json",
        {
            "complete_sha256": sha((RUN / "complete.json").read_bytes()),
            "grades_sha256": sha((RUN / "human-grades.json").read_bytes()),
            "conditions": complete["conditions"],
            "historical_reuse": complete["historical_reuse"],
            "cohorts": tables,
            "rows": rows,
        },
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=("grounding", "summary"))
    stage = parser.parse_args().stage
    inputs, rubric, groups, receipts, complete = completed()
    if stage == "grounding":
        grounding(groups, receipts)
    else:
        summarize(inputs, rubric, groups, receipts, complete)


if __name__ == "__main__":
    main()
