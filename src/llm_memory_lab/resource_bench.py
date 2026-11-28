"""One process per policy and size, using the original seeded timing workloads."""

import json
import platform
from contextlib import contextmanager
from dataclasses import replace
from pathlib import Path
from statistics import median
from tempfile import TemporaryDirectory
from threading import Event, Lock, Thread
from time import perf_counter_ns, process_time_ns

import psutil

from .experimental import indexes_for, retrieve_for_policy
from .memory import GRAPH_POLICY, SEMANTIC_POLICIES, RetrievalConfig, assemble
from .replay import DISTRACTOR_SEED, WARM_REPEATS, _distractors, elapsed_ms
from .semantic import MiniLM
from .store import Message, MessageStore

INCREMENT_REPEATS = 5
RAM_TARGET = 250_000_000
RAM_MAX = 500_000_000


class MemorySampler:
    def __init__(self):
        self.process = psutil.Process()
        self.peaks: dict[str, int] = {}
        self.counts: dict[str, int] = {}
        self.phase = "startup"
        self.lock = Lock()
        self.stopped = Event()
        self.worker = Thread(target=self._poll, daemon=True)

    def sample(self) -> dict:
        with self.lock:
            info = self.process.memory_info()
            self.peaks[self.phase] = max(self.peaks.get(self.phase, 0), info.rss)
            self.counts[self.phase] = self.counts.get(self.phase, 0) + 1
            return {
                "working_set_bytes": info.rss,
                "os_peak_working_set_bytes": getattr(info, "peak_wset", None),
                "private_committed_bytes": getattr(info, "private", None),
                "os_peak_process_commit_bytes": getattr(info, "peak_pagefile", None),
            }

    def _poll(self) -> None:
        while not self.stopped.wait(0.01):
            self.sample()

    @contextmanager
    def during(self, phase: str):
        with self.lock:
            old, self.phase = self.phase, phase
        self.sample()
        try:
            yield
        finally:
            self.sample()
            with self.lock:
                self.phase = old


def _ingest(store: MessageStore, records: list[Message]) -> dict:
    start = perf_counter_ns()
    cpu_start = process_time_ns()
    store.ingest(records)
    phases = store.derived.last_update_ms if store.derived else {}
    return {
        "guarded_commit_ms": elapsed_ms(start),
        "cpu_ms": (process_time_ns() - cpu_start) / 1_000_000,
        "source_and_fts_ms": store.last_source_ms,
        "association_ms": phases.get("association", 0.0),
        "embedding_ms": phases.get("embedding", 0.0),
    }


def _read(
    store: MessageStore,
    question: Message,
    config: RetrievalConfig,
    sampler: MemorySampler,
) -> dict:
    with sampler.during("retrieval"):
        start = perf_counter_ns()
        cpu = process_time_ns()
        with store.snapshot() as db:
            result = retrieve_for_policy(db, question, config, store.derived)
        retrieval_wall = elapsed_ms(start)
        retrieval_cpu = (process_time_ns() - cpu) / 1_000_000
    with sampler.during("assembly"):
        start = perf_counter_ns()
        assemble(question, result.bundles, config.max_context_chars)
        assembly_wall = elapsed_ms(start)
    return {
        "retrieval_ms": retrieval_wall,
        "retrieval_cpu_ms": retrieval_cpu,
        "broad_candidates_ms": result.broad_work_ms,
        "anchor_candidates_ms": result.anchor_work_ms,
        "semantic_candidates_ms": result.semantic_work_ms,
        "extra_traversal_ms": result.graph_work_ms,
        "assembly_ms": assembly_wall,
    }


def _increment(store, update, question, config, sampler) -> dict:
    wall = perf_counter_ns()
    cpu = process_time_ns()
    with sampler.during("incremental_indexing"):
        ingestion = _ingest(store, [update])
    retrieval = _read(store, question, config, sampler)
    return {
        "total_serial_ms": elapsed_ms(wall),
        "total_cpu_ms": (process_time_ns() - cpu) / 1_000_000,
        "ingest": ingestion,
        "read": retrieval,
    }


def _medians(rows: list[dict]) -> dict:
    result = {}
    for name, first in rows[0].items():
        values = [row[name] for row in rows]
        if isinstance(first, dict):
            result[name] = _medians(values)
        else:
            result[name] = median(values) if first is not None else None
    return result


def benchmark(policy: str, size: int, model_dir: Path) -> dict:
    config = RetrievalConfig(policy=policy)
    sampler = MemorySampler()
    startup = sampler.sample()
    sampler.worker.start()
    cpu_start = process_time_ns()
    encoder = None
    load_ms = load_cpu_ms = None
    try:
        if policy in SEMANTIC_POLICIES:
            with sampler.during("model_initialization"):
                start = perf_counter_ns()
                cpu = process_time_ns()
                encoder = MiniLM(model_dir)
                load_ms = elapsed_ms(start)
                load_cpu_ms = (process_time_ns() - cpu) / 1_000_000
        ready = sampler.sample()
        with TemporaryDirectory(prefix="infinitemem-memory-bench-") as directory:
            indexes = indexes_for(policy, encoder)
            store = MessageStore(Path(directory) / "bench.sqlite3", indexes, measure_writes=True)
            if indexes is not None:
                store.rebuild_derived()
            with sampler.during("initial_indexing"):
                records = _distractors(size - 1)
                if size == 25000:
                    for i in range(9, len(records), 10):
                        records[i] = replace(records[i], text="It was delayed. " + records[i].text)
                evidence = Message(
                    "sample-evidence",
                    "timing",
                    "2030-01-02T00:00:00Z",
                    "user",
                    "The North station schedule conflicts with evening classes.",
                )
                records.append(evidence)
                initial = _ingest(store, records)
                del records
                database_bytes = store.path.stat().st_size
            update = Message(
                "sample-update",
                "timing",
                "2030-01-03T00:00:00Z",
                "user",
                "The North station schedule now includes a later train.",
                reply_to=evidence.id,
            )
            question = Message(
                "sample-question",
                "timing",
                "2030-01-04T00:00:00Z",
                "user",
                "What is the North station schedule?",
            )
            first = _increment(store, update, question, config, sampler)
            updated_bytes = store.path.stat().st_size
            graph_rows = vector_rows = 0
            if indexes:
                with store.snapshot() as db:
                    graph_rows, vector_rows = db.execute(
                        "SELECT edges, vectors FROM memory_index_state"
                    ).fetchone()
            warm = [_read(store, question, config, sampler) for _ in range(WARM_REPEATS)]
            steady = [
                _increment(store, replace(update, id=f"repeat-{i}"), question, config, sampler)
                for i in range(INCREMENT_REPEATS)
            ]
            graph_probe = None
            if policy == GRAPH_POLICY:
                # Keep the unchanged timing workload above comparable to earlier iterations.
                cue = replace(update, id="probe-cue", text="It jams at dusk.", reply_to=None)
                probe_question = replace(question, id="probe-question", text="What jams at dusk?")
                graph_probe = _increment(store, cue, probe_question, config, sampler)
                with store.snapshot() as db:
                    graph_probe["inserted_edges"] = db.execute(
                        """SELECT count(*) FROM memory_edges WHERE newer IN
                           (SELECT sequence FROM messages WHERE id=?)""",
                        (cue.id,),
                    ).fetchone()[0]
            idle = sampler.sample()
    finally:
        sampler.stopped.set()
        sampler.worker.join()
    total_cpu_ms = (process_time_ns() - cpu_start) / 1_000_000
    final = sampler.sample()
    peak = max(max(sampler.peaks.values()), final["os_peak_working_set_bytes"] or 0)
    return {
        "policy": policy,
        "seed": DISTRACTOR_SEED,
        "initial_sources": size,
        "platform": platform.platform(),
        "python": platform.python_version(),
        "model_initialization_ms": load_ms,
        "model_initialization_cpu_ms": load_cpu_ms,
        "initial_ms": initial,
        "first_increment": first,
        "cpu_total_ms": total_cpu_ms,
        "warm_reads": warm,
        "warm_medians": _medians(warm),
        "repeated_serial": steady,
        "repeated_serial_medians": _medians(steady),
        "graph_increment_probe": graph_probe,
        "database_initial_bytes": database_bytes,
        "database_after_first_update_bytes": updated_bytes,
        "edges_after_first_update": graph_rows,
        "vectors_after_first_update": vector_rows,
        "memory": {
            "startup": startup,
            "model_ready": ready,
            "idle_after_work": idle,
            "final": final,
            "sampled_phase_peaks_bytes": sampler.peaks,
            "samples_per_phase": sampler.counts,
            "poll_interval_ms": 10,
            "budget_peak_bytes": peak,
            "budget_peak_decimal_mb": peak / 1_000_000,
            "under_250_mb_target": peak < RAM_TARGET,
            "within_500_mb_maximum": peak <= RAM_MAX,
            "subprocesses_used": 0,
        },
    }


def write_benchmark(policy: str, size: int, model_dir: Path, output: Path) -> None:
    result = benchmark(policy, size, model_dir)
    output.mkdir(parents=True, exist_ok=True)
    (output / f"{policy}-{size}.json").write_text(
        json.dumps(result, indent=2) + "\n", encoding="utf-8"
    )
