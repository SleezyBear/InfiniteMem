"""Offline frozen baseline runner with exact batch reuse and sealed validation receipts."""

import ctypes
import os
import sqlite3
from array import array
from collections import OrderedDict
from contextlib import closing, contextmanager
from dataclasses import asdict
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter
from uuid import uuid4

from .assembly import assemble_provenance
from .derived import DerivedIndexes
from .external import write_json
from .external_data import ExternalStore
from .iteration8 import CONFIGS, digest, read
from .replay import retrieve_trace
from .semantic import MiniLM


class CachedModelBatches(MiniLM):
    """Reuse only identical inputs to the pinned model, including padding-relevant order."""

    def __init__(self):
        super().__init__()
        self.model_cache = OrderedDict()

    def _embed(self, encodings):
        key = tuple(
            (array("i", e.ids).tobytes(), bytes(e.attention_mask), bytes(e.type_ids))
            for e in encodings
        )
        if key in self.model_cache:
            self.model_cache.move_to_end(key)
        else:
            self.model_cache[key] = tuple(super()._embed(encodings))
            if len(self.model_cache) > 768:
                self.model_cache.popitem(last=False)
        return self.model_cache[key]


class BatchEncoder:
    """Reuse exact calls, including order and batch neighbours, within one encoder."""

    def __init__(self, encoder, capacity=512):
        self.encoder = encoder
        self.signature = encoder.signature
        self.dimensions = encoder.dimensions
        self.capacity = capacity
        self.cache = OrderedDict()
        self.hits = 0
        self.misses = 0

    def encode(self, texts):
        key = tuple(texts)
        if key in self.cache:
            self.cache.move_to_end(key)
            self.hits += 1
        else:
            self.cache[key] = tuple(tuple(spans) for spans in self.encoder.encode(texts))
            self.misses += 1
            if len(self.cache) > self.capacity:
                self.cache.popitem(last=False)
        return [list(spans) for spans in self.cache[key]]

    def cosine(self, query, vectors):
        return self.encoder.cosine(query, vectors)


def windows_seal(data):
    """Encrypt evaluator-only values to the local Windows account through DPAPI."""
    if os.name != "nt":
        raise OSError("Sealed baseline execution requires Windows DPAPI.")
    from ctypes import wintypes

    class Blob(ctypes.Structure):
        _fields_ = [("size", wintypes.DWORD), ("data", ctypes.c_void_p)]

    raw = ctypes.create_string_buffer(data)
    source = Blob(len(data), ctypes.cast(raw, ctypes.c_void_p))
    destination = Blob()
    protect = ctypes.WinDLL("crypt32", use_last_error=True).CryptProtectData
    protect.argtypes = (
        ctypes.POINTER(Blob),
        wintypes.LPCWSTR,
        ctypes.c_void_p,
        ctypes.c_void_p,
        ctypes.c_void_p,
        wintypes.DWORD,
        ctypes.POINTER(Blob),
    )
    protect.restype = wintypes.BOOL
    release = ctypes.WinDLL("kernel32", use_last_error=True).LocalFree
    release.argtypes = (ctypes.c_void_p,)
    release.restype = ctypes.c_void_p
    if not protect(
        ctypes.byref(source),
        "InfiniteMem Iteration 8 validation",
        None,
        None,
        None,
        1,
        ctypes.byref(destination),
    ):
        raise ctypes.WinError(ctypes.get_last_error())
    try:
        return ctypes.string_at(destination.data, destination.size)
    finally:
        release(destination.data)


def compact_policy(store, question, config, groups, irrelevant, dependencies, session_map):
    bundles = []
    trace, whole = retrieve_trace(store, question, config, bundle_capture=bundles)
    provenance = assemble_provenance(question, bundles, config.max_context_chars, baseline=whole)
    packing = {}
    for name, assembly in (("whole-bundle", whole), ("provenance-v1", provenance)):
        included = {m.id for m in assembly.evidence}
        support = included if session_map is None else {session_map[key] for key in included}
        packing[name] = {
            "missing_groups": [i for i, any_of in enumerate(groups) if support.isdisjoint(any_of)],
            "broken_dependencies": sorted(
                child
                for child, parent in dependencies.items()
                if child in included and parent not in included
            ),
            "sources": len(included),
            "chars": assembly.characters,
            "bytes": assembly.utf8_bytes,
            "irrelevant": len(included & irrelevant),
            "omitted_sources": len(assembly.omitted_ids),
        }
    return {
        "packing": packing,
        "caps": [path["name"] for path in trace["candidate_paths"] if path["saturated"]],
        "seeds": trace["selected_ids"],
        "timings_ms": trace["timings_ms"],
    }


def evaluate(
    store, question, groups, irrelevant=(), dependencies=None, session_map=None, configs=CONFIGS
):
    irrelevant = set(irrelevant)
    dependencies = dependencies or {}
    return {
        "groups": len(groups),
        "policies": {
            name: compact_policy(
                store, question, config, groups, irrelevant, dependencies, session_map
            )
            for name, config in configs.items()
        },
    }


@contextmanager
def open_store(directory, encoder, source_count, store_type=ExternalStore):
    indexes = DerivedIndexes(graph=True, encoder=encoder)
    if source_count <= 3000:
        uri = f"file:iteration8-{uuid4().hex}?mode=memory&cache=shared"

        class ScratchStore(store_type):
            def _connect(self):
                return sqlite3.connect(uri, uri=True)

        with closing(sqlite3.connect(uri, uri=True)):
            store = ScratchStore(Path(directory) / "memory.sqlite3", indexes, measure_writes=True)
            store.rebuild_derived()
            yield store
    else:
        with TemporaryDirectory(dir=directory) as scratch:
            store = store_type(Path(scratch) / "history.sqlite3", indexes, measure_writes=True)
            store.rebuild_derived()
            yield store


def benchmark_history(directory, encoder, messages, question, groups, irrelevant, dependencies):
    started = perf_counter()
    with open_store(directory, encoder, len(messages)) as store:
        indexed = perf_counter()
        store.ingest(messages)
        ingestion = {
            "schema_ms": (indexed - started) * 1000,
            "guarded_ingestion_ms": (perf_counter() - indexed) * 1000,
            "source_and_fts_ms": store.last_source_ms,
            **{f"{k}_ms": v for k, v in store.derived.last_update_ms.items()},
        }
        result = evaluate(store, question, groups, irrelevant, dependencies)
    return {**result, "ingestion": ingestion, "wall_ms": (perf_counter() - started) * 1000}


def config_manifest():
    return {name: asdict(config) for name, config in CONFIGS.items()}


class Checkpoints:
    def __init__(self, root, population, track, plan_hash):
        self.plan_hash = plan_hash
        self.sealed = population == "B"
        self.directory = root / ("sealed" if self.sealed else "discovery") / track
        self.directory.mkdir(parents=True, exist_ok=True)

    def completed(self, identity, expected):
        path = self.directory / f"{identity}.json"
        if not path.exists():
            return False
        receipt = read(path)
        if receipt["plan"] != self.plan_hash or receipt["cases"] != list(expected):
            raise ValueError(f"Checkpoint {identity} has a different plan or case inventory.")
        if self.sealed:
            if set(receipt) != {"plan", "cases", "sha256"}:
                raise ValueError("Sealed completion receipt contains unexpected fields.")
            if digest(path.with_suffix(".dpapi")) != receipt["sha256"]:
                raise ValueError("Sealed payload hash mismatch.")
        else:
            if set(receipt["records"]) != set(expected):
                raise ValueError("Discovery checkpoint missing cases.")
        return True

    def save(self, identity, expected, records):
        import json

        if list(records) != list(expected):
            raise ValueError("Cannot checkpoint an incomplete batch.")
        path = self.directory / f"{identity}.json"
        receipt = {"plan": self.plan_hash, "cases": list(expected)}
        if self.sealed:
            cipher = windows_seal(json.dumps(records, ensure_ascii=False).encode("utf-8"))
            blob = path.with_suffix(".dpapi")
            temporary = blob.with_suffix(".partial")
            temporary.write_bytes(cipher)
            temporary.replace(blob)
            receipt["sha256"] = digest(blob)
        else:
            receipt["records"] = records
        write_json(path, receipt)
