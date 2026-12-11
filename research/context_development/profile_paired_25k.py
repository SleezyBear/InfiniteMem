"""Larger paired end-to-end profile of Compression and the unified selector."""

import argparse
import json
import shutil
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter

from llm_memory_lab.store import Message
from research.context_development.data import OUT
from research.context_development.evaluate import CALIBRATION, load_constructor
from research.context_development.live_selector import select_originals
from research.context_development.scale import QUERIES, SIZE
from research.context_development.selector import Model
from research.context_development.semantic_features import (
    LiveSemanticFeatures,
    MappedSemanticFeatures,
    SemanticFeatures,
)
from research.context_development.unified import Heads
from research.context_repair.runtime import source_map
from research.context_repair.tools.compact_tokenizer import CompactCapacity
from research.context_repair.tools.token_cache import CachedCapacity
from research.context_selection.data import digest, read, write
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
    parser.add_argument("--index-token-parts", action="store_true")
    parser.add_argument("--packet-cache-mib", type=int, default=32)
    parser.add_argument("--unified-first", action="store_true")
    parser.add_argument("--cached-tokenizer", action="store_true")
    parser.add_argument("--shared-semantic-encoder", action="store_true")
    parser.add_argument("--mapped-semantic", type=Path)
    parser.add_argument("--rebuild-index", action="store_true")
    parser.add_argument("--attributed-model", type=Path)
    parser.add_argument("--unbound-model", type=Path)
    parser.add_argument("--first-person-attribution", action="store_true")
    args = parser.parse_args()
    if args.queries <= 0 or args.packet_cache_mib < 0:
        parser.error("Queries must be positive and cache size cannot be negative")
    if (OUT / args.result).exists():
        parser.error("Choose a new result path to preserve the existing profile")
    if bool(args.attributed_model) != bool(args.unbound_model):
        parser.error("Both attribution and fallback models are required for the repacking arm")
    queries = variants()[: args.queries]
    matched = False if args.arm == "characters" else "token"
    constructor = load_constructor()
    cal = read(CALIBRATION)["calibration"]["individual"]
    began = perf_counter()
    capacity = None
    if args.arm == "token" or args.index_token_parts:
        capacity = CachedCapacity() if args.cached_tokenizer else CompactCapacity()
    capacity_open_ms = (perf_counter() - began) * 1000
    semantic_path = SCALE / "natural-25000-semantic-texts.npz"
    shared = args.shared_semantic_encoder or args.mapped_semantic is not None
    semantic = None if shared else SemanticFeatures(semantic_path)
    heads = Heads.load()
    attributed = Model.load(args.attributed_model) if args.attributed_model is not None else None
    unbound = Model.load(args.unbound_model) if args.unbound_model is not None else None
    with TemporaryDirectory(dir=OUT) as root:
        root = Path(root)
        source = SCALE / "natural.sqlite3"
        target = root / "natural.sqlite3"
        if not args.rebuild_index:
            shutil.copyfile(source, target)
            shutil.copyfile(
                source.with_suffix(".tokens.sqlite3"),
                target.with_suffix(".tokens.sqlite3"),
            )
        from research.context_development.engine import Runtime

        def open_runtime():
            return Runtime(
                target,
                packet_cache_bytes=args.packet_cache_mib * 1024**2,
                token_capacity=capacity if args.index_token_parts else None,
            )

        token_index = None
        original_index = None
        if args.rebuild_index:
            originals_path = SCALE / "natural-originals.json"
            originals = [Message(**row) for row in read(originals_path)]
            roster = read(SCALE / "natural-25000.json")
            if (
                len({m.text for m in originals}) != SIZE
                or [m.id for m in originals] != roster["source_ids"]
            ):
                raise ValueError("Originals differ from the registered natural profile")
            with open_runtime() as indexer:
                began = perf_counter()
                for offset in range(0, len(originals), 512):
                    indexer.extend(originals[offset:offset + 512])
                    if offset % 4096 == 0:
                        print("indexed", min(offset + 512, len(originals)), flush=True)
                original_index = {
                    "elapsed_ms": (perf_counter() - began) * 1000,
                    "originals_sha256": digest(originals_path),
                    "indexed_originals": len(originals),
                    "indexed_token_fragments": args.index_token_parts,
                    "source_index_bytes": target.stat().st_size,
                    "token_sidecar_bytes": indexer.tokens_path.stat().st_size,
                    "process_resource": resource(),
                }
            del originals
        elif args.index_token_parts:
            with open_runtime() as indexer:
                size_before = indexer.tokens_path.stat().st_size
                began = perf_counter()
                indexer.index_token_parts()
                token_index = {
                    "backfill_ms": (perf_counter() - began) * 1000,
                    "sidecar_growth_bytes": indexer.tokens_path.stat().st_size - size_before,
                }
        if args.arm == "token":
            # Start the measured request with a fresh process-local fragment cache.
            capacity.token_parts.counts.clear()
        began = perf_counter()
        runtime = open_runtime()
        runtime_open_ms = (perf_counter() - began) * 1000
        with runtime as engine:
            if args.mapped_semantic is not None:
                semantic = MappedSemanticFeatures(args.mapped_semantic, engine.encoder.encoder)
            elif semantic is None:
                semantic = LiveSemanticFeatures(semantic_path, engine.encoder.encoder)
            samples = []
            for index, text in enumerate(queries):
                question = Message(f"paired-{index}", "paired-request", "", "user", text)
                captured = {}
                captured_u = {}

                def unified(frame, bank, base, full, captured=captured_u):
                    captured.update(select_originals(
                        engine, frame, bank, full if matched == "token" else base, capacity,
                        semantic, heads, matched_tokens=matched == "token", attributed=attributed,
                        unbound=unbound, first_person=args.first_person_attribution,
                    ))
                    return {}, {}

                def run_stock():
                    base, full = engine.stock_request(question, cal, capacity, matched=matched)
                    captured["stock"] = full if matched == "token" else base

                def run_unified():
                    _, captured_u["stages"] = engine.request(
                        question, constructor, cal, capacity, unified, matched=matched,
                        bind_sessions=attributed is not None,
                    )

                calls = {}
                stock = ("stock", run_stock)
                selected = ("unified", run_unified)
                ordered = (selected, stock) if args.unified_first else (stock, selected)
                for name, policy in ordered:
                    began = perf_counter()
                    policy()
                    calls[name] = (perf_counter() - began) * 1000
                if captured_u["stock"] != captured["stock"]:
                    raise ValueError("The stock-only and paired selector requests differ")
                frame = captured_u.pop("frame")
                token_counts = {}
                if matched == "token":
                    sources = source_map(frame)
                    for name, ids in (
                        ("stock", captured["stock"]), ("unified", captured_u["selected"])
                    ):
                        actual = capacity.exact(frame.question, sources, ids)
                        if actual > capacity.limit:
                            raise ValueError(f"{name} request exceeded the exact token allowance")
                        token_counts[f"{name}_tokens"] = actual
                samples.append(
                    {
                        "query": text,
                        "stock_ms": calls["stock"],
                        "unified_ms": calls["unified"],
                        "model_ms": captured_u["model_ms"],
                        "routed": len(frame.history),
                        "stock_chars": captured_u["stock_chars"],
                        "selected_chars": captured_u["selected_chars"],
                        "changed": captured_u["selected"] != captured["stock"],
                        "meta": captured_u["meta"],
                        "stages": captured_u["stages"],
                        **token_counts,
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
            probe = {}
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
                lambda frame, bank, base, full: unified(frame, bank, base, full, captured=probe),
                matched=matched,
                bind_sessions=attributed is not None,
            )
            probe_ms = (perf_counter() - begin) * 1000
            update_visibility = {
                "routed": "paired-update" in probe["frame"].ids,
                "stock": "paired-update" in probe["stock"],
                "selected": "paired-update" in probe["selected"],
            }
        payload = {
            "queries": len(samples),
            "single_arm": True,
            "arm": args.arm,
            "token_index": token_index,
            "original_index": original_index,
            "runtime_open_ms": runtime_open_ms,
            "capacity_open_ms": capacity_open_ms,
            "cached_tokenizer": args.cached_tokenizer,
            "shared_semantic_encoder": shared,
            "mapped_semantic": str(args.mapped_semantic) if args.mapped_semantic else None,
            "attribution_models": {
                str(path): digest(path) for path in (args.attributed_model, args.unbound_model)
                if path is not None
            },
            "first_person_attribution": args.first_person_attribution,
            "samples": samples,
            "stock": metrics([s["stock_ms"] for s in samples]),
            "unified": metrics([s["unified_ms"] for s in samples]),
            "first_policy": "unified" if args.unified_first else "stock",
            "cold_first_request_ms": samples[0]["unified_ms" if args.unified_first else "stock_ms"],
            "packet_cache_mib": args.packet_cache_mib,
            "warm_stock": metrics([s["stock_ms"] for s in samples[1:] or samples]),
            "warm_unified": metrics([s["unified_ms"] for s in samples[1:] or samples]),
            "delta": metrics([s["unified_ms"] - s["stock_ms"] for s in samples]),
            "ratio": metrics([s["unified_ms"] / max(1e-9, s["stock_ms"]) for s in samples]),
            "selector": metrics([s["model_ms"] for s in samples]),
            "update_ms": update_ms,
            "probe_ms": probe_ms,
            "update_visibility": update_visibility,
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
