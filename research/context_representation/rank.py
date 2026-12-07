"""Differentiable evidence-set representation and pairwise ranking."""

import re
from dataclasses import dataclass

import numpy as np

from research.context_selection.engine import CAP, exact_message_cost, tokens

from .encoder import DIM, OUT, RANK

REASON = re.compile(r"\b(?:because|due to|so that|reason)\b", re.I)
UPDATE = re.compile(r"\b(?:now|instead|corrected|changed|moved|no longer|cancel\w*)\b", re.I)
PAST = re.compile(r"\b(?:prior|earlier|previous|original|formerly|first|used to)\b", re.I)
REFERENCE = re.compile(r"^(?:yes|no|it|this|that|they|he|she|exactly)\b", re.I)


def query_views(text):
    rest = re.split(r"[,;]|\s+and\s+(?=(?:who|what|where|when|why|how|which)\b)", text, flags=re.I)
    return list(dict.fromkeys([text, *(r.strip() for r in rest if len(tokens(r)) >= 2)]))


def normalize(v):
    return v / np.maximum(1e-6, np.linalg.norm(v, axis=-1, keepdims=True))


@dataclass
class Projection:
    readout: np.ndarray
    gamma: np.ndarray
    bias: np.ndarray

    @classmethod
    def load(cls):
        with np.load(OUT / "projection.npz", allow_pickle=False) as x:
            return cls(x["readout"], x["gamma"], x["bias"])

    def apply(self, state, adapter, use_pooled=False):
        if use_pooled:
            return normalize(state @ self.readout), None
        low = state[..., DIM:]
        z = state[..., :DIM] + low @ adapter
        z -= z.mean(axis=-1, keepdims=True)
        s = 1 / np.sqrt((z * z).mean(axis=-1, keepdims=True) + 1e-12)
        z *= s
        projected = (z * self.gamma + self.bias) @ self.readout
        magnitude = np.maximum(1e-6, np.linalg.norm(projected, axis=-1, keepdims=True))
        vectors = projected / magnitude
        return vectors, (low, z, s, vectors, magnitude)

    def backward(self, tape, grad):
        low, z, s, v, magnitude = tape
        grad = (grad - (grad * v).sum(axis=-1, keepdims=True) * v) / magnitude
        grad = (grad @ self.readout.T) * self.gamma
        grad = s * (
            grad - grad.mean(axis=-1, keepdims=True) - z * (grad * z).mean(axis=-1, keepdims=True)
        )
        return low.reshape(-1, RANK).T @ grad.reshape(-1, DIM)


def source_metadata(question, history):
    question_words = tokens(question.text)
    words = [tokens(m.text) for m in history]
    queried = sorted(question_words)
    hits = np.asarray([[q in terms for q in queried] for terms in words], dtype=bool)
    lex = hits.sum(axis=1) / max(1, len(queried))
    names = [
        tokens((m.model or "").removeprefix("speaker:"))
        if (m.model or "").startswith("speaker:")
        else set()
        for m in history
    ]
    user_first = bool(re.search(r"\b(?:first speaker|did i|i do|my|me)\b", question.text, re.I))
    second = bool(re.search(r"\bsecond speaker\b", question.text, re.I))
    who_matches = [
        bool(n & question_words)
        or (user_first and m.role == "user")
        or (second and m.role == "assistant")
        for m, n in zip(history, names, strict=True)
    ]
    ids = {m.id: i for i, m in enumerate(history)}
    parents = np.asarray([ids.get(m.reply_to, -1) for m in history], dtype=np.int32)
    temporal_match = UPDATE.search(question.text)
    historical_match = PAST.search(question.text)
    asks_reason = REASON.search(question.text) or "why" in question_words
    evidence_signals = np.asarray(
        [
            [
                lex[i],
                who_matches[i],
                bool(temporal_match and UPDATE.search(m.text)),
                bool(historical_match and PAST.search(m.text)),
                bool(asks_reason and REASON.search(m.text)),
                bool(REFERENCE.search(m.text)),
                m.role == "user",
                i / max(1, len(history) - 1),
                m.conversation_id == question.conversation_id,
                np.log1p(len(m.text)) / 8,
            ]
            for i, m in enumerate(history)
        ],
        dtype=np.float32,
    )
    cost = np.asarray([exact_message_cost(m) + 1 for m in history], dtype=np.float32)
    text_identity = [m.text.strip().casefold() for m in history]
    return evidence_signals, hits, parents, cost, text_identity


@dataclass
class SetInput:
    sets: list
    positions: np.ndarray
    member: np.ndarray
    static: np.ndarray
    broken: np.ndarray

    @classmethod
    def build(cls, question, history, sets):
        sig, hits, parents, cost, identity = source_metadata(question, history)
        lengths = np.asarray([len(x) for x in sets])
        positions = np.zeros((len(sets), max(1, int(lengths.max()))), dtype=np.int32)
        member = np.zeros_like(positions, dtype=bool)
        n = len(history)
        present = np.zeros((len(sets), n), dtype=bool)
        for i, group in enumerate(sets):
            order = sorted(group)
            positions[i, : len(order)] = order
            member[i, : len(order)] = True
            present[i, order] = True
        denom = np.maximum(1, lengths)
        total = present.astype(np.float32) @ sig
        peaks = np.where(member[:, :, None], sig[positions], 0).max(axis=1)
        lexical = ((present.astype(np.float32) @ hits.astype(np.float32)) > 0).sum(axis=1)
        children = np.flatnonzero(parents >= 0)
        grounded = (present[:, children] & present[:, parents[children]]).sum(axis=1)
        broken = (present[:, children] & ~present[:, parents[children]]).sum(axis=1)
        repeated = [max(0, len(s) - len({identity[j] for j in s})) for s in sets]
        costs = present @ cost / CAP
        static = np.column_stack(
            [
                peaks,
                total / np.sqrt(denom)[:, None],
                costs,
                lengths / 20,
                lexical / max(1, hits.shape[1]),
                grounded,
                broken,
                np.asarray(repeated) / denom,
                present @ (~present[0]).astype(np.float32) / 20,
            ]
        ).astype(np.float32)
        return cls(sets, positions, member, static, broken)

    def semantic(self, evidence):
        ncue = evidence.shape[1]
        values = evidence[self.positions]
        padded = np.where(self.member[:, :, None], values, -1.01)
        peak = padded.argmax(axis=1)
        top = np.take_along_axis(padded, peak[:, None, :], axis=1)[:, 0, :]
        offer_index = np.arange(len(peak))[:, None]
        cues = np.arange(ncue)
        padded[offer_index, peak, cues] = -1.01
        runner = padded.argmax(axis=1)
        second = np.take_along_axis(padded, runner[:, None, :], axis=1)[:, 0, :]
        sizes = self.member.sum(axis=1)
        top[sizes == 0] = 0
        second[sizes < 2] = 0
        divisor = np.sqrt(np.maximum(1, sizes))
        mass = (values * self.member[:, :, None]).sum(axis=1) / divisor[:, None]
        weak = top.argmin(axis=1)
        columns = np.column_stack(
            [top.mean(axis=1), top.min(axis=1), second.mean(axis=1), mass.mean(axis=1)]
        )
        return np.column_stack([columns, self.static]), (peak, runner, weak, sizes, divisor)

    def gradient(self, tape, grad, w, nsource, ncue):
        peak, runner, weak, sizes, divisor = tape
        result = np.zeros((nsource, ncue), dtype=np.float32)
        cues = np.arange(ncue)
        for i, g in enumerate(grad):
            if g == 0 or not sizes[i]:
                continue
            picked = self.positions[i, peak[i]]
            result[picked, cues] += g * w[0] / ncue
            result[picked[weak[i]], weak[i]] += g * w[1]
            if sizes[i] >= 2:
                result[self.positions[i, runner[i]], cues] += g * w[2] / ncue
            result[self.positions[i, : sizes[i]], :] += g * w[3] / (ncue * divisor[i])
        return result


@dataclass
class Ranker:
    weights: np.ndarray
    adapter: np.ndarray
    mode: str

    def save(self, path):
        np.savez_compressed(path, weights=self.weights, adapter=self.adapter, mode=self.mode)

    @classmethod
    def load(cls, path):
        with np.load(path, allow_pickle=False) as item:
            return cls(item["weights"], item["adapter"], str(item["mode"]))

    def readout(self, projection, states):
        return projection.apply(states, self.adapter, self.mode == "pooled")[0]

    def score(self, views, q, options):
        similarity = np.einsum("nwd,jd->nwj", views, q)
        win = similarity.argmax(axis=1)
        captured = similarity.max(axis=1)
        columns, pooling = options.semantic(captured)
        return columns @ self.weights, (columns, win, pooling)

    def fit_grad(self, source_states, question_states, options, pairs, projection):
        pooled = self.mode == "pooled"
        messages, sm = projection.apply(source_states, self.adapter, pooled)
        questions, qm = projection.apply(question_states, self.adapter, pooled)
        q = questions[:, 0]
        values, (columns, win, pooling) = self.score(messages, q, options)
        positive, negative = map(np.asarray, zip(*pairs, strict=True))
        ordering = values[positive] - values[negative]
        score_grad = -1 / (1 + np.exp(np.clip(ordering, -25, 25))) / len(pairs)
        weights = np.zeros(len(values), dtype=np.float32)
        np.add.at(weights, positive, score_grad)
        np.add.at(weights, negative, -score_grad)
        dw = weights @ columns
        if self.mode != "adapted":
            return dw, np.zeros_like(self.adapter), np.logaddexp(0, -ordering).mean()
        de = options.gradient(pooling, weights, self.weights, len(messages), len(q))
        by_window = np.eye(2, dtype=np.float32)[win].transpose(0, 2, 1)
        delta = de[:, None, :] * by_window
        msg_grad = np.einsum("nwj,jd->nwd", delta, q)
        q_grad = np.zeros_like(questions)
        q_grad[:, 0] = np.einsum("nwj,nwd->jd", delta, messages)
        da = projection.backward(sm, msg_grad) + projection.backward(qm, q_grad)
        return dw, da, np.logaddexp(0, -ordering).mean()
