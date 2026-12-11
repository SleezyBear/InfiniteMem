"""Paired end-to-end CPU profile of the guarded continuation candidate."""

import argparse
import shutil
from pathlib import Path
from platform import machine, processor, system
from tempfile import TemporaryDirectory
from time import perf_counter

from llm_memory_lab.store import Message
from research.context_repair.runtime import source_map
from research.context_repair.tools.count_only_qwen import DEFAULT, CountOnlyCapacity
from research.context_selection.data import digest, read, write
from research.context_selection.profile import metrics, resource

from .bounded_runtime import FastStockRuntime
from .data import OUT
from .evaluate import CALIBRATION, load_constructor
from .live_continuation import request_with_continuation
from .profile_episode_repairs import EPISODE_PROMPTS
from .profile_paired_25k import variants
from .selector import Model
from .semantic_features import MappedSemanticFeatures
from .unified import Heads


def profile(args):
    token_arm = args.arm == "matched-tokens"
    began = perf_counter()
    capacity = CountOnlyCapacity(DEFAULT.with_name("qwen-count-only-mapped")) if token_arm else None
    capacity_open_ms = (perf_counter() - began) * 1000
    constructor, heads = load_constructor(), Heads.load()
    cal = read(CALIBRATION)["calibration"]["individual"]
    weights = args.attributed, args.unbound, args.model
    code = [Path(__file__).with_name(name) for name in (
        "engine.py", "continuation_evidence.py", "live_continuation.py",
        "location_evidence.py", "live_episode_selector.py", "bounded_runtime.py",
        "semantic_evidence.py", "explicit_fact_evidence.py", "claim_preservation.py",
        "experienced_activity.py",
    )]
    attributed, unbound, continuation = (Model.load(path) for path in weights)
    source = OUT / "scale/natural.sqlite3"
    matched = "token" if token_arm else False
    receipt = {
        "answering_calls": 0, "histories": 25000, "arm": args.arm,
        "host": {"system": system(), "machine": machine(), "processor": processor()},
        "pins": {str(path): digest(path) for path in (*weights, *code)},
    }
    with TemporaryDirectory(dir=OUT) as tmp:
        database = Path(tmp) / "natural.sqlite3"
        shutil.copyfile(source, database)
        shutil.copyfile(source.with_suffix(".tokens.sqlite3"),
                        database.with_suffix(".tokens.sqlite3"))
        if token_arm:
            with FastStockRuntime(database, token_capacity=capacity) as prepare:
                began = perf_counter()
                prepare.index_token_parts()
                receipt["backfill_ms"] = (perf_counter() - began) * 1000
                capacity.token_parts.counts.clear()
        receipt["index_bytes"] = database.stat().st_size
        receipt["token_sidecar_bytes"] = database.with_suffix(".tokens.sqlite3").stat().st_size
        began = perf_counter()
        with FastStockRuntime(database, token_capacity=capacity) as engine:
            semantic = MappedSemanticFeatures(OUT / "scale/takeover-mapped-semantic",
                                              engine.encoder.encoder)
            receipt["setup_ms"] = (perf_counter() - began) * 1000 + capacity_open_ms

            def request(question):
                return request_with_continuation(
                    engine, question, constructor, cal, capacity, semantic, heads, attributed,
                    unbound, continuation, matched_tokens=token_arm,
                )

            rows = []
            for i, text in enumerate([*variants()[:24], *EPISODE_PROMPTS]):
                question = Message(f"continuation-scale-{i}", "profile-query", "", "user", text)
                started = perf_counter()
                result, stages = request(question)
                selected_ms = (perf_counter() - started) * 1000
                started = perf_counter()
                characters, tokens = engine.stock_request(question, cal, capacity, matched=matched)
                stock_ms = (perf_counter() - started) * 1000
                stock = tokens if token_arm else characters
                if stock != result["stock"]:
                    raise ValueError("Full candidate and paired request returned different stock")
                selected = result["selected"]
                original_sources = source_map(result["frame"])
                cost = (capacity.exact(question, original_sources, selected)
                        if token_arm else result["selected_chars"])
                if cost > (capacity.limit if token_arm else 6000):
                    raise ValueError("Full candidate exceeded exact capacity")
                rows.append({
                    "stock_ms": stock_ms, "selected_ms": selected_ms, "cost": cost,
                    "model_ms": result["model_ms"], "stages": stages,
                    "continuation_additions": result["meta"].get("continuation_additions", 0),
                    "semantic_additions": result["meta"].get("semantic_evidence_additions", 0),
                    "question": vars(question), "original_ids": selected,
                })
                if (i + 1) % 5 == 0:
                    print("continuation profile", i + 1, flush=True)
            started = perf_counter()
            engine.extend([Message("continuation-append", "profile-festival", "2026-08-18", "user",
                                   "The Gable Warehouse festival pickup moved from 8 PM to 9 PM.",
                                   reply_to="profile-other")])
            receipt["append_ms"] = (perf_counter() - started) * 1000
            started = perf_counter()
            probe, _ = request(Message(
                "continuation-probe", "profile-query", "", "user",
                "When was the festival pickup booked and what did it move to?",
            ))
            receipt["probe_ms"] = (perf_counter() - started) * 1000
            receipt["linked_append_visible"] = {"continuation-append", "profile-other"} <= set(
                probe["selected"]
            )
    receipt.update({"cold_ms": rows[0]["selected_ms"], "rows": rows,
                    "warm": metrics([r["selected_ms"] for r in rows[1:]]),
                    "stock": metrics([r["stock_ms"] for r in rows]), "memory": resource()})
    return receipt


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--arm", required=True, choices=("characters", "matched-tokens"))
    parser.add_argument("--attributed", type=Path, required=True)
    parser.add_argument("--unbound", type=Path, required=True)
    parser.add_argument("--model", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error("Choose a fresh profile path")
    result = profile(args)
    write(args.output, result)
    print({k: result[k] for k in ("cold_ms", "warm", "stock", "memory", "linked_append_visible")})


if __name__ == "__main__":
    main()
