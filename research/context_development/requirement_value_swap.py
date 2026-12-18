"""Matched value-swap pairs: the identifying value alone decides which dialogue is needed.

Diagnosis (outputs/requirement-binding/natural-v1/execution.md, 2026-12-15): on retained
requests the binder selects by service and field ("turns stating a destination city in a
flight dialogue") instead of by the dialogue the request's identifying value picks out.
With the gold dialogue and one same-service rival in one history, it selects rival turns
in most requests, and when the identifying value is swapped to the rival's it mostly keeps
selecting the original dialogue. This holds on fitting rows as well as development rows.

The verified Schema-Guided fitting cohort (counterfactual-necessity-v2/fit.json) already
holds, for many same-service dialogue pairs, one row per dialogue with the *same* two-dialogue
history, the same question template ("For the flight request with X, what were the final A
and B?") and a different identifying value. Each row's labels come from published slot
state, and its identifying value is verified absent from the other dialogue. No comparison
links those rows, so training never sees that only the value changed.

This module adds no new labels. It copies both endpoints of each such group under new case
ids and links them with a ``same_history_value_swap`` comparison:
  * became_necessary   = the right endpoint's evidence (verified absent from the left's)
  * became_unnecessary = the left endpoint's evidence
The trainer audits every comparison (same family, verified label change on both endpoints)
and applies its existing counterfactual loss. The copies carry exactly their source rows'
labels: no certified exclusions are added. Earlier runs showed that bulk negatives cut
surplus but cost recall (e8, 2026-12-14), so the only new signal is the matched contrast.
A pair is kept only when, for both endpoints, the certifier's rule proves the rival dialogue\nstates no literal or canonical identifying value (it cannot be the identified dialogue).
Only the train split is read; no development, protected or evaluation material.

usage: python -m research.context_development.requirement_value_swap NAME
  writes outputs/requirement-binding/natural-v1/NAME.json and NAME-receipt.json
"""
import argparse
import hashlib
import json
import re
from collections import Counter, defaultdict
from pathlib import Path

from research.context_selection.data import digest, read

from .counterfactual_data import DESTINATION, key, source_inputs
from .counterfactual_verified_scale import audited_pairs, reason_to_exclude
from .requirement_certified_exclusions import slot_exclusions

NATURAL = Path("outputs/requirement-binding/natural-v1")
TEMPLATE = re.compile(r"^(?:Use what I said in that conversation\. )?(?:For|In) the "
                      r"(.+? request) with (.+?), (what .*)$")


def groups(cases):
    """Same family, identical history, same request template; keyed per primary dialogue."""
    found = defaultdict(dict)
    for case in sorted(cases, key=lambda c: key("value-swap-v1", c["case_id"])):
        if case.get("status") != "sufficient" or case.get("quarantine"):
            continue
        match = TEMPLATE.match(case["question"]["text"])
        if not match or len(case.get("source_dialogues") or ()) != 2:
            continue
        if len({m["conversation_id"] for m in case["history"]}) != 2:
            continue
        lead = case["question"]["text"].split(match.group(1))[0]
        group = (case["family"], tuple(m["id"] for m in case["history"]), lead,
                 match.group(1), match.group(3))
        found[group].setdefault(case["source_dialogues"][0], case)
    return {g: rows for g, rows in found.items() if len(rows) == 2}


def endpoint(case, dialogues, audit):
    row = {**case, "case_id": key("value-swap-v1", case["case_id"]),
           "distinction": "sgd_value_swap", "source_row": case["source_row"],
           "masked_possible_restatements": case.get("masked_possible_restatements", [])}
    row["question"] = {**case["question"], "id": row["case_id"] + "-q"}
    certified = slot_exclusions(row, dialogues, audit)
    gold = set().union(*map(set, row["accepted_selections"]))
    if set(certified) & gold:
        raise ValueError(f"A certified exclusion is evidence in {row['case_id']}")
    rival = {m["id"] for m in row["history"]
             if m["conversation_id"] == f"sgd:{row['source_dialogues'][1]}"}
    certifiable = bool(rival) and rival <= set(certified)
    row["verified_unnecessary"] = list(case.get("verified_unnecessary", ()))
    return row, certifiable


def comparison(left, right):
    lset = set.intersection(*map(set, left["accepted_selections"]))
    rset = set.intersection(*map(set, right["accepted_selections"]))
    lall = set.union(*map(set, left["accepted_selections"]))
    rall = set.union(*map(set, right["accepted_selections"]))
    return {"left": left["case_id"], "right": right["case_id"],
            "type": "same_history_value_swap",
            "became_necessary": sorted(rset - lall), "became_unnecessary": sorted(lset - rall),
            "stable_necessary": sorted(lset & rset), "aligned": []}


def build(fit):
    dialogues, _, release = source_inputs("train")
    audit, rows, pairs = Counter(), [], []
    for group, members in sorted(groups(fit["cases"]).items(),
                                 key=lambda kv: key("value-swap-v1", *kv[1])):
        a, b = (members[k] for k in sorted(members))
        if {a["source_dialogues"][0], b["source_dialogues"][0]} != set(a["source_dialogues"]):
            audit["dialogue_mismatch"] += 1
            continue
        (left, left_ok), (right, right_ok) = endpoint(a, dialogues, audit), endpoint(
            b, dialogues, audit)
        if not (left_ok and right_ok):
            # Keep only pairs where each rival provably cannot be the identified dialogue.
            audit["rival_not_certifiable_pair_dropped"] += 1
            continue
        edge = comparison(left, right)
        if not edge["became_necessary"] or not edge["became_unnecessary"]:
            audit["no_label_change"] += 1
            continue
        if reason_to_exclude(left) or reason_to_exclude(right):
            audit["invalid_endpoint"] += 1
            continue
        rows += [left, right]
        pairs.append(edge)
    approved, check = audited_pairs(rows, pairs)
    if len(approved) != len(pairs):
        raise ValueError(f"Unverified comparisons: {dict(check)}")
    return rows, pairs, audit, release


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("name")
    args = parser.parse_args()
    target = NATURAL / f"{args.name}.json"
    receipt_path = NATURAL / f"{args.name}-receipt.json"
    if target.exists() or receipt_path.exists():
        raise FileExistsError(target)
    source = DESTINATION / "fit.json"
    pinned = read(DESTINATION / "sgd-receipt.json")["fit_sha256"]
    if digest(source) != pinned:
        raise ValueError("The verified fitting cohort changed")
    rows, pairs, audit, release = build(read(source))
    partial = target.with_suffix(".json.partial")
    partial.write_text(json.dumps({"cases": rows, "pairs": pairs}), encoding="utf8")
    partial.rename(target)
    code = Path(__file__)
    receipt = {
        "sha256": digest(target), "source": str(source), "source_sha256": pinned,
        "train_release_sha256": release, "rows": len(rows), "pairs": len(pairs),
        "services": dict(Counter(r["source_service"] for r in rows[::2])),
        "verified_unnecessary": sum(len(r["verified_unnecessary"]) for r in rows),
        "verified_distractors": sum(len(r.get("verified_distractors", ())) for r in rows),
        "audit": dict(audit), "answering_calls": 0,
        "code_sha256": hashlib.sha256(code.read_bytes()).hexdigest(),
    }
    receipt_path.write_text(json.dumps(receipt, indent=1), encoding="utf8")
    print(json.dumps(receipt, indent=1))


if __name__ == "__main__":
    main()
