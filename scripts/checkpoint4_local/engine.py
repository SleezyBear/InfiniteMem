"""Label-free engines and their wire formats."""

import math
import sqlite3
from contextlib import closing, contextmanager
from dataclasses import asdict, fields
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter
from uuid import uuid4

import psutil

from llm_memory_lab.assembly import assemble_provenance, available_sources
from llm_memory_lab.checkpoint4_eval import (
    BUDGET,
    GATES,
    POLICIES,
    Evidence,
    capture,
    retrieve_panel,
)
from llm_memory_lab.derived import DerivedIndexes
from llm_memory_lab.experimental import retrieve_for_policy
from llm_memory_lab.external_data import ExternalStore
from llm_memory_lab.iteration8_nolima import DocumentStore
from llm_memory_lab.iteration8_runner import BatchEncoder, CachedModelBatches
from llm_memory_lab.iteration8_thresholds import enumerate_candidates, expand
from llm_memory_lab.iteration9_scoring import original_channels
from llm_memory_lab.iteration10_admission import CUTOFF, corrected_scores, ranked
from llm_memory_lab.iteration11_rules import compression_boundaries, original_admission
from llm_memory_lab.iteration12 import char_measure
from llm_memory_lab.iteration12_packing import pack_rescue
from llm_memory_lab.memory import RetrievalConfig, Source, _serialize, assemble
from llm_memory_lab.store import Message

HARD = GATES["ram_hard_ceiling_bytes"]
MESSAGE_FIELDS = {f.name for f in fields(Message)}
EVIDENCE_FIELDS = {f.name for f in fields(Evidence)}


class ResourceLimit(Exception):
    pass


def peak(process=None):
    info = (process or psutil.Process()).memory_info()
    return getattr(info, "peak_wset", info.rss)


def guard_peak(value):
    if value > HARD:
        raise ResourceLimit
    return value


@contextmanager
def store_for(root, document, encoder, size):
    base = DocumentStore if document else ExternalStore
    indexes = DerivedIndexes(graph=encoder is not None, encoder=encoder)
    if size <= 3000:
        uri = f"file:checkpoint4-{uuid4().hex}?mode=memory&cache=shared"

        class ScratchStore(base):
            def _connect(self):
                return sqlite3.connect(uri, uri=True)

        with closing(sqlite3.connect(uri, uri=True)):
            store = ScratchStore(root / "unused.sqlite3", indexes, measure_writes=True)
            store.rebuild_derived()
            yield store
    else:
        with TemporaryDirectory(dir=root) as scratch:
            store = base(Path(scratch) / "history.sqlite3", indexes, measure_writes=True)
            store.rebuild_derived()
            yield store


def single(store, question, calibration, name):
    start = perf_counter()
    with store.snapshot() as db:
        if name == "production":
            config = RetrievalConfig()
            found = retrieve_for_policy(db, question, config, store.derived)
            return capture(found.bundles, assemble(question, found.bundles, BUDGET), start)
        candidate = enumerate_candidates(store, db, question)
        channels = original_channels(
            {key: getattr(candidate, key) for key in ("bm25", "anchors", "semantic")}
        )
        scores, order = original_admission(channels, calibration)
        primary = 0
        if name != "control":
            primary = compression_boundaries(channels, scores, order)["compression"]
            order = order[:primary]
        if name == "corrected":
            corrected = corrected_scores(channels, calibration, scores)
            order += [seq for seq in ranked(scores) if scores[seq] < CUTOFF <= corrected[seq]]
        bundles, _ = expand(db, order, True, {})
        measure = char_measure(question, available_sources(bundles))
        assembly = (
            pack_rescue(question, bundles, BUDGET, primary, "tiered", measure=measure)
            if name == "corrected"
            else assemble_provenance(question, bundles, BUDGET, measure=measure)
        )
        return capture(bundles, assembly, start)


def message(row):
    if (
        not isinstance(row, dict)
        or row.keys() != MESSAGE_FIELDS
        or any(type(row[k]) is not str for k in MESSAGE_FIELDS - {"model", "reply_to"})
        or any(row[k] is not None and type(row[k]) is not str for k in ("model", "reply_to"))
    ):
        raise ValueError("Invalid message schema")
    return Message(**row)


def request(row):
    if row.keys() != {"messages", "question"} or not isinstance(row["messages"], list):
        raise ValueError("Invalid retrieval request")
    question = message(row["question"])
    if question.role != "user":
        raise ValueError("Invalid query role")
    return list(map(message, row["messages"])), question


def wire(messages, question):
    return dict(messages=[asdict(m) for m in messages], question=asdict(question))


def cold(payload, calibration, path, encoder_factory=CachedModelBatches):
    if (
        payload.keys() != {"document", "request", "policy", "ingest_ends", "store_size"}
        or payload["policy"] not in POLICIES
    ):
        raise ValueError("Invalid resource request")
    if type(payload["document"]) is not bool:
        raise ValueError("Invalid source mode")
    messages, question = request(payload["request"])
    ends, size = payload["ingest_ends"], payload["store_size"]
    if (
        not isinstance(ends, (list, tuple))
        or not ends
        or any(type(end) is not int for end in ends)
        or any(end <= start for start, end in zip((0, *ends[:-1]), ends, strict=True))
        or ends[-1] != len(messages)
        or type(size) is not int
        or size < len(messages)
    ):
        raise ValueError("Invalid registered profiling prefix boundaries")
    started = perf_counter()
    name = payload["policy"]
    encoder = None if name == "production" else BatchEncoder(encoder_factory(), capacity=96)
    with store_for(path, payload["document"], encoder, size) as store:
        for start, end in zip((0, *ends[:-1]), ends, strict=True):
            store.ingest(messages[start:end])
        result = single(store, question, calibration, name)
        elapsed = (perf_counter() - started) * 1000
    return dict(evidence=asdict(result), milliseconds=elapsed, peak_bytes=guard_peak(peak()))


def panel_stream(channel, calibration, scratch, encoder_factory=CachedModelBatches):
    encoder = None
    while True:
        command = channel.receive()
        if command == {"op": "finished"}:
            guard_peak(peak())
            channel.send({"state": "finished"})
            return
        if command.keys() != {"op", "document", "size"} or command["op"] != "batch":
            raise ValueError("Invalid batch request")
        document, size = command["document"], command["size"]
        if type(document) is not bool or type(size) is not int or size <= 0:
            raise ValueError("Invalid history scope")
        if encoder is None:
            encoder = BatchEncoder(encoder_factory(), capacity=96)
        cursor = 0
        with store_for(scratch, document, encoder, size) as store:
            while True:
                row = channel.receive()
                if row == {"op": "close"}:
                    if cursor != size:
                        raise ValueError("Incomplete batch scope")
                    break
                messages, question = request(row)
                cursor += len(messages)
                if cursor > size or not cursor:
                    raise ValueError("Invalid historical prefix")
                if messages:
                    store.ingest(messages)
                outcomes, _ = retrieve_panel(store, question, calibration)
                channel.send(
                    {
                        "outcomes": {n: asdict(v) for n, v in outcomes.items()},
                        "peak_bytes": guard_peak(peak()),
                    }
                )
        channel.send({"state": "closed", "peak_bytes": guard_peak(peak())})


def positive(value):
    return type(value) in (int, float) and math.isfinite(value) and value > 0


def verified_evidence(row, case):
    if not isinstance(row, dict) or row.keys() != EVIDENCE_FIELDS:
        raise ValueError("Invalid engine outcome")
    original = {m.id: Source(i, m) for i, m in enumerate(case.messages, 1)}
    for k in ("seeds", "expanded", "packed"):
        ids = row[k]
        if (
            not isinstance(ids, list)
            or any(type(key) is not str for key in ids)
            or len(ids) != len(set(ids))
            or not set(ids) <= original.keys()
        ):
            raise ValueError("Invalid evidence scope")
        row[k] = tuple(ids)
    if not (set(row["seeds"]) | set(row["packed"])) <= set(row["expanded"]):
        raise ValueError("Inconsistent delivery scope")
    packed = {i: original[i] for i in row["packed"]}
    _, prompt = _serialize(case.question, packed)
    if (
        any(type(row[k]) is not int or row[k] < 0 for k in ("chars", "bytes", "omitted"))
        or row["chars"] != len(prompt)
        or row["bytes"] != len(prompt.encode("utf-8"))
        or row["omitted"] != len(row["expanded"]) - len(packed)
        or not positive(row["pipeline_ms"])
    ):
        raise ValueError("Inconsistent delivery metrics")
    return Evidence(**row)
