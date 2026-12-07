"""Cheap semantic evidence features from the pinned MiniLM sentence encoder.

Message and question vectors are precomputed and cached; a live request only
encodes the question and performs dot products against the cached originals.
"""

from hashlib import sha256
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
        encoded = self.model.encode(missing)
        rows = []
        for spans in encoded:
            if not spans:
                rows.append(np.zeros(self.dimensions, dtype="f"))
                continue
            matrix = np.stack([np.frombuffer(span.vector, dtype="<f4") for span in spans])
            vector = matrix.mean(axis=0)
            vector /= max(float(np.linalg.norm(vector)), 1e-8)
            rows.append(vector.astype("f"))
        start = len(self.texts)
        self.texts.extend(missing)
        self.index.update({t: start + i for i, t in enumerate(missing)})
        self.vectors = np.vstack((self.vectors, np.asarray(rows, dtype="f")))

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
