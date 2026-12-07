"""Live cold/index/update/query profile in a clean CPU process."""

import argparse
from collections import Counter, OrderedDict
from dataclasses import replace
from math import ceil
from pathlib import Path
from statistics import median
from tempfile import TemporaryDirectory
from time import perf_counter, process_time

import psutil

from llm_memory_lab.semantic import MiniLM
from llm_memory_lab.store import MemoryBlocked, Message

from .data import OUT, digest, read, write
from .engine import Model
from .live import Engine, dense_filler, filler, safe_name


class ReusedEmbeddings:
    """Bound resident exact-text reuse, independent of candidate visibility."""

    def __init__(self, encoder):
        self.encoder = encoder
        self.dimensions = encoder.dimensions
        self.signature = encoder.signature + ":exact-text-cache"
        self.cache = OrderedDict()
        self.stats = Counter()

    def encode(self, texts):
        needed = list(dict.fromkeys(t for t in texts if t not in self.cache))
        self.stats.update({"requests": len(texts), "encoded": len(needed)})
        if needed:
            encoded = self.encoder.encode(needed)
            self.cache.update(zip(needed, encoded, strict=True))
        output = [self.cache[t] for t in texts]
        for text in texts:
            self.cache.move_to_end(text)
        while len(self.cache) > 1024:
            self.cache.popitem(last=False)
        return output

    def cosine(self, query, vectors):
        return self.encoder.cosine(query, vectors)


def resource():
    mem = psutil.Process().memory_info()
    return {
        "working_set_bytes": mem.rss,
        "peak_working_set_bytes": mem.peak_wset,
        "private_commit_bytes": mem.private,
        "page_faults": mem.num_page_faults,
    }


def measured(call):
    before = perf_counter()
    cpu = process_time()
    result = call()
    seconds = perf_counter() - before
    stats = {"ms": seconds * 1000, "cpu_ms": (process_time() - cpu) * 1000} | resource()
    if stats["peak_working_set_bytes"] > 500_000_000:
        raise RuntimeError("Observed 500 MB memory ceiling exceeded")
    return result, stats


def metrics(values):
    ordered = sorted(values)
    return {
        "median": median(ordered),
        "p95": ordered[ceil(0.95 * len(ordered)) - 1],
        "max": ordered[-1],
    }


def source_stream(size, dense):
    factory = dense_filler if dense else filler
    for i in range(size):
        # 384 distinct scenario texts, repeated as separate events. No source
        # is collapsed. This stresses search breadth and database size.
        original = factory(i % 384)
        yield replace(original, id=f"scale-{i}", conversation_id=f"scale-history-{i // 8}")


def run(args):
    name = safe_name(args.model)
    proof = read(OUT / f"{name}-training.json")
    calibration = read(OUT.parent / "iteration9/selection.json")["calibration"]["individual"]
    model, model_load = measured(lambda: Model.read(OUT / f"{name}.npz"))
    if proof["model_sha256"] != digest(OUT / f"{name}.npz"):
        raise ValueError("Model artifact does not match receipt")
    encoder, encoder_load = measured(lambda: ReusedEmbeddings(MiniLM()))
    profile = []
    for dense in (False, True):
        with TemporaryDirectory(dir=OUT) as work:
            path = Path(work) / "store.sqlite3"
            engine, init = measured(lambda: Engine(path, encoder))
            stream = iter(source_stream(args.size - 2, dense))

            def build():
                from itertools import islice

                while batch := list(islice(stream, args.ingest_batch)):
                    engine.extend(batch)

            stats_before = encoder.stats.copy()
            _, initial_index = measured(build)
            initial_cache = dict(encoder.stats - stats_before)
            old = Message(
                "fresh-old",
                "docks",
                "2026-10-01",
                "user",
                "Our refrigerated citrus for the museum banquet is dispatched "
                "through Gable Warehouse at 6 PM on Tuesday.",
            )
            other = Message(
                "fresh-similar",
                "other_docks",
                "2026-10-02",
                "user",
                "The citrus for the children's fair still leaves Gable Warehouse at 6 PM.",
            )
            engine.extend([old, other])
            q = Message(
                "query-profile",
                "docks",
                "",
                "user",
                "What pickup time is current for the museum banquet citrus?",
            )
            fresh_context, first_query = measured(
                lambda: engine.query(q, model, calibration, baseline=False)
            )
            update = Message(
                "fresh-new",
                "docks",
                "2026-10-03",
                "user",
                "They changed the museum banquet citrus pickup from 6 PM to "
                "11 AM Tuesday. Gable Warehouse confirmed the new time.",
                reply_to=old.id,
            )
            _, update_stats = measured(lambda: engine.extend([update]))
            blocks = []
            visible = []
            selectors = []
            for _ in range(args.samples):
                old_vs_new, wall = measured(
                    lambda: engine.query(q, model, calibration, baseline=False)
                )
                blocks.append(
                    wall
                    | old_vs_new["times_ms"]
                    | {k: v for k, v in old_vs_new["trace"].items() if k != "offered"}
                )
                visible.append(update.id in old_vs_new["ids"])
                selectors.append(old_vs_new["ids"])
            # Complete same-store Compression comparison, timed separately from the prototype.
            incumbent, compare = measured(lambda: engine.query(q, model, calibration))
            # Exercise the real read/write barrier with no answering request.
            barrier = Message("profile-barrier", "docks", "", "user", "Profile transaction barrier")
            engine.store._start_answer(barrier)
            try:
                engine.query(q, model, calibration, baseline=False)
            except MemoryBlocked:
                read_blocked = True
            else:
                read_blocked = False
            engine.store._finish_answer(barrier.id, None, {})
            profile.append(
                {
                    "profile": "dense" if dense else "mixed",
                    "startup_store": init,
                    "index": initial_index,
                    "index_encoded_texts": initial_cache,
                    "first_query": first_query,
                    "before_update_ids": fresh_context["ids"],
                    "append": update_stats,
                    "post_append": blocks,
                    "post_append_latency": metrics(b["ms"] for b in blocks),
                    "post_append_update_delivered": visible,
                    "post_append_selected": selectors,
                    "stock_and_companion_measured_together": compare | incumbent["times_ms"],
                    "stock_selected": incumbent["baseline_ids"],
                    "active_inference_read_blocked": read_blocked,
                    "source_count_after_append": args.size + 1,
                    "database_bytes": path.stat().st_size,
                }
            )
    hardware = {
        "logical_cpus": psutil.cpu_count(),
        "total_system_ram_bytes": psutil.virtual_memory().total,
    }
    label = safe_name(args.label) if args.label else ""
    suffix = f"-{label}" if label else ""
    write(
        OUT / f"{name}-resources{suffix}.json",
        {
            "hardware": hardware,
            "encoder_load": encoder_load,
            "model_load": model_load,
            "profiles": profile,
            "cache": dict(encoder.stats),
            "memory": resource(),
            "cpu_provider": encoder.encoder.providers,
            "answering_inference_calls": 0,
            "ingest_transaction_messages": args.ingest_batch,
        },
    )
    print(
        [
            {
                "name": p["profile"],
                "index_ms": p["index"]["ms"],
                "queries": p["post_append_latency"],
                "update_delivered": p["post_append_update_delivered"],
            }
            for p in profile
        ],
        resource(),
        flush=True,
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("model")
    parser.add_argument("--size", type=int, default=25000)
    parser.add_argument("--samples", type=int, default=7)
    parser.add_argument("--ingest-batch", type=int, choices=(128, 1024), default=128)
    parser.add_argument("--label", default="")
    run(parser.parse_args())
