"""Live CPU index, matching Compression comparator, and measured prototype query."""

import re
from time import perf_counter

import numpy as np

from llm_memory_lab.assembly import assemble_provenance, available_sources
from llm_memory_lab.derived import DerivedIndexes
from llm_memory_lab.iteration8_thresholds import expand, fts_rows
from llm_memory_lab.iteration11_rules import compression_boundaries, original_admission
from llm_memory_lab.iteration12 import char_measure
from llm_memory_lab.memory import broad_expression, literal_fts, search_terms, surface_anchors
from llm_memory_lab.store import SOURCE_COLUMNS, Message, MessageStore

from .engine import CAP, DIM, Frame, select, tokens, unit


def stock(db, question, channels, calibration):
    scores, eligible = original_admission(channels, calibration)
    end = compression_boundaries(channels, scores, eligible)["compression"]
    bundles, _ = expand(db, eligible[:end], True, {})
    sources = available_sources(bundles)
    assembled = assemble_provenance(question, bundles, CAP, measure=char_measure(question, sources))
    return [m.id for m in assembled.evidence]


class Engine:
    def __init__(self, path, encoder):
        self.encoder = encoder
        self.store = MessageStore(path, DerivedIndexes(graph=True, encoder=encoder))
        with self.store.snapshot() as db:
            derived = db.execute(
                "SELECT 1 FROM sqlite_master WHERE name='memory_index_state'"
            ).fetchone()
        if not derived:
            self.store.rebuild_derived()

    def extend(self, items):
        self.store.ingest(items)

    def query(
        self,
        question,
        model,
        calibration,
        *,
        baseline=True,
        stock_incumbent=None,
        use_pairs=True,
        retain=False,
    ):
        """Stock comparison is separately timed. The standalone selector does not need it."""
        times = {}
        with self.store.snapshot() as db:
            start = perf_counter()
            q_spans = self.encoder.encode([question.text])[0]
            q_matrix = np.frombuffer(b"".join(s.vector for s in q_spans), "<f4").reshape(-1, DIM)
            q_vector = unit([s.vector for s in q_spans])
            times["query_encoding_ms"] = (perf_counter() - start) * 1000
            start = perf_counter()
            terms = search_terms(question.text)
            broad = [
                (seq, score) for seq, _, score in fts_rows(db, broad_expression(terms), ranked=True)
            ]
            best = -broad[0][1] if broad else 0
            lexical = {seq: -s / best if best else 1.0 for seq, s in broad}
            anchors = {}
            for phrase in surface_anchors(question.text):
                matches = list(fts_rows(db, literal_fts(phrase), ranked=False))
                if len(matches) == 1:
                    anchors[matches[0][0]] = 1.0
            times["fts_and_anchors_ms"] = (perf_counter() - start) * 1000
            start = perf_counter()
            history, sequences = [], []
            for row in db.execute(
                f"SELECT sequence,{SOURCE_COLUMNS} FROM messages ORDER BY sequence"
            ):
                sequences.append(row[0])
                history.append(Message(*row[1:]))
            if not sequences:
                raise ValueError("Use a nonempty research history")
            offsets = {seq: i for i, seq in enumerate(sequences)}
            vectors = np.zeros((len(history), DIM), dtype="f")
            dense = np.full(len(history), -np.inf, dtype="f")
            pending = db.execute("SELECT source, vector FROM memory_vectors ORDER BY source, start")
            spans = 0
            while block := pending.fetchmany(512):
                v = np.frombuffer(b"".join(row[1] for row in block), "<f4").reshape(-1, DIM)
                i = np.asarray([offsets[seq] for seq, _ in block])
                spans += len(block)
                score = (v @ q_matrix.T).max(axis=1)
                if np.all(i[1:] != i[:-1]):
                    vectors[i] += v
                    dense[i] = np.maximum(dense[i], score)
                else:
                    np.add.at(vectors, i, v)
                    np.maximum.at(dense, i, score)
            if not np.isfinite(dense).all():
                raise ValueError("Indexed originals are missing embeddings")
            vectors /= np.maximum(np.linalg.norm(vectors, axis=1, keepdims=True), 1e-8)
            times["database_and_vector_scan_ms"] = (perf_counter() - start) * 1000
            previous = stock_incumbent
            if baseline:
                start = perf_counter()
                channels = {
                    "bm25": lexical,
                    "anchors": anchors,
                    "semantic": dict(zip(sequences, dense.tolist(), strict=True)),
                }
                previous = stock(db, question, channels, calibration)
                times["stock_compression_ms"] = (perf_counter() - start) * 1000
            start = perf_counter()
            words = tokens(question.text)
            # The fixed feature is lexical overlap. FTS evidence remains separately measured.
            overlap = np.asarray(
                [len(words & tokens(m.text)) / max(1, len(words)) for m in history], dtype="f"
            )
            frame = Frame(question, history, vectors, q_vector, overlap)
            times["frame_ms"] = (perf_counter() - start) * 1000
            ids, payload, trace = select(
                frame, model, previous or (), use_pairs=use_pairs, retain=retain
            )
        return {
            "ids": ids,
            "payload": payload,
            "baseline_ids": previous,
            "times_ms": times,
            "span_count": spans,
            "fts_count": len(lexical),
            "trace": trace,
        }


def filler(i):
    # Large deterministic stress family with repeated vocabulary, distinct dates,
    # and many similar experiences. Each indexed original has unique text.
    nouns = ("bench", "room", "route", "badge", "request", "studio", "repair", "delivery")
    noun = nouns[i % len(nouns)]
    minute = 5 + i % 50
    return Message(
        f"bulk-{i}",
        f"bulk-episode-{i // 16}",
        "2025-09-01",
        "user",
        f"Repair log {i}. The {noun} is on the east side. "
        f"It takes {minute} minutes to carry out the usual inspection.",
    )


def dense_filler(i):
    return Message(
        f"dense-{i}",
        f"dense-episode-{i // 7}",
        "2026-01-12",
        "user",
        f"Parcel depot schedule {i}: We moved the afternoon pickup at "
        f"Dock {i % 113} from {i % 11 + 1} to {i % 11 + 2}. "
        "The earlier delivery window is closed; check the reference before calling.",
    )


def safe_name(name):
    if not re.fullmatch(r"[-A-Za-z0-9_]+", name):
        raise ValueError("Use an isolated simple artifact name")
    return name
