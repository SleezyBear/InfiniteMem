"""Read two text windows from MiniLM's final feed-forward projection."""

from collections import OrderedDict
from hashlib import sha256
from pathlib import Path

import numpy as np
import onnxruntime as ort

from llm_memory_lab.semantic import CPU_THREADS, MiniLM

OUT = Path("outputs/context-selection-representation")
GRAPH = OUT / "minilm-taps.onnx"
RANK = 32
DIM = 384
READOUT = 64


def key(text):
    return sha256(text.encode()).digest()


class TappedMiniLM(MiniLM):
    """The original semantic output plus detached input to the trainable projection."""

    def __init__(self):
        super().__init__()
        self.session = None
        options = ort.SessionOptions()
        options.intra_op_num_threads = CPU_THREADS
        options.inter_op_num_threads = 1
        options.execution_mode = ort.ExecutionMode.ORT_SEQUENTIAL
        options.add_session_config_entry("session.intra_op.allow_spinning", "0")
        options.add_session_config_entry("session.inter_op.allow_spinning", "0")
        options.enable_cpu_mem_arena = False
        options.enable_mem_pattern = False
        self.session = ort.InferenceSession(str(GRAPH), options, providers=self.providers)
        self.taps = []
        self.signals = []

    def _embed(self, encodings):
        size = max(len(item.ids) for item in encodings)
        ids = np.full((len(encodings), size), self.pad, dtype=np.int64)
        mask = np.zeros_like(ids)
        types = np.zeros_like(ids)
        for row, item in enumerate(encodings):
            length = len(item.ids)
            ids[row, :length] = item.ids
            mask[row, :length] = item.attention_mask
            types[row, :length] = item.type_ids
        hidden, residual, low = self.session.run(
            ["last_hidden_state", "selector_residual", "selector_low"],
            {"input_ids": ids, "attention_mask": mask, "token_type_ids": types},
        )
        pooled = np.einsum("btd,bt->bd", hidden, mask.astype(np.float32))
        pooled /= mask.sum(axis=1, keepdims=True)
        pooled /= np.maximum(np.linalg.norm(pooled, axis=1, keepdims=True), 1e-12)
        for row in range(len(encodings)):
            count = int(mask[row].sum())
            # Windows belong to the original turn. Final normalization of the
            # adapter branch is applied after these linear pools.
            left, right = (1, count - 1) if count > 2 else (0, count)
            suffix = left + (right - left) // 2
            state = np.concatenate((residual[row], low[row]), axis=1)
            self.taps.append(
                (
                    state[left:right].sum(axis=0),
                    max(1, right - left),
                    state[suffix:right].mean(axis=0),
                )
            )
        return [item.astype("<f4", copy=False).tobytes() for item in pooled]

    def encode(self, texts):
        self.taps.clear()
        vectors = super().encode(texts)
        self.signals = []
        start = 0
        for spans in vectors:
            parts = self.taps[start : start + len(spans)]
            start += len(spans)
            total = sum(x[1] for x in parts)
            pooled = np.sum([x[0] for x in parts], axis=0) / total
            self.signals.append(np.asarray([pooled, parts[-1][2]], dtype=np.float32))
        if start != len(self.taps):
            raise ValueError("Readout and semantic span counts disagree")
        self.taps.clear()
        return vectors


class States:
    def __init__(self, db, encoder, signature):
        self.db = db
        self.encoder = encoder
        db.execute("CREATE TABLE IF NOT EXISTS metadata (signature TEXT PRIMARY KEY)")
        db.execute("CREATE TABLE IF NOT EXISTS states (id BLOB PRIMARY KEY, state BLOB)")
        row = db.execute("SELECT signature FROM metadata").fetchone()
        if row and row[0] != signature:
            raise ValueError("State cache uses a different encoder graph")
        db.execute("INSERT OR IGNORE INTO metadata VALUES (?)", (signature,))
        db.commit()

    def fill(self, texts):
        need = [
            x
            for x in dict.fromkeys(texts)
            if self.db.execute("SELECT 1 FROM states WHERE id=?", (key(x),)).fetchone() is None
        ]
        need.sort(key=len)
        for start in range(0, len(need), 64):
            batch = need[start : start + 64]
            self.encoder.encode(batch)
            self.db.executemany(
                "INSERT OR IGNORE INTO states VALUES (?,?)",
                [
                    (key(text), np.asarray(signal, dtype="<f2").tobytes())
                    for text, signal in zip(batch, self.encoder.signals, strict=True)
                ],
            )
        if need:
            self.db.commit()

    def stack(self, texts):
        self.fill(texts)
        return np.stack(
            [
                np.frombuffer(
                    self.db.execute("SELECT state FROM states WHERE id=?", (key(x),)).fetchone()[0],
                    "<f2",
                ).reshape(2, DIM + RANK)
                for x in texts
            ]
        ).astype(np.float32)


class IndexedReadout:
    """Collect compact adapted vectors during the original indexing inference."""

    def __init__(self, encoder, readout):
        self.encoder = encoder
        self.dimensions = encoder.dimensions
        self.signature = encoder.signature
        self.cache = OrderedDict()
        self.derived = {}
        self.readout = readout

    def encode(self, texts):
        needed = [t for t in dict.fromkeys(texts) if t not in self.cache]
        if needed:
            base = self.encoder.encode(needed)
            updated = self.readout(np.stack(self.encoder.signals))
            self.cache.update(zip(needed, base, strict=True))
            self.derived.update(
                (key(t), x.astype(np.float16)) for t, x in zip(needed, updated, strict=True)
            )
        result = [self.cache[t] for t in texts]
        for t in texts:
            self.cache.move_to_end(t)
        while len(self.cache) > 1024:
            self.cache.popitem(last=False)
        return result

    def cosine(self, query, vectors):
        return self.encoder.cosine(query, vectors)

    def views(self, texts):
        missing = [t for t in dict.fromkeys(texts) if key(t) not in self.derived]
        if missing:
            self.encode(missing)
        return np.stack([self.derived[key(t)] for t in texts]).astype(np.float32)
