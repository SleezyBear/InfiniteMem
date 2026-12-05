"""Prepare blind cards from verified receipts and consolidate reviewed answers."""

import argparse
import json
from collections import Counter, defaultdict
from math import ceil
from pathlib import Path
from statistics import median

from iteration29_run import encode, read, save, sha
from iteration54_run import OUT, RUN, frozen, inventory

REFERENCE = Path("outputs/iteration45/case-results.json")
REGISTRY = Path("outputs/iteration52/protocol.json")
EXTRA = {
    "39d3e8cb3b0d2e6b359f3467": (
        "Q3's current KPI is the Lead-to-Opportunity Conversion Rate. Number of Sales "
        "Qualified Leads was the Q2 metric. The question asks for the current KPI."
    ),
    "e2a056a09a05ce2e76e35eee": (
        "Moonstone (adularia), amethyst and garnet. The user called moonstone one of their "
        "favorite stones, says they love amethysts and has loved the garnets since youth."
    ),
}
CODES = {"C", "P", "W", "U"}
GROUNDING = {"S", "M", "A", "U"}
ATTRIBUTION = {"S", "M", "A", "U"}


def cards():
    p, pin, requests, old = frozen()
    ready = inventory(requests, old, p, pin)
    prior = {r["id"]: r for r in read(REFERENCE)["cases"]}
    registry = {r["id"]: r["iteration45_id"] for r in read(REGISTRY)["case_roster"]}
    answers = {k: v[0] for k, v in old.items()} | {k: read(RUN / f"{k}.json") for k in ready}
    rows, codebook, originals = {}, defaultdict(list), {}
    for slot in p["calls"]:
        case = slot["id"]
        reference = prior.get(case) or prior.get(registry.get(case))
        request = slot["request_sha256"]
        decoded = json.loads(slot["request"]["input"])
        secret = sha(encode(["iteration54-blind", case, request]))[:24]
        codebook[secret].append((case, slot["condition"], request))
        if request not in answers:
            continue
        row = answers[request]
        rows[secret] = {
            "card": secret,
            "question": decoded["question"],
            "expected": reference["reference"]["expected"] if reference else EXTRA[case],
            "answer": row["answer"],
        }
        compact = decoded.get("messages")
        if compact is None:
            supplied = [
                {
                    "turn": idx,
                    "role": m["role"],
                    "text": m["text"],
                    "conversation_id": m["conversation_id"],
                    "timestamp": m["timestamp"],
                }
                for idx, m in enumerate(decoded["history"], 1)
            ]
        else:
            names = {
                i: name
                for name, ids in decoded.get("verified_speakers_by_turn", {}).items()
                for i in ids
            }
            supplied = [
                {
                    "turn": seq,
                    "role": role,
                    "text": text,
                    "conversation_id": str(conversation),
                    "timestamp": decoded["timestamps"][str(stamp)],
                    "verified_speaker": names.get(seq),
                }
                for seq, conversation, stamp, role, text, *_ in compact
            ]
        aliases = {
            k: i for i, k in enumerate(dict.fromkeys(m["conversation_id"] for m in supplied))
        }
        for m in supplied:
            m["conversation_id"] = aliases[m["conversation_id"]]
        originals[secret] = supplied
    ordered = sorted(rows.values(), key=lambda r: (r["question"], r["card"]))
    OUT.mkdir(exist_ok=True)
    save(OUT / "blind-cards.json", ordered)
    save(OUT / "blind-originals.json", originals)
    save(OUT / "blind-map.json", dict(codebook))
    print(f"{len(ordered)}/{len(codebook)} unique answer cards ready.")
    return ordered, codebook, answers, pin


def tendency(values):
    if not values:
        return None
    values = sorted(values)
    return [median(values), values[ceil(len(values) * 0.95) - 1], values[-1]]


def result():
    board, mapping, answers, pin = cards()
    grades = read(OUT / "blind-grades.json")
    if set(grades) != set(mapping) or len(board) != len(mapping):
        raise ValueError("Blinded answer grading is incomplete")
    complete = read(RUN / "complete.json")
    panel, _, requests, old = frozen()
    if (
        complete["panel_sha256"] != pin
        or complete["receipts"] != inventory(requests, old, panel, pin)
        or complete["archive"] != {k: v[1] for k, v in old.items()}
        or len(complete["receipts"]) != 54
    ):
        raise ValueError("Complete answering inventory differs")
    rows = {}
    for card, slots in mapping.items():
        grade = grades[card]
        if (
            grade["quality"] not in CODES
            or grade["grounding"] not in GROUNDING
            or grade["attribution"] not in ATTRIBUTION
            or grade["outdated"] not in {"Y", "N", "U"}
        ):
            raise ValueError("Unrecognized blinded grade")
        for case, arm, request in slots:
            answer = answers[request]
            rows.setdefault(case, {})[arm] = grade | {
                "card": card,
                "request": request,
                "answer": answer["answer"],
                "input_tokens": answer["stats"]["input_tokens"],
                "output_tokens": answer["stats"]["total_output_tokens"],
                "remote_ms": answer["remote_ms"],
                "ttft_seconds": answer["stats"].get("time_to_first_token_seconds"),
                "generation_tokens_per_second": answer["stats"].get("tokens_per_second"),
            }
    pairs = defaultdict(list)
    for case, conditions in rows.items():
        a = conditions["A / archived Compression"]
        if "B / compact same Compression memory" in conditions:
            b = conditions["B / compact same Compression memory"]
        else:
            b = conditions["B"]
        pairs["same_originals"].append((case, a, b))
        if "compact necessary reference with attribution" in conditions:
            pairs["attribution"].append(
                (
                    case,
                    conditions["compact necessary reference"],
                    conditions["compact necessary reference with attribution"],
                )
            )
            pairs["same_short_originals"].append(
                (
                    case,
                    conditions["archived necessary reference"],
                    conditions["compact necessary reference"],
                )
            )
            pairs["archived_failure_to_enriched"].append(
                (
                    case,
                    conditions["archived necessary reference"],
                    conditions["compact necessary reference with attribution"],
                )
            )
        else:
            pairs["recovery"].append((case, b, conditions["D"]))
    summary = {}
    for name, entries in pairs.items():
        tally = Counter()
        for _, a, b in entries:
            aa, bb = a["quality"] == "C", b["quality"] == "C"
            tally["A_complete"] += aa
            tally["B_complete"] += bb
            tally["A_grounded_complete"] += aa and a["grounding"] == "S"
            tally["B_grounded_complete"] += bb and b["grounding"] == "S"
            tally["gains"] += bb and not aa
            tally["losses"] += aa and not bb
            tally["A_mixed_or_unsupported"] += a["grounding"] == "M"
            tally["B_mixed_or_unsupported"] += b["grounding"] == "M"
            tally["A_misattributed"] += a["attribution"] == "M"
            tally["B_misattributed"] += b["attribution"] == "M"
            tally["A_outdated"] += a["outdated"] == "Y"
            tally["B_outdated"] += b["outdated"] == "Y"
            tally["A_partial"] += a["quality"] == "P"
            tally["B_partial"] += b["quality"] == "P"
            tally["A_attribution_uncertain"] += a["attribution"] == "U"
            tally["B_attribution_uncertain"] += b["attribution"] == "U"
            tally["A_uncertain"] += a["quality"] == "U"
            tally["B_uncertain"] += b["quality"] == "U"
        summary[name] = {
            "cases": len(entries),
            "counts": dict(tally),
            "A_input_tokens": tendency([a["input_tokens"] for _, a, _ in entries]),
            "B_input_tokens": tendency([b["input_tokens"] for _, _, b in entries]),
            "A_minus_B_tokens": tendency(
                [a["input_tokens"] - b["input_tokens"] for _, a, b in entries]
            ),
            "A_ms": tendency([a["remote_ms"] for _, a, _ in entries]),
            "B_ms": tendency([b["remote_ms"] for _, _, b in entries]),
            "pairs": [[case, a["card"], b["card"]] for case, a, b in entries],
        }
    new = [answers[k] for k in requests.keys() - old.keys()]
    save(
        OUT / "answer-results.json",
        {
            "comparisons": summary,
            "cases": rows,
            "new": len(new),
            "reused": len(old),
            "new_remote_ms": tendency([r["remote_ms"] for r in new]),
            "new_input_tokens": tendency([r["stats"]["input_tokens"] for r in new]),
            "new_output_tokens": tendency([r["stats"]["total_output_tokens"] for r in new]),
            "new_total_remote_seconds": sum(r["remote_ms"] for r in new) / 1000,
            "new_ttft_seconds": tendency(
                [
                    r["stats"]["time_to_first_token_seconds"]
                    for r in new
                    if isinstance(r["stats"].get("time_to_first_token_seconds"), (int, float))
                ]
            ),
            "new_generation_tokens_per_second": tendency(
                [
                    r["stats"]["tokens_per_second"]
                    for r in new
                    if isinstance(r["stats"].get("tokens_per_second"), (int, float))
                ]
            ),
            "settings": panel["model"],
            "panel": pin,
        },
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--final", action="store_true")
    result() if parser.parse_args().final else cards()
