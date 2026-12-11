"""Locate where source-verified evidence stops progressing toward delivery."""

import argparse
import json
import shutil
import sqlite3
from collections import Counter, defaultdict
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np

from llm_memory_lab.memory import Source
from llm_memory_lab.store import Message
from research.context_interaction.tokens import TokenMemory
from research.context_repair.tools.compact_tokenizer import CompactCapacity
from research.context_selection.data import digest, read, write
from research.context_selection.train import Cache
from research.context_selector.data import witnesses

from .data import OUT
from .evaluate_discovery import reply_closure
from .evaluate_evidence_state import ARMS, baseline_policy, input_paths
from .fixture_eval import arm_meter, frame_bank
from .fixtures import load_fixture
from .semantic_features import SemanticFeatures
from .unified import Heads


def classify(case, frame, route, stock, delivered, count, limit, prepare):
    inventory = {
        row["id"]: Source(i, Message(**row)) for i, row in enumerate(case["history"], 1)
    }
    groups = [
        frozenset(frame.ids[i] for i in group)
        for witness in witnesses(case) if (group := reply_closure(witness, inventory))
        if group <= route
    ]
    if not groups:
        return "witness_outside_routed_pool", {}
    groups = [group for group in groups if count(group) <= limit]
    if not groups:
        return "routed_witness_exceeds_capacity", {}
    prepared, policy = prepare()
    shortlist = stock | frozenset().union(*prepared.options)
    threshold = (
        policy.get("safe_add", 0.30) if prepared.gate < policy["safe_gate"]
        else policy["add_threshold"]
    )
    eligible = stock | frozenset().union(*(
        original for original, score, complete in zip(
            prepared.options, policy["accept_scores"], prepared.complete, strict=True,
        )
        if score >= threshold or complete >= policy["complete_threshold"]
    ))
    details = {
        "options": len(prepared.options),
        "additional_witness_fits": any(count(g | delivered) <= limit for g in groups),
        "best_added_originals": min(len(g - delivered) for g in groups),
        "stock_gate": prepared.gate,
        "stock_gate_cutoff": policy["gate_threshold"],
        "necessary_originals_missing_at_best_shortlist": min(len(g - shortlist) for g in groups),
        "necessary_originals_missing_at_best_scores": min(len(g - eligible) for g in groups),
        "best_missing_from_stock": min(len(g - stock) for g in groups),
        "maximum_option_witness_score": float(np.max(prepared.witness, initial=0)),
    }
    if prepared.gate >= policy["gate_threshold"]:
        return "stock_sufficiency_gate", details
    if not any(g <= shortlist for g in groups):
        return "witness_outside_option_shortlist", details
    if not any(g <= eligible for g in groups):
        return "necessary_option_below_addition_score", details
    return "witness_in_eligible_options_incomplete_delivery", details


def run(paths, records, capacity, heads):
    cases_path, fixture_path, semantic_path, tokens, pooled = paths
    fixtures = load_fixture(fixture_path)
    semantic = SemanticFeatures(semantic_path)
    with TemporaryDirectory(dir=OUT) as root:
        local_tokens, local_pooled = Path(root) / "tokens.sqlite3", Path(root) / "pooled.sqlite3"
        shutil.copyfile(tokens, local_tokens)
        shutil.copyfile(pooled, local_pooled)
        with closing(sqlite3.connect(local_tokens)) as tdb:
            with closing(sqlite3.connect(local_pooled)) as pdb:
                packets = TokenMemory(tdb)
                cache = Cache(pdb, packets)
                for case in read(cases_path):
                    identity = case["case_id"]
                    fixture = fixtures[identity]
                    frame, bank, _ = frame_bank(case, fixture, cache, packets)
                    route = frame.ids.keys()
                    for arm, key in ARMS.items():
                        record = records[(identity, arm)]
                        if record["complete"]:
                            yield {"id": identity, "arm": arm, "stage": "complete"}
                            continue
                        stock = frozenset(frame.ids[i] for i in fixture[key])
                        delivered = frozenset(frame.ids[i] for i in record["selected"])
                        count, limit = arm_meter(frame, capacity, arm)

                        def prepare():
                            return baseline_policy(
                                frame, bank, fixture[key], count, limit, semantic, heads, arm,
                            )

                        stage, details = classify(
                            case, frame, route, stock, delivered, count, limit, prepare,
                        )
                        yield {"id": identity, "arm": arm, "stage": stage, **details}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--receipt", type=Path, required=True)
    parser.add_argument("--board", nargs="+", required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error("Choose a new output path")
    receipt = read(args.receipt)
    heads, capacity = Heads.load(), CompactCapacity()
    boards = {}
    for board in args.board:
        records = {
            (row["id"], row["arm"]): row for row in receipt["boards"][board]["records"]
            if row["policy"] == receipt["method"]
        }
        cases = list(run(input_paths(OUT, board), records, capacity, heads))
        summary = defaultdict(Counter)
        for case in cases:
            summary[case["arm"]][case["stage"]] += 1
        boards[board] = {"summary": summary, "cases": cases}
        print(board, json.dumps(summary), flush=True)
    write(args.output, {
        "receipt_sha256": digest(args.receipt), "boards": boards, "answering_calls": 0,
    })


if __name__ == "__main__":
    main()
