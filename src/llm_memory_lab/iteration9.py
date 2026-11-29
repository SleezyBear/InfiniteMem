"""Resumable offline Set A contextual indexing and candidate fusion experiment."""

import argparse
import gzip
import json
import sqlite3
from contextlib import closing
from itertools import chain
from pathlib import Path
from time import perf_counter, process_time

import psutil

from .external import safe_output, write_json
from .iteration8 import digest, read
from .iteration8_checkpoint2 import ROOT as CP2
from .iteration8_checkpoint2 import TRACKS, fixed, plans
from .iteration8_checkpoint3 import ROOT as CP3
from .iteration8_checkpoint3 import case_path, histories
from .iteration8_continue import ROOT as FROZEN
from .iteration8_continue import serial_hash
from .iteration8_runner import BatchEncoder
from .iteration8_threshold_eval import telemetry
from .iteration9_context import ExchangeBatchCache, contextual_channels

ROOT = Path("outputs/iteration9")
VERSION = "iteration9-selectivity-v1"
CONFIGS = ("individual-independent", "context-independent", "individual-unified", "context-unified")
GRID = {
    "lexical": (0.0, 0.1, 0.25, 0.5),
    "semantic": (0.0, 0.05, 0.1, 0.2, 0.25, 0.35),
    "fusion": ("calibrated-max", "calibrated-mean", "rank-max", "rank-mean"),
    "calibrated": (0.0, 0.05, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9),
    "rank": (0.0, 0.0001, 0.001, 0.005, 0.01, 0.02, 0.05, 0.1, 0.2, 0.4, 0.7),
}
SEALED = "3a14f665bafe6af36636f2ea87ed871d8812a3e0d6da10a6fc074e1e884ccaad"


def verify_seal():
    root = FROZEN / "sealed"
    paths = list(root.glob("*/*.json"))
    if {path.with_suffix(".dpapi") for path in paths} != set(root.glob("*/*.dpapi")):
        raise ValueError("Set B inventories disagree.")
    inventory = []
    for path in paths:
        opaque = read(path)
        if set(opaque) != {"cases", "plan", "sha256"} or not opaque["cases"]:
            raise ValueError("Invalid sealed completion receipt.")
        if digest(path.with_suffix(".dpapi")) != opaque["sha256"]:
            raise ValueError("Set B ciphertext hash mismatch.")
        inventory.append((path.parent.name, path.stem, opaque["sha256"]))
    if len(inventory) != 5406 or serial_hash(sorted(inventory)) != SEALED:
        raise ValueError("Sealed inventory differs from Checkpoint 1.")
    return len(inventory)


def protocol_for(root, previous, signature):
    pilot = read(CP3 / "protocol.json")["pilot"]
    if any(previous["units"][key]["fold"] != "dev" for key in pilot):
        raise ValueError("Development sample overlaps the internal fold.")
    document = {
        "version": VERSION,
        "population": "A",
        "prior_protocol": signature,
        "prior_criteria": digest(CP2 / "criteria.json"),
        "prior_report": digest(CP2 / "report.json"),
        "cursor": "Original chronological Set A scopes and previously frozen grouped folds",
        "representations": "Original messages plus chronological explicit replies or "
        "alternating adjacent turns",
        "index_projection": "Each observed best score projects to both distinct "
        "original source IDs",
        "configurations": CONFIGS,
        "grid": GRID,
        "pilot": pilot,
        "rule": [
            "Use only existing development cases to fit label-weighted monotone calibration.",
            "Prefer fewer individually lost pre-packing groups after fixed structural expansion.",
            "Break equal recall by lower pooled seed count, then fewer positive-evidence "
            "cases lost.",
            "Measure full original graph and unchanged 6000-character assembly for principal runs.",
        ],
    }
    return document, fixed(root / "protocol.json", document)


def pending_for(root, previous, track, stage, signature, wanted=None):
    pending = {}
    for key, unit in previous["units"].items():
        if unit["track"] != track:
            continue
        for variant in unit["cases"] if wanted is None else wanted.get(key, ()):
            path = case_path(root / stage, track, key, variant)
            if path.exists():
                receipt = read(path)
                if (receipt["plan"], receipt["family"], receipt["variant"]) != (
                    signature,
                    key,
                    variant,
                ):
                    raise ValueError(f"Incompatible receipt: {path}")
            else:
                pending[key, variant] = path
    return pending


def read_control(track, key, variant, cp2_signature):
    location = case_path(CP2 / "principal", track, key, variant)
    row = read(location)
    path = location.with_suffix(".json.gz")
    if row["signature"] != cp2_signature or row["censored"] or digest(path) != row["trace_sha256"]:
        raise ValueError(f"Incompatible archived control {location}")
    with gzip.open(path, "rt", encoding="utf-8") as file:
        trace = json.load(file)
    return row, trace


def prepare(track, root, previous, data, catalogue, protocol, signature, limit):
    pending = pending_for(root, previous, track, "context", signature)
    if not pending:
        return
    start, cpu = perf_counter(), process_time()
    count = 0
    pilot = {(key, variant) for key, variants in protocol["pilot"].items() for variant in variants}
    first = pending.keys() & pilot
    remainder = pending.keys() - first
    ordered = chain.from_iterable(
        histories(track, phase, data, catalogue) for phase in (first, remainder) if phase
    )
    with closing(sqlite3.connect(root / f"exchange-batches-{track}.sqlite3")) as cache:
        encoder = BatchEncoder(ExchangeBatchCache(cache), capacity=96)
        for key, variant, messages, question, _ in ordered:
            contextual = contextual_channels(messages, question, encoder)
            cache.commit()
            contextual.update(plan=signature, family=key, variant=variant, history=len(messages))
            write_json(pending[key, variant], contextual)
            count += 1
            if count in (1, 10) or count % 100 == 0:
                print(f"Context {track}: {count} new cases", flush=True)
            if limit and count == limit:
                break
    if count != min(limit or len(pending), len(pending)):
        raise ValueError("Context case coverage differs from planned work.")
    resource_report(root, f"context-{track}", count, start, cpu)


def resource_report(root, filename, count, start, cpu):
    memory = psutil.Process().memory_info()
    result = telemetry(start, cpu) | {
        "cases": count,
        "peak_working_set": getattr(memory, "peak_wset", memory.rss),
        "working_set": memory.rss,
        "private_bytes": getattr(memory, "private", None),
    }
    write_json(root / f"{filename}-resources.json", result)
    print(result, flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "mode", choices=("plan", "prepare", "calibrate", "principal", "report", "profile", "seal")
    )
    parser.add_argument("--track", choices=TRACKS, default="synthetic")
    parser.add_argument("--limit", type=int, default=0)
    parser.add_argument("--shard", help="Principal receipt shard as INDEX/TOTAL, starting at 1")
    args = parser.parse_args()
    if args.limit < 0:
        parser.error("Use a nonnegative limit.")
    if args.shard:
        try:
            index, total = map(int, args.shard.split("/"))
        except ValueError:
            parser.error("Use --shard INDEX/TOTAL for principal work.")
        if args.mode != "principal" or not 1 <= index <= total:
            parser.error("Use 1 <= INDEX <= TOTAL for principal sharding.")
        args.shard = index, total
    if args.mode == "seal":
        print(f"Verified {verify_seal()} encrypted Set B receipts.")
        return
    root = safe_output(ROOT)
    previous, data, catalogue, prior_signature = plans(CP2)
    protocol, signature = protocol_for(root, previous, prior_signature)
    if args.mode == "plan":
        print(
            json.dumps(
                {
                    "signature": signature,
                    "cases": sum(len(u["cases"]) for u in previous["units"].values()),
                    "pilot": sum(map(len, protocol["pilot"].values())),
                    "sealed": verify_seal(),
                }
            )
        )
    elif args.mode == "prepare":
        prepare(args.track, root, previous, data, catalogue, protocol, signature, args.limit)
    else:
        from .iteration9_eval import dispatch

        dispatch(args, root, previous, data, catalogue, protocol, signature)


if __name__ == "__main__":
    main()
