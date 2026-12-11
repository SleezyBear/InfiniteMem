"""Capture genuine stock outputs for the article-separated natural development panel."""

import argparse
import json
from collections import Counter, defaultdict
from time import perf_counter

from research.context_selection.data import digest, read

from .counterfactual_data import DESTINATION, write_new
from .counterfactual_live import CAPACITIES, SPAN_DIR, measure, saved_stack, ticket

DATA = DESTINATION / "diverse-scale-v3"


def capture(limit=None, *, authored=False, request_first=False, fresh_open=False,
            independent_natural=False):
    if independent_natural:
        directory = DATA / "source-verified-v4" / "request-first" / "request-scope"
        stem = "independent-natural"
        receipt_name = "independent-natural-development-receipt.json"
    elif fresh_open:
        directory = DATA / "source-verified-v4" / "request-first"
        stem = "fresh-open"
        receipt_name = "fresh-open-development-receipt.json"
    elif request_first:
        directory = DATA / "source-verified-v4" / "request-first"
        stem = "published-request"
        receipt_name = "published-request-fit-receipt.json"
    elif authored:
        directory = DATA / "source-verified-v4"
        stem = "authored"
        receipt_name = "authored-development-receipt.json"
    else:
        directory = DATA
        stem = "topical"
        receipt_name = "topical-receipt.json"
    population = f"{stem}-development"
    source = directory / f"{population}.json"
    receipt = read(directory / receipt_name)
    if digest(source) != receipt["development_sha256"]:
        raise ValueError("The article-separated development roster changed")
    cases = read(source)["cases"]
    if independent_natural:
        from .counterfactual_independent_natural import verify_original_histories

        verify_original_histories(cases)
    elif any(row["synthetic"] for row in cases):
        raise ValueError("Constructed histories cannot enter the natural development capture")
    if limit is not None:
        cases = cases[:limit]
    stem += "-live-development"
    if limit is not None:
        stem += f"-preflight-{limit}"
    result = directory / f"{stem}.json"
    journal = directory / f"{stem}.jsonl"
    if result.exists():
        raise FileExistsError(result)
    baseline = saved_stack()
    # saved_stack registers the legacy iteration script directory first.
    from research.context_repair.tools.count_only_qwen import DEFAULT, CountOnlyCapacity

    capacity = CountOnlyCapacity(DEFAULT.with_name("qwen-count-only-mapped"))
    rows = []
    totals = {arm: defaultdict(Counter) for arm in CAPACITIES}
    begun = perf_counter()
    with journal.open("x", encoding="utf-8") as log:
        for i, case in enumerate(cases, 1):
            operational = {name: case[name] for name in ("case_id", "question", "history")}
            for arm in CAPACITIES:
                record = ticket(operational, arm, capacity, baseline, None, {})
                refs = [set(option) for option in case["accepted_selections"]]
                support = set(case["supporting_originals"])
                misleading = set(case["verified_distractors"])
                routed = set(record["routed"])
                record["reference_available_in_route"] = any(ref <= routed for ref in refs)
                measure(record, refs, support, misleading, totals[arm])
                rows.append(record)
                log.write(json.dumps(record, ensure_ascii=False) + "\n")
            log.flush()
            if i == 1 or i % 10 == 0:
                print(f"Recorded natural live baseline {i}/{len(cases)}", flush=True)
    write_new(result, {"roster_sha256": digest(source), "records": rows,
                       "population": population,
                       "preserved_span_sha256": digest(SPAN_DIR / "witnesses.npz"),
                       "results": totals, "elapsed_seconds": perf_counter() - begun,
                       "capture_kind": "preflight" if limit is not None else "full",
                       "answering_calls": 0})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--limit", type=int)
    sources = parser.add_mutually_exclusive_group()
    sources.add_argument("--authored-v4", action="store_true")
    sources.add_argument("--request-first", action="store_true")
    sources.add_argument("--fresh-open", action="store_true")
    sources.add_argument("--independent-natural", action="store_true")
    args = parser.parse_args()
    capture(args.limit, authored=args.authored_v4, request_first=args.request_first,
            fresh_open=args.fresh_open, independent_natural=args.independent_natural)
