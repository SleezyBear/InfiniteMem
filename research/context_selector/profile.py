"""Measure the actual learned companion and standalone CPU runtime."""

from argparse import ArgumentParser
from dataclasses import replace
from itertools import islice
from pathlib import Path
from tempfile import TemporaryDirectory

import psutil

from llm_memory_lab.semantic import MiniLM
from llm_memory_lab.store import MemoryBlocked, Message
from research.context_selection.data import digest, read, write
from research.context_selection.profile import ReusedEmbeddings, measured, metrics, resource
from research.context_selection_phase2.profile import source_stream

from .audit import OUT, load_constructor
from .evaluate import select_model
from .live import SelectorEngine


def run(size, repeats):
    in_scope, models = select_model()
    model = models[in_scope]
    constructor = load_constructor()
    calibration = read(Path("outputs/iteration9/selection.json"))["calibration"]["individual"]
    encoder, load = measured(lambda: ReusedEmbeddings(MiniLM()))
    all_scales = []
    for dense in (False, True):
        encoder.cache.clear()
        with TemporaryDirectory(dir=OUT) as path:
            engine = SelectorEngine(Path(path) / "live.sqlite3", encoder)
            old = Message(
                "museum-first",
                "museum",
                "2026-12-01",
                "user",
                "The museum banquet citrus pickup at Gable Warehouse used to be 6 PM Tuesday.",
            )
            rival = Message(
                "fair-separate",
                "fair",
                "2026-12-02",
                "user",
                "The fair citrus pickup at Gable Warehouse still begins at 6 PM Tuesday.",
            )
            new = Message(
                "museum-latest",
                "museum",
                "2026-12-03",
                "user",
                "Gable Warehouse moved the museum banquet citrus pickup "
                "from 6 PM to 11 AM Tuesday.",
                reply_to=old.id,
            )
            stream = iter(source_stream(size - 2, dense))

            def build():
                while batch := list(islice(stream, 1024)):
                    engine.extend(batch)
                engine.extend([old, rival])

            _, indexing = measured(build)
            question = Message(
                "before-q", "museum", "", "user", "When is the museum banquet citrus pickup now?"
            )
            _, cold = measured(lambda: engine.select(question, constructor, model))
            _, append = measured(lambda: engine.extend([new]))
            asks = [
                "When can we collect the museum banquet's citrus after the change?",
                "What did Gable Warehouse say about the latest museum banquet pickup time?",
                "What was the original museum banquet time and what is the new pickup time?",
                "When is the citrus ready now and who confirmed the museum banquet update?",
                "Which pickup time is now confirmed for the museum's order?",
                "When should the museum banquet team go to Gable Warehouse for its citrus?",
                "What time is the updated citrus collection for that museum banquet?",
            ]
            checks = []
            for i in range(repeats):
                query = replace(question, id=f"q-{i}", text=asks[i % len(asks)])

                def accompanied():
                    stock, baseline = measured(lambda: engine.compression(query, calibration))
                    selection, offers, trace = engine.select(query, constructor, model, stock)
                    return stock, baseline, selection, offers, trace

                (stock, baseline, selection, offers, trace), entire = measured(accompanied)
                (standalone, _, _), standalone_perf = measured(
                    lambda: engine.select(query, constructor, model)
                )
                checks.append(
                    {
                        "whole": entire,
                        "compression": baseline,
                        "standalone": standalone_perf,
                        "live_selector": trace,
                        "sequence": i,
                        "stock": stock,
                        "selected": selection["ids"],
                        "selected_standalone": standalone["ids"],
                        "both_versions_possible": any(
                            {old.id, new.id} <= choice for choice in offers
                        ),
                    }
                )
            barrier = Message("lifecycle", "museum", "", "user", "Isolation check")
            blocked = False
            engine.store._start_answer(barrier)
            try:
                engine.select(question, constructor, model)
            except MemoryBlocked:
                blocked = True
            finally:
                engine.store._finish_answer(barrier.id, None, {})
            all_scales.append(
                {
                    "profile": "dense" if dense else "mixed",
                    "source_count": size + 1,
                    "history_rebuild": indexing,
                    "cold": cold,
                    "one_source_update": append,
                    "warm": checks,
                    "stock_ms": metrics([r["compression"]["ms"] for r in checks]),
                    "companion_ms": metrics([r["whole"]["ms"] for r in checks]),
                    "standalone_ms": metrics([r["standalone"]["ms"] for r in checks]),
                    "newly_available": sum(new.id in r["selected"] for r in checks),
                    "newly_available_standalone": sum(
                        new.id in r["selected_standalone"] for r in checks
                    ),
                    "both_versions": sum({old.id, new.id} <= set(r["selected"]) for r in checks),
                    "blocked_during_answer": blocked,
                    "database_bytes": engine.store.path.stat().st_size,
                }
            )
            print(all_scales[-1]["profile"], all_scales[-1]["companion_ms"], flush=True)
    write(
        OUT / f"resources-{size}.json",
        {
            "selector": in_scope,
            "selector_sha256": digest(OUT / in_scope),
            "encoder_load": load,
            "providers": encoder.encoder.providers,
            "logical_cpus": psutil.cpu_count(),
            "process": resource(),
            "profiles": all_scales,
            "answering_inference_calls": 0,
        },
    )


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--size", type=int, default=25000)
    parser.add_argument("--repeats", type=int, default=7)
    args = parser.parse_args()
    if args.size < 3 or args.repeats < 1:
        raise SystemExit("Use at least three source messages and one repetition")
    run(args.size, args.repeats)
