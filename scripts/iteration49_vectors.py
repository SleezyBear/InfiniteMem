"""Pinned CPU encoders and disk-backed replay indexes for Iteration 49."""

import sqlite3
from contextlib import closing
from hashlib import file_digest, sha256
from itertools import islice
from json import loads
from pathlib import Path
from time import perf_counter

import numpy as np
import onnxruntime as ort
from iteration22_perf import check_ram
from tokenizers import Tokenizer

from llm_memory_lab.semantic import CPU_THREADS

CACHE = Path(".model-cache/mxbai-edge-colbert-17m")
REVISION = "4451857b361128891d8d6677d2a2f3683eadce8f"
ARTIFACTS = {
    "model_int8.onnx": "02b670f46d27a8aa97437b0dcfdb068115c5b5e9ef10aea0925c5d96b01bb066",
    "onnx_config.json": "13b0ef95ce3ae609f45d9522606b1953739ecb1cb9f42d3928247ae3fe405090",
    "tokenizer.json": "594291000b476c98ed600cbb1914ff128c79642a9433aac86213c7a5562d7c1a",
}


def verify_colbert():
    for name, expected in ARTIFACTS.items():
        with (CACHE / name).open("rb") as source:
            if file_digest(source, "sha256").hexdigest() != expected:
                raise ValueError(f"ColBERT artifact differs: {name}")
    return {"revision": REVISION, "hashes": ARTIFACTS, "onnxruntime": ort.__version__}


class ColBERT:
    dimensions = 48
    batch = 8

    def __init__(self):
        self.manifest = verify_colbert()
        self.signature = f"edge-colbert49/{REVISION}/ort-{ort.__version__}/batch-{self.batch}"
        self.config = loads((CACHE / "onnx_config.json").read_bytes())
        self.tokenizer = Tokenizer.from_file(str(CACHE / "tokenizer.json"))
        self.tokenizer.no_padding()
        self.tokenizer.no_truncation()
        self.pad = self.config["pad_token_id"]
        self.skip = {
            token
            for word in self.config["skiplist_words"]
            for token in self.tokenizer.encode(word, add_special_tokens=False).ids
        }
        self.marker = {}
        for mode in ("document", "query"):
            prefix = self.config[f"{mode}_prefix"]
            ids = self.tokenizer.encode(prefix, add_special_tokens=False).ids
            if ids != [self.config[f"{mode}_prefix_id"]]:
                raise ValueError("ColBERT marker token differs from publisher configuration")
            self.marker[mode] = ids[0]
        empty = self.tokenizer.encode("")
        self.start, self.end = empty.ids
        options = ort.SessionOptions()
        options.intra_op_num_threads = CPU_THREADS
        options.inter_op_num_threads = 1
        options.enable_cpu_mem_arena = False
        options.enable_mem_pattern = False
        options.add_session_config_entry("session.intra_op.allow_spinning", "0")
        started = perf_counter()
        self.model = ort.InferenceSession(
            str(CACHE / "model_int8.onnx"), options, providers=["CPUExecutionProvider"]
        )
        self.load_ms = (perf_counter() - started) * 1000
        if (
            {item.name: item.type for item in self.model.get_inputs()}
            != dict.fromkeys(("input_ids", "attention_mask"), "tensor(int64)")
            or [item.name for item in self.model.get_outputs()] != ["embeddings"]
            or self.model.get_outputs()[0].shape[-1] != self.dimensions
            or self.model.get_providers() != ["CPUExecutionProvider"]
        ):
            raise ValueError("Unexpected ColBERT CPU graph")

    def windows(self, text, mode):
        prefix = self.config[f"{mode}_prefix"]
        tokens = self.tokenizer.encode(prefix + text, add_special_tokens=False).ids
        if not tokens or tokens[0] != self.marker[mode]:
            raise ValueError("Missing ColBERT prefix")
        size = self.config[f"{mode}_length"] - 3
        body = tokens[1:]
        for off in range(0, max(1, len(body)), size):
            if mode == "query" and off:
                break
            yield [self.start, tokens[0], *body[off : off + size], self.end]

    def _infer(self, entries, mode):
        ids = np.full((len(entries), max(map(len, entries))), self.pad, dtype=np.int64)
        mask = np.zeros(ids.shape, dtype=np.int64)
        for i, row in enumerate(entries):
            ids[i, : len(row)] = row
            mask[i, : len(row)] = 1
        (matrix,) = self.model.run(["embeddings"], {"input_ids": ids, "attention_mask": mask})
        if matrix.shape != (*ids.shape, self.dimensions) or not np.isfinite(matrix).all():
            raise ValueError("Invalid ColBERT output")
        check_ram()
        output = []
        for i, row in enumerate(entries):
            indices = [
                j for j, token in enumerate(row) if mode == "query" or token not in self.skip
            ]
            vectors = matrix[i, indices]
            norms = np.maximum(np.linalg.norm(vectors, axis=1, keepdims=True), 1e-12)
            output.append(np.ascontiguousarray(vectors / norms, dtype="<f4"))
        return output

    def encode(self, texts, mode="document"):
        entries = [
            (index, tokens)
            for index, text in enumerate(texts)
            for tokens in self.windows(text, mode)
        ]
        # Fixed work batches bound temporary tensors, with no cutoff on candidate count.
        slots = [[] for _ in texts]
        for offset in range(0, len(entries), self.batch):
            batch = entries[offset : offset + self.batch]
            for (key, _), matrix in zip(
                batch, self._infer([row for _, row in batch], mode), strict=True
            ):
                slots[key].append(matrix)
        return [np.concatenate(rows) for rows in slots]


def maxsim(query, document):
    return float(np.max(query @ document.T, axis=1).sum())


def qualify_colbert(model):
    (q,) = model.encode(["Where does Alice live?"], "query")
    results = model.encode(
        ["Alice lives in Paris.", "The chemical has a melting point of 40 degrees."]
    )
    scores = [maxsim(q, matrix) for matrix in results]
    if scores[0] <= scores[1] or any(
        not np.allclose(np.linalg.norm(v, axis=1), 1.0, atol=2e-5) for v in [q, *results]
    ):
        raise ValueError("ColBERT failed its token normalization or matched retrieval fixture")
    return {"scores": scores, "load_ms": model.load_ms, "query_tokens": len(q)}


class VectorCache:
    def __init__(self, path, model, *, unit):
        self.path = path
        self.model = model
        self.unit = unit
        self.salt = (model.signature + f"/{unit}").encode()

    def key(self, text):
        return sha256(self.salt + b"\0" + text.encode()).digest()

    def prepare(self, sources):
        start = perf_counter()
        keys = {seq: self.key(source.message.text) for seq, source in sources.items()}
        pending = {keys[seq]: s.message.text for seq, s in sources.items()}
        stored_bytes = encoded = 0
        with closing(sqlite3.connect(self.path)) as db:
            db.execute(
                "CREATE TABLE IF NOT EXISTS vectors(key BLOB PRIMARY KEY, payload BLOB) "
                "WITHOUT ROWID"
            )
            reused = 0
            items = iter(pending.items())
            while batch := list(islice(items, self.unit)):
                missing = []
                for key, text in batch:
                    row = db.execute(
                        "SELECT length(payload) FROM vectors WHERE key=?", (key,)
                    ).fetchone()
                    if row:
                        reused += 1
                        stored_bytes += row[0]
                    else:
                        missing.append((key, text))
                if missing:
                    outputs = self.model.encode([text for _, text in missing])
                    for (key, _), vectors in zip(missing, outputs, strict=True):
                        payload = (
                            vectors.tobytes()
                            if isinstance(vectors, np.ndarray)
                            else b"".join(s.vector for s in vectors)
                        )
                        stored_bytes += len(payload)
                        db.execute("INSERT INTO vectors VALUES (?,?)", (key, payload))
                    encoded += len(missing)
                    db.commit()
                    check_ram()
        return keys, {
            "ms": (perf_counter() - start) * 1000,
            "unique_bytes": stored_bytes,
            "new_texts": encoded,
            "reused_texts": reused,
            "history_sources": len(sources),
            "index_file_bytes": self.path.stat().st_size,
        }

    def vectors(self, db, key):
        stored = db.execute("SELECT payload FROM vectors WHERE key=?", (key,)).fetchone()
        if stored is None:
            raise ValueError("Precomputed source vector is missing")
        return np.frombuffer(stored[0], dtype="<f4").reshape(-1, self.model.dimensions)

    def score(self, question, keys, candidates):
        start = perf_counter()
        (q,) = self.model.encode([question], "query")
        encoded_ms = (perf_counter() - start) * 1000
        with closing(sqlite3.connect(self.path)) as db:
            scores = {seq: maxsim(q, self.vectors(db, keys[seq])) for seq in sorted(candidates)}
        check_ram()
        return scores, encoded_ms, (perf_counter() - start) * 1000


class Continuity:
    def __init__(self, vectors, edges):
        self.vectors = vectors
        self.edges = {
            (i, j): self.score(i, j)
            for i in vectors
            for j in edges.get(i, ())
            if i < j and j in vectors
        }
        self.edge_scores = list(self.edges.values())

    def score(self, a, b):
        if a not in self.vectors or b not in self.vectors:
            return None
        key = min(a, b), max(a, b)
        if hasattr(self, "edges") and key in self.edges:
            return self.edges[key]
        return float(np.max(self.vectors[a] @ self.vectors[b].T))


def continuity(path, model, sources, edges, reachable):
    limited = {seq: sources[seq] for seq in sorted(reachable) if seq in edges}
    cache = VectorCache(path, model, unit=16)
    keys, update = cache.prepare(limited)
    with closing(sqlite3.connect(path)) as db:
        vectors = {seq: cache.vectors(db, key) for seq, key in keys.items()}
    return Continuity(vectors, edges), update
