"""Research-only cache of query-independent projected original tokens."""

import json
import sqlite3
from contextlib import closing
from hashlib import sha256
from pathlib import Path
from sys import getsizeof
from time import perf_counter

import numpy as np

from research.context_selection.data import digest

from .requirement_binding import (
    TOKENIZER,
    WIDTH,
    NumpyOps,
    binding_scores,
    originals_for,
    request_metadata,
)


def source_identity(original):
    # The encoder text depends on these fields. Routing and live reply metadata
    # are applied after loading and are never stored in these records.
    fields = original.timestamp, original.role, original.text
    return sha256(json.dumps(fields, ensure_ascii=False).encode()).hexdigest()


class ContiguousTokens(NumpyOps):
    """Reduce contiguous original-token runs without indexed element additions."""

    @staticmethod
    def grouped_tokens(scores, tokens, owners, count):
        lengths = np.bincount(owners, minlength=count)
        if len(lengths) != count or np.any(lengths == 0) or np.any(owners[1:] < owners[:-1]):
            raise ValueError("Projected tokens are not ordered by original")
        starts = np.cumsum(lengths) - lengths
        maxima = np.maximum.reduceat(scores, starts, axis=1)
        mass = np.exp(scores - maxima[:, owners])
        totals = np.add.reduceat(mass, starts, axis=1)
        attention = mass / totals[:, owners]
        return np.stack([
            np.add.reduceat(weight[:, None] * tokens, starts, axis=0)
            for weight in attention
        ])


class OriginalRepresentations:
    """Derived output in a separate local database, bound to encoder and projection."""

    def __init__(self, path, model, artifact, head, *, ops=NumpyOps, mapped_reads=False,
                 compact=False, resident_bytes=0):
        self.model = model
        self.path = path
        self.ops = ops
        self.mapped_reads = mapped_reads
        self.storage = np.dtype("i1" if compact else "<f4")
        self.resident_limit = resident_bytes
        self.resident = {}
        self.resident_payload = 0
        identity = {
            "encoder_sha256": digest(artifact),
            "projection_sha256": sha256(model.weights["tokens"].tobytes()).hexdigest(),
            "head_sha256": digest(head),
            "tokenizer_sha256": digest(TOKENIZER),
            "input": "independent-original-role-and-timestamp-v1",
            "window": model.tokenizer.window,
            "dtype": self.storage.str,
        }
        if compact:
            identity["quantization"] = "round-to-nearest-times-127-v1"
        if model.encoder.lookup is not None:
            identity["lookup_sha256"] = digest(Path(model.encoder.lookup.filename))
        self.identity = json.dumps(identity, sort_keys=True)
        with closing(sqlite3.connect(path)) as db, db:
            db.execute("CREATE TABLE IF NOT EXISTS binding_identity (value TEXT NOT NULL)")
            db.execute(
                "CREATE TABLE IF NOT EXISTS projected_originals ("
                "id TEXT PRIMARY KEY, source TEXT NOT NULL, projection BLOB NOT NULL)",
            )
            identities = db.execute("SELECT value FROM binding_identity").fetchall()
            if not identities:
                db.execute("INSERT INTO binding_identity VALUES (?)", (self.identity,))
            elif identities != [(self.identity,)]:
                raise ValueError("Derived token cache belongs to a different encoder or projection")
        if resident_bytes:
            with closing(self.open_reader()) as db:
                for record in db.execute("SELECT id, source, projection FROM projected_originals"):
                    if not self.keep_resident(*record):
                        break

    def open_reader(self):
        uri = self.path.resolve().as_uri() + "?mode=ro"
        db = sqlite3.connect(uri, uri=True)
        if self.mapped_reads:
            db.execute("PRAGMA mmap_size = 268435456")
        return db

    def keep_resident(self, identity, source, data):
        def allocation(key, record):
            return getsizeof(key) + getsizeof(record) + sum(map(getsizeof, record))

        if not self.resident_limit:
            return False
        record = (source, data)
        existing = self.resident.get(identity)
        change = allocation(identity, record) - (allocation(identity, existing) if existing else 0)
        # Reserve room for the dictionary's next allocation before retaining bytes.
        if self.resident_payload + change + 2 * getsizeof(self.resident) > self.resident_limit:
            return False
        self.resident[identity] = record
        self.resident_payload += change
        return True

    def stored(self, values):
        if self.storage == np.dtype("i1"):
            values = np.rint(values * np.float32(127))
        return values.astype(self.storage, copy=False).tobytes()

    def projected(self, data):
        values = np.frombuffer(data, dtype=self.storage).reshape(-1, WIDTH)
        if self.storage == np.dtype("i1"):
            return values.astype(np.float32) / np.float32(127)
        return values

    def _encode_uncached(self, originals):
        records = [self.model.tokenizer.record(message) for message in originals]
        chunks = [part for record in records for part in record]
        encoded = [None] * len(chunks)
        for inputs, order in self.model.tokenizer.batches(chunks):
            values = self.model.encoder.run_hidden(inputs)
            for row, (position, stop) in enumerate(order):
                encoded[position] = np.tanh(values[row, 1:stop] @ self.model.weights["tokens"])
        start = 0
        for record in records:
            end = start + len(record)
            yield np.concatenate(encoded[start:end])
            start = end

    def extend(self, originals):
        new_resident = []
        with closing(sqlite3.connect(self.path)) as db, db:
            # Use bounded write batches. Each batch first checks available derived
            # records, then publishes replacements within the same transaction.
            for start in range(0, len(originals), 64):
                batch = originals[start:start + 64]
                pending = []
                for message in batch:
                    source = source_identity(message)
                    before = db.execute(
                        "SELECT source FROM projected_originals WHERE id = ?", (message.id,),
                    ).fetchone()
                    if before != (source,):
                        pending.append((message, source))
                projected = self._encode_uncached([message for message, _ in pending])
                records = [
                    (message.id, source, self.stored(values))
                    for (message, source), values in zip(pending, projected, strict=True)
                ]
                db.executemany(
                    "INSERT INTO projected_originals VALUES (?, ?, ?) "
                    "ON CONFLICT(id) DO UPDATE SET source=excluded.source,"
                    "projection=excluded.projection",
                    records,
                )
                if self.resident_limit:
                    new_resident.extend(records)
        for record in new_resident:
            self.keep_resident(*record)

    def get(self, history):
        identities = {m.id: source_identity(m) for m in history}
        values = {mid: self.resident[mid] for mid, identity in identities.items()
                  if self.resident.get(mid, (None,))[0] == identity}
        lookup = [mid for mid in identities if mid not in values]
        if lookup:
            with closing(self.open_reader()) as db:
                for start in range(0, len(lookup), 500):
                    ids = lookup[start:start + 500]
                    slots = ",".join("?" for _ in ids)
                    rows = db.execute(
                        "SELECT id, source, projection FROM projected_originals "
                        f"WHERE id IN ({slots})",
                        ids,
                    )
                    values.update((mid, (source, data)) for mid, source, data in rows)
        missing = [m for m in history if values.get(m.id, (None,))[0] != identities[m.id]]
        # The store is authoritative. A concurrently appended or stale source is
        # visible in this request even if its derived data has not been prepared.
        for message, projection in zip(missing, self._encode_uncached(missing), strict=True):
            values[message.id] = (identities[message.id], self.stored(projection))
        return [self.projected(values[m.id][1]) for m in history]

    def select(self, question, history):
        began = perf_counter()
        query, length, _ = self.model.encode(question, ())
        query_ready = perf_counter()
        cached = self.get(history)
        originals_ready = perf_counter()
        owners = np.repeat(np.arange(len(history)), [len(values) for values in cached])
        metadata, parents = request_metadata(question, history)
        scores, roles, _ = binding_scores(
            np.concatenate((query, *cached)), length, owners, metadata, parents,
            self.model.weights, self.ops,
        )
        decision = originals_for(scores, roles, history)
        self.last_timing = {
            "query_encode_ms": (query_ready - began) * 1000,
            "read_projected_originals_ms": (originals_ready - query_ready) * 1000,
            "binding_and_metadata_ms": (perf_counter() - originals_ready) * 1000,
            "routed_tokens": int(len(query) + sum(map(len, cached))),
        }
        return decision
