"""Trace six existing token replays and test archived selectors with stock serialization."""

from collections import Counter
from dataclasses import replace
from math import ceil
from pathlib import Path
from statistics import median
from time import perf_counter

from iteration22_perf import compression
from iteration29_run import encode, read, save
from iteration45_run import frozen
from iteration53 import key
from iteration58_packing import pack
from iteration61_packing import baseline, reserve
from iteration62_replay import original_edge, tentative
from iteration63_capacity import archive_scope
from iteration63_tokens import build
from iteration64_packing import Meter, SegmentedMeter
from iteration64_replay import find_history, require

from llm_memory_lab.assembly import assemble_provenance
from llm_memory_lab.iteration8 import digest
from llm_memory_lab.iteration8_runner import open_store
from llm_memory_lab.iteration8_threshold_eval import source_cost
from llm_memory_lab.iteration9 import read_control
from llm_memory_lab.iteration9_scoring import original_channels
from llm_memory_lab.iteration10_experiment import peak
from llm_memory_lab.memory import Message, _serialize, assemble

ROOT = Path("outputs")
OUT = ROOT / "iteration65"
CAP = 6000
BYTE_CAP = 7400


class OriginalWire:
    """Exact stock character/byte accounting for the unchanged Iteration 58 offer loop."""

    def __init__(self, question, pool):
        self.pool = pool
        self.costs = {i: source_cost(s.message) for i, s in pool.items()}
        _, payload = _serialize(question, {})
        self.shell = len(payload), len(payload.encode())

    def measure(self, ids):
        commas = max(len(ids) - 1, 0)
        return tuple(
            shell + commas + sum(self.costs[i][axis] for i in ids)
            for axis, shell in enumerate(self.shell)
        )

    def fits(self, ids):
        chars, size = self.measure(ids)
        return chars <= CAP and size <= BYTE_CAP


def originals(pool, ids):
    return {i: vars(pool[i].message) | {"sequence": pool[i].sequence}
            for i in sorted(ids, key=lambda i: pool[i].sequence)}


def reply_breaks(pool, ids):
    return {(i, pool[i].message.reply_to) for i in ids
            if pool[i].message.reply_to and pool[i].message.reply_to not in ids}


def replay_source(meta, question, turns, scope):
    _, _, _, criteria, calibration = scope
    proof, trace = read_control(meta["track"], *key(meta), criteria)
    history = [Message(**m) for m in turns]
    with open_store(OUT, None, len(history)) as store:
        store.ingest(history)
        with store.snapshot() as db:
            bundles, pool, fused = compression(db, question, original_channels(trace), calibration)
    return bundles, pool, proof["trace_sha256"], fused


def trace_token(question, bundles, pool, row, tokenizer, cap, fused):
    meter = SegmentedMeter(question, pool, tokenizer, row["token_arm_request"])
    base = assemble(question, bundles, cap, measure=meter.count)
    whole = []
    accepted = set()
    targets = set(row["omitted_still_missing"])
    ranks = {b.seed.message.id: n for n, b in enumerate(bundles, 1)}

    for rank, b in enumerate(bundles, 1):
        seed = b.seed.message.id
        group = [seed, *(e.source.message.id for e in b.expansions)]
        proposed = meter.count(accepted.union(group))
        whole.append({"rank": rank, "seed": seed, "members": group,
                      "proposed_tokens": proposed, "accepted": proposed <= cap})
        if proposed <= cap:
            accepted.update(group)
    require(accepted == {m.id for m in base.evidence} and base.omitted_ids,
            "Whole pass did not replay")
    log = []
    guard = replace(base, characters=meter.count(accepted))
    result = assemble_provenance(question, bundles, cap, baseline=guard, decisions=log,
                                 measure=meter.count)
    after = [m.id for m in result.evidence]
    exact = Meter(question, pool, tokenizer, row["token_arm_request"]).count(after)
    require(after == row["new_original_ids"] and exact == row["new_tokens"],
            "Iteration 64 final context did not replay")

    details = {}
    for target in targets:
        occupied = set()
        blockers = []
        rejected, = [event for event in log if target in event["group"]]
        unit = set(rejected["group"])
        first_cross = None
        for event in log:
            if event is rejected:
                break
            if event["reason"] != "fits":
                continue
            new = occupied.union(event["group"])
            cost_before = meter.count(occupied | unit)
            cost_after = meter.count(new | unit)
            record = {"trigger": event["trigger"], "members": event["group"],
                      "trigger_rank": ranks.get(event["trigger"]),
                      "phase": event["priority"],
                      "added_tokens": event["additional_chars"],
                      "running_tokens": event["proposed_chars"]}
            if first_cross is None and cost_before <= cap < cost_after:
                first_cross = record | {
                    "with_target_before": cost_before, "with_target_after": cost_after,
                    "originals": originals(pool, event["group"]),
                }
            occupied = new
            blockers.append(record)
        require(rejected["reason"] != "fits"
                and meter.count(occupied | unit) == rejected["proposed_chars"],
                "Missing original was not rejected by the reproduced fit test")
        unit_checks = [("alone", unit), ("after_earlier_offers", occupied | unit)]
        exact_meter = Meter(question, pool, tokenizer, row["token_arm_request"])
        for _, ids in unit_checks:
            require(meter.count(ids) == exact_meter.count(ids), "Target token count differs")
        details[target] = {
            "seed_rank": ranks.get(target), "fused": fused.get(pool[target].sequence),
            "target_originals": originals(pool, unit),
            "target_unit_alone_tokens": meter.count(unit),
            "whole_bundle_offers": [e for e in whole if target in e["members"]],
            "whole_pass_provisionally_delivered": target in accepted,
            "decisive_offer": {"trigger": rejected["trigger"], "phase": rejected["priority"],
                               "occupied_tokens": rejected["previous_chars"],
                               "proposed_tokens": rejected["proposed_chars"]},
            "first_crossing": first_cross, "earlier_accepted_offers": blockers,
            "earlier_occupants": originals(pool, occupied),
            "final_occupants": originals(pool, after),
        }
    return details


def fallback_arms(question, bundles, pool, foundation):
    started = perf_counter()
    wire = OriginalWire(question, pool)
    setup_ms = (perf_counter() - started) * 1000
    arms, timing = {}, {}
    for name, immediate in (("ordinary_delayed", False), ("ordinary_immediate", True)):
        started = perf_counter()
        selected = pack(wire, bundles, foundation, immediate=immediate)
        timing[name] = (perf_counter() - started) * 1000
        _, payload = _serialize(question, {i: pool[i] for i in selected})
        require((len(payload), len(payload.encode())) == wire.measure(selected)
                and foundation <= selected <= pool.keys() and len(payload) <= CAP,
                "Stock serialization, dependencies or limits changed")
        arms[name] = selected
    return arms, timing | {"counter_setup": setup_ms}, wire.fits(foundation)


def tentative_archive():
    prior = read(ROOT / "iteration62/tentative-replay.json")
    for path, checksum in prior["archive_pins"].items():
        require(digest(ROOT / path) == checksum, "Tentative source archive differs")
    by_pair = {(r["family"], r["variant"]): r for r in prior["cases"]}
    automatic = {}
    for candidate in read(ROOT / "iteration61/relationship-audit.json")["cue_subset"]:
        pair, edge = original_edge(candidate)
        automatic.setdefault(pair, []).append(edge)
    verified = {(r["family"], r["variant"]): r
                for r in read(ROOT / "iteration61/packing-results.json")["all"]
                if r["reference_unit"]}
    return by_pair, automatic, verified


def analyze_case(case, review, scope, history, target, archives, token, cap):
    meta, card, turns, exact = history
    question = Message(**case["question"])
    bundles, pool, score_pin, fused = replay_source(meta, question, turns, scope)
    if exact:
        require(set(pool) == set(card["pool"]), "Archived exact candidate IDs changed")
    started = perf_counter()
    stock, accepted, measure = baseline(question, bundles, pool)
    stock_ms = (perf_counter() - started) * 1000
    before = [m.id for m in stock.evidence]
    require(before == case["arms"]["compression"]
            and stock.characters == case["serialized_chars"]["compression"]
            and before == review["compression"]["supplied_original_ids"],
            "Original context did not replay")
    foundation = set(before)
    arms, timing, fits = fallback_arms(question, bundles, pool, foundation)
    pair = key(meta)
    prior, automatic, verified_archive = archives
    existing = prior.get(pair)
    active = automatic.get(pair, [])
    started = perf_counter()
    if existing and existing["question"] == question.text and before == existing["stock_ids"]:
        proposed, events = tentative(before, active, pool, accepted, measure)
        require(proposed == set(existing["tentative_ids"]), "Archived tentative replay differs")
        reference = existing
    else:
        # The reused automatic archive is confined to its validated questions.
        proposed, events, reference = foundation, [], None
    tentative_ms = (perf_counter() - started) * 1000
    arms["tentative"] = proposed
    control = verified_archive.get(pair) if reference else None
    started = perf_counter()
    if control:
        reserved, _, _ = reserve(question, pool, stock, accepted, measure,
                                  [control["reference_unit"]])
        require(reserved == set(control["proposed_ids"]), "Reviewed reservation replay differs")
    else:
        reserved = foundation
    reviewed_ms = (perf_counter() - started) * 1000
    arms["reviewed_reservation"] = reserved
    need = set(target["missing_needed_or_support_ids"]) if target else set()
    verified = set(review["compression"]["support_ids"])
    if reference:
        verified.update(s["id"] for s in reference["reviewed_support"]
                        if s["essential"] and s["id"] in foundation)
    needed = (set(case["arms"]["necessary"]) & foundation) | verified
    temporal = review["temporal_review"] or {}
    needed.update(i for i in temporal.get("original_ids", []) if i in foundation)
    notes = {}
    for name, ids in arms.items():
        used, payload = _serialize(question, {i: pool[i] for i in ids})
        require(len(payload) <= CAP and {m.id for m in used} == ids,
                "Original serialization out of scope")
        notes[name] = {
            "original_ids": [m.id for m in used], "chars": len(payload),
            "bytes": len(payload.encode()),
            "target_delivered": sorted(need & ids), "target_missing": sorted(need - ids),
            "retained_known_witness_lost": sorted(needed - ids),
            "new_reply_breaks": sorted(reply_breaks(pool, ids) - reply_breaks(pool, foundation)),
            "added": originals(pool, ids - foundation),
            "removed": originals(pool, foundation - ids),
        }
    omission = None
    if token:
        tok_row, tokenizer = token
        require(tok_row["score_trace_sha256"] == score_pin
                and tok_row["candidate_count"] == len(pool), "Token trace scope differs")
        omission = trace_token(question, bundles, pool, tok_row, tokenizer, cap, fused)
    return {"id": case["id"], "ordinal": review["review_ordinal"], "question": question.text,
            "dataset": review["dataset"], "diagnosis": review["diagnosis"],
            "scope": "exact" if exact else "verified_family_prefix", "score_sha256": score_pin,
            "original_stock": before, "stock_chars": stock.characters, "arms": notes,
            "candidate_count": len(pool), "foundation_within_both_guards": fits,
            "novel_automatic_events": events, "archived_automatic_comparison": bool(reference),
            "token_omission_trace": omission, "timing_ms": timing | {
            "stock": stock_ms, "tentative_offers": tentative_ms,
            "reviewed_reservation": reviewed_ms}, "peak_bytes": peak()}


def old_panel(scope):
    pins = read(ROOT / "iteration58/panel-complete.json")["receipts"]
    deltas = read(ROOT / "iteration58/paired-evidence-changes.json")
    roster = {r["id"]: r for r in read(ROOT / "iteration52/protocol.json")["case_roster"]}
    result = []
    for delta in deltas:
        if delta["pair"] != "AB" or not delta["changes"].keys() & {"groups", "background"}:
            continue
        i = delta["case"]
        path = ROOT / "iteration58/cases" / f"{i}.json"
        require(pins[i] == digest(path), "Prior immediate-fallback receipt changed")
        old = read(path)
        meta = roster[i]
        card = scope[1][key(meta)]
        question = Message(**card["question"])
        bundles, pool, score_pin, _ = replay_source(meta, question, card["turns"], scope)
        stock, _, _ = baseline(question, bundles, pool)
        before = [m.id for m in stock.evidence]
        require(before == old["baseline"]["original_ids"], "Prior panel stock originals differ")
        arms, timing, fits = fallback_arms(question, bundles, pool, set(before))
        gains = set(old["arms"]["B"]["original_ids"]) - set(old["arms"]["A"]["original_ids"])
        result.append(delta | {"score_sha256": score_pin, "stock_chars": stock.characters,
                               "stock_originals": originals(pool, before),
                               "archived_compact_added_originals": originals(pool, gains),
                               "archive_changed_originals": old["changed_originals"],
                               "foundation_within_both_guards": fits, "timing_ms": timing,
                               "original_serialization_arms": {
                                   k: {"added": originals(pool, v - set(before)),
                                       "removed": originals(pool, set(before) - v)}
                                   for k, v in arms.items()
                               }})
    return result


def summarize(rows):
    result = {}
    for name in rows[0]["arms"]:
        result[name] = Counter()
        for row in rows:
            arm = row["arms"][name]
            result[name].update({
                "changed": bool(arm["added"] or arm["removed"]),
                "added_originals": len(arm["added"]), "removed_originals": len(arm["removed"]),
                "reviewed_omitted_originals_recovered": len(arm["target_delivered"]),
                "known_stock_witness_lost": len(arm["retained_known_witness_lost"]),
                "new_reply_breaks": len(arm["new_reply_breaks"]),
            })
    times = {}
    for name in rows[0]["timing_ms"]:
        values = sorted(r["timing_ms"][name] for r in rows)
        times[name] = {"median": median(values), "p95": values[ceil(len(values) * .95) - 1],
                       "max": values[-1]}
    paired = sorted(r["timing_ms"]["ordinary_immediate"] - r["timing_ms"]["ordinary_delayed"]
                    for r in rows)
    times["immediate_minus_delayed"] = {
        "median": median(paired), "p95": paired[ceil(len(paired) * .95) - 1], "max": paired[-1],
    }
    return {"arms": result, "ms": times, "replayed": len(rows)}


def run():
    OUT.mkdir(exist_ok=True)
    capdata = read(ROOT / "iteration63/capacity-ledger.json")
    cap = capdata["token_accounting"]["maximum_input_tokens"]
    targets = {r["case"]: r for r in capdata["cases"]}
    tok, metadata_config, metadata = build()
    del metadata_config
    require(encode(metadata) == encode(capdata["token_accounting"]["gguf"]), "Tokenizer differs")
    replay = read(ROOT / "iteration64/analysis.json")
    token = {r["id"]: r for r in replay["cases"] if r["omitted_still_missing"]}
    del replay
    require(len(token) == 6, "Expected six remaining token omissions")
    trace = read(ROOT / "iteration60/trace-ledger.json")
    scope = archive_scope(trace)
    diagnoses = read(ROOT / "iteration59/case-diagnostics.json")["cases"]
    eligible = {r["id"]: r for r in diagnoses if r["diagnosis"] == "confirmed"
                or r["sufficiency"] == r["appropriateness"] == "yes"}
    require(sum(r["diagnosis"] == "confirmed" for r in eligible.values()) == 36
            and len(eligible) == 145, "Frozen regression roster differs")
    archives = tentative_archive()
    cases, _, _, _ = frozen()
    plan = {i: {"ordinal": r["review_ordinal"], "dataset": r["dataset"],
                "question": r["question"], "confirmed": r["diagnosis"] == "confirmed",
                "cause": r["cause"], "source_reference": r["reference"],
                "review_note": r["review_note"]}
            for i, r in eligible.items()}
    save(OUT / "plan.json", {"roster": plan, "token_omissions": sorted(token),
                            "stock_caps": [CAP, BYTE_CAP], "trace_input_cap": cap,
                            "inference_calls": 0})
    verified, missing = [], {}
    for case in cases:
        i = case["id"]
        if i not in eligible:
            continue
        info, reason = find_history(scope, case)
        if not info:
            require(i not in token, "A verified token-failure history became unavailable")
            missing[i] = plan[i] | {"reason": reason}
            continue
        rec = analyze_case(case, eligible[i], scope, info, targets.get(i), archives,
                           (token[i], tok) if i in token else None, cap)
        verified.append(rec | {"source_review": plan[i]})
    panel = old_panel(scope)
    groups = {name: summarize([r for r in verified if
                               (r["diagnosis"] == "confirmed") == confirmed])
              for name, confirmed in (("confirmed", True), ("sufficient", False))}
    save(OUT / "results.json", {"summary": groups, "cases": verified,
                               "unavailable": missing, "iteration58_cases": panel,
                               "peak_process_bytes": peak()})
    print({k: v for k, v in groups.items()}, flush=True)


if __name__ == "__main__":
    run()
