"""Measure a single learned interaction mode on live CPU and disk."""

import argparse
from dataclasses import replace
from itertools import islice
from pathlib import Path
from tempfile import TemporaryDirectory

from llm_memory_lab.store import MemoryBlocked, Message
from research.context_selection.data import digest, read, write
from research.context_selection.profile import measured, metrics, resource
from research.context_selection_phase2.profile import source_stream
from research.context_selector.audit import load_constructor
from research.context_selector.selector import Model as Legacy

from .audit import OUT, PREVIOUS_SELECTOR
from .evaluate import load_models
from .live import Runtime


def authors(size, dense, unique):
    for i, m in enumerate(source_stream(size, dense)):
        if unique:
            m = replace(m, text=f"{m.text} Original manifest number SJ-{i:08d}.")
        yield m


def main(size, repeats, unique, transient=False):
    if transient:
        from .diagnostics.query_cache import QueryRuntime

        engine_type = QueryRuntime
    else:
        engine_type = Runtime
    models = load_models(False)
    models = {"token-relative": models["token-relative"]}
    constructor = load_constructor()
    legacy = Legacy.load(PREVIOUS_SELECTOR)
    cal = read(Path("outputs/iteration9/selection.json"))["calibration"]["individual"]
    out = []
    for dense in (False, True):
        with TemporaryDirectory(dir=OUT) as working:
            runtime, load = measured(lambda: engine_type(Path(working) / "engine.sqlite3"))
            with runtime as engine:
                old = Message(
                    "first",
                    "orders",
                    "2026-01-01",
                    "user",
                    "Our museum banquet citrus pickup at Gable Warehouse was 6 PM Tuesday.",
                )
                rival = Message(
                    "fair",
                    "fair",
                    "2026-01-02",
                    "user",
                    "I booked the county fair citrus at Gable Warehouse for 6 PM Tuesday.",
                )
                corrected = Message(
                    "corrected",
                    "orders",
                    "2026-01-03",
                    "user",
                    "The Gable Warehouse museum citrus pickup moved to 11 AM Tuesday from 6 PM.",
                    reply_to=old.id,
                )
                source = iter(authors(size - 2, dense, unique))

                def build():
                    while section := list(islice(source, 1024)):
                        engine.extend(section)
                    engine.extend([old, rival])

                _, indexing = measured(build)
                _, append = measured(lambda: engine.extend([corrected]))
                queries = (
                    "What time is the museum banquet citrus pickup now?",
                    "When did Gable confirm the museum citrus pickup after the reschedule?",
                    "What was the original time and what is the new time for museum citrus?",
                    "Remind me of the confirmed museum pickup time at Gable Warehouse.",
                    "When is our citrus delivery ready now for the museum?",
                    "What pickup time is current for the museum's citrus order?",
                    "At what time do we collect the museum banquet citrus following the change?",
                )
                trace = []
                for i in range(repeats):
                    q = Message(f"profile-q-{i}", "query", "", "user", queries[i % len(queries)])

                    def retrieve(query=q):
                        stock, base = measured(lambda: engine.compression(query, cal))
                        result, proposals, stages = engine.select_interactions(
                            query, constructor, legacy, stock, models
                        )
                        return stock, base, result, proposals, stages

                    (stock, base, result, proposals, stages), duration = measured(retrieve)
                    trace.append(
                        {
                            "stock_ms": base,
                            "total_ms": duration,
                            "stages": stages,
                            "stock": stock,
                            "selected": result["token-relative"]["ids"],
                            "free": result["token-free"]["ids"],
                            "update_in_offer": any(corrected.id in p for p in proposals),
                        }
                    )
                stop = Message("barrier", "query", "", "user", "Read barrier test")
                engine.store._start_answer(stop)
                blocked = False
                try:
                    engine.select_interactions(q, constructor, legacy, [], models)
                except MemoryBlocked:
                    blocked = True
                finally:
                    engine.store._finish_answer(stop.id, None, {})
                entry = {
                    "profile": "dense" if dense else "mixed",
                    "messages_after_append": size + 1,
                    "index": indexing,
                    "append": append,
                    "model_load": load,
                    "requests": trace,
                    "median_p95_max": metrics([x["total_ms"]["ms"] for x in trace]),
                    "stock_median_p95_max": metrics([x["stock_ms"]["ms"] for x in trace]),
                    "token_index_bytes": engine.tokens_path.stat().st_size,
                    "token_index_rows": engine.db.execute(
                        "SELECT count(*) FROM token_packets"
                    ).fetchone()[0],
                    "updated_original_delivered": sum(corrected.id in x["selected"] for x in trace),
                    "both_versions": sum(
                        {old.id, corrected.id} <= set(x["selected"]) for x in trace
                    ),
                    "updated_stock": sum(corrected.id in x["stock"] for x in trace),
                    "updated_free": sum(corrected.id in x["free"] for x in trace),
                    "inference_barrier_ok": blocked,
                    "cpu_provider": engine.encoder.encoder.providers,
                }
                out.append(entry)
                print(
                    entry["profile"],
                    entry["median_p95_max"],
                    entry["updated_original_delivered"],
                    flush=True,
                )
        end = resource()
    write(
        OUT
        / f"resources-{size}{'-unique' if unique else ''}{'-transient' if transient else ''}.json",
        {
            "model": digest(OUT / "token-relative.npz"),
            "profiles": out,
            "peak": end,
            "transient_query_packets": transient,
            "answering_model_calls": 0,
        },
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--size", type=int, default=25000)
    parser.add_argument("--repeats", type=int, default=7)
    parser.add_argument("--unique", action="store_true")
    parser.add_argument("--transient-queries", action="store_true")
    a = parser.parse_args()
    if a.size < 3 or a.repeats < 1:
        raise SystemExit("Use at least three originals and one request")
    main(a.size, a.repeats, a.unique, a.transient_queries)
