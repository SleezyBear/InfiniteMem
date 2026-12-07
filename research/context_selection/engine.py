"""Isolated CPU context selector. Runtime receives original messages and a question."""

import json
import re
from collections import defaultdict
from dataclasses import dataclass
from functools import lru_cache
from hashlib import sha256
from time import perf_counter

import numpy as np

from llm_memory_lab.memory import Source, _serialize
from llm_memory_lab.store import Message

CAP = 6000
WORDS = re.compile(r"[a-z0-9]+", re.I)
STOP = frozenset("the a an it i you of for to in on and that is was are with my me did".split())
CHANGE = re.compile(
    r"\b(?:instead|actually|changed|switch\w*|cancel\w*|no longer|now|moved)\b", re.I
)
REASON = re.compile(r"\b(?:because|since|so that|due to|reason)\b", re.I)
ACCEPT = re.compile(
    r"\b(?:let.s do|go with|i.ll try|i.ll do|agreed|sounds good|works for me)\b", re.I
)
HISTORY = re.compile(r"\b(?:originally|first|previously|used to|before|at the time)\b", re.I)
CURRENT = re.compile(r"\b(?:current\w*|latest|now|still|updated|instead)\b", re.I)
MULTIPLE = re.compile(r"\b(?:both|compare|which two|total|average|how many|difference)\b", re.I)
DIM = 384
PROJ = np.random.default_rng(1045).choice([-1, 1], size=(DIM, 24)).astype("f") / np.sqrt(DIM)
ROLES = ("direct", "support", "harmful")
RELATIONS = ("support", "update", "reason", "endorsement", "same_event")


@lru_cache(maxsize=2048)
def tokens(text):
    return frozenset(w for w in WORDS.findall(text.casefold()) if w not in STOP)


@lru_cache(maxsize=2048)
def source_cues(text):
    return tuple(bool(p.search(text)) for p in (CHANGE, REASON, ACCEPT))


@lru_cache(maxsize=2048)
def json_scalar_length(value):
    return len(json.dumps(value, ensure_ascii=False, separators=(",", ":")))


EMPTY_MESSAGE_LENGTH = len(
    json.dumps(dict.fromkeys(Message.__dataclass_fields__), separators=(",", ":"))
) - 4 * len(Message.__dataclass_fields__)


def exact_message_cost(message):
    return EMPTY_MESSAGE_LENGTH + sum(json_scalar_length(value) for value in vars(message).values())


def unit(vectors):
    rows = np.frombuffer(b"".join(vectors), dtype="<f4").reshape(-1, DIM)
    value = rows.mean(axis=0) if len(rows) > 1 else rows[0]
    return value / max(float(np.linalg.norm(value)), 1e-8)


def vocabulary_key(text):
    return sha256(text.encode("utf-8")).digest()


def sigmoid(value):
    return 1 / (1 + np.exp(-np.clip(value, -30.0, 30.0)))


@dataclass
class Head:
    mean: np.ndarray
    scale: np.ndarray
    weights: np.ndarray
    bias: np.ndarray

    def predict(self, rows):
        return sigmoid(self.logits(rows))

    def logits(self, rows):
        return np.clip((rows - self.mean) / self.scale, -30, 30) @ self.weights + self.bias


@dataclass
class Model:
    evidence: Head
    relation: Head
    sufficiency: Head
    margin: float
    relation_gate: float

    def save(self, path):
        values = {}
        for name in ("evidence", "relation", "sufficiency"):
            values.update(
                {f"{name}_{key}": value for key, value in vars(getattr(self, name)).items()}
            )
        np.savez_compressed(path, **values, margin=self.margin, relation_gate=self.relation_gate)

    @classmethod
    def read(cls, path):
        with np.load(path, allow_pickle=False) as values:
            heads = [
                Head(*(values[f"{name}_{k}"] for k in ("mean", "scale", "weights", "bias")))
                for name in ("evidence", "relation", "sufficiency")
            ]
            return cls(*heads, float(values["margin"]), float(values["relation_gate"]))


class Frame:
    def __init__(self, question, history, vectors, query_vector, lexical, dense=None):
        self.question = question
        self.history = history
        self.vectors = vectors
        self.projection = vectors @ PROJ
        self.query_projection = query_vector @ PROJ
        self.words = [tokens(m.text) for m in history]
        self.ids = {m.id: i for i, m in enumerate(history)}
        self.shell = len(_serialize(question, {})[1])
        self.cost = [exact_message_cost(m) + 1 for m in history]
        self.lexical = lexical
        self.query_words = tokens(question.text)
        self.dense = vectors @ query_vector if dense is None else dense
        self.scope = [
            bool(pattern.search(question.text)) for pattern in (HISTORY, CURRENT, MULTIPLE)
        ]
        self.cues = np.asarray([source_cues(m.text) for m in history], dtype="f").reshape(-1, 3)

    def evidence_rows(self):
        n = len(self.history)
        base = np.asarray(
            [
                [
                    self.dense[i],
                    self.lexical[i],
                    len(w & self.query_words) / max(1, len(self.query_words)),
                    len(w & self.query_words) / max(1, len(w)),
                    m.role == "user",
                    bool(m.reply_to),
                    np.log1p(self.cost[i]) / 10,
                    i / max(1, n - 1),
                    *self.scope,
                ]
                for i, (m, w) in enumerate(zip(self.history, self.words, strict=True))
            ],
            dtype="f",
        ).reshape(-1, 11)
        return np.column_stack((base, self.cues, self.projection * self.query_projection))

    def pair_rows(self, pairs):
        if not pairs:
            return np.zeros((0, 39), dtype="f")
        left, right = np.asarray(pairs, dtype=int).T
        base = []
        for i, j in pairs:
            a, b = self.history[i], self.history[j]
            shared = self.words[i] & self.words[j]
            base.append(
                [
                    len(shared) / max(1, len(self.words[i] | self.words[j])),
                    len(shared & self.query_words) / max(1, len(self.query_words)),
                    a.conversation_id == b.conversation_id,
                    a.role == b.role,
                    a.role == "user",
                    b.role == "user",
                    a.reply_to == b.id or b.reply_to == a.id,
                    i < j,
                    np.log1p(abs(i - j)) / 10,
                    self.dense[i],
                    self.dense[j],
                    *self.cues[j],
                ]
            )
        dot = np.einsum("ij,ij->i", self.vectors[left], self.vectors[right])
        return np.column_stack(
            (np.asarray(base, "f"), dot, self.projection[left] * self.projection[right])
        )

    def fits(self, positions):
        return self.shell + sum(self.cost[i] for i in positions) - bool(positions) <= CAP

    def render(self, positions):
        evidence, content = _serialize(
            self.question,
            {self.history[i].id: Source(i, self.history[i]) for i in positions},
        )
        if len(content) > CAP:
            raise ValueError("Selection exceeded original serialization budget")
        return [m.id for m in evidence], content

    def native(self, i):
        closure = {i}
        while parent := self.history[i].reply_to:
            j = self.ids.get(parent)
            if j is None or j in closure:
                break
            closure.add(j)
            i = j
        return closure


def set_row(frame, positions, evidence, relation, cache, use_pairs=True):
    ids = sorted(positions)
    if ids:
        scores = evidence[ids]
        top = np.sort(scores, axis=0)[-3:][::-1]
        slots = np.zeros((3, len(ROLES)), dtype="f")
        slots[: len(top)] = top
        avg = scores.mean(axis=0)
        projection = (frame.projection[ids] * frame.query_projection).max(axis=0)
    else:
        slots = np.zeros((3, len(ROLES)), dtype="f")
        avg = np.zeros(len(ROLES), dtype="f")
        projection = np.zeros(PROJ.shape[1], dtype="f")
    # Adjacent chosen sources plus first-to-later sources are a sparse set view.
    pairs = set(zip(ids, ids[1:])) | {(ids[0], j) for j in ids[1:]} if ids else set()
    if use_pairs and pairs:
        missing = sorted(pairs - cache.keys())
        if missing:
            cache.update(zip(missing, relation.predict(frame.pair_rows(missing)), strict=True))
        links = np.asarray([cache[p] for p in sorted(pairs)], dtype="f").max(axis=0)
    else:
        links = np.zeros(len(RELATIONS), dtype="f")
    return np.concatenate(
        [
            slots.ravel(),
            avg,
            projection,
            links,
            np.asarray(
                [
                    len(ids) / 20,
                    sum(frame.cost[i] for i in ids) / CAP,
                    len({frame.history[i].conversation_id for i in ids}) / 20,
                    *frame.scope,
                ],
                dtype="f",
            ),
        ]
    ).astype("f", copy=False)


def select(frame, model, incumbent=(), use_pairs=True, retain=False):
    """Score proposals built from whole originals. No evaluator fields participate."""
    started = perf_counter()
    evidence = model.evidence.predict(frame.evidence_rows())
    score_ms = (perf_counter() - started) * 1000
    anchor_score = evidence[:, 0] + 0.12 * frame.dense + 0.08 * frame.lexical
    order = np.argsort(-anchor_score, kind="stable")
    cache = {}
    proposals = {}
    incumbent = frozenset(frame.ids[key] for key in incumbent if key in frame.ids)

    def offer(ids, source):
        key = frozenset(ids)
        if retain:
            key |= incumbent
        if key not in proposals and frame.fits(key):
            proposals[key] = source

    if not frame.fits(incumbent):
        raise ValueError("Comparison context does not fit the original serialization budget")
    offer(incumbent, "stock")
    offer((), "empty")
    started = perf_counter()
    # Each ranking traverses every source and budget-tests the complete native unit.
    # The pair head runs on the candidates already retained by those cost-feasible paths.
    paths = []
    for priorities in (order, np.argsort(-(anchor_score + 0.4 * evidence[:, 1]), kind="stable")):
        chosen = set()
        spent = frame.shell
        for index in priorities:
            i = int(index)
            if i in chosen:
                continue
            additions = frame.native(i) - chosen
            cost = sum(frame.cost[j] for j in additions)
            if spent + cost - 1 <= CAP and additions:
                chosen.update(additions)
                spent += cost
                offer(chosen, "ordered")
        paths.append(chosen)
    relation_count = 0
    if use_pairs and len(order):
        anchor = int(order[0])
        costs = frame.cost
        # Connect a strong entry point to any source that can coexist with it.
        # Low-confidence links provide no authority to skip or remove an original.
        neighborhood = defaultdict(list)
        for pool in paths:
            for peer in pool:
                if peer != anchor:
                    neighborhood[frame.history[peer].conversation_id].append(peer)
        peers = {i for group in neighborhood.values() for i in group}
        # Nearby originals are explicitly offered even if they scored poorly.
        peers.update(
            i
            for i in range(len(frame.history))
            if i != anchor
            and frame.history[i].conversation_id == frame.history[anchor].conversation_id
            and abs(i - anchor) <= 2
        )
        pairs = sorted(
            {
                tuple(sorted((anchor, i)))
                for i in peers
                if costs[i] + costs[anchor] + frame.shell - 1 <= CAP
            }
        )
        if pairs:
            predictions = model.relation.predict(frame.pair_rows(pairs))
            cache.update(zip(pairs, predictions, strict=True))
            relation_count = len(pairs)
            for pair, pred in zip(pairs, predictions, strict=True):
                if max(pred) >= model.relation_gate:
                    offered = set().union(*(frame.native(i) for i in pair))
                    offer(offered, "linked")
                    for j in paths[0]:
                        candidate = offered | frame.native(j)
                        if frame.fits(candidate):
                            offered = candidate
                    offer(offered, "linked_plus")
    proposal_ms = (perf_counter() - started) * 1000
    started = perf_counter()
    keys = list(proposals)
    values = model.sufficiency.logits(
        np.stack(
            [
                set_row(frame, ids, evidence, model.relation, cache, use_pairs=use_pairs)
                for ids in keys
            ]
        )
    )[:, 0]
    best = max(range(len(keys)), key=lambda i: (values[i], -sum(frame.cost[j] for j in keys[i])))
    if values[best] - values[0] < model.margin:
        best = 0
    picked = keys[best]
    ids, rendered = frame.render(picked)
    if len(rendered) != frame.shell + sum(frame.cost[i] for i in picked) - bool(picked):
        raise ValueError("Optimized budget calculation differs from the original serializer")
    return (
        ids,
        rendered,
        {
            "evidence_ms": score_ms,
            "proposal_ms": proposal_ms,
            "sufficiency_render_ms": (perf_counter() - started) * 1000,
            "candidates": len(order),
            "proposals": len(keys),
            "relation_offers_scored": relation_count,
            "relation_pairs_scored": len(cache),
            "decision": proposals[picked],
            "sufficiency_score": float(sigmoid(values[best])),
            "offered": [[frame.history[i].id for i in sorted(k)] for k in keys],
        },
    )
