"""Append-only source messages and the inference boundary for one database."""

import json
import sqlite3
from contextlib import closing, contextmanager
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from time import perf_counter_ns
from typing import TYPE_CHECKING
from uuid import uuid4

if TYPE_CHECKING:
    from .derived import DerivedIndexes


class MemoryBlocked(RuntimeError):
    pass


@dataclass(frozen=True)
class Message:
    id: str
    conversation_id: str
    timestamp: str
    role: str
    text: str
    model: str | None = None
    reply_to: str | None = None

    @classmethod
    def new(
        cls,
        conversation_id: str,
        role: str,
        text: str,
        model: str | None = None,
        reply_to: str | None = None,
    ) -> "Message":
        return cls(
            uuid4().hex, conversation_id, datetime.now(UTC).isoformat(), role, text, model, reply_to
        )


SOURCE_COLUMNS = "id, conversation_id, timestamp, role, text, model, reply_to"


class MessageStore:
    _ROLE_CHECK = "role IN ('user', 'assistant')"
    _MODEL_CHECK = """(role = 'assistant' AND COALESCE(length(trim(model)), 0) > 0)
                   OR (role = 'user' AND model IS NULL)"""

    def __init__(
        self,
        path: Path,
        derived: "DerivedIndexes | None" = None,
        *,
        measure_writes: bool = False,
    ):
        self.path = path
        self.derived = derived
        self.measure_writes = measure_writes
        self.last_source_ms = None
        path.parent.mkdir(parents=True, exist_ok=True)
        with closing(self._connect()) as db:
            initialized = db.execute(
                "SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = 'inference_state'"
            ).fetchone()
            if not initialized:
                db.executescript(f"""
                    BEGIN IMMEDIATE;
                    CREATE TABLE IF NOT EXISTS messages (
                        sequence INTEGER PRIMARY KEY,
                        id TEXT UNIQUE NOT NULL,
                        conversation_id TEXT NOT NULL,
                        timestamp TEXT NOT NULL,
                        role TEXT NOT NULL CHECK ({self._ROLE_CHECK}),
                        text TEXT NOT NULL,
                        model TEXT,
                        CHECK ({self._MODEL_CHECK})
                    );
                    CREATE INDEX IF NOT EXISTS messages_by_conversation
                        ON messages (conversation_id, sequence);
                    CREATE TABLE IF NOT EXISTS inference_runs (
                        id TEXT PRIMARY KEY NOT NULL REFERENCES messages(id),
                        diagnostics TEXT NOT NULL
                    );
                    CREATE TABLE IF NOT EXISTS inference_state (
                        slot INTEGER PRIMARY KEY CHECK (slot = 1),
                        pending_id TEXT REFERENCES messages(id)
                    );
                    INSERT OR IGNORE INTO inference_state (slot) VALUES (1);
                    COMMIT;
                """)
            indexed = db.execute(
                "SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = 'message_search'"
            ).fetchone()
        if not indexed:
            with self._write() as db:
                self._initialize_index(db)

    def _connect(self) -> sqlite3.Connection:
        return sqlite3.connect(self.path)

    @staticmethod
    def _initialize_index(db: sqlite3.Connection) -> None:
        if db.execute(
            "SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = 'message_search'"
        ).fetchone():
            return
        if not any(row[1] == "reply_to" for row in db.execute("PRAGMA table_info(messages)")):
            db.execute("ALTER TABLE messages ADD COLUMN reply_to TEXT REFERENCES messages(id)")
        db.execute("CREATE INDEX IF NOT EXISTS messages_by_reply ON messages (reply_to, sequence)")
        db.execute(
            "CREATE VIRTUAL TABLE message_search USING fts5("
            "text, content='messages', content_rowid='sequence')"
        )
        db.execute("""
            CREATE TRIGGER IF NOT EXISTS index_source_message AFTER INSERT ON messages BEGIN
                INSERT INTO message_search(rowid, text) VALUES (new.sequence, new.text);
            END
        """)
        db.execute("INSERT INTO message_search(message_search) VALUES ('rebuild')")

    def rebuild_index(self) -> None:
        with self._write() as db:
            db.execute("INSERT INTO message_search(message_search) VALUES ('rebuild')")

    def rebuild_derived(self) -> None:
        if self.derived is None:
            raise ValueError("Configure derived indexes before rebuilding them.")
        with self._write() as db:
            self.derived.rebuild(db)

    @contextmanager
    def snapshot(self):
        if self.derived is not None:
            # Retain the same exclusive writer reservation used for inference entry.
            with self._write() as db:
                db.execute("PRAGMA query_only = ON")
                yield db
            return
        with closing(self._connect()) as db, db:
            db.execute("PRAGMA query_only = ON")
            db.execute("BEGIN")
            yield db

    @contextmanager
    def _write(self, *, completing: str | None = None):
        with closing(self._connect()) as db, db:
            db.execute("PRAGMA foreign_keys = ON")
            db.execute("BEGIN IMMEDIATE")
            (pending,) = db.execute(
                "SELECT pending_id FROM inference_state WHERE slot = 1"
            ).fetchone()
            if pending != completing:
                raise MemoryBlocked(
                    "Memory writes are blocked while inference is active or completion is unknown. "
                    "Establish backend idleness before recovery."
                )
            if self.derived is not None:
                db.create_function("memory_index_profile", 0, lambda: self.derived.profile)
            yield db

    @staticmethod
    def _insert(db: sqlite3.Connection, message: Message) -> int:
        if (
            message.reply_to is not None
            and not db.execute(
                "SELECT 1 FROM messages WHERE id = ? AND conversation_id = ?",
                (message.reply_to, message.conversation_id),
            ).fetchone()
        ):
            raise ValueError("A reply must reference an earlier source in the same conversation.")
        cursor = db.execute(
            "INSERT INTO messages (" + SOURCE_COLUMNS + ") VALUES (?, ?, ?, ?, ?, ?, ?)",
            (
                message.id,
                message.conversation_id,
                message.timestamp,
                message.role,
                message.text,
                message.model,
                message.reply_to,
            ),
        )
        return cursor.lastrowid

    def _append(self, db: sqlite3.Connection, message: Message) -> None:
        sequence = self._insert(db, message)
        if self.derived is not None:
            self.derived.update(db, [(sequence, message)])

    def append(self, message: Message) -> None:
        with self._write() as db:
            self._append(db, message)

    def ingest(self, messages: list[Message]) -> None:
        """Ingest a chronological batch atomically, accepting identical replay records."""
        with self._write() as db:
            added = []
            start = perf_counter_ns() if self.measure_writes else 0
            for message in messages:
                existing = db.execute(
                    f"SELECT {SOURCE_COLUMNS} FROM messages WHERE id = ?", (message.id,)
                ).fetchone()
                if existing is None:
                    sequence = self._insert(db, message)
                    if self.derived is not None:
                        added.append((sequence, message))
                elif Message(*existing) != message:
                    raise ValueError(f"Conflicting immutable source ID {message.id!r}.")
            if self.measure_writes:
                self.last_source_ms = (perf_counter_ns() - start) / 1_000_000
            if self.derived is not None and added:
                self.derived.update(db, added)

    def messages(self, conversation_id: str) -> list[Message]:
        with closing(self._connect()) as db:
            rows = db.execute(
                f"SELECT {SOURCE_COLUMNS} FROM messages "
                "WHERE conversation_id = ? ORDER BY sequence",
                (conversation_id,),
            )
            return [Message(*row) for row in rows]

    def _start_answer(self, user_message: Message) -> None:
        # Commit the source and durable barrier together before making the HTTP request.
        with self._write() as db:
            self._append(db, user_message)
            db.execute(
                "UPDATE inference_state SET pending_id = ? WHERE slot = 1", (user_message.id,)
            )

    def _finish_answer(
        self, user_message_id: str, assistant_message: Message | None, diagnostics: dict
    ) -> None:
        with self._write(completing=user_message_id) as db:
            if assistant_message is not None:
                self._append(db, assistant_message)
            db.execute(
                "INSERT INTO inference_runs (id, diagnostics) VALUES (?, ?)",
                (user_message_id, json.dumps(diagnostics)),
            )
            db.execute("UPDATE inference_state SET pending_id = NULL WHERE slot = 1")


def verify_fts5() -> None:
    with closing(sqlite3.connect(":memory:")) as db:
        db.execute("CREATE VIRTUAL TABLE probe USING fts5(body)")
        db.execute("INSERT INTO probe VALUES (?)", ("memory evidence",))
        match = db.execute("SELECT body FROM probe WHERE probe MATCH ?", ("evidence",)).fetchone()
        if match != ("memory evidence",):
            raise RuntimeError("FTS5 returned an unexpected result.")
