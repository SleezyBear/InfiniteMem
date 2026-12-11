"""Verify the routed semantic candidate through the ordinary live request entry point."""

import argparse
import importlib.metadata
import os
import platform
import sqlite3
from collections import defaultdict
from contextlib import closing
from dataclasses import astuple
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import numpy as np

from llm_memory_lab.semantic import MODEL_DIR
from llm_memory_lab.store import SOURCE_COLUMNS, Message
from research.context_repair.tools.count_only_qwen import DEFAULT, CountOnlyCapacity
from research.context_selection.data import digest, read, write
from research.context_selection_phase2.model import facets
from research.context_selector.audit import archive_cases

from . import compact, continuation_evidence, live_continuation
from .audit_claim_preservation import original_inputs
from .audit_live_inputs import forbid, load_settings
from .bounded_runtime import FastStockRuntime
from .data import OUT
from .evaluate_evidence_state import ARMS, compare, input_paths
from .fixture_eval import arm_meter
from .semantic_features import LiveSemanticFeatures
from .semantic_selector import PROTECT_COSINE, STOCK_COSINE_GATE, TOP_K


def configuration(freeze, constructor):
    trace = read(OUT / "takeover-ordinary-live-code-trace.json")
    prior = read(freeze)
    snapshots = [
        OUT / "takeover-before-routed-semantic-completion",
        OUT / "takeover-before-connected-semantic",
        OUT / "takeover-before-fitted-retention",
        OUT / "takeover-before-canonical-pooled-spans",
        OUT / "takeover-before-contextual-priority",
        OUT / "takeover-before-reconciliation-speaker-dependencies",
        OUT / "takeover-before-reconciliation-stage-retention",
    ]
    stable = original_inputs(prior["pins"], snapshots)
    paths = [Path(p) for p in trace["executed_source_pins"]]
    paths += [Path(__file__).with_name(name) for name in (
        "verify_semantic_completion.py", "semantic_completion.py", "semantic_features.py",
        "semantic_reconciliation.py", "window_discovery.py",
    )]
    paths.append(freeze)
    for directory in (MODEL_DIR, DEFAULT.with_name("qwen-count-only-mapped")):
        paths.extend(sorted(p for p in directory.rglob("*") if p.is_file()))
    pins = stable | {str(p): digest(p) for p in paths}
    software = {p: importlib.metadata.version(p) for p in ("numpy", "onnxruntime", "tokenizers")}
    return {
        "pins": pins,
        "settings": {
            "python": platform.python_version(),
            "software": software,
            "cpu_environment": {key: os.environ.get(key) for key in (
                "OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS", "PYTHONHASHSEED",
            )},
            "frontier_budgets": constructor.frontier_budgets,
            "semantic_top_k": TOP_K,
            "semantic_stock_gate": STOCK_COSINE_GATE,
            "semantic_protect_cosine": PROTECT_COSINE,
            "semantic_remove": os.environ.get("SEMANTIC_REMOVE", "1"),
            "collective": os.environ.get("UNIFIED_COLLECTIVE", "0"),
            "capacities": {"characters": 6000, "input_tokens": 8064, "reserved_tokens": 128},
            "complete_routed_semantic": True,
            "semantic_state": "fresh per case; character request before matched tokens",
            "original_index_state": "shared across questions with identical ordered history",
            "semantic_cache_capacity": 1024,
        },
    }


def load_pooled_rows(path, expected_hash, question, case):
    if digest(path) != expected_hash:
        raise ValueError(f"Canonical pooled cache changed at {path}")
    texts = {
        question.text, *facets(question.text), *(message["text"] for message in case["history"]),
    }
    visible = {sha256(text.encode()).hexdigest(): text for text in texts}
    rows = defaultdict(dict)
    with np.load(path, allow_pickle=False) as saved:
        for arm, key, vector in zip(
            saved["arms"], saved["text_keys"], saved["vectors"], strict=True,
        ):
            if key in visible:
                rows[arm][visible[key]] = vector
    return rows


def measure(runtime, root, case, capacity, settings, cached_vectors, mode, *,
            canonical_spans=False, seed=None):
    results = []
    constructor, calibration, heads, weights = settings
    semantic = LiveSemanticFeatures(
        root / "semantic.npz", runtime.encoder.encoder, canonical_spans=canonical_spans,
    )
    question = Message(**case["question"])
    rows = {}
    warm = load_pooled_rows(*seed, question, case) if seed else {}
    for arm in ARMS:
        if canonical_spans:
            semantic.configure_live(semantic.dynamic_limit)
            semantic.dynamic.update(warm.get(arm, {}))
        with (patch.object(compact, "domain_of", forbid),
              patch.object(continuation_evidence, "archive_cases", forbid),
              patch.object(continuation_evidence, "witnesses", forbid),
              patch.object(continuation_evidence, "read", forbid)):
            result, _ = live_continuation.request_with_continuation(
                runtime, question, constructor, calibration, capacity, semantic, heads,
                *weights, matched_tokens=arm == "matched-tokens",
                complete_routed_semantic=True, routed_semantic_mode=mode,
            )
        frame = result["frame"]
        count, limit = arm_meter(frame, capacity, arm)
        selected = frozenset(frame.ids[i] for i in result["selected"])
        results.append(compare(case, arm, "continuation", frame, selected, result["stock"],
                               count, limit, capacity))
        if canonical_spans:
            rows.update({(arm, text): vector for text, vector in semantic.dynamic.items()})
    groups = {"arms": np.asarray([arm for arm, _ in rows])} if canonical_spans else {}
    texts = (text for _, text in rows) if canonical_spans else semantic.dynamic
    vectors = rows.values() if canonical_spans else semantic.dynamic.values()
    np.savez_compressed(
        cached_vectors,
        text_keys=np.asarray([sha256(t.encode()).hexdigest() for t in texts]),
        vectors=np.asarray(list(vectors), dtype="f"),
        **groups,
    )
    return results


def totals(rows):
    counts = defaultdict(lambda: defaultdict(int))
    for row in rows:
        count = counts[row["arm"]]
        for key in ("before_complete", "complete", "gains", "losses"):
            count[key] += int(row[key])
        count["cases"] += 1
    return counts


def store_archived_originals(path, originals):
    """Materialize legacy originals for read-only native replay without inventing authors."""
    if path.exists():
        raise FileExistsError(path)
    with closing(sqlite3.connect(path)) as db, db:
        db.executescript("""
            CREATE TABLE messages (
                sequence INTEGER PRIMARY KEY, id TEXT UNIQUE NOT NULL,
                conversation_id TEXT NOT NULL, timestamp TEXT NOT NULL,
                role TEXT NOT NULL CHECK (role IN ('user', 'assistant')),
                text TEXT NOT NULL, model TEXT, reply_to TEXT REFERENCES messages(id)
            );
            CREATE TABLE inference_runs (
                id TEXT PRIMARY KEY NOT NULL REFERENCES messages(id), diagnostics TEXT NOT NULL
            );
            CREATE TABLE inference_state (
                slot INTEGER PRIMARY KEY CHECK (slot = 1), pending_id TEXT REFERENCES messages(id)
            );
            INSERT INTO inference_state (slot) VALUES (1);
        """)
        db.execute("PRAGMA foreign_keys = ON")
        db.executemany(
            f"INSERT INTO messages ({SOURCE_COLUMNS}) VALUES (?, ?, ?, ?, ?, ?, ?)",
            map(astuple, originals),
        )
        observed = tuple(Message(*row) for row in db.execute(
            f"SELECT {SOURCE_COLUMNS} FROM messages ORDER BY sequence"
        ))
        if observed != originals:
            raise ValueError("Archived originals changed during materialization")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--board", required=True, choices=(
        "archive", "locomo-exposed", "personamem-exposed", "halumem-early", "previous",
        "fresh", "crowded",
    ))
    subset = parser.add_mutually_exclusive_group()
    subset.add_argument("--check-personamem", action="store_true")
    subset.add_argument("--check-routes", action="store_true")
    subset.add_argument("--check-retention", action="store_true")
    subset.add_argument("--check-preservation", action="store_true")
    parser.add_argument("--mode", default="residual",
                        choices=("residual", "attributed", "attributed-feasible", "connected",
                                 "connected-repack", "fitted-retention", "fitted-reconciliation"))
    parser.add_argument("--canonical-spans", action="store_true")
    parser.add_argument("--warm-vector-receipt", type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    if args.output.exists():
        raise FileExistsError(args.output)
    path = None if args.board == "archive" else input_paths(OUT, args.board)[0]
    cases = list(archive_cases()) if path is None else read(path)
    freeze = OUT / "takeover-qaconv-freeze.json"
    settings = load_settings(read(freeze))
    manifest = configuration(freeze, settings[0])
    manifest["settings"]["routed_semantic_mode"] = args.mode
    manifest["settings"]["pooled_span_batch"] = 1 if args.canonical_spans else "cache misses"
    if args.canonical_spans:
        manifest["settings"]["semantic_state"] = "request-isolated canonical pooled cache"
    seeds = {}
    if args.warm_vector_receipt:
        prior = read(args.warm_vector_receipt)
        if (not args.canonical_spans or prior["board"] != args.board
                or prior["settings"]["pooled_span_batch"] != 1):
            raise ValueError("Expected canonical pooled vectors from the same board")
        encoder_pins = {
            p: v for p, v in manifest["pins"].items()
            if Path(p).is_relative_to(MODEL_DIR) or Path(p).name == "semantic_features.py"
        }
        if not encoder_pins or any(prior["pins"].get(p) != v for p, v in encoder_pins.items()):
            raise ValueError("The pooled cache was built with a different encoder")
        seeds = {Path(p).name: (Path(p), v) for p, v in prior["pooled_vectors"].items()}
        manifest["pins"][str(args.warm_vector_receipt)] = digest(args.warm_vector_receipt)
    if path is not None:
        manifest["pins"][str(path)] = digest(path)
    else:
        manifest["settings"]["archive_originals_sha256"] = sha256(repr(cases).encode()).hexdigest()
    if args.check_personamem:
        source = OUT / "takeover-personamem-live-reconciliation.json"
        target = {r["native"]["id"] for r in read(source)["records"]}
        cases = [c for c in cases if c["case_id"] in target]
        if len(cases) != len(target):
            raise ValueError("PersonaMem verification requires the two registered native rechecks")
        manifest["pins"][str(source)] = digest(source)
    elif args.check_preservation:
        source = OUT / "takeover-semantic-development-gates.json"
        earlier = read(source)["boards"][args.board]["preservation_failures"]
        target = {r["id"] for r in earlier}
        cases = [c for c in cases if c["case_id"] in target]
        if len(cases) != len(target) or not cases:
            raise ValueError("No registered preservation losses for this board")
        manifest["pins"][str(source)] = digest(source)
    elif args.check_retention:
        source = OUT / "takeover-connected-semantic-exchange-gates.json"
        target = {r["id"] for r in read(source)["records"]}
        cases = [c for c in cases if c["case_id"] in target]
        if len(cases) != len(target):
            raise ValueError("Retention verification requires the diagnosed LoCoMo probes")
        manifest["pins"][str(source)] = digest(source)
    elif args.check_routes:
        rank_source = OUT / "takeover-routed-ranking-locomo.json"
        target = {r["id"] for r in read(rank_source)["records"]
                  if r["best_needed_rank"]["attributed_residual"] <= 5}
        source = rank_source
        if args.mode in {"connected", "connected-repack", *live_continuation.FITTED_SEMANTIC_MODES}:
            source = OUT / "takeover-connected-routed-window-ranks.json"
            target.update(r["id"] for r in read(source)["records"] if r["rank"] and r["rank"] <= 4)
            manifest["pins"][str(rank_source)] = digest(rank_source)
        cases = [c for c in cases if c["case_id"] in target]
        if len(cases) != len(target):
            raise ValueError("Routed-ranking verification requires the registered LoCoMo probes")
        manifest["pins"][str(source)] = digest(source)
    manifest_hash = sha256(repr(manifest).encode()).hexdigest()
    cache = args.output.with_suffix(".checkpoints")
    cache.mkdir(parents=True, exist_ok=True)
    capacity = CountOnlyCapacity(DEFAULT.with_name("qwen-count-only-mapped"))
    completed = {}
    artifacts = {}
    pending = defaultdict(list)
    for case in cases:
        identity = case["case_id"]
        key = sha256(identity.encode()).hexdigest()
        checkpoint = cache / f"{key}.json"
        vectors = cache / f"{key}.npz"
        if checkpoint.exists():
            saved = read(checkpoint)
            if saved["manifest"] != manifest_hash or saved["pooled_vectors"] != digest(vectors):
                raise ValueError(f"Checkpoint inputs changed for {case['case_id']}")
            completed[identity] = saved["records"]
            artifacts[str(vectors)] = saved["pooled_vectors"]
        else:
            originals = tuple(Message(**m) for m in case["history"])
            pending[originals].append((case, checkpoint, vectors))
    for originals, group in pending.items():
        with TemporaryDirectory(dir=OUT) as directory:
            root = Path(directory)
            database = root / "memory.sqlite3"
            if path is None:
                store_archived_originals(database, originals)
            with FastStockRuntime(database, token_capacity=capacity) as runtime:
                if path is None:
                    runtime.index_token_parts()
                else:
                    runtime.extend(originals)
                for case, checkpoint, vectors in group:
                    results = measure(
                        runtime, root, case, capacity, settings, vectors, args.mode,
                        canonical_spans=args.canonical_spans,
                        seed=seeds.get(vectors.name),
                    )
                    hashed = digest(vectors)
                    artifacts[str(vectors)] = hashed
                    write(checkpoint, {"manifest": manifest_hash, "pooled_vectors": hashed,
                                       "path": str(vectors), "records": results})
                    completed[case["case_id"]] = results
                    if len(completed) % 5 == 0 or args.check_personamem or args.check_retention:
                        print(args.board, len(completed), [r["complete"] for r in results],
                              flush=True)
    rows = [row for case in cases for row in completed[case["case_id"]]]
    write(args.output, {"board": args.board, **manifest, "manifest_sha256": manifest_hash,
                        "summary": totals(rows), "records": rows, "pooled_vectors": artifacts,
                        "answering_calls": 0})


if __name__ == "__main__":
    main()
