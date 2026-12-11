"""Separate learned ranking, stopping and route coverage on registered development."""

import argparse
import sys
from collections import Counter, defaultdict
from itertools import combinations
from pathlib import Path

import numpy as np

from research.context_selection.data import digest, read

from .counterfactual_data import DESTINATION, EXPOSED, write_new
from .counterfactual_scoped_supervision import OUTPUT

STAGE = OUTPUT / "curve-8000"
BOARDS = {
    "development": DESTINATION / "sgd-natural-history-development.json",
    "exposed": EXPOSED,
    "authored": OUTPUT / "authored-development.json",
}


def examine(result, case, counts, tokens):
    refs = [set(option) for option in case["accepted_selections"]]
    available = set(result["routed"])
    stock = set(result["selections"]["compression"])
    stock_full = any(option <= stock for option in refs)
    support = set(case.get("supporting_originals", []))
    misleading = set(case.get("verified_distractors", []))
    for arm, selected in result["selections"].items():
        outcome = counts[arm]
        chosen = set(selected)
        closest = min(refs, key=lambda r: (len(r - chosen), len(chosen - r), sorted(r)))
        missing, surplus = closest - chosen, chosen - closest
        outcome.update({
            "cases": 1,
            "exact": int(chosen in refs),
            "complete": int(not missing),
            "compression_gain": int(not missing and not stock_full),
            "compression_loss": int(bool(missing) and stock_full),
            "false_empty": int(not chosen and bool(closest)),
            "correct_empty": int(not chosen and not closest),
            "missing_support": len(missing & support),
            "missing_fact": len(missing - support),
            "surplus_originals": len(surplus),
            "surplus_content_tokens": sum(tokens[mid] for mid in surplus),
            "annotated_misleading_tokens": sum(tokens[mid] for mid in misleading & chosen),
        })
        scores = result.get("direct_logits", {}).get(arm)
        if scores is None or not closest:
            continue
        logits = np.asarray(scores)
        order = np.argsort(-logits[1:], kind="stable")
        ranking = [result["routed"][i] for i in order]
        exact_order = any(set(ranking[:len(ref)]) == ref for ref in refs)
        outcome.update({
            "complete_reference_in_route": int(any(ref <= available for ref in refs)),
            "correct_at_reference_size": int(exact_order),
            "good_ranking_but_extra_originals": int(exact_order and not missing and bool(surplus)),
            "good_ranking_but_suppressed": int(exact_order and bool(missing)),
            "missing_outside_route": len(missing - available),
        })
        if not missing:
            continue
        pairs = zip(result["routed"], logits[1:], strict=True)
        positive = {mid for mid, score in pairs if score >= 0}
        if logits[0] >= 0:
            outcome["missing_from_empty_decision"] += len(missing & available)
        else:
            outcome["missing_with_negative_score"] += len((missing & available) - positive)
            outcome["missing_after_positive_score"] += len(missing & positive)


def natural_transitions(records, cases):
    groups = defaultdict(list)
    for record in records:
        case = cases[record["case_id"]]
        if case["status"] != "no_history_needed":
            groups[record["arm"], case["family"]].append(record)
    counts = defaultdict(Counter)
    for (allowance, _), rows in groups.items():
        for left, right in combinations(rows, 2):
            if set(left["routed"]) != set(right["routed"]):
                continue
            refs = [
                [set(option) for option in cases[row["case_id"]]["accepted_selections"]]
                for row in (left, right)
            ]
            removed = set.intersection(*refs[0]) - set.union(*refs[1])
            added = set.intersection(*refs[1]) - set.union(*refs[0])
            changes = [(mid, -1) for mid in removed] + [(mid, 1) for mid in added]
            if not changes:
                continue
            for name, left_scores in left["direct_logits"].items():
                scores = [
                    dict(zip(row["routed"], logits[1:], strict=True))
                    for row, logits in ((left, left_scores), (right, right["direct_logits"][name]))
                ]
                stats = counts[allowance, name]
                for mid, direction in changes:
                    if mid not in scores[0]:
                        continue
                    before, after = scores[0][mid], scores[1][mid]
                    stats["verified_score_changes"] += 1
                    stats["correct_score_direction"] += (after - before) * direction > 0
                    stats["correct_admission_change"] += (
                        before < 0 <= after if direction > 0 else after < 0 <= before
                    )
    return [{"allowance": allowance, "selector": name, **stats}
            for (allowance, name), stats in sorted(counts.items())]


def run(*, decision_change=False):
    sys.path.insert(0, str(Path("scripts").resolve()))
    from research.context_repair.tools.count_only_qwen import DEFAULT, CountOnlyCapacity

    tokenizer = CountOnlyCapacity(DEFAULT.with_name("qwen-count-only-mapped")).tokenizer
    by_text = {}
    receipts = {}
    summary = []
    cohorts = {}
    for board, roster in BOARDS.items():
        cases = {c["case_id"]: c for c in read(roster)["cases"]}
        cohorts[board] = cases, {
            c["case_id"]: {m["id"]: m["text"] for m in c["history"]} for c in cases.values()
        }
    if decision_change:
        stage = OUTPUT / "curve-8000-decision-change"
        paths = [(1, board, stage / f"{stem}-epoch-01-live-input-diagnostic.json")
                 for board, stem in (("development", "development"), ("exposed", "exposed"),
                                     ("authored", "authored-development"))]
    else:
        paths = [(i, board, STAGE / f"{board}-epoch-{i:02}-live-input-diagnostic.json")
                 for i in range(1, 4) for board in BOARDS]
    paths.append((0, "authored", OUTPUT / "authored-retained-live-input-diagnostic.json"))
    transitions = []
    for epoch, board, path in paths:
        receipt = read(path)
        cases, source_text = cohorts[board]
        if receipt["roster_sha256"] != digest(BOARDS[board]):
            raise ValueError("The live comparison came from a different roster")
        totals = defaultdict(lambda: defaultdict(Counter))
        for record in receipt["records"]:
            cid, allowance = record["case_id"], record["arm"]
            case = cases[cid]
            tokens = {}
            for mid, message in source_text[cid].items():
                if message not in by_text:
                    by_text[message] = len(tokenizer.encode(message, add_special_tokens=False).ids)
                tokens[mid] = by_text[message]
            no_history = case["status"] == "no_history_needed"
            group = "self_contained" if no_history else "memory_dependent"
            examine(record, case, totals[allowance, group], tokens)
        if board == "authored":
            transitions.extend(
                {"pass": epoch, **row} for row in natural_transitions(receipt["records"], cases)
            )
        receipts[str(path)] = digest(path)
        summary.extend(
            {"pass": epoch, "board": board, "allowance": arm, "group": group, "selector": name,
             **counts}
            for (arm, group), models in sorted(totals.items()) for name, counts in models.items()
        )
    filename = "decision-change-audit.json" if decision_change else "corrected-transfer-audit.json"
    write_new(OUTPUT / filename, {
        "scope": "Existing development only. Reference sizes and targets used only after delivery.",
        "content_token_scope": "Token counts exclude serialization and question.",
        "misleading_scope": "Counts verified distractors in the original annotations only.",
        "input_sha256": receipts, "results": summary,
        "natural_question_transitions": transitions, "answering_calls": 0,
    })


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--decision-change", action="store_true")
    run(decision_change=parser.parse_args().decision_change)
