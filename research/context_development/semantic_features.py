"""Cheap semantic evidence features from the pinned MiniLM sentence encoder.

Message and question vectors are precomputed and cached; a live request only
encodes the question and performs dot products against the cached originals.
"""

import json
from collections import OrderedDict
from hashlib import file_digest, sha256
from pathlib import Path

import numpy as np

from llm_memory_lab.semantic import MiniLM


class SemanticFeatures:
    dimensions = 384

    def __init__(self, cache_path, model=None):
        self.path = Path(cache_path)
        self.model = model if model is not None else MiniLM()
        self.texts = []
        self.index = {}
        self.vectors = np.zeros((0, self.dimensions), dtype="f")
        if self.path.exists():
            with np.load(self.path, allow_pickle=False) as data:
                self.texts = [str(x) for x in data["texts"]]
                self.vectors = np.asarray(data["vectors"], dtype="f")
                self.index = {text: i for i, text in enumerate(self.texts)}

    def _key(self, text):
        return sha256(text.encode("utf-8")).hexdigest()

    def ensure(self, texts):
        missing = [t for t in dict.fromkeys(texts) if t not in self.index]
        if not missing:
            return
        rows = self.encode_rows(missing)
        start = len(self.texts)
        self.texts.extend(missing)
        self.index.update({t: start + i for i, t in enumerate(missing)})
        self.vectors = np.vstack((self.vectors, np.asarray(rows, dtype="f")))

    def encode_rows(self, texts):
        encoded = self.model.encode(texts)
        rows = []
        for spans in encoded:
            if not spans:
                rows.append(np.zeros(self.dimensions, dtype="f"))
                continue
            matrix = np.stack([np.frombuffer(span.vector, dtype="<f4") for span in spans])
            vector = matrix.mean(axis=0)
            vector /= max(float(np.linalg.norm(vector)), 1e-8)
            rows.append(vector.astype("f"))
        return rows

    def save(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        temporary = self.path.with_suffix(".next.npz")
        np.savez_compressed(
            temporary,
            texts=np.asarray(self.texts),
            vectors=self.vectors,
        )
        temporary.replace(self.path)

    def vector(self, text):
        self.ensure([text])
        return self.vectors[self.index[text]]

    def matrix(self, texts):
        self.ensure(texts)
        return self.vectors[[self.index[t] for t in texts]]

    def cosines(self, question, messages):
        self.ensure([question, *(m.text for m in messages)])
        query = self.vector(question)
        matrix = self.matrix([m.text for m in messages])
        return matrix @ query

    def candidate_features(self, scope, stock, options):
        frame = scope.edits.frame
        cos = self.cosines(frame.question.text, frame.history)
        stock_values = cos[sorted(stock)] if stock else np.zeros(1, dtype="f")
        stock_max = float(np.max(stock_values))
        stock_mean = float(np.mean(stock_values))
        maxima = np.asarray([float(np.max(cos[sorted(option)])) for option in options], dtype="f")
        order = np.argsort(-maxima, kind="stable")
        ranks = np.empty(len(options), dtype="f")
        ranks[order] = np.arange(len(options), dtype="f") / max(1, len(options) - 1)
        rows = []
        for option, top, rank in zip(options, maxima, ranks, strict=True):
            values = cos[sorted(option)]
            rows.append(
                [
                    top,
                    float(np.mean(values)),
                    float(np.min(values)),
                    top - stock_max,
                    top - stock_mean,
                    float(rank),
                ]
            )
        return np.asarray(rows, dtype="f")

    def stock_features(self, scope, stock):
        frame = scope.edits.frame if hasattr(scope, "edits") else scope
        cos = self.cosines(frame.question.text, frame.history)
        values = cos[sorted(stock)] if stock else np.zeros(1, dtype="f")
        return np.asarray(
            [
                float(np.max(values)),
                float(np.mean(values)),
                float(np.min(values)),
                float(np.mean(values > 0.55)),
                float(np.mean(values > 0.40)),
                float(len(stock)),
            ],
            dtype="f",
        )

    def stock_role_features(self, frame, stock):
        """Separate user/assistant coverage of the delivered stock context."""
        cos = self.cosines(frame.question.text, frame.history)
        ids = sorted(stock)
        user = np.asarray([cos[i] for i in ids if frame.history[i].role == "user"], dtype="f")
        other = np.asarray([cos[i] for i in ids if frame.history[i].role != "user"], dtype="f")
        none = np.zeros(1, dtype="f")

        def stats(values):
            values = values if len(values) else none
            return [
                float(np.max(values)),
                float(np.mean(values)),
                float(np.mean(values > 0.55)),
                float(len(values)),
            ]

        return np.asarray(
            [
                *stats(user),
                *stats(other),
                float(len(stock)) / max(1, len(frame.history)),
                float(len(user)) / max(1, len(frame.history)),
            ],
            dtype="f",
        )

    def candidate_role_features(self, scope, options):
        frame = scope.edits.frame
        cos = self.cosines(frame.question.text, frame.history)
        rows = []
        for option in options:
            user = [float(cos[i]) for i in option if frame.history[i].role == "user"]
            other = [float(cos[i]) for i in option if frame.history[i].role != "user"]
            rows.append(
                [
                    max(user, default=0.0),
                    max(other, default=0.0),
                    float(len(user)),
                    float(len(other)),
                ]
            )
        return np.asarray(rows, dtype="f")


class PooledEncoder(MiniLM):
    """Run the original pooling operation with the runtime's pinned CPU session."""

    def __init__(self, token_encoder):
        self.tokenizer = token_encoder.tokenizer
        self.session = token_encoder.session
        self.np = token_encoder.np
        self.pad = token_encoder.pad


class PerSpanPooledEncoder(PooledEncoder):
    """Keep quantized pooled vectors independent of other cache misses."""

    def _embed(self, encodings):
        embed = super()._embed
        return [embed((encoding,))[0] for encoding in encodings]


class LiveSemanticFeatures(SemanticFeatures):
    """Keep the precomputed matrix fixed while caching live questions and appends."""

    def __init__(self, cache_path, token_encoder, *, dynamic_limit=1024, canonical_spans=False):
        encoder = PerSpanPooledEncoder if canonical_spans else PooledEncoder
        super().__init__(cache_path, model=encoder(token_encoder))
        if canonical_spans and self.index:
            raise ValueError("Per-span encoding requires an empty semantic cache")
        self.configure_live(dynamic_limit)

    def configure_live(self, dynamic_limit):
        if dynamic_limit < 0:
            raise ValueError("Dynamic vector capacity cannot be negative")
        self.dynamic = OrderedDict()
        self.dynamic_limit = dynamic_limit
        self.last_cosines = None

    def matrix(self, texts):
        texts = tuple(texts)
        distinct = dict.fromkeys(texts)
        indexed = {t: self.index.get(self.reference_key(t)) for t in distinct}
        missing = [t for t in distinct if indexed[t] is None and t not in self.dynamic]
        if missing:
            self.dynamic.update(zip(missing, self.encode_rows(missing), strict=True))
        indexed_vectors = (
            self.vectors.read_rows(i for i in indexed.values() if i is not None)
            if isinstance(self.vectors, FileSemanticRows) else self.vectors
        )
        result = np.asarray(
            [
                indexed_vectors[indexed[t]] if indexed[t] is not None else self.dynamic[t]
                for t in texts
            ],
            dtype="f",
        ).reshape(-1, self.dimensions)
        for text in distinct:
            if text in self.dynamic:
                self.dynamic.move_to_end(text)
        while len(self.dynamic) > self.dynamic_limit:
            self.dynamic.popitem(last=False)
        return result

    def reference_key(self, text):
        return text

    def vector(self, text):
        return self.matrix([text])[0]

    def ensure(self, texts):
        self.matrix(texts)

    def cosines(self, question, messages):
        sources = tuple(messages)
        recent = self.last_cosines
        if recent is not None and recent[0] == question and recent[1] == sources:
            return recent[2]
        vectors = self.matrix([question, *(m.text for m in sources)])
        scores = vectors[1:] @ vectors[0]
        self.last_cosines = (question, sources, scores)
        return scores


def checksum(path):
    with path.open("rb") as file:
        return file_digest(file, "sha256").hexdigest()


def write_memory_map(source, destination):
    """Persist the exact existing semantic rows in a read-only memory-mapped format."""
    destination.mkdir()
    vector_path = destination / "vectors.npy"
    key_path = destination / "text-hashes.bin"
    with np.load(source, allow_pickle=False) as archive:
        vectors = np.asarray(archive["vectors"], dtype="f")
        texts = archive["texts"]
        if len(vectors) != len(texts) or vectors.shape[1:] != (SemanticFeatures.dimensions,):
            raise ValueError("Original semantic cache has inconsistent rows")
        np.save(vector_path, vectors, allow_pickle=False)
        with key_path.open("xb") as file:
            for text in texts:
                file.write(sha256(str(text).encode("utf-8")).digest())
    manifest = {
        "source_sha256": checksum(source),
        "rows": len(vectors),
        "vectors_sha256": checksum(vector_path),
        "keys_sha256": checksum(key_path),
    }
    (destination / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")


class MappedSemanticFeatures(LiveSemanticFeatures):
    """Access identical precomputed vectors on demand from the local mapped file."""

    def __init__(self, directory, token_encoder, *, dynamic_limit=1024, canonical_spans=False,
                 file_rows=False):
        directory = Path(directory)
        pin = json.loads((directory / "manifest.json").read_text(encoding="utf-8"))
        vector_path = directory / "vectors.npy"
        keys = (directory / "text-hashes.bin").read_bytes()
        if (
            checksum(vector_path) != pin["vectors_sha256"]
            or sha256(keys).hexdigest() != pin["keys_sha256"]
            or len(keys) != 32 * pin["rows"]
        ):
            raise ValueError("Mapped semantic cache differs from its manifest")
        if canonical_spans and (
            not pin.get("canonical_spans")
            or pin.get("encoder_signature") != token_encoder.signature
        ):
            raise ValueError("The indexed semantic rows differ from live per-span encoding")
        vectors = np.load(vector_path, mmap_mode="r", allow_pickle=False)
        if vectors.shape != (pin["rows"], self.dimensions) or vectors.dtype != np.dtype("f"):
            raise ValueError("Mapped semantic vectors have an unexpected shape or type")
        self.path = directory
        self.vectors = vectors
        if file_rows:
            self.vectors = FileSemanticRows(vector_path, vectors.offset, vectors.shape[1])
        self.index = {keys[i:i + 32]: i // 32 for i in range(0, len(keys), 32)}
        encoder = PerSpanPooledEncoder if canonical_spans else PooledEncoder
        self.model = encoder(token_encoder)
        self.configure_live(dynamic_limit)

    def reference_key(self, text):
        return sha256(text.encode("utf-8")).digest()


class FileSemanticRows:
    """Read exact fixed-size rows without retaining mapped pages in the worker."""

    def __init__(self, path, offset, width):
        self.path = path
        self.offset = offset
        self.row_bytes = width * np.dtype("f").itemsize

    def read_rows(self, indices):
        result = {}
        with self.path.open("rb", buffering=0) as stream:
            for index in sorted(set(indices)):
                stream.seek(self.offset + index * self.row_bytes)
                row = stream.read(self.row_bytes)
                if len(row) != self.row_bytes:
                    raise ValueError("The semantic index no longer contains the full row")
                result[index] = np.frombuffer(row, dtype="f")
        return result
