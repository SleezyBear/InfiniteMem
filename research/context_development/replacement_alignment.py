"""Measure local source coverage with existing indexed wordpiece representations."""

import numpy as np

from research.context_interaction.model import token_query


def window_starts(length, width):
    end = max(0, length - width)
    starts = list(range(0, end + 1, width // 2))
    if starts[-1] != end:
        starts.append(end)
    return starts


def window_vectors(tokens, width):
    """Return overlapping passages without crossing an original's boundary."""
    if not len(tokens):
        return np.zeros((0, tokens.shape[1]), dtype="f")
    starts = window_starts(len(tokens), width)
    pooled = np.stack([tokens[i:i + width].mean(axis=0) for i in starts])
    return pooled / np.maximum(np.linalg.norm(pooled, axis=1, keepdims=True), 1e-8)


def distribution(scores):
    if not scores.size:
        return np.zeros(3, dtype="f")
    return np.asarray((scores.min(), scores.mean(), scores.max()), dtype="f")


class PassageAlignment:
    """Keep local coverage and semantic redundancy separate from topical similarity."""

    def __init__(self, memory, frame, candidates):
        ordered = sorted(candidates)
        rows = [frame.history[i].text for i in ordered]
        query, *sources = memory.packets([frame.question.text, *rows])
        query_ids, self.query = token_query(memory, query)
        frequency = np.asarray(
            [(query_ids[:, None] == ids).any(axis=1) for ids, _ in sources],
            dtype="f",
        ).sum(axis=0)
        self.weights = 1 / np.sqrt(1 + frequency)
        self.weights /= self.weights.sum() or 1
        self.passages = {}
        self.token_coverage = {}
        self.lexical_coverage = {}
        for i, (ids, raw) in zip(ordered, sources, strict=True):
            vectors = raw.astype("f") / 127
            self.passages[i] = window_vectors(vectors, 16)
            if len(vectors):
                related = self.query @ vectors.T
                self.token_coverage[i] = related.max(axis=1)
                self.lexical_coverage[i] = (query_ids[:, None] == ids).any(axis=1)
            else:
                self.token_coverage[i] = np.zeros(len(query_ids), dtype="f")
                self.lexical_coverage[i] = np.zeros(len(query_ids), dtype=bool)
        self.local_query = window_vectors(self.query, 8)

    def windows(self, ids):
        parts = [self.passages[i] for i in sorted(ids) if len(self.passages[i])]
        return np.concatenate(parts) if parts else self.local_query[:0]

    def context_features(self, selected):
        if not selected:
            return np.zeros(8, dtype="f")
        selected = sorted(selected)
        words = np.maximum.reduce([self.token_coverage[i] for i in selected])
        exact = np.logical_or.reduce([self.lexical_coverage[i] for i in selected])
        passages = self.windows(selected)
        if len(passages) and len(self.local_query):
            local = (self.local_query @ passages.T).max(axis=1)
        else:
            local = np.zeros(0, dtype="f")
        return np.asarray(
            (
                *distribution(words), words @ self.weights, exact @ self.weights,
                *distribution(local),
            ),
            dtype="f",
        )

    def redundancy(self, changed, other):
        original = self.windows(changed)
        retained = self.windows(other)
        if not len(original) or not len(retained):
            return np.zeros(4, dtype="f")
        support = (original @ retained.T).max(axis=1)
        if len(self.local_query):
            relevance = (original @ self.local_query.T).max(axis=1)
            weights = np.maximum(relevance, 0)
            weighted = float(support @ weights / max(float(weights.sum()), 1e-8))
        else:
            weighted = float(support.mean())
        return np.asarray((*distribution(support), weighted), dtype="f")

    def transition_features(self, before, after):
        common = before & after
        lost, gained = before - after, after - before
        prior = self.context_features(before)
        result = self.context_features(after)
        return np.concatenate((
            prior, result, result - prior,
            self.redundancy(lost, common), self.redundancy(lost, after),
            self.redundancy(gained, common), self.redundancy(gained, before),
        ))
