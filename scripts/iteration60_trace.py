"""Trace frozen Compression offers and answer-context deltas without model inference."""
from collections import Counter, defaultdict
from pathlib import Path

from iteration22_perf import compression
from iteration29_run import save
from iteration53 import O52, historical_cases, key
from iteration56_scores import calibrated

from llm_memory_lab.assembly import assemble_provenance
from llm_memory_lab.iteration8 import digest, read
from llm_memory_lab.iteration8_runner import open_store
from llm_memory_lab.iteration9 import CP2, read_control
from llm_memory_lab.iteration9_scoring import PATHS, original_channels
from llm_memory_lab.iteration10_admission import CUTOFF
from llm_memory_lab.iteration11_rules import compression_boundaries, original_admission
from llm_memory_lab.iteration12 import char_measure
from llm_memory_lab.memory import Source, _serialize, assemble
from llm_memory_lab.store import Message

OUT = Path("outputs/iteration60")
ROOT = OUT.parent
CAP = 6000
TARGET_SUBSETS = {
    59: ["d3131881d8a059fce4b615d5773b835f"],
    258: ["12d155d0abcc75374784c08061d6cdfa"],
}


def require(condition, note):
    if not condition:
        raise ValueError(note)


def stock_size(question, messages, keys):
    sources = {mid: Source(i, Message(**messages[mid])) for i, mid in enumerate(keys, 1)}
    return len(_serialize(question, sources)[1])


def offer_trace(question, bundles, pool):
    measure = char_measure(question, pool)
    before = assemble(question, bundles, CAP, measure=measure)
    decisions = []
    final = assemble_provenance(
        question, bundles, CAP, baseline=before, decisions=decisions, measure=measure
    )
    initial = []
    occupied = {}
    for index, b in enumerate(bundles, 1):
        members = [b.seed.message.id, *(e.source.message.id for e in b.expansions)]
        proposed = occupied | dict.fromkeys(members)
        cost = measure(proposed)
        initial.append({
            "position": index,
            "trigger": members[0],
            "group": members,
            "routes": {members[0]: "direct_seed"} | {
                e.source.message.id: {"reason": e.reason, "graph": bool(e.evidence)}
                for e in b.expansions
            },
            "previous_chars": measure(occupied),
            "proposed_chars": cost,
            "accepted": cost <= CAP,
        })
        if cost <= CAP:
            occupied = proposed
    require(
        set(occupied) == {m.id for m in before.evidence},
        "Instrumented stock whole-bundle pass differs",
    )
    return final, initial, decisions


def trace_one(question, turns, case, row, expected, targets, criteria, calibration):
    history = [Message(**m) for m in turns]
    ids = {m.id: m for m in history}
    require(len(history) == row["history"] and len(ids) == len(history)
            and all(ids.get(k) == Message(**v) for k, v in expected.items()),
            f"Scoped original prefix differs for {case['review_ordinal']}")
    receipt, trace = read_control(row["track"], row["family"], row["variant"], criteria)
    channels = original_channels(trace)
    scores, eligible = original_admission(channels, calibration)
    boundary = compression_boundaries(channels, scores, eligible)["compression"]
    with open_store(OUT, None, len(history)) as store:
        store.ingest(history)
        with store.snapshot() as db:
            bundles, pool, actual = compression(db, question, channels, calibration)
    require(actual == scores and [b.seed.sequence for b in bundles] == eligible[:boundary],
            "Frozen score order differs")
    final, whole, fallback = offer_trace(question, bundles, pool)
    baseline = case["compression"]["supplied_original_ids"]
    require([m.id for m in final.evidence] == baseline
            and final.characters == case["compression"]["chars"], "Stock answer context differs")
    sequence = {m.id: i for i, m in enumerate(history, 1)}
    seed_order = {b.seed.message.id: n for n, b in enumerate(bundles, 1)}
    eligible_order = {i: n for n, i in enumerate(eligible, 1)}
    measure = char_measure(question, pool)

    def info(mid):
        i = sequence[mid]
        return {
            "sequence": i,
            "fused_score": scores.get(i),
            "channels": {k: channels[k][i] for k in PATHS if i in channels[k]},
            "calibrated": calibrated(channels, calibration, i),
            "rank_at_cutoff": eligible_order.get(i),
            "seed_rank": seed_order.get(mid),
            "in_discovered_pool": mid in pool,
        }

    audited = {}
    for target in targets:
        if target not in ids:
            audited[target] = {"status": "outside_verified_history"}
            continue
        details = info(target)
        offers = [e for e in whole if target in e["group"]]
        decisions = [e for e in fallback if target in e["group"]]
        diagnostic = details | {"whole_bundle_offers": offers, "fallback_offers": decisions}
        if decisions:
            require(len(decisions) == 1, "Fallback marks entire reply group visited")
            event = decisions[0]
            before = {}
            first_cross = None
            for earlier in fallback:
                if earlier is event:
                    break
                if earlier["reason"] == "fits":
                    added = dict.fromkeys(earlier["group"])
                    if (first_cross is None
                            and measure(before | dict.fromkeys(event["group"])) <= CAP
                            < measure(before | added | dict.fromkeys(event["group"]))):
                        first_cross = {
                            **earlier,
                            "target_group_with_earlier_offer_chars":
                                measure(before | added | dict.fromkeys(event["group"])),
                            "target_group_before_earlier_offer_chars":
                                measure(before | dict.fromkeys(event["group"])),
                            "source_rank": info(earlier["trigger"]),
                        }
                    before.update(added)
            diagnostic |= {
                "earlier_accepted_original_ids": list(before),
                "earlier_occupants": {i: vars(pool[i].message) for i in before},
                "crossed_capacity_after": (
                    first_cross | {"originals": {i: vars(pool[i].message)
                                             for i in first_cross["group"]}}
                    if first_cross else None
                ),
                "group_when_alone_chars": measure(dict.fromkeys(event["group"])),
                "individual_with_prior_offers_chars": measure(before | {target: None}),
                "status": "unchanged_baseline_delivered"
                    if event["reason"] == "fits" else "fallback_capacity_rejection",
            }
        elif target in pool:
            diagnostic["status"] = "unchanged_baseline_delivered" if target in baseline else (
                "bundle_capacity_rejection_without_fallback_offer"
            )
        else:
            diagnostic["status"] = (
                "no_recorded_score" if details["fused_score"] is None else
                "below_frozen_cutoff" if details["fused_score"] < CUTOFF else
                "beyond_compression_seed_boundary_without_expansion"
            )
        audited[target] = diagnostic
    w = case["verified_recovery"]
    score_ids = set(baseline) | set(w["original_ids"])
    known_scores = {i: info(i) for i in sorted(score_ids) if i in sequence}
    return {
        "verified_baseline": True,
        "archived_trace_sha256": receipt["trace_sha256"],
        "admitted_at_threshold": len(eligible),
        "seed_count": boundary,
        "pool_count": len(pool),
        "fallback_ran": bool(fallback),
        "whole_bundle_pass_delivered": len({i for e in whole if e["accepted"] for i in e["group"]}),
        "targets": audited,
        "source_scores": known_scores,
    }


def run():
    OUT.mkdir(exist_ok=True)
    ledger = ROOT / "iteration59/case-diagnostics.json"
    cases = [r for r in read(ledger)["cases"] if r["diagnosis"] == "confirmed"]
    roster = read(O52 / "protocol.json")["case_roster"]
    scope = {r["iteration45_id"]: r for r in roster if r["iteration45_id"]}
    cards, _ = historical_cases(roster)
    families = defaultdict(list)
    for (family, _), card in cards.items():
        families[family].append(card)
    protocol = read(ROOT / "iteration9/protocol.json")
    selection = read(ROOT / "iteration9/selection.json")
    criteria = digest(CP2 / "criteria.json")
    require(
        protocol["population"] == "A" and protocol["prior_criteria"] == criteria
        and selection["plan"] == digest(ROOT / "iteration9/protocol.json"),
        "Score archive provenance differs",
    )
    calibration = selection["calibration"]["individual"]
    all_inputs = {r["id"]: r for r in read(ROOT / "iteration45/inputs.json")}
    outputs = []
    for case in cases:
        i = case["id"]
        ordinal = case["review_ordinal"]
        original = all_inputs[i]
        question = Message(**original["question"])
        w = case["verified_recovery"]
        targets = TARGET_SUBSETS.get(ordinal, w["added"])
        baseline = original["arms"]["compression"]
        messages = case["full_originals_for_primary_comparison"]
        require(ordinal == 258 or set(w["original_ids"]) <= messages.keys(),
                "Recovery context originals differ")
        sizes = {k: {
            "original_alone_chars": stock_size(question, messages, [k]),
            "with_all_delivered_originals_chars": stock_size(question, messages, [*baseline, k]),
            "known_candidate_membership": w["added_exact_discovery"].get(k),
            "source": messages[k],
        } for k in targets}
        require(stock_size(question, messages, baseline) == case["compression"]["chars"],
                "Original payload size differs")
        row = scope.get(i)
        replay = None
        if row:
            candidates = [cards[key(row)]] if key(row) in cards else families[row["family"]]
            for card in candidates:
                if len(card["turns"]) < row["history"]:
                    continue
                turns = card["turns"][:row["history"]]
                ids = {m["id"]: m for m in turns}
                if not all(ids.get(k) == v for k, v in original["messages"].items()):
                    continue
                replay = trace_one(
                    question, turns, case, row, original["messages"], targets, criteria,
                    calibration,
                )
                replay["source"] = "exact_question_card" if key(row) in cards else (
                    "independently_verified_same_family_prefix"
                )
                break
        outputs.append({
            "id": i, "review": ordinal, "dataset": case["dataset"],
            "question": case["question"], "cause": case["cause"],
            "prior_analysis": case["review_note"],
            "baseline_answer": case["compression"]["answer"],
            "recovery_answer": w["answer"],
            "baseline_chars": case["compression"]["chars"],
            "baseline_positions": [
                {"id": k, "marginal_chars": stock_size(question, messages, [k])
                 - stock_size(question, messages, []) + 1, **messages[k]} for k in baseline
            ],
            "recovery_added": {k: messages[k] for k in w["added"]},
            "recovery_removed": {k: messages[k] for k in w["removed"]},
            "reviewed_support_originals_removed": sorted(
                set(w["removed"]) & set(case["compression"]["support_ids"])
            ),
            "reviewed_background_originals_removed": sorted(
                set(w["removed"]) & set(case["compression"]["background_ids"])
            ),
            "targets": sizes, "exact_replay": replay,
        })
    require(len(outputs) == 36, "Expected all confirmed failures")
    save(OUT / "trace-ledger.json", {
        "iteration59_sha256": digest(ledger), "score_pin": criteria,
        "cases": outputs,
    })
    for r in outputs:
        replay = r["exact_replay"]
        if replay:
            print(r["review"], [(k[:8], t["status"], t.get("seed_rank"),
                                 [(e["priority"], e["proposed_chars"])
                                  for e in t.get("fallback_offers", [])])
                                for k, t in replay["targets"].items()])
    print("Replayed", sum(r["exact_replay"] is not None for r in outputs), "exact cases.")
    print(Counter(r["cause"] for r in outputs))


if __name__ == "__main__":
    run()

