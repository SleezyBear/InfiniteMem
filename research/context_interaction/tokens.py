"""Reuse the pinned encoder and store projected wordpiece states on disk."""

from collections import OrderedDict
from hashlib import sha256

import numpy as np

from llm_memory_lab.semantic import MiniLM

WIDTH = 32
WORD_BYTES = 2 + WIDTH
PROJECTION = (
    np.random.default_rng(207).choice([-1, 1], (384, WIDTH)).astype(np.float32) / np.sqrt(WIDTH)
).astype(np.float32)


def key(text):
    return sha256(text.encode()).digest()


class TokenEncoder(MiniLM):
    def __init__(self):
        super().__init__()
        self.parts = []
        self.packets = []

    def _embed(self, batch):
        width = max(len(x.ids) for x in batch)
        ids = np.full((len(batch), width), self.pad, dtype=np.int64)
        mask = np.zeros_like(ids)
        types = np.zeros_like(ids)
        for i, item in enumerate(batch):
            n = len(item.ids)
            ids[i, :n], mask[i, :n], types[i, :n] = item.ids, item.attention_mask, item.type_ids
        (state,) = self.session.run(
            ["last_hidden_state"],
            {"input_ids": ids, "attention_mask": mask, "token_type_ids": types},
        )
        pooled = np.einsum("btd,bt->bd", state, mask.astype(np.float32))
        pooled /= mask.sum(axis=1, keepdims=True)
        pooled /= np.maximum(np.linalg.norm(pooled, axis=1, keepdims=True), 1e-12)
        projected = state @ PROJECTION
        projected /= np.maximum(1e-6, np.linalg.norm(projected, axis=-1, keepdims=True))
        for i, item in enumerate(batch):
            rows = [j for j, (a, b) in enumerate(item.offsets) if b > a]
            selected = np.asarray(rows, dtype=np.int32)
            word_ids = ids[i, selected].astype("<u2")
            v = np.rint(127 * projected[i, selected]).astype(np.int8)
            self.parts.append((word_ids, v))
        return [v.astype("<f4", copy=False).tobytes() for v in pooled]

    def encode(self, texts):
        self.parts.clear()
        base = super().encode(texts)
        self.packets = []
        cursor = 0
        for spans in base:
            pieces = self.parts[cursor : cursor + len(spans)]
            cursor += len(spans)
            ids = np.concatenate([p[0] for p in pieces])
            vectors = np.concatenate([p[1] for p in pieces])
            self.packets.append(ids.tobytes() + vectors.tobytes())
        if cursor != len(self.parts):
            raise ValueError("Token and source spans disagree")
        self.parts.clear()
        return base


def unpack(data):
    if len(data) % WORD_BYTES:
        raise ValueError("Corrupt token packet")
    n = len(data) // WORD_BYTES
    ids = np.frombuffer(data, dtype="<u2", count=n)
    vectors = np.frombuffer(data, dtype=np.int8, offset=2 * n).reshape(n, WIDTH)
    return ids, vectors


class TokenMemory:
    """Memoize exact pooled vectors and persist only compact token packets."""

    def __init__(self, db):
        self.db = db
        self.encoder = TokenEncoder()
        self.dimensions = self.encoder.dimensions
        self.signature = self.encoder.signature
        self.cache = OrderedDict()
        signature = self.signature + ":token32-int8-v1:" + sha256(PROJECTION.tobytes()).hexdigest()
        db.execute("CREATE TABLE IF NOT EXISTS token_model (signature TEXT PRIMARY KEY)")
        db.execute("CREATE TABLE IF NOT EXISTS token_packets (id BLOB PRIMARY KEY, packet BLOB)")
        row = db.execute("SELECT signature FROM token_model").fetchone()
        if row and row[0] != signature:
            raise ValueError("Wordpiece cache was built with a different encoder")
        db.execute("INSERT OR IGNORE INTO token_model VALUES (?)", (signature,))
        db.commit()

    def encode(self, texts):
        absent = [t for t in dict.fromkeys(texts) if t not in self.cache]
        if absent:
            vectors = self.encoder.encode(absent)
            self.cache.update(zip(absent, vectors, strict=True))
            self.db.executemany(
                "INSERT OR IGNORE INTO token_packets VALUES (?,?)",
                [
                    (key(text), data)
                    for text, data in zip(absent, self.encoder.packets, strict=True)
                ],
            )
        result = [self.cache[t] for t in texts]
        for t in texts:
            self.cache.move_to_end(t)
        while len(self.cache) > 1024:
            self.cache.popitem(last=False)
        return result

    def cosine(self, query, vectors):
        return self.encoder.cosine(query, vectors)

    def packets(self, texts):
        keys = [key(t) for t in texts]
        known = {}
        for i in range(0, len(keys), 400):
            values = keys[i : i + 400]
            markers = ",".join("?" for _ in values)
            known.update(
                self.db.execute(
                    f"SELECT id,packet FROM token_packets WHERE id IN ({markers})", values
                )
            )
        missing = {k: t for k, t in zip(keys, texts, strict=True) if k not in known}
        if missing:
            ordered = sorted(missing.values(), key=len)
            for i in range(0, len(ordered), 96):
                group = ordered[i : i + 96]
                # Encoding also handles a freshly opened derived database.
                self.encode(group)
                for text in group:
                    k = key(text)
                    known[k] = self.db.execute(
                        "SELECT packet FROM token_packets WHERE id=?", (k,)
                    ).fetchone()[0]
        return [unpack(known[k]) for k in keys]
