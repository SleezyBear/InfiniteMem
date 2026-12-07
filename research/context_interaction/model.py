"""Learn whether individual claims and sets meet the requested evidence."""

import re
from dataclasses import dataclass

import numpy as np

from research.context_selection.engine import tokens

from .tokens import WIDTH

SPLIT = re.compile(r"[,;]\s+|\s+and\s+(?=(?:why|what|which|who|how|where|when|whether)\b)", re.I)
STOP = {
    "a",
    "an",
    "the",
    "i",
    "we",
    "it",
    "a",
    "to",
    "did",
    "is",
    "of",
    "for",
    "and",
    "was",
    "were",
    "that",
    "do",
    "does",
    "about",
    "my",
    "what",
    "which",
    "how",
    "when",
}
REASON = re.compile(r"\b(?:why|reason|because|since|due to|so that)\b", re.I)
CURRENT = re.compile(r"\b(?:now|currently|new|reschedul\w*|confirm\w*|chang\w*|instead)\b", re.I)
HISTORY = re.compile(r"\b(?:previous|original\w*|first|earlier|formerly|used to)\b", re.I)
AFFIRM = re.compile(r"^\s*(?:yes|that's right|exactly|correct|agreed)\b", re.I)
TIME = re.compile(
    r"\b(?:morning|afternoon|evening|monday|tuesday|wednesday|thursday|"
    r"friday|saturday|sunday|\d+\s*(?:a\.?m\.?|p\.?m\.?))\b",
    re.I,
)


def clauses(question):
    ask = question.strip()
    choices = [x.strip() for x in SPLIT.split(ask) if len(tokens(x)) >= 2]
    return choices if len(choices) > 1 else [ask]


def query_words(question):
    return [question, *[x for x in clauses(question) if x != question]]


def token_query(memory, packet):
    ids, vec = packet
    if not len(ids):
        return ids, np.zeros((0, WIDTH), dtype=np.float32)
    tokenizer = memory.encoder.tokenizer
    carry = np.asarray(
        [
            bool(re.search(r"\w", tokenizer.id_to_token(int(i)) or ""))
            and (tokenizer.id_to_token(int(i)) or "") not in STOP
            for i in ids
        ]
    )
    if not carry.any():
        carry[:] = True
    return ids[carry], vec[carry].astype(np.float32) / 127


def semantic(q, d, pooled):
    qid, query = q
    did, doc = d
    if not len(query) or not len(doc):
        return np.zeros(7 + WIDTH * 2, dtype=np.float32)
    doc = doc.astype(np.float32) / 127
    exact = qid[:, None] == did[None, :]
    if pooled:
        # No token alignment in this comparator. It preserves the same
        # dimensionality, learned decision architecture and source metadata.
        co = float(query.mean(axis=0) @ doc.mean(axis=0))
        winner = np.repeat(doc.mean(axis=0)[None, :], len(query), axis=0)
        peak = np.repeat(co, len(query))
    else:
        cosine = query @ doc.T
        pairing = cosine.argmax(axis=1)
        peak = cosine[np.arange(len(query)), pairing]
        winner = doc[pairing]
    matched = exact.any(axis=1)
    return np.concatenate(
        (
            np.asarray(
                [
                    peak.mean(),
                    np.partition(peak, len(peak) // 4)[len(peak) // 4],
                    peak.max(),
                    matched.mean(),
                    np.mean(peak[~matched]) if (~matched).any() else peak.mean(),
                    np.mean(np.maximum(0, 0.52 - peak)),
                    float(query.mean(axis=0) @ doc.mean(axis=0)),
                ],
                dtype=np.float32,
            ),
            (query * winner).mean(axis=0),
            winner.mean(axis=0),
        )
    )


def role_signals(full, cue, msg):
    phrase = (full + " " + cue).casefold()
    lower = msg.text.casefold()
    voice = (msg.model or "").removeprefix("speaker:").casefold()
    ask_first = bool(re.search(r"\b(?:first speaker|i|my|me)\b", phrase))
    ask_second = "second speaker" in phrase
    named = bool(
        voice
        and voice not in {"fixture", "second"}
        and len(voice) > 1
        and re.search(r"(?<!\w)" + re.escape(voice) + r"(?!\w)", phrase)
    )
    current = bool(CURRENT.search(cue))
    historical = bool(HISTORY.search(cue))
    reasons = bool(REASON.search(cue))
    timing = bool(re.search(r"\b(?:when|time|date|year|day)\b", cue, re.I))
    return np.asarray(
        [
            ask_first and msg.role == "user",
            ask_second and msg.role == "assistant",
            named,
            current and bool(CURRENT.search(msg.text)),
            historical and bool(HISTORY.search(msg.text)),
            reasons and bool(REASON.search(msg.text)),
            timing and bool(TIME.search(msg.text)),
            bool(msg.reply_to),
            reasons and bool(AFFIRM.search(msg.text)),
            len((tokens(cue) - STOP) & tokens(msg.text)) / max(1, len(tokens(cue) - STOP)),
            float("?" in lower),
            bool(re.search(r"\b(?:not|never|cancel\w*|unconfirmed)\b", lower)),
            timing and bool(re.search(r"\d", lower)),
        ],
        dtype=np.float32,
    )


def cards(memory, question, messages, modes):
    prompts = query_words(question.text)
    qs, *ds = memory.packets([prompts[0], *[m.text for m in messages]])
    all_queries = [qs, *memory.packets(prompts[1:])] if len(prompts) > 1 else [qs]
    selected = zip(prompts, all_queries, strict=True)
    result = {m: [] for m in modes}
    for c, p in selected:
        q = token_query(memory, p)
        for kind in modes:
            result[kind].append(
                np.stack(
                    [
                        np.concatenate(
                            [semantic(q, d, kind == "pooled"), role_signals(question.text, c, m)]
                        )
                        for m, d in zip(messages, ds, strict=True)
                    ]
                )
            )
    return {m: np.stack(v).transpose(1, 0, 2).astype(np.float32) for m, v in result.items()}


def sigmoid(x):
    return 1 / (1 + np.exp(-np.clip(x, -35, 35)))


@dataclass
class Network:
    mean: np.ndarray
    scale: np.ndarray
    first: np.ndarray
    bias: np.ndarray
    last: np.ndarray
    final: np.ndarray

    @classmethod
    def create(cls, x, outputs, seed, hidden=24):
        rng = np.random.default_rng(seed)
        return cls(
            x.mean(axis=0),
            np.maximum(0.03, x.std(axis=0)),
            (rng.normal(0, 0.13, (x.shape[1], hidden))).astype(np.float32),
            np.zeros(hidden, "f"),
            rng.normal(0, 0.07, (hidden, outputs)).astype(np.float32),
            np.zeros(outputs, "f"),
        )

    def forward(self, x):
        f = np.clip((x - self.mean) / self.scale, -8, 8)
        y = np.tanh(f @ self.first + self.bias)
        return y @ self.last + self.final, (f, y)

    def fit(self, x, y, epochs, weights=None, match=(), *, learn_preservation=False):
        valid = y >= 0
        y = np.clip(y, 0, 1)
        if weights is None:
            weights = np.ones(len(x), "f")
        # Contrast pairs share a question; compare scores directly.
        left = np.asarray([i for i, j in match], dtype=np.int32)
        right = np.asarray([j for i, j in match], dtype=np.int32)
        scale = valid * weights[:, None]
        if learn_preservation:
            for k in (0, 1):
                mask = valid[:, 1] & (y[:, 1] == k)
                scale[mask, 1] /= max(1, scale[mask, 1].sum())
        denom = np.maximum(1, scale.sum(axis=0))
        for epoch in range(epochs):
            logits, (a, h) = self.forward(x)
            d = (sigmoid(logits) - y) * (scale / denom)
            if len(left):
                paired = 0.6 * sigmoid(logits[right, 0] - logits[left, 0]) / len(left)
                np.add.at(d[:, 0], right, paired)
                np.add.at(d[:, 0], left, -paired)
            dh = (d @ self.last.T) * (1 - h * h)
            lr = 0.22 / (1 + epoch / 45)
            self.last -= lr * (h.T @ d + 0.003 * self.last)
            self.final -= lr * d.sum(axis=0)
            self.first -= lr * (a.T @ dh + 0.003 * self.first)
            self.bias -= lr * dh.sum(axis=0)
        return self


def set_view(evidence, messages, choices, *, relative=False):
    present = np.zeros((len(choices), len(messages)), dtype=bool)
    for i, row in enumerate(choices):
        present[i, sorted(row)] = True
    amount = present.sum(axis=1)
    old = present[0]
    gathered = evidence[None, :, :] * present[:, :, None]
    highs = gathered.max(axis=1)
    aggregated = gathered.sum(axis=1)
    maxes = evidence.max(axis=1)
    removed = old[None, :] & ~present
    added = present & ~old[None, :]
    lost = removed * maxes[None, :]
    gained = added * maxes[None, :]
    existing = np.asarray([m.reply_to for m in messages], dtype=object)
    parent = {m.id: i for i, m in enumerate(messages)}
    child = np.flatnonzero([r in parent for r in existing])
    parents = [parent[existing[j]] for j in child]
    broken = (present[:, child] & ~present[:, parents]).sum(axis=1)
    explained = (present[:, child] & present[:, parents]).sum(axis=1)
    # Native reply closure is evidence about dependence. Context size and
    # conversation identity are deliberately absent from learned inputs.
    reserve = np.maximum(1, amount)
    unique = np.asarray([len({messages[i].text.casefold() for i in row}) for row in choices])
    columns = [
        highs.min(axis=1),
        highs.mean(axis=1),
        highs.max(axis=1),
        aggregated.mean(axis=1) / np.sqrt(reserve),
        gathered.mean(axis=2).max(axis=1),
        np.mean(np.sort(gathered, axis=1)[:, -2, :], axis=1)
        if len(messages) > 1
        else np.zeros(len(choices)),
        gained.max(axis=1),
        gained.sum(axis=1),
        lost.max(axis=1),
        lost.sum(axis=1),
        explained,
        broken,
        (amount - unique) / reserve,
    ]
    if relative:
        gap = highs - highs[0]
        lost_facets = (evidence[None, :, :] * removed[:, :, None]).max(axis=1)
        gained_facets = (evidence[None, :, :] * added[:, :, None]).max(axis=1)
        columns.extend(
            [
                gap.min(axis=1),
                gap.mean(axis=1),
                gap.max(axis=1),
                np.maximum(0, lost_facets - highs).max(axis=1),
                np.maximum(0, gained_facets - highs[0]).mean(axis=1),
            ]
        )
    return np.column_stack(columns).astype(np.float32), broken


@dataclass
class Model:
    evidence: Network
    context: Network
    mode: str
    policy: str = "base"

    def save(self, path):
        arrays = {
            network + "_" + key: v
            for network in ("evidence", "context")
            for key, v in vars(getattr(self, network)).items()
        }
        np.savez_compressed(path, mode=self.mode, policy=self.policy, **arrays)

    @classmethod
    def load(cls, path):
        with np.load(path, allow_pickle=False) as x:
            return cls(
                *(
                    Network(
                        *(
                            x[f"{name}_{v}"]
                            for v in ("mean", "scale", "first", "bias", "last", "final")
                        )
                    )
                    for name in ("evidence", "context")
                ),
                str(x["mode"]),
                str(x["policy"]) if "policy" in x else "base",
            )

    def project(self, cards):
        n, m, d = cards.shape
        logits, _ = self.evidence.forward(cards.reshape(n * m, d))
        return sigmoid(logits[:, 0]).reshape(n, m)

    def choose(self, cards, messages, choices):
        signals = self.project(cards)
        frames, broken = set_view(signals, messages, choices, relative=self.policy == "relative")
        values, _ = self.context.forward(frames)
        raw = values[:, 0]
        structurally_safe = broken <= broken[0]
        free = int(np.argmax(np.where(structurally_safe, raw, -np.inf)))
        # The preservation head is trained from known losses against stock.
        compatible = structurally_safe & (values[:, 1] <= 0)
        compatible[0] = True
        guarded = int(np.argmax(np.where(compatible, raw, -np.inf)))
        return guarded, free, values, signals, broken
