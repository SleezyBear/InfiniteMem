"""Evaluate the frozen add-only prototype and a separate ceiling using labels."""

import argparse
from collections import Counter
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory

from iteration22_perf import compression

from llm_memory_lab.iteration8_runner import open_store
from llm_memory_lab.iteration9 import CP2, read_control
from llm_memory_lab.iteration9_scoring import original_channels
from llm_memory_lab.store import Message
from research.context_evidence_set.audit import ArchivedTokens
from research.context_evidence_set.data import OUT as DIRECT
from research.context_evidence_set.data import PRIOR, REP
from research.context_evidence_set.evaluate import CALIBRATION, load_models
from research.context_interaction.audit import ArchivedVectors, readonly
from research.context_interaction.evaluate import crowded_replay
from research.context_interaction.model import cards
from research.context_selection.data import digest, read, write
from research.context_selection.profile import resource
from research.context_selection_phase2.model import CAP
from research.context_selection_phase2.train import frame_for
from research.context_selector.audit import archive_cases, load_constructor
from research.context_selector.data import witnesses

from .data import OUT
from .repair import propose, repair
from .runtime import CAPACITY_RECEIPT, Capacity, Runtime, sessions, source_map, stocks

PANELS = ("archive", "prior-natural", "crowded", "exposed", "fresh")
BUDGETS = ("characters", "headroom", "matched")


def freeze():
    files = [
        OUT / "fresh.json",
        DIRECT / "training.json",
        DIRECT / "joint.npz",
        DIRECT / "frozen-evaluation.json",
        DIRECT / "test.json",
        PRIOR / "corpus-test.json",
        PRIOR / "test-results.json",
        REP / "corpus-test.json",
        REP / "crowded-failure-audit.json",
        CALIBRATION,
        CAPACITY_RECEIPT,
        Path("outputs/iteration52/protocol.json"),
        Path("outputs/context-selection-phase2/full-regression.json"),
        Path("outputs/context-selection-phase2/full.npz"),
    ]
    pins = {
        "artifacts": {p.as_posix(): digest(p) for p in files},
        "code": {
            p.as_posix(): digest(p)
            for p in Path(__file__).parent.glob("*.py")
            if p.name != "profile.py"
        },
        "primary": "contribution in headroom scenario",
        "independent": "18 distinct unexposed source article families; all other panels exposed",
        "originals_never_removed": True,
        "characters": CAP,
        "configured_input_tokens": 8064,
        "reserved_output": 128,
        "answering_calls": 0,
    }
    dest = OUT / "freeze.json"
    if dest.exists() and read(dest) != pins:
        raise ValueError("This evaluation is already frozen")
    write(dest, pins)


def check_memory():
    r = resource()
    if r["peak_working_set_bytes"] > 500_000_000:
        raise RuntimeError("Observed 500 MB process ceiling exceeded")
    return r


def assess(case, frame, base, result, proposed, measure, limit, token_count):
    """Labels are joined only to completed action decisions."""
    old, after = set(base), set(result["ids"])
    if not old <= after:
        raise ValueError("Repair removed a Compression original")
    full = witnesses(case)
    required = set().union(*full)
    support = set(case.get("known_support", ()))
    support.update(k for d in case.get("dependencies", {}).values() for k in d)
    full = [w | {k for orig in w for k in case.get("dependencies", {}).get(orig, ())} for w in full]
    before_good = any(w <= old for w in full)
    after_good = any(w <= after for w in full)
    offered = {frame.history[i].id for i in proposed.originals} if proposed else set()
    direct = {frame.history[i].id for i in proposed.direct_core} if proposed else set()
    if proposed:
        offer_supports = [
            set(frame.history[i].id for i in ids) for ids in proposed.constructor_sets
        ]
    else:
        offer_supports = []
    old_indices = {frame.ids[i] for i in old}
    raw_ceiling = []
    eligible = set()
    for w in full:
        if not w <= old | offered:
            continue
        completed = old_indices | frame.closure(frame.ids[i] for i in w)
        size = measure(completed)
        raw_ceiling.append(size)
        if size <= limit:
            eligible.update(w - old)
    raw_ceiling = min(raw_ceiling) if raw_ceiling else None
    duplicates = after - old
    sources = {m.id: m for m in frame.history}
    additions = [vars(sources[i]) for i in result["ids"] if i in duplicates]
    target = case.get("target_session")
    if not target and case["case_id"] in case.get("source_sessions", ()):
        target = case["case_id"]
    distractors = set(case.get("distractors", ()))

    def parent_break(ids):
        return {i for i in ids if sources[i].reply_to in sources and sources[i].reply_to not in ids}

    initial = result["initial"] or {}
    return result | {
        "before_complete": before_good,
        "after_complete": after_good,
        "gain": after_good and not before_good,
        "lost": before_good and not after_good,
        "tokens_before": token_count(base),
        "tokens_after": token_count(result["ids"]),
        "base_ids": base,
        "added_originals": additions,
        "verified_original_gains": sorted(duplicates & required),
        "verified_support_gains": sorted(duplicates & support),
        "explicit_distractors_added": sorted(duplicates & distractors),
        "explicit_conflicting_or_separate_added": sorted(
            duplicates & set(case.get("competing_types", {}))
        ),
        "other_session_added": sorted(
            i for i in duplicates if target and sources[i].conversation_id != target
        ),
        "new_reply_breaks": sorted(parent_break(after) - parent_break(old)),
        "candidate_available": any(w <= old | offered for w in full),
        "ceiling_cost": raw_ceiling,
        "ceiling_fits": raw_ceiling is not None and raw_ceiling <= limit,
        "complete_union_tokens": token_count(old | offered),
        "direct_core_contains_missing_witness": any(w - old <= direct for w in full),
        "constructor_has_missing_witness_in_single_proposal": any(
            w - old <= option for w in full for option in offer_supports
        ),
        "missing_and_fit": sorted(eligible),
        "missing_above_stop": sorted(eligible & set(initial.get("above_stop", ()))),
        "missing_has_contribution": sorted(eligible & set(initial.get("justified", ()))),
        "still_missing_from_all_alternatives": [sorted(w - after) for w in full],
    }


def compare(frame, bank, stock, full, constructor, model, capacity, *, variants=True):
    pool = source_map(frame)
    meter = capacity.meter(frame.question, pool)
    verified = {}

    def token_ids(ids):
        key = frozenset(ids)
        if key not in verified:
            count = meter.count(key)
            if count != capacity.exact(frame.question, pool, key):
                raise ValueError("Segmented Qwen token count differs from full formatted prompt")
            verified[key] = count
        return verified[key]

    def price(indices):
        return meter.count(frame.history[i].id for i in indices)

    proposals = propose(frame, bank, constructor, model, stock) if bank is not None else None
    conditions = (
        (
            ("characters", stock, frame.price, CAP),
            ("headroom", stock, price, capacity.limit),
            ("matched", full, price, capacity.limit),
        )
        if variants
        else (("headroom", stock, price, capacity.limit),)
    )
    checked = {}
    for name, base, measure, limit in conditions:
        choices = {}
        for arm in (
            ("contribution", "action") if variants and name == "headroom" else ("contribution",)
        ):
            result = (
                repair(proposals, base, measure, limit, contextual=arm == "contribution")
                if proposals
                else {
                    "ids": base,
                    "trace": [],
                    "initial": None,
                    "cost": measure(set()),
                    "repair_ms": 0,
                }
            )
            count = token_ids(result["ids"])
            if count > capacity.limit:
                raise ValueError("Result exceeds the verified complete request capacity")
            choices[arm] = result
        checked[name] = (base, measure, limit, choices)
    return (
        checked,
        proposals,
        token_ids,
        {
            "character_stock": stock,
            "token_stock": full,
            "stock_token_counts": {"characters": token_ids(stock), "matched": token_ids(full)},
        },
    )


def scoped_archive(capacity, complete):
    roster = read(Path("outputs/iteration52/protocol.json"))["case_roster"]
    registered = {}
    for r in roster:
        if r["iteration45_id"]:
            registered.setdefault(r["iteration45_id"], []).append(r)
    segment = Path("outputs/iteration64/segmented-cases")
    cal = read(CALIBRATION)["calibration"]["individual"]
    trace_pin = digest(CP2 / "criteria.json")
    with (
        closing(readonly(PRIOR / "regression-pooled.sqlite3")) as pooled,
        closing(readonly(PRIOR / "tokens.sqlite3")) as token,
    ):
        ts = ArchivedTokens(token)
        vectors = ArchivedVectors(pooled)
        for case in archive_cases():
            cid = case["case_id"]
            if cid in complete:
                continue
            frame = frame_for(case, vectors)
            stock = case["stock"]
            p = segment / f"{cid}.json"
            if p.exists():
                old = read(p)
                if stock != old["stock_original_ids"]:
                    raise ValueError("Archived matched stock no longer agrees")
                full = old["new_original_ids"]
            else:
                compat = [
                    r
                    for r in registered[cid]
                    if r["family"] == case["family"] and r["history"] == len(frame.history)
                ]
                (r,) = compat
                _, channel = read_control(r["track"], r["family"], r["variant"], trace_pin)
                with open_store(OUT, None, len(frame.history)) as db_store:
                    db_store.ingest(frame.history)
                    with db_store.snapshot() as db:
                        bundles, pool, _ = compression(
                            db, frame.question, original_channels(channel), cal
                        )
                reproduced, full = stocks(frame.question, bundles, pool, capacity)
                if stock != reproduced:
                    raise ValueError(f"Archived matched stock could not reproduce {cid}")
            bank = cards(ts, frame.question, frame.history, ("token",))["token"]
            yield case, frame, bank, stock, full


def summarize(rows):
    out = {}
    for name in BUDGETS:
        out[name] = {}
        for arm in rows[0]["results"][name]:
            aggregate = Counter()
            for row in rows:
                result = row["results"][name][arm]
                for k in (
                    "before_complete",
                    "after_complete",
                    "gain",
                    "lost",
                    "candidate_available",
                    "ceiling_fits",
                    "direct_core_contains_missing_witness",
                    "constructor_has_missing_witness_in_single_proposal",
                ):
                    aggregate[k] += int(result[k])
                for k in (
                    "added_originals",
                    "verified_original_gains",
                    "verified_support_gains",
                    "explicit_distractors_added",
                    "explicit_conflicting_or_separate_added",
                    "other_session_added",
                    "new_reply_breaks",
                ):
                    aggregate[k] += len(result[k])
                aggregate["changed"] += bool(result["added_originals"])
                aggregate["ceiling_possible_gain"] += bool(
                    result["ceiling_fits"] and not result["before_complete"]
                )
                aggregate["cases"] += 1
            out[name][arm] = dict(aggregate)
    return out


def run(panel):
    freeze()
    capacity = Capacity()
    constructor = load_constructor()
    model = load_models(False)["joint"]
    target = OUT / f"{panel}-progress.json"
    rows = read(target) if target.exists() else []
    completed = {r["id"] for r in rows}
    if panel == "archive":
        for case, frame, bank, base, full in scoped_archive(capacity, completed):
            compared = compare(frame, bank, base, full, constructor, model, capacity)
            rows.append(finalize(case, frame, compared, {}))
            write(target, rows)
            if len(rows) % 5 == 0:
                print(panel, len(rows), flush=True)
    else:
        if panel == "prior-natural":
            cases = read(PRIOR / "corpus-test.json")
        elif panel == "crowded":
            cases = crowded_replay()
        else:
            cases = read((DIRECT / "test.json") if panel == "exposed" else (OUT / "fresh.json"))
        calibration = read(CALIBRATION)["calibration"]["individual"]
        for items in sessions(cases, completed):
            with (
                TemporaryDirectory(dir=OUT) as path,
                Runtime(Path(path) / "memory.sqlite3") as engine,
            ):
                engine.extend([Message(**m) for m in items[0]["history"]])
                for case in items:
                    frame_choice = []

                    def select(frame, bank, base, full):
                        frame_choice.append(frame)
                        return compare(frame, bank, base, full, constructor, model, capacity)

                    compared, timing = engine.request(
                        Message(**case["question"]), constructor, calibration, capacity, select
                    )
                    rows.append(finalize(case, frame_choice[0], compared, timing))
                    write(target, rows)
                    if len(rows) % 5 == 0:
                        print(panel, len(rows), flush=True)
    summary = summarize(rows)
    write(
        OUT / f"{panel}-results.json", {"cases": rows, "summary": summary, "peak": check_memory()}
    )
    print(
        panel,
        {k: (v["contribution"]["gain"], v["contribution"]["lost"]) for k, v in summary.items()},
        flush=True,
    )


def finalize(case, frame, compared, timing):
    checked, proposals, token_ids, meta = compared
    results = {
        name: {
            arm: assess(case, frame, base, result, proposals, measure, cap, token_ids)
            for arm, result in arms.items()
        }
        for name, (base, measure, cap, arms) in checked.items()
    }
    check_memory()
    return {
        "id": case["case_id"],
        "family": case["family"],
        "question": case["question"]["text"],
        "tags": case["tags"],
        "review": case.get("review"),
        "results": results,
        "stock_comparison": meta,
        "runtime": timing | (proposals.trace if proposals else {}),
        "source_count": len(frame.history),
        "answering_calls": 0,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("panel", choices=PANELS)
    run(parser.parse_args().panel)
