"""Build blind review cards and compare the completed formatting probes."""

import argparse
import json
from collections import Counter
from math import ceil
from pathlib import Path
from statistics import median

from iteration29_run import encode, read, save, sha
from iteration54_run import frozen as prior_frozen
from iteration55_answer_run import PIN, RUN, finished, preflight
from iteration55_formatting import inline_format, object_format

OUT = Path("outputs/iteration55")
PRIOR = Path("outputs/iteration54")
LA = "labeled_compact_messages"
IN = "inline_verified_speaker"


def companion():
    plan, model, requests, controls = preflight()
    prior, _, _, _ = prior_frozen()
    old = read(PRIOR / "answer-results.json")
    by_key = {
        (case, r["request"]): r for case, values in old["cases"].items() for r in values.values()
    }
    slots = {(r["id"], r["request_sha256"]): r for r in prior["calls"]}
    prior_cards = {r["card"]: r for r in read(PRIOR / "blind-cards.json")}
    originals = read(PRIOR / "blind-originals.json")
    available = finished(requests, model)
    rows = {}
    board = []
    normalized = {}
    for probe in plan["candidates"]:
        case = probe["case"]
        key = probe["sha256"]
        ctrl = probe["reuse_control_request_sha256"]
        history = json.loads(slots[case, ctrl]["request"]["input"])
        transform = {LA: object_format, IN: inline_format}[probe["variant"]]
        if json.loads(probe["request"]["input"]) != transform(history):
            raise ValueError("A proposed request no longer reproduces its exact format change.")
        card = sha(encode(["iteration55-formatting-blind", case, key]))[:24]
        reference = by_key[case, ctrl]
        if key not in available:
            continue
        response = read(RUN / f"{key}.json")
        expected = prior_cards[reference["card"]]["expected"]
        board.append(
            {
                "card": card,
                "question": history["question"],
                "expected": expected,
                "answer": response["answer"],
            }
        )
        normalized[card] = originals[reference["card"]]
        rows[card] = {
            "request": key,
            "case": case,
            "variant": probe["variant"],
            "control": reference,
            "stock": by_key[case, probe["original_stock_request_sha256"]],
            "response": response,
        }
    save(OUT / "formatting-blind-cards.json", sorted(board, key=lambda r: r["card"]))
    save(OUT / "formatting-blind-originals.json", normalized)
    print(f"{len(rows)}/12 formatting answers ready for blind review.")
    return rows, available, controls


def distribution(values):
    ordered = sorted(values)
    return [median(ordered), ordered[ceil(len(ordered) * 0.95) - 1], ordered[-1]]


def finalize():
    rows, available, controls = companion()
    completion = read(RUN / "complete.json")
    if completion != {"panel_sha256": PIN, "receipts": available} or len(rows) != 12:
        raise ValueError("The completed answer inventory differs.")
    grades = read(OUT / "formatting-blind-grades.json")
    if grades.keys() != rows.keys():
        raise ValueError("Blind grades are incomplete.")
    groups = {}
    for identity, case in rows.items():
        grade = grades[identity]
        if (
            grade["quality"] not in "CPWU"
            or grade["grounding"] not in "SMAU"
            or grade["attribution"] not in "SMAU"
            or grade["outdated"] not in "YNU"
        ):
            raise ValueError("Unrecognized answer grade.")
        response = case.pop("response")
        case["probe"] = grade | {
            "answer": response["answer"],
            "input_tokens": response["stats"]["input_tokens"],
            "output_tokens": response["stats"]["total_output_tokens"],
            "remote_ms": response["remote_ms"],
        }
        groups.setdefault(case["variant"], []).append(case)
    comparisons = {}
    for variant, cases in groups.items():
        counts = Counter()
        for case in cases:
            for k in ("probe", "control", "stock"):
                a = case[k]
                counts[f"{k}_complete"] += a["quality"] == "C"
                counts[f"{k}_grounded_complete"] += a["quality"] == "C" and a["grounding"] == "S"
                counts[f"{k}_unsupported"] += a["grounding"] == "M"
                counts[f"{k}_uncertain_or_wrong_attribution"] += a["attribution"] in "MU"
            a, b = case["control"], case["probe"]
            ac, bc = (x["quality"] == "C" for x in (a, b))
            ag, bg = (x["quality"] == "C" and x["grounding"] == "S" for x in (a, b))
            counts["complete_gains"] += bc and not ac
            counts["complete_losses"] += ac and not bc
            counts["grounded_gains"] += bg and not ag
            counts["grounded_losses"] += ag and not bg
        comparisons[variant] = {
            "cases": len(cases),
            "grades": counts,
            "input_tokens": {
                k: distribution([r[k]["input_tokens"] for r in cases])
                for k in ("stock", "control", "probe")
            },
            "remote_ms": {
                k: distribution([r[k]["remote_ms"] for r in cases])
                for k in ("stock", "control", "probe")
            },
        }
    save(
        OUT / "formatting-answer-results.json",
        {
            "panel_sha256": PIN,
            "new_calls": len(available),
            "reused_controls": len(controls),
            "format_comparisons": comparisons,
            "cases": rows,
            "new_api_ms": distribution([r["probe"]["remote_ms"] for r in rows.values()]),
            "new_api_total_seconds": sum(r["probe"]["remote_ms"] for r in rows.values()) / 1000,
        },
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--final", action="store_true")
    finalize() if parser.parse_args().final else companion()
