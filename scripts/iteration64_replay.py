"""Replay exact candidate inventories under stock and Qwen-token limits."""

import argparse
from collections import Counter
from pathlib import Path
from time import perf_counter

from iteration22_perf import compression
from iteration29_run import encode, read, save, sha
from iteration45_run import frozen, schedule
from iteration61_packing import baseline
from iteration63_capacity import archive_scope
from iteration63_tokens import build
from iteration64_packing import Meter, SegmentedMeter, pack_tokens

from llm_memory_lab.iteration8 import digest
from llm_memory_lab.iteration8_runner import open_store
from llm_memory_lab.iteration9 import read_control
from llm_memory_lab.iteration9_scoring import original_channels
from llm_memory_lab.iteration10_experiment import peak
from llm_memory_lab.memory import Message

ROOT = Path("outputs")
OUT = ROOT / "iteration64"


def require(condition, note):
    if not condition:
        raise ValueError(note)


def find_history(scope, case):
    roster, cards, families, _, _ = scope
    row = roster.get(case["id"])
    if not row:
        return None, "no_authorized_scoped_roster"
    from iteration53 import key
    early = cards.get(key(row))
    options = [early] if early else families[row["family"]]
    for entry in options:
        turns = entry["turns"][:row["history"]]
        by_id = {m["id"]: m for m in turns}
        if len(turns) == row["history"] and all(
            by_id.get(i) == m for i, m in case["messages"].items()
        ):
            return (row, entry, turns, bool(early)), None
    return None, "no_complete_verified_original_prefix"


def assemble_case(case, review, question_source, archive_scope, request, tok, cap, target,
                  meter_type):
    meta, entry, turns, exact_card = question_source
    _, _, _, criteria, calibration = archive_scope
    q = Message(**case["question"])
    history = [Message(**m) for m in turns]
    frozen_trace, trace = read_control(meta["track"], meta["family"], meta["variant"], criteria)
    started = perf_counter()
    with open_store(OUT, None, len(history)) as store:
        store.ingest(history)
        with store.snapshot() as db:
            bundles, pool, _ = compression(db, q, original_channels(trace), calibration)
    sourcing_ms = (perf_counter() - started) * 1000
    if exact_card:
        require(set(pool) == set(entry["pool"]), "The exact scoped candidate list changed")
    if target:
        require(len(pool) == target["full_candidate_count"], "Iteration 63 pool count differs")
    m = meter_type(q, pool, tok, request)
    started = perf_counter()
    stock, _, _ = baseline(q, bundles, pool)
    stock_ms = (perf_counter() - started) * 1000
    before = [s.id for s in stock.evidence]
    require(before == case["arms"]["compression"]
            and stock.characters == case["serialized_chars"]["compression"],
            f"Stock delivery parity differs for {case['id']}")
    before_request = m.request(before)
    require(before_request == request, "Answer serialization differs")
    stock_count = m.count(before)
    require(stock_count == review["compression"]["input_tokens"], "Known token count differs")
    m.calls = 0
    started = perf_counter()
    packed = pack_tokens(q, bundles, m, cap)
    token_ms = (perf_counter() - started) * 1000
    token_calls = m.calls
    after = [s.id for s in packed.evidence]
    n = m.count(after)
    if meter_type is SegmentedMeter:
        require(n == Meter(q, pool, tok, request).count(after), "Segmented final count differs")
    bs, ats = set(before), set(after)
    require(n <= cap and set(after) <= pool.keys(), "Capacity or candidate scope differs")
    require(after == m.chronological(after), "Original chronology differs")
    next_request = m.request(after)
    next_key = sha(encode(next_request))
    full = m.count(pool.keys())
    if target:
        require(full == target["complete_pool"]["input_tokens_max"],
                "Full-pool capacity differs from Iteration 63")
    native = {k: pool[k].message.reply_to for k in pool if pool[k].message.reply_to}
    broken_before = {(i, native[i]) for i in bs & native.keys() if native[i] not in bs}
    broken_after = {(i, native[i]) for i in ats & native.keys() if native[i] not in ats}
    added = [k for k in after if k not in bs]
    removed = [k for k in before if k not in ats]
    need = set(target["missing_needed_or_support_ids"]) if target else set()
    necessary = set(case["arms"]["necessary"])
    supporting = set(review["compression"]["support_ids"])
    temporal = review.get("temporal_review")
    return {
        "id": case["id"], "review": review["review_ordinal"], "dataset": review["dataset"],
        "question": q.text, "stratum": "omission" if target else "stock_success",
        "score_trace_sha256": frozen_trace["trace_sha256"],
        "scope": "exact_question_archive" if exact_card else "verified_same_family_prefix",
        "stock_tokens": stock_count, "new_tokens": n, "complete_pool_tokens": full,
        "candidate_count": len(pool), "stock_original_ids": before, "new_original_ids": after,
        "missing_witness": sorted(need), "omitted_recovered": sorted(need & ats),
        "omitted_still_missing": sorted(need - ats),
        "known_needed_stock_lost": sorted((necessary & bs) - ats),
        "known_support_stock_lost": sorted(supporting - ats),
        "added": {k: m.case["messages"][k] for k in added},
        "removed": {k: m.case["messages"][k] for k in removed},
        "new_broken_reply_dependencies": sorted(broken_after - broken_before),
        "old_current_review": temporal,
        "token_arm_request": next_request, "token_arm_request_sha256": next_key,
        "stock_request_sha256": sha(encode(request)),
        "stock_answer": review["compression"]["answer"],
        "reviewed_reference_request": review["other_archived_answers"]["necessary"],
        "whole_context_bytes": len(next_request["input"].encode()),
        "stock_ms": stock_ms, "token_pack_ms": token_ms, "exact_meter_calls": token_calls,
        "pool_replay_ms": sourcing_ms, "peak_bytes": peak(),
    }


def run(segmented=False):
    OUT.mkdir(exist_ok=True)
    tok, _, metadata = build()
    del _
    capdata = read(ROOT / "iteration63/capacity-ledger.json")
    require(encode(metadata) == encode(capdata["token_accounting"]["gguf"]),
            "Verified local tokenizer differs")
    cap = capdata["token_accounting"]["maximum_input_tokens"]
    targets = {r["case"]: r for r in capdata["cases"]}
    trace = read(ROOT / "iteration60/trace-ledger.json")
    scope = archive_scope(trace)
    report = read(ROOT / "iteration59/case-diagnostics.json")
    review = {r["id"]: r for r in report["cases"]}
    del report
    cases, _, _, _ = frozen()
    del _
    requests, slots = schedule(cases, capdata["token_accounting"]["model"]["instance"])
    elig = {r["id"] for r in review.values() if r["sufficiency"] == r["appropriateness"] == "yes"}
    plan = {
        "model": capdata["token_accounting"]["model"], "maximum_input_tokens": cap,
        "omission_cases": sorted(targets), "stock_success_cases": sorted(elig),
        "scope_pins": {
            name: digest(ROOT / name) for name in (
                "iteration59/case-diagnostics.json", "iteration60/trace-ledger.json",
                "iteration63/capacity-ledger.json",
            )
        },
    }
    save(OUT / "replay-plan.json", plan)
    dest = OUT / ("segmented-cases" if segmented else "cases")
    dest.mkdir(exist_ok=True)
    omitted = {}
    tally = Counter()
    for case in cases:
        i = case["id"]
        if i not in elig and i not in targets:
            continue
        target = targets.get(i)
        which = "omission" if target else "stock_success"
        if target and target["complete_pool"] is None:
            omitted[i] = {"group": which, "reason": "iteration63_full_pool_unverified"}
            continue
        compatible, reason = find_history(scope, case)
        if compatible is None:
            require(target is None, "Previously verified omission pool lost")
            omitted[i] = {"group": which, "reason": reason}
            continue
        k = dict(slots[i])["compression"]
        result = assemble_case(
            case, review[i], compatible, scope, requests[k], tok, cap, target,
            SegmentedMeter if segmented else Meter,
        )
        if segmented:
            original = read(OUT / "cases" / f"{i}.json")
            for field in ("new_original_ids", "new_tokens", "complete_pool_tokens",
                          "token_arm_request_sha256"):
                require(result[field] == original[field], f"Segmented {field} differs for {i}")
        require(result["peak_bytes"] <= 500_000_000, "Replay exceeded the 500 MB ceiling")
        tally[which] += 1
        save(dest / f"{i}.json", result)
    complete = "segmented-complete.json" if segmented else "replay-complete.json"
    save(OUT / complete, {"replayed": tally, "unavailable": omitted,
                          "plan_sha256": digest(OUT / "replay-plan.json")})
    print(tally, Counter(r["group"] for r in omitted.values()), "peak", peak(), flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--segmented", action="store_true")
    run(parser.parse_args().segmented)
