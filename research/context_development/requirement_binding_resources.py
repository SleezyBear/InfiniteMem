"""Profile the unchanged CPU route with indexed requirement representations."""

import argparse
import sqlite3
from contextlib import closing
from dataclasses import replace
from pathlib import Path
from time import perf_counter, process_time

import psutil

from llm_memory_lab.store import Message
from research.context_selection.data import digest, read
from research.context_selection.profile import metrics

from .counterfactual_data import DESTINATION, write_new
from .requirement_binding import EncodedBinding
from .requirement_binding_evaluation import configuration
from .requirement_binding_index import ContiguousTokens, OriginalRepresentations
from .requirement_binding_live import BindingCapacityFailure, live_binding

SCALE = DESTINATION.parent / "scale"
RESOURCE = DESTINATION / "retained-assessment"
MAP = DESTINATION / "diverse-scale-v3/source-verified-v4/canonical-retained-index"


def peak_set():
    memory = psutil.Process().memory_info()
    return getattr(memory, "peak_wset", memory.rss)


def snapshot_copy(source, target):
    with (closing(sqlite3.connect(source.resolve().as_uri() + "?mode=ro", uri=True)) as db,
          closing(sqlite3.connect(target)) as local):
        db.backup(local)


def snapshot_originals(db):
    return [Message(*row) for row in db.execute(
        "SELECT id, conversation_id, timestamp, role, text, model, reply_to "
        "FROM messages ORDER BY sequence",
    )]


def run(args):
    import sys

    sys.path.insert(0, str(Path("scripts").resolve()))
    from .audit_live_inputs import load_settings
    from .bounded_runtime import BatchStockRuntime
    from .evaluate import CALIBRATION
    from .scale import CORRECTION, LEGACY_BARRIER_ID
    from .semantic_features import MappedSemanticFeatures

    args.output.mkdir(parents=True, exist_ok=True)
    result_path = args.output / f"{args.phase}-{args.allowance}.json"
    if result_path.exists():
        raise FileExistsError(result_path)
    matched = args.allowance == "matched-tokens"
    mode = "token" if matched else False
    graph, head = args.checkpoint / "model.onnx", args.checkpoint / "head.npz"
    pin = read(args.checkpoint / "receipt.json")
    if (digest(graph), digest(head)) != (pin["graph_sha256"], pin["head_sha256"]):
        raise ValueError("Resource checkpoint differs from its receipt")
    if args.package:
        from .requirement_binding_package import MappedBinding

        model_graph = args.package / "encoder.onnx"

        def open_model():
            return MappedBinding(args.package, args.checkpoint, threads=args.threads)
    else:
        model_graph = graph

        def open_model():
            return EncodedBinding(graph, head, threads=args.threads)
    derived = args.output / f"binding-originals-{args.allowance}.sqlite3"
    roster_path = SCALE / "natural-originals.json"
    baseline_path = RESOURCE / f"retrieval-25000-{args.allowance}-compression.json"
    baseline = read(baseline_path)
    path = args.output / f"originals-{args.allowance}.sqlite3"
    if args.phase == "index":
        began = perf_counter()
        snapshot_copy(SCALE / "natural.sqlite3", path)
        snapshot_copy(SCALE / "natural.tokens.sqlite3", path.with_suffix(".tokens.sqlite3"))
        copied = perf_counter() - began
        rows = read(roster_path)
        registered = read(SCALE / "natural-25000.json")
        if [row["id"] for row in rows] != registered["source_ids"]:
            raise ValueError("The resource history differs from the pinned 25,000 originals")
        with closing(sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True)) as db:
            physical = snapshot_originals(db)
        ids = set(registered["source_ids"])
        if any(m.id not in ids | {CORRECTION.id, LEGACY_BARRIER_ID} for m in physical):
            raise ValueError("Resource snapshot contains unregistered originals")
        if [vars(m) for m in physical if m.id in ids] != rows:
            raise ValueError("Resource snapshot changed original order or content")
        native_tokens = None
        if args.preindex_exact_token_parts:
            if not matched:
                raise ValueError("Exact token fragment indexing is for the token allowance")
            native_capacity = configuration(args.allowance)
            with BatchStockRuntime(path, token_capacity=native_capacity) as runtime:
                begin, begin_cpu = perf_counter(), process_time()
                runtime.index_token_parts()
                namespace = runtime.token_parts.namespace
                count = runtime.db.execute(
                    "SELECT COUNT(*) FROM exact_token_parts WHERE tokenizer=?", (namespace,),
                ).fetchone()[0]
                native_tokens = {
                    "entries": count, "namespace": namespace.hex(),
                    "wall_s": perf_counter() - begin, "cpu_s": process_time() - begin_cpu,
                    "database_bytes": path.with_suffix(".tokens.sqlite3").stat().st_size,
                }
        model = open_model()
        index = OriginalRepresentations(
            derived, model, model_graph, head, compact=args.compact_original_cache,
        )
        start, cpu = perf_counter(), process_time()
        index.extend(physical)
        write_new(result_path, {
            "originals": len(physical), "derived_index_wall_s": perf_counter() - start,
            "derived_index_cpu_s": process_time() - cpu, "index_bytes": derived.stat().st_size,
            "source_snapshot_copy_s": copied, "source_sha256": digest(roster_path),
            "native_exact_token_index": native_tokens,
            "projected_storage": index.storage.str,
            "peak_index_process_bytes": peak_set(), "answering_calls": 0,
        })
        return
    if not path.exists() or not derived.exists():
        raise ValueError("Build the registered derived index and source snapshot first")
    capacity = configuration(args.allowance)
    process_start = perf_counter()
    runtime_model, settings = None, None
    calibration = read(CALIBRATION)["calibration"]["individual"]
    if args.phase == "binding":
        settings = load_settings(read(DESTINATION.parent / "takeover-qaconv-freeze.json"))
        model = open_model()
        options = {"ops": ContiguousTokens} if args.contiguous_reduction else {}
        runtime_model = OriginalRepresentations(
            derived, model, model_graph, head, mapped_reads=args.mapped_index_reads,
            compact=args.compact_original_cache, resident_bytes=args.resident_cache_mib * 2**20,
            **options,
        )
    with BatchStockRuntime(path, token_capacity=capacity) as runtime:
        with runtime.store.snapshot() as db:
            count = db.execute(
                "SELECT COUNT(*) FROM messages WHERE id NOT IN (?, ?)",
                (CORRECTION.id, LEGACY_BARRIER_ID),
            ).fetchone()[0]
            supplemental = [Message(*row) for row in db.execute(
                "SELECT id, conversation_id, timestamp, role, text, model, reply_to "
                "FROM messages WHERE id IN (?, ?)", (CORRECTION.id, LEGACY_BARRIER_ID),
            )]
        if count != baseline["base_originals"]:
            raise ValueError(f"Resource history contains {count} registered originals")
        if runtime_model:
            runtime_model.extend(supplemental)
        semantic = (MappedSemanticFeatures(MAP, runtime.encoder.encoder, canonical_spans=True)
                    if runtime_model else None)
        startup = perf_counter() - process_start
        rows = []
        for i, row in enumerate(baseline["rows"][:args.requests]):
            question = Message(f"binding-scale-{i}", "profile-request", "", "user", row["query"])
            start, started_cpu = perf_counter(), process_time()
            if runtime_model is None:
                _, selected = runtime.stock_request(question, calibration, capacity, matched=mode)
                result = {"compression": selected, "wall_ms": (perf_counter() - start) * 1000}
            else:
                try:
                    result = live_binding(runtime, question, settings, capacity, semantic,
                                          runtime_model, matched_tokens=matched)
                except BindingCapacityFailure as error:
                    result = {
                        "capacity_failure": True, "required_originals": error.originals,
                        "required_cost": error.cost, "capacity": error.allowance,
                        "wall_ms": (perf_counter() - start) * 1000,
                    }
            rows.append({"question": question.text, **result,
                         "cpu_ms": (process_time() - started_cpu) * 1000})
        append = None
        if runtime_model is not None:
            correction = replace(
                CORRECTION, id="binding-profile-correction", timestamp="2026-08-18",
                text="Gable moved the museum banquet citrus pickup from 11 AM to 10 AM.",
                reply_to=CORRECTION.id,
            )
            start = perf_counter()
            runtime.extend([correction])
            native_append_ms = (perf_counter() - start) * 1000
            start = perf_counter()
            runtime_model.extend([correction])
            cache_append_ms = (perf_counter() - start) * 1000
            q = Message("binding-scale-append", "profile-request", "", "user", rows[0]["question"])
            try:
                after = live_binding(runtime, q, settings, capacity, semantic, runtime_model,
                                     matched_tokens=matched)
                append = {
                    "routed": correction.id in after.get("routed", ()),
                    "correction_delivered": correction.id in after["delivered"],
                    "original_delivered": CORRECTION.reply_to in after["delivered"],
                    "previous_correction_delivered": CORRECTION.id in after["delivered"],
                }
            except BindingCapacityFailure as error:
                append = {"capacity_failure": True, "required_cost": error.cost}
            append |= {"native_append_ms": native_append_ms, "binding_append_ms": cache_append_ms}
    write_new(result_path, {
        "allowance": args.allowance, "policy": args.phase, "rows": rows,
        "retrieval_ms": metrics([row["wall_ms"] for row in rows]),
        "retrieval_cpu_ms": metrics([row["cpu_ms"] for row in rows]), "threads": args.threads,
        "startup_ms": startup * 1000, "append": append, "peak_runtime_bytes": peak_set(),
        "registered_originals": count, "fixture_originals": len(supplemental),
        "contiguous_reduction": bool(args.contiguous_reduction),
        "mapped_index_reads": bool(args.mapped_index_reads),
        "projected_storage": runtime_model.storage.str if runtime_model else None,
        "resident_originals": len(runtime_model.resident) if runtime_model else None,
        "resident_cache_mib_limit": args.resident_cache_mib,
        "mapped_package_sha256": digest(args.package / "representation.json")
        if args.package else None,
        "answering_calls": 0, "request_roster_sha256": digest(baseline_path),
        "model_receipt_sha256": digest(args.checkpoint / "receipt.json"),
    })


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("checkpoint", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("phase", choices=("index", "compression", "binding"))
    parser.add_argument("allowance", choices=("characters", "matched-tokens"))
    parser.add_argument("--threads", type=int, default=2)
    parser.add_argument("--requests", type=int, default=30)
    parser.add_argument("--package", type=Path)
    parser.add_argument("--contiguous-reduction", action="store_true")
    parser.add_argument("--mapped-index-reads", action="store_true")
    parser.add_argument("--preindex-exact-token-parts", action="store_true")
    parser.add_argument("--compact-original-cache", action="store_true")
    parser.add_argument("--resident-cache-mib", type=int, default=0)
    args = parser.parse_args()
    if min(args.threads, args.requests) < 1:
        parser.error("Threads and request count must be positive")
    if args.resident_cache_mib < 0:
        parser.error("Cache memory must be nonnegative")
    run(args)
