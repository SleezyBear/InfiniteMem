"""Evaluate selection policies against genuine cached Compression stocks.

The fixture stores the exact IDs Compression delivered for both arms plus the
exact candidate pool the live selector saw.  Reconstruction uses the same
pinned encoders and token packets, so policy comparisons are like-for-like and
do not rebuild the runtime.
"""

import json
import sqlite3
from contextlib import closing
from pathlib import Path

import numpy as np

from research.context_development.data import OUT
from research.context_development.evaluate import score
from research.context_development.fixtures import load_fixture
from research.context_interaction.model import cards
from research.context_interaction.tokens import TokenMemory
from research.context_repair.runtime import source_map
from research.context_repair.tools.compact_tokenizer import CompactCapacity
from research.context_selection.data import write
from research.context_selection.engine import CAP
from research.context_selection.train import Cache
from research.context_selection_phase2.train import frame_for
from research.context_selector.data import witnesses


def frame_bank(case, record, cache, packets, semantic=None, expand=0):
    pool = set(record["pool"])
    if semantic is not None and expand:
        history = case["history"]
        proxy = [type("M", (), {"text": m["text"]})() for m in history]
        cos = semantic.cosines(case["question"]["text"], proxy)
        order = np.argsort(-cos, kind="stable")[:expand]
        pool.update(history[int(i)]["id"] for i in order)
    subset = case | {"history": [m for m in case["history"] if m["id"] in pool]}
    frame = frame_for(subset, cache)
    bank = cards(packets, frame.question, frame.history, ("token",))["token"]
    return frame, bank, subset


def arm_meter(frame, capacity, arm):
    if arm == "characters":
        return frame.price, CAP
    meter = capacity.meter(frame.question, source_map(frame))
    return (lambda group: meter.count(frame.history[i].id for i in group)), capacity.limit


def oracle(case, frame, bank, stock, count, limit):
    """Add the cheapest sufficient evidence unit set, then remove stock to fit."""
    registered = witnesses(case)
    groups = [
        frame.closure(frame.ids[m] for m in witness)
        for witness in registered if witness <= frame.ids.keys()
    ]
    stock = set(stock)
    if any(group <= stock for group in groups):
        return sorted(stock), {"sufficient": True}
    best = None
    for group in groups:
        missing = group - stock
        if not missing:
            return sorted(stock), {"sufficient": True}
        trial = stock | missing
        if count(frozenset(trial)) > limit:
            removable = sorted(
                (i for i in stock if i not in group),
                key=lambda i: (frame.costs[i], i),
            )
            for i in removable:
                trial -= {j for j in trial if i in frame.closure((j,))}
                if count(frozenset(trial)) <= limit:
                    break
        if count(frozenset(trial)) <= limit:
            if best is None or len(trial) < len(best):
                best = trial
    if best is None:
        return sorted(stock), {"sufficient": False}
    return sorted(best), {"sufficient": True}


def evaluate(
    cases_path,
    fixture_path,
    policies,
    *,
    limit=None,
    result_path=None,
    progress=10,
):
    cases = json.loads(Path(cases_path).read_text(encoding="utf-8"))
    if limit:
        cases = cases[:limit]
    fixtures = load_fixture(fixture_path)
    missing = [c["case_id"] for c in cases if c["case_id"] not in fixtures]
    if missing:
        raise ValueError(f"Fixture is missing {len(missing)} cases, first {missing[0]}")
    capacity = CompactCapacity()
    diagnostics = OUT / "diagnostics"
    stem = Path(cases_path).stem
    words = diagnostics / f"{stem.split('-')[0]}-tokens.sqlite3"
    pooled = diagnostics / f"{stem.split('-')[0]}-pooled.sqlite3"
    if not words.exists():
        raise ValueError(f"No token cache at {words}")
    records = []
    with closing(sqlite3.connect(words)) as tdb, closing(sqlite3.connect(pooled)) as pdb:
        packets = TokenMemory(tdb)
        cache = Cache(pdb, packets)
        for number, case in enumerate(cases, 1):
            fixture = fixtures[case["case_id"]]
            frame, bank, _ = frame_bank(case, fixture, cache, packets)
            groups = [set(g) for g in witnesses(case)]
            for arm in ("characters", "matched-tokens"):
                stock = fixture["base"] if arm == "characters" else fixture["full"]
                stock_indices = {frame.ids[m] for m in stock if m in frame.ids}
                stock_ids = [frame.history[i].id for i in sorted(stock_indices)]
                count, limit = arm_meter(frame, capacity, arm)
                stock_characters = frame.price(stock_indices)
                for name, policy in policies.items():
                    selected, meta = policy(case, frame, bank, stock_indices, count, limit)
                    ids = [frame.history[i].id for i in sorted(selected)]
                    outcome = {
                        "stock": stock_ids,
                        "selected": ids,
                        "moves": [],
                        "pool": [m.id for m in frame.history],
                        "contextual_assessments": 0,
                    }
                    result = score(case, outcome)
                    result.update(
                        {
                            "id": case["case_id"],
                            "family": case["family"],
                            "arm": arm,
                            "policy": name,
                            "stock_characters": stock_characters,
                            "selected_characters": frame.price(selected),
                            "selected_tokens": count(frozenset(selected)),
                            "limit": limit,
                            "evidence_in_pool": any(group <= frame.ids.keys() for group in groups),
                            "evidence_in_stock": bool(groups)
                            and any(g <= set(stock_ids) for g in groups),
                            "all_evidence_in_stock": bool(groups)
                            and all(g <= set(stock_ids) for g in groups),
                            "all_evidence_selected": bool(groups)
                            and all(g <= set(ids) for g in groups),
                            **meta,
                        }
                    )
                    records.append(result)
            if number % progress == 0:
                print("cases", number, flush=True)
    totals = {}
    for name in policies:
        for arm in ("characters", "matched-tokens"):
            subset = [r for r in records if r["policy"] == name and r["arm"] == arm]
            totals[f"{name}:{arm}"] = {
                "cases": len(subset),
                "before_complete": sum(int(r["before_complete"]) for r in subset),
                "complete": sum(int(r["complete"]) for r in subset),
                "gains": sum(int(r["gains"]) for r in subset),
                "losses": sum(int(r["losses"]) for r in subset),
                "all_evidence_selected": sum(int(r["all_evidence_selected"]) for r in subset),
                "evidence_in_pool": sum(int(r["evidence_in_pool"]) for r in subset),
                "evidence_in_stock": sum(int(r["evidence_in_stock"]) for r in subset),
            }
    payload = {
        "source": str(cases_path),
        "fixture": str(fixture_path),
        "totals": totals,
        "cases": records,
        "answering_calls": 0,
    }
    destination = Path(result_path) if result_path else OUT / f"fixture-{stem}-results.json"
    write(destination, payload)
    print(json.dumps(totals, indent=1), flush=True)
    return payload
