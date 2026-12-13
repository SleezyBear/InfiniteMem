"""Profile the deployed CPU route at 25,000 registered originals with the joint binder.

The joint binder encodes the request together with the routed originals at request time,
so it needs no derived per-original index: the established live route (unchanged routing,
staged fallback, native closure and delivery) calls ``EncodedJointBinding.select`` on the
routed history. The registered 25,000-original snapshot and request roster are the same
ones the earlier profiles used (``requirement_binding_resources``). One process per run;
wall time, CPU time and the process peak working set are recorded. No answering model.
"""

import argparse
import json
from pathlib import Path
from time import perf_counter, process_time

from llm_memory_lab.store import Message
from research.context_selection.data import digest, read
from research.context_selection.profile import metrics

from .counterfactual_data import DESTINATION, write_new
from .requirement_binding_evaluation import configuration
from .requirement_binding_joint import EncodedJointBinding
from .requirement_binding_live import BindingCapacityFailure, live_binding
from .requirement_binding_resources import (
    MAP, RESOURCE, SCALE, peak_set, snapshot_copy, snapshot_originals,
)


def run(args):
    import sqlite3
    import sys
    from contextlib import closing

    sys.path.insert(0, str(Path("scripts").resolve()))
    from .audit_live_inputs import load_settings
    from .bounded_runtime import BatchStockRuntime
    from .scale import CORRECTION, LEGACY_BARRIER_ID
    from .semantic_features import MappedSemanticFeatures

    args.output.mkdir(parents=True, exist_ok=True)
    result_path = args.output / f"joint-{args.allowance}-t{args.threads}.json"
    if result_path.exists():
        raise FileExistsError(result_path)
    matched = args.allowance == "matched-tokens"
    graph, head = args.checkpoint / "model.onnx", args.checkpoint / "head.npz"
    pin = read(args.checkpoint / "receipt.json")
    if (digest(graph), digest(head)) != (pin["graph_sha256"], pin["head_sha256"]):
        raise ValueError("Resource checkpoint differs from its receipt")
    path = args.output / f"originals-{args.allowance}.sqlite3"
    roster_path = SCALE / "natural-originals.json"
    baseline_path = RESOURCE / f"retrieval-25000-{args.allowance}-compression.json"
    baseline = read(baseline_path)
    if not path.exists():
        snapshot_copy(SCALE / "natural.sqlite3", path)
        snapshot_copy(SCALE / "natural.tokens.sqlite3", path.with_suffix(".tokens.sqlite3"))
        registered = read(SCALE / "natural-25000.json")
        if [row["id"] for row in read(roster_path)] != registered["source_ids"]:
            raise ValueError("The resource history differs from the pinned 25,000 originals")
        with closing(sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True)) as db:
            physical = snapshot_originals(db)
        ids = set(registered["source_ids"])
        if any(m.id not in ids | {CORRECTION.id, LEGACY_BARRIER_ID} for m in physical):
            raise ValueError("Resource snapshot contains unregistered originals")
    capacity = configuration(args.allowance)
    process_start = perf_counter()
    settings = load_settings(read(DESTINATION.parent / "takeover-qaconv-freeze.json"))
    model = EncodedJointBinding(graph, head, threads=args.threads)
    with BatchStockRuntime(path, token_capacity=capacity) as runtime:
        with runtime.store.snapshot() as db:
            count = db.execute(
                "SELECT COUNT(*) FROM messages WHERE id NOT IN (?, ?)",
                (CORRECTION.id, LEGACY_BARRIER_ID),
            ).fetchone()[0]
        if count != baseline["base_originals"]:
            raise ValueError(f"Resource history contains {count} registered originals")
        semantic = MappedSemanticFeatures(MAP, runtime.encoder.encoder, canonical_spans=True)
        startup = perf_counter() - process_start
        rows = []
        for i, row in enumerate(baseline["rows"][:args.requests]):
            question = Message(f"binding-scale-{i}", "profile-request", "", "user", row["query"])
            start, started_cpu = perf_counter(), process_time()
            try:
                result = live_binding(runtime, question, settings, capacity, semantic, model,
                                      matched_tokens=matched)
            except BindingCapacityFailure as error:
                result = {"capacity_failure": True, "required_cost": error.cost,
                          "wall_ms": (perf_counter() - start) * 1000}
            result.pop("stages", None)
            rows.append({"question": question.text, **result,
                         "cpu_ms": (process_time() - started_cpu) * 1000})
    binding = [r["binding_wall_ms"] for r in rows if "binding_wall_ms" in r]
    write_new(result_path, {
        "allowance": args.allowance, "threads": args.threads, "rows": rows,
        "total_ms": metrics([r["wall_ms"] for r in rows]),
        "total_cpu_ms": metrics([r["cpu_ms"] for r in rows]),
        "binding_ms": metrics(binding) if binding else None,
        "routed_originals": metrics([len(r.get("routed", ())) for r in rows if "routed" in r]),
        "capacity_failures": sum(bool(r.get("capacity_failure")) for r in rows),
        "startup_ms": startup * 1000, "peak_runtime_bytes": peak_set(),
        "registered_originals": count, "answering_calls": 0,
        "request_roster_sha256": digest(baseline_path),
        "model_receipt_sha256": digest(args.checkpoint / "receipt.json"),
        "quiet": args.quiet,
    })
    print(json.dumps({k: v for k, v in read(result_path).items() if k != "rows"}, indent=1))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("checkpoint", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("allowance", choices=("characters", "matched-tokens"))
    parser.add_argument("--threads", type=int, default=2)
    parser.add_argument("--requests", type=int, default=30)
    parser.add_argument("--quiet", action="store_true",
                        help="record that no other workload ran during the profile")
    run(parser.parse_args())
