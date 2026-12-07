"""Isolated full live profile for quantized discovery and original-set selection."""

import argparse
from dataclasses import replace
from itertools import islice
from pathlib import Path
from tempfile import TemporaryDirectory

import psutil

from llm_memory_lab.semantic import MiniLM
from llm_memory_lab.store import MemoryBlocked, Message
from research.context_selection.data import digest, read, write
from research.context_selection.live import dense_filler, filler
from research.context_selection.profile import ReusedEmbeddings, measured, metrics, resource

from .data import OUT
from .live import Engine
from .model import Model


def source_stream(size, dense):
    factory = dense_filler if dense else filler
    for i in range(size):
        yield replace(factory(i % 384), id=f"stress-{i}", conversation_id=f"history-{i // 8}")


def profile(name, size, repeats):
    fitting = read(OUT / "training.json")
    path = OUT / f"{name}.npz"
    if fitting["models"][name]["artifact_sha256"] != digest(path):
        raise ValueError("Model hash differs")
    model, load_heads = measured(lambda: Model.load(path))
    encoder, load_embed = measured(lambda: ReusedEmbeddings(MiniLM()))
    calibration = read(OUT.parent / "iteration9/selection.json")["calibration"]["individual"]
    results = []
    for dense in (False, True):
        encoder.cache.clear()
        with TemporaryDirectory(dir=OUT) as work:
            db, create = measured(lambda: Engine(Path(work) / "profile.sqlite3", encoder))
            feed = iter(source_stream(size - 2, dense))

            def build():
                while batch := list(islice(feed, 1024)):
                    db.extend(batch)

            before = encoder.stats.copy()
            _, index = measured(build)
            indexed = dict(encoder.stats - before)
            old = Message(
                "museum-old",
                "museum",
                "2026-10-01",
                "user",
                "Our refrigerated citrus for the museum banquet is dispatched "
                "through Gable Warehouse at 6 PM on Tuesday.",
            )
            rival = Message(
                "fair-separate",
                "fair",
                "2026-10-02",
                "user",
                "The citrus for the children's fair still leaves Gable Warehouse at 6 PM.",
            )
            db.extend([old, rival])
            q = Message(
                "profile-q",
                "museum",
                "",
                "user",
                "What pickup time is current for the museum banquet citrus?",
            )
            _, first = measured(lambda: db.query(q, model))
            updated = Message(
                "museum-new",
                "museum",
                "2026-10-03",
                "user",
                "They changed the museum banquet citrus pickup from 6 PM to 11 AM "
                "Tuesday. Gable Warehouse confirmed the new time.",
                reply_to=old.id,
            )
            _, update = measured(lambda: db.extend([updated]))
            warm = []
            for _ in range(repeats):
                (arms, _, stages), t = measured(lambda: db.query(q, model))
                warm.append(t | stages | {"selected": arms["guarded"]["ids"]})
            questions = (
                "When is the current pickup for the museum banquet citrus?",
                "What latest time did the warehouse confirm for the museum's banquet citrus?",
                "At what time should the museum banquet collect the citrus now?",
                "Remind me of the latest museum banquet pickup time for the citrus delivery.",
                "What time is the museum citrus leaving after the warehouse change?",
                "When will Gable Warehouse release the museum banquet's citrus now?",
                "What is the confirmed dispatch time for the museum banquet's refrigerated citrus?",
            )
            fresh = []
            for query_index, question in enumerate(questions[:repeats]):
                variant = replace(q, id=f"profile-new-question-{query_index}", text=question)
                (arms, _, stages), t = measured(lambda variant=variant: db.query(variant, model))
                fresh.append(t | stages | {"selected": arms["guarded"]["ids"]})
            combined_questions = (
                "What time was the museum banquet citrus first due "
                "and what is its new pickup time?",
                "Which warehouse confirms the museum banquet citrus pickup "
                "and what is the new time?",
                "When was the museum banquet pickup and what time is it now and who confirmed it?",
            )
            combined = []
            for query_index, question in enumerate(combined_questions):
                variant = replace(q, id=f"profile-multi-facet-{query_index}", text=question)
                (arms, _, stages), t = measured(lambda variant=variant: db.query(variant, model))
                combined.append(t | stages | {"selected": arms["guarded"]["ids"]})
            baseline, baseline_cost = measured(lambda: db.compression(q, calibration))
            (arm, _, grouping), companion = measured(lambda: db.query(q, model, baseline))
            blocked = False
            marker = Message("lifecycle-barrier", "museum", "", "user", "Profile read barrier")
            db.store._start_answer(marker)
            try:
                db.query(q, model)
            except MemoryBlocked:
                blocked = True
            db.store._finish_answer(marker.id, None, {})
            results.append(
                {
                    "profile": "dense" if dense else "mixed",
                    "sources_after_append": size + 1,
                    "startup_database": create,
                    "index": index,
                    "first_query": first,
                    "update": update,
                    "embedding_work": indexed,
                    "warm": warm,
                    "warm_wall_ms": metrics([x["ms"] for x in warm]),
                    "fresh_questions": fresh,
                    "fresh_question_wall_ms": metrics([x["ms"] for x in fresh]),
                    "multi_facet_questions": combined,
                    "multi_facet_wall_ms": metrics([x["ms"] for x in combined]),
                    "stock": baseline,
                    "full_compression_wall": baseline_cost,
                    "guarded_on_stock": companion | grouping | {"selected": arm["guarded"]["ids"]},
                    "fresh_update_delivered": [updated.id in x["selected"] for x in warm],
                    "fresh_question_update_delivered": [updated.id in x["selected"] for x in fresh],
                    "active_answer_read_blocked": blocked,
                    "database_bytes": db.store.path.stat().st_size,
                }
            )
            print(
                results[-1]["profile"],
                results[-1]["warm_wall_ms"],
                results[-1]["fresh_update_delivered"],
                flush=True,
            )
    write(
        OUT / f"{name}-profile-{size}.json",
        {
            "weights_sha256": digest(path),
            "load_heads": load_heads,
            "load_embed": load_embed,
            "hardware": {
                "logical_cpus": psutil.cpu_count(),
                "physical_ram": psutil.virtual_memory().total,
            },
            "peak": resource(),
            "profiles": results,
            "cpu_providers": encoder.encoder.providers,
            "answering_calls": 0,
        },
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--model", choices=("full", "curve-60", "curve-180", "full-no-foreign"), default="full"
    )
    parser.add_argument("--size", type=int, default=25000)
    parser.add_argument("--repeats", type=int, default=7)
    args = parser.parse_args()
    if args.size < 3 or args.repeats < 1:
        raise SystemExit("Use at least three source messages and one repetition")
    profile(args.model, args.size, args.repeats)
