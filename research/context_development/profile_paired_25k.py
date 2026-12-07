"""Larger paired end-to-end profile of Compression and the unified selector."""

import argparse
import json
import shutil
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter

import numpy as np

from llm_memory_lab.store import Message
from research.context_development.data import OUT
from research.context_development.evaluate import CALIBRATION, load_constructor
from research.context_development.scale import QUERIES
from research.context_development.semantic_features import SemanticFeatures
from research.context_development.unified import Heads, apply_case, prepare
from research.context_repair.runtime import source_map
from research.context_repair.tools.compact_tokenizer import CompactCapacity
from research.context_selection.data import read, write
from research.context_selection.engine import CAP
from research.context_selection.profile import metrics, resource

SCALE = OUT / "scale"


def variants():
    base = list(QUERIES)
    extra = [
        "What time is the museum banquet citrus pickup at Gable Warehouse?",
        "When does the festival citrus pickup happen at Gable Warehouse?",
        "Did the museum banquet pickup move from 6 PM to 11 AM?",
        "Who moved the museum banquet pickup time?",
        "Where is the museum citrus pickup booked?",
        "What changed about the museum banquet pickup?",
        "What was the original festival citrus pickup time?",
        "What is the current festival pickup time?",
        "Contrast the museum and festival citrus pickup times.",
        "When was the museum banquet originally booked?",
        "What time did Gable move the museum pickup to?",
        "Which pickup happens at 8 PM Tuesday?",
        "Which pickup was changed from 6 PM?",
        "What is the updated time for the museum banquet?",
        "What was the earlier festival pickup time?",
        "Did the correction change the festival pickup?",
        "Where did the museum banquet move?",
        "When is the museum banquet now?",
        "What time is the festival order due?",
        "What happened to the museum citrus order?",
        "Summarize the two citrus pickup times.",
        "Which event is at Gable Warehouse on Tuesday?",
        "What time was the museum banquet before the move?",
        "What time is the museum banquet after the move?",
        "Is the festival pickup earlier or later than the museum pickup?",
        "What did the correction say about the museum pickup?",
        "When is the new museum pickup?",
        "What was the old museum pickup?",
        "Which citrus pickup is at 11 AM?",
        "Which citrus pickup is at 8 PM?",
    ]
    return base + extra


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--queries", type=int, default=30)
    parser.add_argument("--result", default="natural-25000-unified-paired.json")
    parser.add_argument("--single-arm", action="store_true")
    parser.add_argument("--arm", choices=("characters", "token"), default="characters")
    args = parser.parse_args()
    queries = variants()[: args.queries]
    matched = False if args.arm == "characters" else "token"
    constructor = load_constructor()
    cal = read(CALIBRATION)["calibration"]["individual"]
    capacity = CompactCapacity()
    semantic = SemanticFeatures(SCALE / "natural-25000-semantic-texts.npz")
    heads = Heads.load()
    with TemporaryDirectory(dir=OUT) as root:
        root = Path(root)
        source = SCALE / "natural.sqlite3"
        target = root / "natural.sqlite3"
        shutil.copyfile(source, target)
        shutil.copyfile(
            source.with_suffix(".tokens.sqlite3"),
            target.with_suffix(".tokens.sqlite3"),
        )
        from research.context_development.engine import Runtime

        runtime = Runtime(target, packet_cache_bytes=32 * 1024**2)
        with runtime as engine:
            samples = []
            for index, text in enumerate(queries):
                question = Message(f"paired-{index}", "paired-request", "", "user", text)
                captured = {}

                def stock(frame, bank, base, full, captured=captured):
                    captured["base"] = list(base)
                    captured["stock_chars"] = frame.price(
                        {frame.ids[m] for m in base if m in frame.ids}
                    )
                    captured["routed"] = len(frame.history)
                    return {}, {}

                began = perf_counter()
                engine.request(
                    question,
                    constructor,
                    cal,
                    capacity,
                    stock,
                    matched=matched,
                )
                stock_ms = (perf_counter() - began) * 1000
                captured_u = {}

                def unified(frame, bank, base, full, captured=captured_u):
                    started = perf_counter()
                    if args.arm == "token":
                        meter = capacity.meter(frame.question, source_map(frame))
                        limit = capacity.limit

                        def count(group):
                            return meter.count(frame.history[i].id for i in group)

                        unit_count = count
                    else:
                        limit = CAP
                        unit_count = frame.price
                    prepared = prepare(
                        frame,
                        bank,
                        base,
                        unit_count,
                        limit,
                        semantic,
                        heads,
                        candidate_limit=128,
                    )
                    if prepared.options:
                        priority = (
                            0.4 * prepared.witness
                            + 0.2 * prepared.complete
                            + 0.4 * prepared.sem
                        )
                        accept = np.maximum(prepared.witness, prepared.sem)
                        chosen, meta = apply_case(
                            prepared,
                            heads,
                            semantic,
                            unit_count,
                            limit,
                            mode="witness",
                            max_edits=8,
                            gate_threshold=0.75 if args.arm == "characters" else 1.10,
                            protect_threshold=0.50,
                            verify=True,
                            safe_gate=0.0,
                            priority_scores=priority,
                            accept_scores=accept,
                            old_protect=False,
                        )
                    else:
                        chosen, meta = prepared.stock, {}
                    captured["model_ms"] = (perf_counter() - started) * 1000
                    captured["selected"] = (
                        [frame.history[i].id for i in sorted(chosen)]
                        if chosen
                        else []
                    )
                    captured["selected_chars"] = frame.price(set(chosen))
                    captured["meta"] = meta
                    return {}, {}

                began = perf_counter()
                engine.request(
                    question,
                    constructor,
                    cal,
                    capacity,
                    unified,
                    matched=matched,
                )
                unified_ms = (perf_counter() - began) * 1000
                samples.append(
                    {
                        "query": text,
                        "stock_ms": stock_ms,
                        "unified_ms": unified_ms,
                        "model_ms": captured_u["model_ms"],
                        "routed": captured["routed"],
                        "stock_chars": captured["stock_chars"],
                        "selected_chars": captured_u["selected_chars"],
                        "changed": captured_u["selected"] != captured["base"],
                        "meta": captured_u["meta"],
                    }
                )
                if (index + 1) % 5 == 0:
                    print("paired", index + 1, flush=True)
            began = perf_counter()
            engine.extend(
                [
                    Message(
                        "paired-update",
                        "paired-update",
                        "2026-12-07",
                        "user",
                        "Gable moved the festival citrus pickup from 8 PM to 9 PM Tuesday.",
                    )
                ]
            )
            update_ms = (perf_counter() - began) * 1000
            begin = perf_counter()
            engine.request(
                Message(
                    "paired-probe",
                    "paired-request",
                    "",
                    "user",
                    "What is the festival citrus pickup time?",
                ),
                constructor,
                cal,
                capacity,
                lambda frame, bank, base, full: ({}, {}),
            )
            probe_ms = (perf_counter() - begin) * 1000
        payload = {
            "queries": len(samples),
            "single_arm": args.single_arm,
            "samples": samples,
            "stock": metrics([s["stock_ms"] for s in samples]),
            "unified": metrics([s["unified_ms"] for s in samples]),
            "delta": metrics([s["unified_ms"] - s["stock_ms"] for s in samples]),
            "ratio": metrics([s["unified_ms"] / max(1e-9, s["stock_ms"]) for s in samples]),
            "selector": metrics([s["model_ms"] for s in samples]),
            "update_ms": update_ms,
            "probe_ms": probe_ms,
            "process_resource": resource(),
            "answering_calls": 0,
        }
        write(OUT / args.result, payload)
        print(
            json.dumps(
                {
                    "stock": payload["stock"],
                    "unified": payload["unified"],
                    "delta": payload["delta"],
                    "selector": payload["selector"],
                    "resource": payload["process_resource"],
                },
                indent=1,
            ),
            flush=True,
        )


if __name__ == "__main__":
    main()
