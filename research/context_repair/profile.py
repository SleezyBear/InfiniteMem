"""Profile the add-only headroom path with both local tokenizers and no evaluator labels."""

import argparse
from itertools import islice
from pathlib import Path
from tempfile import TemporaryDirectory

from llm_memory_lab.store import MemoryBlocked, Message
from research.context_evidence_set.evaluate import CALIBRATION, load_models
from research.context_evidence_set.profile import QUERIES
from research.context_interaction.profile import authors
from research.context_selection.data import digest, read, write
from research.context_selection.profile import measured, metrics, resource
from research.context_selector.audit import load_constructor

from .data import OUT
from .evaluate import compare
from .runtime import Capacity, Runtime


def measure_history(size, repeats, dense, unique, constructor, calibration, capacity, model):
    with TemporaryDirectory(dir=OUT) as working:
        runtime, startup = measured(lambda: Runtime(Path(working) / "engine.sqlite3"))
        with runtime as engine:
            earlier = Message(
                "old",
                "museum",
                "2026-01-01",
                "user",
                "Our museum banquet citrus pickup at Gable Warehouse was 6 PM Tuesday.",
            )
            rival = Message(
                "rival",
                "fair",
                "2026-01-02",
                "user",
                "I booked the county fair citrus at Gable Warehouse for 6 PM Tuesday.",
            )
            correction = Message(
                "update",
                "museum",
                "2026-01-03",
                "user",
                "The Gable Warehouse museum citrus pickup moved to 11 AM Tuesday from 6 PM.",
                reply_to=earlier.id,
            )
            stream = iter(authors(size - 2, dense, unique))

            def ingest():
                while batch := list(islice(stream, 1024)):
                    engine.extend(batch)
                engine.extend([earlier, rival])

            _, index = measured(ingest)
            _, append = measured(lambda: engine.extend([correction]))
            requests = []
            for i in range(repeats):
                q = Message(f"profile-repair-{i}", "query", "", "user", QUERIES[i % len(QUERIES)])

                def select(frame, bank, base, full):
                    return compare(
                        frame, bank, base, full, constructor, model, capacity, variants=False
                    )

                def run(q=q):
                    return engine.request(
                        q, constructor, calibration, capacity, select, matched=False
                    )

                ((checks, proposed, token_ids, meta), timings), duration = measured(run)
                result = checks["headroom"][-1]["contribution"]
                stock = meta["character_stock"]
                requests.append(
                    {
                        "wall": duration,
                        "stages": timings | proposed.trace,
                        "repair_ms": result["repair_ms"],
                        "base": stock,
                        "final": result["ids"],
                        "tokens_before": meta["stock_token_counts"]["characters"],
                        "tokens_after": token_ids(result["ids"]),
                        "candidates": proposed.evidence.length,
                        "available": correction.id in proposed.evidence.frame.ids,
                        "delivered": correction.id in result["ids"],
                        "preserved_stock": set(stock) <= set(result["ids"]),
                        "rival_introduced": rival.id in result["ids"] and rival.id not in stock,
                    }
                )
            barred = False
            engine.store._start_answer(q)
            try:
                engine.request(q, constructor, calibration, capacity, select, matched=False)
            except MemoryBlocked:
                barred = True
            finally:
                engine.store._finish_answer(q.id, None, {})
            return {
                "history": "dense" if dense else "mixed",
                "sources_after_append": size + 1,
                "peak": resource(),
                "initialize": startup,
                "index": index,
                "append": append,
                "wall_ms": metrics([r["wall"]["ms"] for r in requests]),
                "compression_ms": metrics([r["stages"]["stocks_ms"] for r in requests]),
                "repair_ms": metrics([r["repair_ms"] for r in requests]),
                "requester": requests,
                "barrier_passed": barred,
                "provider": engine.encoder.encoder.providers,
            }


def main(size, repeats, unique, loader):
    if loader == "cached":
        from .tools.token_cache import CachedCapacity

        capacity, init = measured(CachedCapacity)
    elif loader == "compact":
        from .tools.compact_tokenizer import CompactCapacity

        capacity, init = measured(CompactCapacity)
    else:
        capacity, init = measured(Capacity)
    model = load_models(False)["joint"]
    constructor = load_constructor()
    calibration = read(CALIBRATION)["calibration"]["individual"]
    profiles = []
    for dense in (False, True):
        profile = measure_history(
            size, repeats, dense, unique, constructor, calibration, capacity, model
        )
        profiles.append(profile)
        print(profile["history"], profile["wall_ms"], profile["peak"], flush=True)
    write(
        OUT / f"resource-{size}{'-unique' if unique else ''}{'-' + loader if loader else ''}.json",
        {
            "tokenizer": init,
            "profiles": profiles,
            "freeze": digest(OUT / "freeze.json"),
            "tokenizer_loader": loader or "original",
            "answering_calls": 0,
        },
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--size", type=int, default=25000)
    parser.add_argument("--repeats", type=int, default=7)
    parser.add_argument("--unique", action="store_true")
    cache = parser.add_mutually_exclusive_group()
    cache.add_argument("--cached-tokenizer", action="store_true")
    cache.add_argument("--compact-tokenizer", action="store_true")
    args = parser.parse_args()
    if args.size < 3 or args.repeats < 1:
        parser.error("Use at least three originals and one query")
    loader = "cached" if args.cached_tokenizer else "compact" if args.compact_tokenizer else ""
    main(args.size, args.repeats, args.unique, loader)
