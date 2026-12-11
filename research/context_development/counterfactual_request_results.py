"""Summarize saved development selections by missing evidence and excess text."""

import argparse
import sys
from collections import Counter, defaultdict
from pathlib import Path

from research.context_selection.data import digest, read

from .counterfactual_data import DESTINATION, EXPOSED, write_new
from .counterfactual_request_first import FIT
from .counterfactual_request_scope_data import OUT as REQUEST_SCOPE

ROSTERS = {
    "authored-development": FIT.parent / "authored-development.json",
    "published-request-development": FIT / "published-request-development.json",
    "fresh-open-development": FIT / "fresh-open-development.json",
    "independent-natural-development": REQUEST_SCOPE / "independent-natural-development.json",
    "development": DESTINATION / "sgd-natural-history-development.json",
    "exposed": EXPOSED,
}


def audit(path, token_count):
    artifact = read(path)
    source = ROSTERS[artifact["population"]]
    if artifact["roster_sha256"] != digest(source):
        raise ValueError("The selection receipt and evidence roster disagree")
    roster = {row["case_id"]: row for row in read(source)["cases"]}
    totals = defaultdict(lambda: defaultdict(lambda: defaultdict(Counter)))
    for row in artifact["records"]:
        case = roster[row["case_id"]]
        text = {original["id"]: original["text"] for original in case["history"]}
        refs = [set(option) for option in case["accepted_selections"]]
        support = set(case.get("supporting_originals", ()))
        counts = {mid: token_count(original) for mid, original in text.items()}
        groups = ["all", case["status"]]
        if case["status"] != "no_history_needed":
            groups.append("needs_history")
        if support:
            groups.append("requires_support")
        if case["history"] and all(ref - {case["history"][-1]["id"]} for ref in refs):
            groups.append("requires_nonadjacent_original")
        for name, delivered in row["selections"].items():
            chosen = set(delivered)
            best = min(refs, key=lambda ref: (len(ref - chosen), len(chosen - ref), sorted(ref)))
            missing, extra = best - chosen, chosen - best
            misleading = chosen.intersection(case["verified_distractors"])
            complete = any(ref <= chosen for ref in refs)
            stock = set(row["selections"]["compression"])
            stock_complete = any(ref <= stock for ref in refs)
            routed = set(row["routed"])
            scores = row.get("direct_logits", {}).get(name)
            diagnostics = {}
            if scores is not None and any(refs):
                logits = dict(zip(row["routed"], scores[1:], strict=True))
                ranking = sorted(logits, key=lambda mid: -logits[mid])
                diagnostics = {
                    "exact_at_reference_size": any(set(ranking[:len(ref)]) == ref for ref in refs),
                    "route_contains_reference": any(ref <= routed for ref in refs),
                    "omitted_below_admission": sum(logits[mid] < 0 for mid in missing & routed),
                    "omitted_outside_route": len(missing - routed),
                    "omitted_by_empty_decision": len(missing & routed) if scores[0] >= 0 else 0,
                }
            for label in groups:
                tally = totals[row["arm"]][label][name]
                tally.update({
                    "cases": 1, "exact": chosen in refs, "complete": complete,
                    "messages_delivered": len(delivered),
                    "tokens_delivered": sum(counts[mid] for mid in delivered),
                    "missing_messages": len(missing), "extra_messages": len(extra),
                    "extra_tokens": sum(counts[mid] for mid in extra),
                    "verified_misleading_messages": len(misleading),
                    "verified_misleading_tokens": sum(counts[mid] for mid in misleading),
                    "missing_support": len(support - chosen),
                    "correct_empty": not chosen and set() in refs,
                    "incorrect_empty": not chosen and set() not in refs,
                    "compression_gains": complete and not stock_complete,
                    "compression_losses": not complete and stock_complete,
                } | diagnostics)
    return totals


def report(output, paths):
    sys.path.insert(0, str(Path("scripts").resolve()))
    from research.context_repair.tools.count_only_qwen import DEFAULT, CountOnlyCapacity

    tokenizer = CountOnlyCapacity(DEFAULT.with_name("qwen-count-only-mapped"))
    cache = {}

    def count(text):
        if text not in cache:
            cache[text] = len(tokenizer.tokenizer.encode(text, add_special_tokens=False).ids)
        return cache[text]

    sections = {
        path.name: {"sha256": digest(path), "metrics": audit(path, count)} for path in paths
    }
    if len(sections) != len(paths):
        raise ValueError("Report input names must be unique")
    write_new(output, {"receipts": sections, "answering_calls": 0,
                       "token_scope": "original text with the pinned allowance tokenizer",
                       "alternative_policy": "fewest omissions, then fewest extras, then IDs"})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("receipts", nargs="+", type=Path)
    args = parser.parse_args()
    report(args.output, args.receipts)
