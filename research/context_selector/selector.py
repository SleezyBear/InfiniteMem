"""Compare intact evidence sets and estimate what each move adds or loses."""

import re
from dataclasses import dataclass
from time import perf_counter

import numpy as np

from research.context_selection.engine import CAP, Head, tokens
from research.context_selection_phase2.construct import build
from research.context_selection_phase2.model import set_features

QUESTION_PARTS = re.compile(
    r"[,;]|\s+(?:and|or)\s+(?=(?:who|what|which|where|when|why|how|whether)\b)", re.I
)
SCOPE_CHANGE = re.compile(
    r"\b(?:actually|instead|correction|no longer|confirmed|changed|moved|used to)\b", re.I
)
REASON = re.compile(r"\b(?:because|since|so that|due to|why|reason)\b", re.I)
START_DEPENDENT = re.compile(r"^(?:yes|no|yeah|it|that|this|they|he|she|exactly)\b", re.I)


def sources(frame, scores):
    """Use shared vectors and source structure without labeling any runtime turns."""
    # Lexical views retain each question clause, including clauses the Phase 2
    # query splitter shortened. No additional encoder invocation is needed.
    parts = [tokens(s) for s in QUESTION_PARTS.split(frame.question.text) if tokens(s)]
    parts = parts or [frame.words]
    role = []
    for i, (message, words) in enumerate(zip(frame.history, frame.source_words, strict=True)):
        previous = frame.history[i - 1] if i else None
        following = frame.history[i + 1] if i + 1 < len(frame.history) else None
        preceding_exchange = (
            previous is not None
            and previous.conversation_id == message.conversation_id
            and (previous.role != message.role or previous.model != message.model)
            and "?" in previous.text
        )
        following_exchange = (
            following is not None
            and following.conversation_id == message.conversation_id
            and (following.role != message.role or following.model != message.model)
            and "?" in message.text
        )
        voice = (
            tokens(message.model.split(":", 1)[1])
            if (message.model or "").startswith("speaker:")
            else set()
        )
        overlap = sorted(len(words & p) / max(1, len(p)) for p in parts)
        role.append(
            [
                frame.dense[i],
                frame.lex[i],
                scores[:, i].min(),
                scores[:, i].mean(),
                scores[:, i].max(),
                overlap[0],
                np.mean(overlap),
                overlap[-1],
                len(words & frame.query_anchors) / max(1, len(frame.query_anchors)),
                len(voice & frame.words) / max(1, len(voice)),
                message.role == "user",
                bool(message.reply_to),
                preceding_exchange,
                following_exchange,
                bool(START_DEPENDENT.search(message.text.strip())),
                bool(REASON.search(message.text)),
                bool(SCOPE_CHANGE.search(message.text)),
                any(frame.tags[i]),
                float(frame.current),
                float(frame.past),
                float(frame.personal),
                np.log1p(len(message.text)) / 8,
                i / max(1, len(frame.history) - 1),
                *(frame.proj[i] * frame.qproj[0]),
            ]
        )
    return np.asarray(role, dtype="f")


def padded(sets):
    result = np.full((len(sets), max(1, max(map(len, sets)))), -1, dtype=np.int32)
    for i, group in enumerate(sets):
        result[i, : len(group)] = sorted(group)
    return result


def stats(gather, mask, ordinals):
    gathered = gather[ordinals]
    kept = np.where(mask, gathered, 0)
    count = np.maximum(1, mask.sum(axis=1))
    peak = kept.max(axis=1)
    return peak, kept.sum(axis=1) / count, kept.sum(axis=1)


def table(frame, pn, fixed, incumbent, options):
    """Describe complete contexts and the information changes relative to stock."""
    gather = padded(options)
    have = gather >= 0
    n = len(frame.history)
    selected = np.zeros((len(options), n), dtype=bool)
    rr, cc = have.nonzero()
    selected[rr, gather[rr, cc]] = True
    original = np.zeros(n, dtype=bool)
    original[list(incumbent)] = True
    is_stock = original[gather] & have
    removal = original[None, :] & ~selected
    division = np.maximum(1, selected.sum(axis=1))
    prices = (selected @ frame.costs) / CAP
    values = []
    for rank in pn.T:
        highest, average, total = stats(rank, have, gather)
        added, _, addition_total = stats(rank, have & ~is_stock, gather)
        loss_peak = np.where(removal, rank, 0).max(axis=1)
        loss_total = removal @ rank
        values.extend([highest, average, total, added, addition_total, loss_peak, loss_total])
    queried = sorted(frame.words)
    if queried:
        covered = np.asarray([[term in words for term in queried] for words in frame.source_words])
        conserved = (selected.astype("f") @ covered.astype("f")) > 0
        old_covered = (original.astype("f") @ covered.astype("f")) > 0
        values.extend(
            [
                conserved.mean(axis=1),
                (conserved & ~old_covered).mean(axis=1),
                (~conserved & old_covered).mean(axis=1),
            ]
        )
    else:
        values.extend([np.zeros(len(options))] * 3)
    # Counts are separated from summed evidence so the model can distinguish
    # broad coverage from a long pile of nearly identical messages.
    episodes = {m.conversation_id: j for j, m in enumerate(frame.history)}
    div = np.asarray(
        [len({episodes[frame.history[i].conversation_id] for i in s}) for s in options]
    )
    originals = {i: frame.ids.get(frame.history[i].reply_to) for i in range(n)}
    relationships = [(i, j) for i, j in originals.items() if j is not None]
    if relationships:
        children, parents = map(np.asarray, zip(*relationships, strict=True))
        broken = (selected[:, children] & ~selected[:, parents]).sum(axis=1)
        grounded = (selected[:, children] & selected[:, parents]).sum(axis=1)
    else:
        broken = grounded = np.zeros(len(options))
    # Pairwise novelty uses a cross-context comparison only against the
    # incumbent. This scales with its serialized size, not all source pairs.
    old = sorted(incumbent)
    if old:
        cross = np.maximum(0, frame.vec @ frame.vec[old].T)
        closest = cross.max(axis=1)
        novel = np.maximum(0, 1 - closest)
        replacements = selected.astype("f") @ (cross >= 0.94).astype("f")
        uncovered_stock = (replacements == 0) @ pn[old, 0]
    else:
        novel = np.ones(n)
        uncovered_stock = np.zeros(len(options))
    novel_peak, _, novelty = stats(novel * pn[:, 0], have & ~is_stock, gather)
    values.extend(
        [
            prices,
            selected.sum(axis=1),
            removal.sum(axis=1),
            div / division,
            broken,
            grounded,
            novel_peak,
            novelty,
            uncovered_stock,
            np.asarray([len(fixed - s) for s in options]),
            np.repeat(len(frame.ph), len(options)),
        ]
    )
    return np.column_stack(values).astype("f"), broken


@dataclass
class Model:
    role: Head
    move: Head
    threshold: float
    harm_limit: float
    mode: str

    def save(self, path):
        params = {
            f"{name}_{field}": array
            for name in ("role", "move")
            for field, array in vars(getattr(self, name)).items()
        }
        np.savez_compressed(
            path, **params, threshold=self.threshold, harm_limit=self.harm_limit, mode=self.mode
        )

    @classmethod
    def load(cls, path):
        with np.load(path, allow_pickle=False) as v:
            heads = [
                Head(*(v[f"{name}_{k}"] for k in ("mean", "scale", "weights", "bias")))
                for name in ("role", "move")
            ]
            return cls(*heads, float(v["threshold"]), float(v["harm_limit"]), str(v["mode"]))


def inventory(frame, constructor, incumbent_ids):
    proposals, scores, _, fixed, incumbent, trace = build(frame, constructor, incumbent_ids)
    return proposals, scores, fixed, incumbent, trace


def recombine(frame, scores, incumbent, role, offers):
    """Explore multi-original repairs using the originals already in the pool."""
    ranks = role.predict(sources(frame, scores))
    base = 0.64 * ranks[:, 0] + 0.25 * ranks[:, 1] - 0.36 * ranks[:, 2]
    base += 0.25 * np.maximum(frame.dense, 0) + 0.13 * frame.lex
    closure = [frame.closure([i]) for i in range(len(frame.history))]
    seeds = set(np.argmax(scores, axis=1))
    seeds.update([int(np.argmax(base)), int(np.argmax(frame.dense))])

    def add(items, name):
        if frame.price(items) <= CAP:
            offers.setdefault(items, name)

    for seed in sorted(seeds):
        items = closure[seed]
        if frame.price(items) > CAP:
            continue
        closeness = np.zeros(len(base), dtype="f")
        for i in items:
            closeness = np.maximum(closeness, frame.vec @ frame.vec[i])
        # Novelty changes ordering softly. Semantically similar originals are
        # eligible when they carry evidence or must accompany a reply.
        for i in np.argsort(-(base - 0.18 * closeness), kind="stable"):
            if i in items or base[i] <= 0:
                continue
            enlarged = items | closure[i]
            if frame.price(enlarged) <= CAP:
                items = enlarged
        add(items, "joint_complement")
        # Reoffer the stock originals as complete units in their estimated
        # preservation order, starting with the joint evidence.
        for i in sorted(incumbent - items, key=lambda j: (-base[j], j)):
            enlarged = items | closure[i]
            if frame.price(enlarged) <= CAP:
                items = enlarged
        add(items, "joint_complement_and_stock")
    soft_order = np.argsort(-base, kind="stable")
    for seed in seeds:
        if seed in incumbent:
            continue
        current = closure[seed]
        for i in soft_order:
            if i not in incumbent or i in current:
                continue
            enlarged = current | closure[i]
            if frame.price(enlarged) <= CAP:
                current = enlarged
        add(current, "direct_repair")
    return offers


def features(frame, constructor, scores, fixed, incumbent, proposals, role, mode):
    x = sources(frame, scores)
    pn = role.predict(x)
    if mode == "pooled":
        cache = {}
        pooled = np.stack([set_features(frame, s, scores, constructor, cache) for s in proposals])
        return pooled, np.zeros(len(proposals))
    return table(frame, pn, fixed, incumbent, proposals)


def index_for(features, broken, model):
    logits = model.move.logits(features)
    if model.mode == "pooled":
        # Same transition interface for the representation ablation.
        values = logits[:, 0]
        risk = model.move.predict(features)[:, 2]
    elif model.mode == "contribution":
        values = logits[:, 0] + 0.75 * logits[:, 1] - 0.60 * logits[:, 2]
        risk = model.move.predict(features)[:, 2]
    else:
        values = logits[:, 0] + 0.35 * logits[:, 1] - 0.55 * logits[:, 2]
        risk = model.move.predict(features)[:, 2]
    eligible = (broken <= broken[0]) & (risk <= model.harm_limit)
    eligible[0] = True
    best = int(np.argmax(np.where(eligible, values, -np.inf)))
    if values[best] - values[0] <= model.threshold:
        best = 0
    return best, values, risk


def choose(frame, constructor, model, incumbent_ids):
    start = perf_counter()
    if not frame.history:
        ids, payload = frame.render(())
        return {"ids": ids, "payload": payload, "chars": len(payload), "offer": "empty"}, [], {}
    proposals, scores, fixed, incumbent, trace = inventory(frame, constructor, incumbent_ids)
    if model.mode == "contribution":
        proposals = recombine(frame, scores, incumbent, model.role, proposals)
    options = list(proposals)
    proposal_ms = (perf_counter() - start) * 1000
    start = perf_counter()
    x, broken = features(
        frame, constructor, scores, fixed, incumbent, options, model.role, model.mode
    )
    best, values, risk = index_for(x, broken, model)
    ids, payload = frame.render(options[best])
    return (
        {
            "ids": ids,
            "payload": payload,
            "chars": len(payload),
            "offer": proposals[options[best]],
            "score_delta": float(values[best] - values[0]),
            "estimated_loss": float(risk[best]),
        },
        options,
        trace
        | {
            "proposal_ms": proposal_ms,
            "selector_ms": (perf_counter() - start) * 1000,
            "selected_index": best,
            "offer_count": len(options),
        },
    )
