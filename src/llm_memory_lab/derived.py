"""Guarded, rebuildable discourse associations and source span vectors."""

import json
import re
import sqlite3
from dataclasses import dataclass
from time import perf_counter_ns
from typing import Protocol

from .store import SOURCE_COLUMNS, Message

GRAPH_VERSION = "provisional-discourse-v1"
LOOKBACK = 4
ENCODE_BATCH = 32
CUE = re.compile(r"^\s*(it|they|this|that|these|those|because|the reason was)\b", re.I)


@dataclass(frozen=True)
class SpanVector:
    start: int
    end: int
    vector: bytes


class Encoder(Protocol):
    signature: str
    dimensions: int

    def encode(self, texts: list[str]) -> list[list[SpanVector]]: ...

    def cosine(self, query: bytes, vectors: list[bytes]) -> list[float]: ...


class DerivedIndexError(ValueError):
    pass


SCHEMA = (
    """CREATE TABLE IF NOT EXISTS memory_index_state(
         slot INTEGER PRIMARY KEY CHECK(slot = 1), profile TEXT NOT NULL,
         last_sequence INTEGER NOT NULL, edges INTEGER NOT NULL, vectors INTEGER NOT NULL)""",
    """CREATE TABLE IF NOT EXISTS memory_edges(
         newer INTEGER REFERENCES messages(sequence), older INTEGER REFERENCES messages(sequence),
         kind TEXT NOT NULL, version TEXT NOT NULL, strength REAL NOT NULL,
         cue_start INTEGER NOT NULL, cue_end INTEGER NOT NULL, cue TEXT NOT NULL,
         CHECK(newer > older), PRIMARY KEY(newer, older)) WITHOUT ROWID""",
    "CREATE INDEX IF NOT EXISTS memory_edges_older ON memory_edges(older, newer)",
    """CREATE TABLE IF NOT EXISTS memory_vectors(
         source INTEGER REFERENCES messages(sequence), start INTEGER, end INTEGER NOT NULL,
         vector BLOB NOT NULL, CHECK(start >= 0 AND end >= start),
         PRIMARY KEY(source, start)) WITHOUT ROWID""",
    """CREATE TRIGGER IF NOT EXISTS memory_require_profile BEFORE INSERT ON messages
         WHEN memory_index_profile() IS NOT (SELECT profile FROM memory_index_state WHERE slot = 1)
         BEGIN SELECT RAISE(ABORT, 'Use the configured derived index to record sources'); END""",
)


class DerivedIndexes:
    def __init__(self, *, graph: bool = False, encoder: Encoder | None = None):
        self.graph = graph
        self.encoder = encoder
        self.profile = json.dumps(
            {
                "graph": GRAPH_VERSION if graph else None,
                "encoder": [encoder.signature, encoder.dimensions] if encoder else None,
            },
            sort_keys=True,
        )
        self.last_update_ms = {"association": 0.0, "embedding": 0.0}

    def _guard(self, db: sqlite3.Connection) -> None:
        try:
            profile = db.execute("SELECT memory_index_profile()").fetchone()[0]
        except sqlite3.OperationalError:
            raise DerivedIndexError(
                "Derived processing requires a guarded store connection."
            ) from None
        if profile != self.profile:
            raise DerivedIndexError("Derived index profile does not match this connection.")

    def _state(self, db: sqlite3.Connection) -> tuple:
        self._guard(db)
        try:
            state = db.execute(
                "SELECT profile, last_sequence, edges, vectors FROM memory_index_state WHERE slot=1"
            ).fetchone()
        except sqlite3.OperationalError as exc:
            if "no such table" not in str(exc):
                raise
            state = None
        if not state or state[0] != self.profile:
            raise DerivedIndexError("Derived indexes are missing or incompatible. Rebuild them.")
        return state

    def verify(self, db: sqlite3.Connection) -> None:
        _, last, edges, vectors = self._state(db)
        try:
            counts = db.execute("""
                SELECT COALESCE((SELECT max(sequence) FROM messages), 0),
                       (SELECT count(*) FROM memory_edges),
                       (SELECT count(*) FROM memory_vectors)
            """).fetchone()
        except sqlite3.OperationalError as exc:
            if "no such table" not in str(exc):
                raise
            raise DerivedIndexError("A derived index is missing. Rebuild it.") from None
        if counts != (last, edges, vectors):
            raise DerivedIndexError("A derived index is stale or incomplete. Rebuild it.")

    def rebuild(self, db: sqlite3.Connection) -> None:
        self._guard(db)
        for sql in SCHEMA:
            db.execute(sql)
        db.execute("DELETE FROM memory_edges")
        db.execute("DELETE FROM memory_vectors")
        db.execute(
            "INSERT OR REPLACE INTO memory_index_state VALUES (1, ?, 0, 0, 0)", (self.profile,)
        )
        rows = db.execute(f"SELECT sequence, {SOURCE_COLUMNS} FROM messages ORDER BY sequence")
        while batch := rows.fetchmany(ENCODE_BATCH):
            self.update(db, [(row[0], Message(*row[1:])) for row in batch])

    def update(self, db: sqlite3.Connection, sources: list[tuple[int, Message]]) -> None:
        _, last, _, _ = self._state(db)
        if sources[0][0] != last + 1:
            raise DerivedIndexError("Derived index is behind the source log. Rebuild it.")
        start = perf_counter_ns()
        edges = self._link(db, sources) if self.graph else 0
        association_ms = (perf_counter_ns() - start) / 1_000_000 if self.graph else 0.0
        start = perf_counter_ns()
        vectors = self._embed(db, sources, self.encoder) if self.encoder else 0
        embedding_ms = (perf_counter_ns() - start) / 1_000_000 if self.encoder else 0.0
        db.execute(
            """UPDATE memory_index_state SET last_sequence=?, edges=edges+?, vectors=vectors+?
               WHERE slot=1""",
            (sources[-1][0], edges, vectors),
        )
        self.last_update_ms = {"association": association_ms, "embedding": embedding_ms}

    @staticmethod
    def _link(db: sqlite3.Connection, sources: list[tuple[int, Message]]) -> int:
        count = 0
        for sequence, message in sources:
            cue = CUE.match(message.text)
            if cue is None or message.reply_to is not None:
                continue
            elders = db.execute(
                """SELECT sequence FROM messages WHERE conversation_id=? AND sequence<?
                   ORDER BY sequence DESC LIMIT ?""",
                (message.conversation_id, sequence, LOOKBACK),
            )
            for distance, (older,) in enumerate(elders, 1):
                db.execute(
                    "INSERT INTO memory_edges VALUES (?,?,?,?,?,?,?,?)",
                    (
                        sequence,
                        older,
                        "possible_continuation",
                        GRAPH_VERSION,
                        1 / distance,
                        cue.start(1),
                        cue.end(1),
                        cue.group(1),
                    ),
                )
                count += 1
        return count

    @staticmethod
    def _embed(db: sqlite3.Connection, sources: list[tuple[int, Message]], encoder: Encoder) -> int:
        count = 0
        for position in range(0, len(sources), ENCODE_BATCH):
            batch = sources[position : position + ENCODE_BATCH]
            vectors = encoder.encode([message.text for _, message in batch])
            for (sequence, message), spans in zip(batch, vectors, strict=True):
                offset = 0
                if not spans:
                    raise DerivedIndexError("Encoder returned no source spans.")
                for span in spans:
                    if (
                        span.start != offset
                        or not span.start <= span.end <= len(message.text)
                        or len(span.vector) != 4 * encoder.dimensions
                    ):
                        raise DerivedIndexError(
                            "Encoder returned incompatible spans or dimensions."
                        )
                    db.execute(
                        "INSERT INTO memory_vectors VALUES (?,?,?,?)",
                        (sequence, span.start, span.end, span.vector),
                    )
                    offset = span.end
                    count += 1
                if offset != len(message.text):
                    raise DerivedIndexError("Encoder omitted part of a source.")
        return count
