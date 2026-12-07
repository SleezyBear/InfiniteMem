"""Slot coverage and missing-evidence retrieval with one shared encoder."""

import re
from dataclasses import dataclass

import numpy as np

from llm_memory_lab.memory import Source, _serialize
from research.context_selection.engine import CAP, DIM, Head, exact_message_cost, tokens, unit

SPLIT = re.compile(r"\s+(?:and|as well as|plus)\s+|[,;]|\s+(?:why|and why)\s+", re.I)
QUERY_LEAD = re.compile(
    r"^(?:what (?:is|are|were|was)|which|remind me of|tell me|how many)\s+", re.I
)
SCOPE_TAIL = re.compile(r"\s+(?:for that|for the|did (?:i|we|they)|was the)\s+", re.I)
VALUE_TYPES = [
    re.compile(p, re.I)
    for p in (
        r"\b(?:\d{1,2}(?::\d{2})?\s*(?:a\.?m\.?|p\.?m\.?)|morning|evening|noon|night)\b",
        r"\b(?:mon|tues|wednes|thurs|fri|satur|sun)day\b|\b(?:january|february|march|april|may|"
        r"june|july|august|september|october|november|december)\b|\b\d{1,2}(?:st|nd|rd|th)\b",
        r"\b(?:\d+|one|two|three|four|five|six|seven|eight)\b",
        r"\b(?:because|due to|since|so that|in order|reason|which is why)\b",
        r"\b(?:moved|actually|instead|cancel\w*|switch\w*|reschedul\w*|changed|no longer)\b",
    )
]
TASK_SCOPE = re.compile(
    r"\b(?:flight request|ride request|coffee order|pizza order|restaurant booking|"
    r"movie tickets|car service appointment)\b",
    re.I,
)
PERSON = re.compile(r"\b(?:first speaker|second speaker|did i|my|do i)\b", re.I)
CURRENT = re.compile(r"\b(?:current|now|latest|after|remaining|changed|new)\b", re.I)
HISTORICAL = re.compile(r"\b(?:earlier|before|original|initial|first|used to)\b", re.I)
NEGATED = re.compile(
    r"\b(?:not available|won.t work|not that|can.t do|no longer|unavailable)\b", re.I
)
PROJECT = np.random.default_rng(31).choice([-1, 1], size=(DIM, 48)).astype("f") / np.sqrt(DIM)


def facets(question):
    # Extract phrases already present in the question. Deliberately retains
    # uncertainty when language does not provide separable requirements.
    body = question.strip().rstrip("?.")
    if "," in body and body.casefold().startswith(("for ", "in ")):
        body = body.split(",", 1)[1].strip()
    body = QUERY_LEAD.sub("", body)
    body = SCOPE_TAIL.split(body, maxsplit=1)[0]
    parts = [p.strip() for p in SPLIT.split(body) if p.strip()]
    return parts or [question]


def qmatrix(encoder, texts):
    return np.stack([unit([span.vector for span in spans]) for spans in encoder.encode(texts)])


def card(ph, words, dense, lexical, messages, tags):
    kind = [
        bool(re.search(p, ph, re.I))
        for p in (
            r"\b(?:time|showtime|when|hour)\b",
            r"\b(?:date|day|deadline)\b",
            r"\b(?:how many|number|size|count)\b",
            r"\b(?:why|reason)\b",
            r"\b(?:changed|current|correction|new|after)\b",
        )
    ]
    wanted = tokens(ph)
    return np.asarray(
        [
            [
                *flags,
                *kind,
                *[a and b for a, b in zip(flags, kind, strict=True)],
                np.log1p(len(m.text)) / 8,
                m.role == "user",
                len(w & wanted) / max(1, len(wanted)),
                len(w & words) / max(1, len(words)),
                dense[i],
                lexical[i],
                bool(m.reply_to),
                bool(NEGATED.search(m.text)),
            ]
            for i, (flags, m, w) in enumerate(
                zip(tags, messages, [tokens(m.text) for m in messages], strict=True)
            )
        ],
        dtype="f",
    )


class Frame:
    def __init__(self, question, history, vec, qv, ph, lexical=None):
        self.question = question
        self.history = history
        self.vec = vec
        self.qv = qv
        self.ph = ph
        self.dense = vec @ qv[0]
        self.ids = {m.id: i for i, m in enumerate(history)}
        self.positions = {m.id: i for i, m in enumerate(history)}
        self.shell = len(_serialize(question, {})[1])
        self.costs = np.asarray([exact_message_cost(m) + 1 for m in history], dtype=np.int32)
        self.words = tokens(question.text)
        self.query_anchors = tokens(TASK_SCOPE.sub("", question.text))
        self.source_words = [tokens(m.text) for m in history]
        self.lex = (
            np.asarray(
                [len(self.words & w) / max(1, len(self.words)) for w in self.source_words],
                dtype="f",
            )
            if lexical is None
            else lexical
        )
        self.tags = [tuple(bool(p.search(m.text)) for p in VALUE_TYPES) for m in history]
        self.qproj = qv @ PROJECT
        self.proj = vec @ PROJECT
        self.current = bool(CURRENT.search(question.text))
        self.past = bool(HISTORICAL.search(question.text))
        self.personal = bool(PERSON.search(question.text))

    def unary(self, j):
        dense = self.vec @ self.qv[j + 1]
        base = card(self.ph[j], self.words, dense, self.lex, self.history, self.tags)
        return np.column_stack((base, self.dense, self.proj * self.qproj[j + 1]))

    def price(self, selected):
        return self.shell + sum(int(self.costs[k]) for k in selected) - bool(selected)

    def closure(self, indices):
        seen = set(indices)
        queue = list(seen)
        while queue:
            parent = self.ids.get(self.history[queue.pop()].reply_to)
            if parent is not None and parent not in seen:
                seen.add(parent)
                queue.append(parent)
        return frozenset(seen)

    def render(self, selected):
        items = {self.history[k].id: Source(k, self.history[k]) for k in selected}
        messages, text = _serialize(self.question, items)
        if len(text) != self.price(selected) or len(text) > CAP:
            raise ValueError("Source context violates original serialization limit")
        return [m.id for m in messages], text

    def relation(self, a, b):
        left, right = self.history[a], self.history[b]
        x, y = self.source_words[a], self.source_words[b]
        return np.concatenate(
            (
                np.asarray(
                    [
                        left.conversation_id == right.conversation_id,
                        left.role == right.role,
                        a < b,
                        np.log1p(abs(a - b)) / 8,
                        float(self.vec[a] @ self.vec[b]),
                        len(x & y) / max(1, len(x | y)),
                        len(x & y & self.query_anchors) / max(1, len(self.query_anchors)),
                        right.reply_to == left.id or left.reply_to == right.id,
                        *self.tags[a],
                        *self.tags[b],
                        self.current,
                        self.past,
                    ],
                    dtype="f",
                ),
                self.proj[a] * self.proj[b],
            )
        )


@dataclass
class Model:
    evidence: Head
    relation: Head
    coverage: Head
    residual: np.ndarray
    margin: float = 0.2
    frontier_budgets: int = 4

    def save(self, path):
        data = {}
        for n in ("evidence", "relation", "coverage"):
            data.update({f"{n}_{k}": v for k, v in vars(getattr(self, n)).items()})
        np.savez_compressed(
            path,
            **data,
            residual=self.residual,
            margin=self.margin,
            frontier_budgets=self.frontier_budgets,
        )

    @classmethod
    def load(cls, path):
        with np.load(path, allow_pickle=False) as values:
            heads = [
                Head(*(values[f"{n}_{k}"] for k in ("mean", "scale", "weights", "bias")))
                for n in ("evidence", "relation", "coverage")
            ]
            return cls(
                *heads, values["residual"], float(values["margin"]), int(values["frontier_budgets"])
            )


def residual_input(frame, j, selected):
    mean = frame.proj[list(selected)].mean(axis=0) if selected else np.zeros(48, "f")
    return np.concatenate(
        (frame.qproj[0], frame.qproj[j + 1], mean, np.asarray([bool(selected), 1], dtype="f"))
    )


def set_features(frame, selected, scores, model, link_cache=None):
    """Coverage is based on the weakest requested facet and its witnesses."""
    if not selected:
        return np.zeros(15, dtype="f")
    idx = sorted(selected)
    sub = scores[:, idx]
    heat = sub.max(axis=1)
    winners = [idx[i] for i in sub.argmax(axis=1)]
    # Only inspect links between per-facet witnesses, not all pairs in context.
    relation = []
    for a, b in zip(winners, winners[1:]):
        if a == b:
            relation.append(1.0)
        else:
            k = (a, b)
            if link_cache is not None and k in link_cache:
                score = link_cache[k]
            else:
                score = float(model.relation.predict(frame.relation(a, b))[0])
                if link_cache is not None:
                    link_cache[k] = score
            relation.append(score)
    active = set(winners)
    density = np.asarray([frame.dense[k] for k in active])
    updated = [frame.tags[k][-1] for k in active]
    return np.asarray(
        [
            heat.min(),
            heat.mean(),
            heat.max(),
            (heat > 0.55).mean(),
            len(active) / len(heat),
            np.mean(relation) if relation else 1.0,
            min(relation, default=1.0),
            density.mean(),
            density.min(),
            np.mean([frame.lex[k] for k in active]),
            np.mean(updated),
            bool(frame.current and any(updated)),
            len({frame.history[k].conversation_id for k in active}) / len(active),
            len(idx) / 32,
            frame.price(selected) / CAP,
        ],
        dtype="f",
    )
