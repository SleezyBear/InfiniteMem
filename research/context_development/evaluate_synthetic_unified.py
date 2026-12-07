"""Evaluate the unified hybrid selector on a synthetic case file with a fixture."""

import argparse
import json
import sqlite3
from contextlib import closing
from pathlib import Path

import numpy as np

from research.context_development.data import OUT
from research.context_development.evaluate import score
from research.context_development.fixture_eval import arm_meter, frame_bank
from research.context_development.fixtures import load_fixture
from research.context_development.semantic_features import SemanticFeatures
from research.context_development.unified import Heads, apply_case, prepare
from research.context_interaction.tokens import TokenMemory
from research.context_repair.tools.compact_tokenizer import CompactCapacity
from research.context_selection.data import write
from research.context_selection.train import Cache


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cases")
    parser.add_argument("--fixture")
    parser.add_argument("--semantic", default="semantic-test.npz")
    parser.add_argument("--stem", default="train")
    parser.add_argument("--expand", type=int, default=0)
    parser.add_argument("--gate", type=float, default=None)
    parser.add_argument("--no-stock-guard", action="store_true")
    parser.add_argument("--limit", type=int)
    parser.add_argument("--candidate-limit", type=int, default=128)
    parser.add_argument("--result", default=None)
    args = parser.parse_args()
    cases = json.loads(Path(args.cases).read_text(encoding="utf-8"))
    if args.limit:
        cases = cases[: args.limit]
    fixture = load_fixture(args.fixture or args.cases)
    missing = [c["case_id"] for c in cases if c["case_id"] not in fixture]
    if missing:
        raise ValueError(f"missing fixture cases: {missing[:3]}")
    semantic = SemanticFeatures(OUT / "diagnostics" / args.semantic)
    heads = Heads.load()
    capacity = CompactCapacity()
    diagnostics = OUT / "diagnostics"
    records = []
    with (
        closing(sqlite3.connect(diagnostics / f"{args.stem}-tokens.sqlite3")) as tdb,
        closing(sqlite3.connect(diagnostics / f"{args.stem}-pooled.sqlite3")) as pdb,
    ):
        packets = TokenMemory(tdb)
        cache = Cache(pdb, packets)
        for case in cases:
            record = fixture[case["case_id"]]
            frame, bank, _ = frame_bank(
                case,
                record,
                cache,
                packets,
                semantic=semantic,
                expand=args.expand,
            )
            for arm, key in (("characters", "base"), ("matched-tokens", "full")):
                stock = record[key]
                count, limit = arm_meter(frame, capacity, arm)
                prepared = prepare(
                    frame,
                    bank,
                    stock,
                    count,
                    limit,
                    semantic,
                    heads,
                    candidate_limit=args.candidate_limit,
                )
                if prepared.options:
                    priority = (
                        0.4 * prepared.witness
                        + 0.2 * prepared.complete
                        + 0.4 * prepared.sem
                    )
                    accept = np.maximum(prepared.witness, prepared.sem)
                    selected, meta = apply_case(
                        prepared,
                        heads,
                        semantic,
                        count,
                        limit,
                        mode="witness",
                        max_edits=8,
                        gate_threshold=(
                            args.gate
                            if args.gate is not None
                            else (0.75 if limit <= 6000 else 1.10)
                        ),
                        protect_threshold=0.50,
                        verify=True,
                        safe_gate=0.0,
                        priority_scores=priority,
                        accept_scores=accept,
                        old_protect=False if args.no_stock_guard else limit > 6000,
                        stock_guard=not args.no_stock_guard,
                    )
                else:
                    selected, meta = prepared.stock, {}
                ids = [frame.history[i].id for i in sorted(selected)]
                result = score(
                    case,
                    {
                        "stock": stock,
                        "selected": ids,
                        "moves": [],
                        "pool": [m.id for m in frame.history],
                        "contextual_assessments": 0,
                    },
                )
                records.append({"id": case["case_id"], "arm": arm, **result, "meta": meta})
            print("cases", len(records) // 2, flush=True)
    totals = {}
    for arm in ("characters", "matched-tokens"):
        subset = [r for r in records if r["arm"] == arm]
        totals[arm] = {
            "cases": len(subset),
            "before_complete": sum(int(r["before_complete"]) for r in subset),
            "complete": sum(int(r["complete"]) for r in subset),
            "gains": sum(int(r["gains"]) for r in subset),
            "losses": sum(int(r["losses"]) for r in subset),
        }
    write(
        OUT / (args.result or f"{Path(args.cases).stem}-unified-results.json"),
        {"totals": totals, "cases": records, "answering_calls": 0},
    )
    print(json.dumps(totals, indent=1), flush=True)


if __name__ == "__main__":
    main()
