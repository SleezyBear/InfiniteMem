"""Clean CPU process profile for the frozen direct evidence-set prototype."""

import argparse
from itertools import islice
from pathlib import Path
from tempfile import TemporaryDirectory

from llm_memory_lab.store import MemoryBlocked, Message
from research.context_interaction.profile import authors
from research.context_selection.data import digest, read, write
from research.context_selection.profile import measured, metrics, resource
from research.context_selector.audit import load_constructor

from .data import OUT
from .evaluate import CALIBRATION, load_models
from .live import Runtime

QUERIES = (
    "What time is the museum banquet citrus pickup now?",
    "When did Gable confirm the museum citrus pickup after the reschedule?",
    "What was the original time and what is the new time for museum citrus?",
    "Remind me of the confirmed museum pickup time at Gable Warehouse.",
    "When is our citrus delivery ready now for the museum?",
    "What pickup time is current for the museum's citrus order?",
    "At what time do we collect the museum banquet citrus following the change?",
)


def scenario(size, repeats, dense, unique, models, constructor, calibration):
    with TemporaryDirectory(dir=OUT) as working:
        runtime, init = measured(lambda: Runtime(Path(working) / "engine.sqlite3"))
        with runtime as engine:
            original = Message(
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
            correction = Message(
                "corrected",
                "orders",
                "2026-01-03",
                "user",
                "The Gable Warehouse museum citrus pickup moved to 11 AM Tuesday from 6 PM.",
                reply_to=original.id,
            )
            stream = iter(authors(size - 2, dense, unique))

            def ingest():
                while group := list(islice(stream, 1024)):
                    engine.extend(group)
                engine.extend([original, rival])

            _, index = measured(ingest)
            _, append = measured(lambda: engine.extend([correction]))
            queries = []
            for i in range(repeats):
                q = Message(f"profile-q-{i}", "query", "", "user", QUERIES[i % len(QUERIES)])

                def run():
                    stock, base = measured(lambda: engine.compression(q, calibration))
                    variants, candidates, stages = engine.select_direct(
                        q, constructor, stock, models
                    )
                    return stock, base, variants["joint"], candidates, stages

                (old, base, new, pool, stages), cost = measured(run)
                queries.append(
                    {
                        "compression": base,
                        "total": cost,
                        "direct": new,
                        "stages": stages,
                        "stock_ids": old,
                        "candidate_count": len(pool),
                        "correction_available": correction.id in pool,
                        "correction_delivered": correction.id in new["ids"],
                        "both_delivered": {original.id, correction.id} <= set(new["ids"]),
                    }
                )
            engine.store._start_answer(q)
            blocked = False
            try:
                engine.select_direct(q, constructor, [], models)
            except MemoryBlocked:
                blocked = True
            finally:
                engine.store._finish_answer(q.id, None, {})
            return {
                "profile": "dense" if dense else "mixed",
                "initialization": init,
                "index": index,
                "append": append,
                "originals": size + 1,
                "queries": queries,
                "total_ms": metrics([r["total"]["ms"] for r in queries]),
                "compression_ms": metrics([r["compression"]["ms"] for r in queries]),
                "model_decision_ms": metrics([r["direct"]["decision_ms"] for r in queries]),
                "peak": resource(),
                "answer_barrier": blocked,
                "providers": engine.encoder.encoder.providers,
            }


def main(size, repeats, unique):
    models = load_models(False)
    constructor = load_constructor()
    calibration = read(CALIBRATION)["calibration"]["individual"]
    profiles = []
    for dense in (False, True):
        item = scenario(size, repeats, dense, unique, models, constructor, calibration)
        profiles.append(item)
        print(item["profile"], item["total_ms"], item["peak"], flush=True)
    write(
        OUT / f"resources-{size}{'-unique' if unique else ''}.json",
        {
            "model": digest(OUT / "joint.npz"),
            "profiles": profiles,
            "unique": unique,
            "answering_calls": 0,
        },
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--size", type=int, default=25000)
    parser.add_argument("--repeats", type=int, default=7)
    parser.add_argument("--unique", action="store_true")
    args = parser.parse_args()
    if args.size < 3 or args.repeats < 1:
        parser.error("Need at least three originals and one query")
    main(args.size, args.repeats, args.unique)
