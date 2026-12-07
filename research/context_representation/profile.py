"""Measure the adapted model on live CPU indexing, retrieval and updates."""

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
from research.context_selector.selector import Model

from .data import OLD
from .encoder import OUT
from .evaluate import read_models
from .live import Runtime


def workload(size, dense, unique):
    for i, m in enumerate(source_stream(size, dense)):
        if unique:
            m = replace(m, text=f"{m.text} The archival dispatch identifier is ZX-{i:06d}.")
        yield m


def run(size, repeats, unique):
    models = read_models(False)
    models = {"adapted": models["adapted"]}
    constructor = load_constructor()
    legacy = Model.load(OLD / "contribution-rank-active.npz")
    cal = read(Path("outputs/iteration9/selection.json"))["calibration"]["individual"]
    profiles = []
    for dense in (False, True):
        with TemporaryDirectory(dir=OUT) as work:
            engine, load = measured(lambda: Runtime(Path(work) / "live.sqlite3", models))
            old = Message(
                "order-old",
                "museum",
                "2026-12-01",
                "user",
                "The museum banquet citrus pickup at Gable Warehouse was booked for 6 PM.",
            )
            unrelated = Message(
                "fair",
                "fair",
                "2026-12-02",
                "user",
                "The county fair citrus pickup at Gable Warehouse remains at 6 PM.",
            )
            new = Message(
                "order-update",
                "museum",
                "2026-12-03",
                "user",
                "Gable Warehouse moved the museum banquet citrus pickup from 6 PM to 11 AM.",
                reply_to=old.id,
            )
            feed = iter(workload(size - 2, dense, unique))

            def build():
                while batch := list(islice(feed, 1024)):
                    engine.extend(batch)
                engine.extend([old, unrelated])

            _, indexing = measured(build)
            before = Message(
                "query-before", "query", "", "user", "What time is the museum citrus pickup?"
            )
            _, first = measured(
                lambda: engine.compare(
                    before,
                    constructor,
                    legacy,
                    engine.compression(before, cal),
                    include_legacy=False,
                )
            )
            _, update = measured(lambda: engine.extend([new]))
            questions = [
                "When is the museum banquet citrus pickup now?",
                "When should the museum collect its citrus at Gable Warehouse after the change?",
                "Which time was originally booked and what is the updated pickup time?",
                "When does Gable Warehouse release the museum's citrus after rescheduling?",
                "What was the previous time and what is the new time for the museum order?",
                "What pickup time did Gable Warehouse confirm after moving the museum order?",
                "What time is the citrus collection for that museum banquet now?",
            ]
            observed = []
            for i in range(repeats):
                q = replace(before, id=f"q-{i}", text=questions[i % len(questions)])

                def accompanied(query=q):
                    stock, t = measured(lambda: engine.compression(query, cal))
                    result, offers, trace = engine.compare(
                        query, constructor, legacy, stock, include_legacy=False
                    )
                    return stock, t, result, offers, trace

                (prior, base, result, inventory, trace), total = measured(accompanied)
                observed.append(
                    {
                        "stock_ms": base,
                        "total_ms": total,
                        "components": trace,
                        "stock": prior,
                        "selected": result["adapted"]["ids"],
                        "update_in_any_offer": any(new.id in proposal for proposal in inventory),
                    }
                )
            marker = Message("lifecycle", "query", "", "user", "Read-block fixture")
            engine.store._start_answer(marker)
            blocked = False
            try:
                engine.compare(before, constructor, legacy, [], include_legacy=False)
            except MemoryBlocked:
                blocked = True
            finally:
                engine.store._finish_answer(marker.id, None, {})
            record = {
                "profile": "dense" if dense else "mixed",
                "original_count": size + 1,
                "load": load,
                "index": indexing,
                "first": first,
                "append": update,
                "requests": observed,
                "complete_retrieval_ms": metrics([x["total_ms"]["ms"] for x in observed]),
                "compression_ms": metrics([x["stock_ms"]["ms"] for x in observed]),
                "indexed_texts": len(engine.encoder.derived),
                "retained_adapter_bytes": sum(x.nbytes for x in engine.encoder.derived.values()),
                "new_original_delivered": sum(new.id in x["selected"] for x in observed),
                "old_and_new_delivered": sum(
                    {old.id, new.id} <= set(x["selected"]) for x in observed
                ),
                "new_original_in_stock": sum(new.id in x["stock"] for x in observed),
                "rival_delivered": sum(unrelated.id in x["selected"] for x in observed),
                "inference_barrier_held": blocked,
                "cpu_provider": engine.encoder.encoder.providers,
            }
            profiles.append(record)
            print(
                record["profile"],
                record["complete_retrieval_ms"],
                record["new_original_delivered"],
                flush=True,
            )
    write(
        OUT / f"resources-{size}{'-unique' if unique else ''}.json",
        {
            "model_sha256": digest(OUT / "adapted.npz"),
            "peak": resource(),
            "profiles": profiles,
            "answering_model_inference_calls": 0,
        },
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--size", type=int, default=25000)
    parser.add_argument("--repeats", type=int, default=7)
    parser.add_argument("--unique", action="store_true")
    args = parser.parse_args()
    if args.size < 3 or args.repeats < 1:
        raise SystemExit("Resource profile needs at least three originals and one query")
    run(args.size, args.repeats, args.unique)
