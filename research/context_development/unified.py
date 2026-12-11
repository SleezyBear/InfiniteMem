"""Content-driven unified selector: semantic retrieval + learned sufficiency heads.

The deployed selector never inspects dataset or conversation identity.  It reads
the question, the delivered Compression stock, and the candidate originals; the
same heads score every population.
"""

import os
import re
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from research.context_development.compact import Edits, Model, Scope
from research.context_development.data import OUT
from research.context_development.semantic_features import SemanticFeatures
from research.context_interaction.model import sigmoid

QUESTION = re.compile(r"\?\s*$")


def question_like(text):
    return bool(QUESTION.search(text))


def option_units(frame, *, source_sessions=None):
    """Conversation-thread candidates: replies, Q/A pairs, and bounded sessions."""
    history = frame.history
    units = {frame.closure((i,)) for i in range(len(history))}
    if source_sessions is not None:
        for identifiers in source_sessions.values():
            positions = [frame.ids.get(identity) for identity in identifiers]
            for i, j in zip(positions, positions[1:]):
                if i is None or j is None or history[i].role == history[j].role:
                    continue
                if question_like(history[i].text) or question_like(history[j].text):
                    units.add(frame.closure((i, j)))
            if 2 <= len(positions) <= 24 and None not in positions:
                units.add(frame.closure(positions))
        return sorted(units, key=lambda unit: (len(unit), sorted(unit)))

    for i in range(len(history) - 1):
        left, right = history[i], history[i + 1]
        if left.conversation_id != right.conversation_id or left.role == right.role:
            continue
        if question_like(left.text) or question_like(right.text):
            units.add(frame.closure((i,)) | frame.closure((i + 1,)))
    sessions = {}
    for i, message in enumerate(history):
        sessions.setdefault(message.conversation_id, []).append(i)
    for indices in sessions.values():
        if 2 <= len(indices) <= 24:
            unit = frozenset().union(*(frame.closure((i,)) for i in indices))
            units.add(unit)
    return sorted(units, key=lambda unit: (len(unit), sorted(unit)))


def diverse_options(options, scores, limit):
    """Share the candidate budget between joint units and distinct originals."""
    ranked = sorted(
        dict.fromkeys(options),
        key=lambda option: (-max(float(scores[i]) for i in option), min(option)),
    )
    shortest = {}
    for option in sorted(ranked, key=lambda ids: (len(ids), sorted(ids))):
        for i in option:
            shortest.setdefault(i, option)
    ordered = sorted(shortest, key=lambda i: (-float(scores[i]), i))
    primaries = list(dict.fromkeys(shortest[i] for i in ordered))[: (limit + 1) // 2]
    return list(dict.fromkeys([*primaries, *ranked]))[:limit]


WITNESS_MODEL = OUT / "unified-witness.npz"
COMPLETE_MODEL = OUT / "unified-complete.npz"
REMOVE_MODEL = OUT / "unified-remove.npz"
STOCK_MODEL = OUT / "unified-stock.npz"
COLLECTIVE_MODEL = OUT / "unified-collective.npz"
GATE_THRESHOLD = float(os.environ.get("UNIFIED_GATE", "0.50"))
ADD_THRESHOLD = float(os.environ.get("UNIFIED_ADD", "0.50"))
COMPLETE_THRESHOLD = float(os.environ.get("UNIFIED_COMPLETE", "0.50"))
PROTECT_THRESHOLD = float(os.environ.get("UNIFIED_PROTECT", "0.50"))
MAX_EDITS = int(os.environ.get("UNIFIED_EDITS", "4"))
MAX_REMOVALS = int(os.environ.get("UNIFIED_REMOVALS", "6"))
COLLECTIVE_ENABLED = os.environ.get("UNIFIED_COLLECTIVE", "0") == "1"


@dataclass
class Heads:
    witness: Model
    complete: Model
    remove: Model
    stock: Model
    collective: Model | None = None

    @classmethod
    def load(cls, root=OUT):
        root = Path(root)
        collective = root / "unified-collective.npz"
        return cls(
            Model.load(root / "unified-witness.npz"),
            Model.load(root / "unified-complete.npz"),
            Model.load(root / "unified-remove.npz"),
            Model.load(root / "unified-stock.npz"),
            Model.load(collective) if collective.exists() else None,
        )


def candidate_matrix(scope, stock, options, semantic, roles=True):
    base = np.asarray([scope.role_view(stock, option) for option in options], dtype="f")
    sem = semantic.candidate_features(scope, stock, options)
    if not roles:
        return np.concatenate((base, sem), axis=1)
    role = semantic.candidate_role_features(scope, options)
    return np.concatenate((base, sem, role), axis=1)


def fast_candidate_matrix(scope, stock, options, semantic, roles=True):
    """Cheap per-candidate features: edit view plus semantic/role summaries."""
    base = np.stack(
        [
            np.atleast_2d(
                scope.edits.view(stock, np.asarray(sorted(option), dtype=int))
            )[0]
            for option in options
        ]
    ).astype("f")
    sem = semantic.candidate_features(scope, stock, options)
    if not roles:
        return np.concatenate((base, sem), axis=1)
    role = semantic.candidate_role_features(scope, options)
    return np.concatenate((base, sem, role), axis=1)


def stock_stats(scope, stock, semantic):
    """Compact structural and semantic summary of one delivered context."""
    base = scope.view(frozenset(), stock)
    stats = base[-8:] if len(base) >= 8 else base
    return np.concatenate(
        (
            stats,
            semantic.stock_features(scope, stock),
            semantic.stock_role_features(scope.edits.frame, stock),
        )
    ).astype("f")


def _top2(values):
    ordered = np.sort(np.asarray(values, dtype="f"))[::-1]
    if len(ordered) == 0:
        return 0.0, 0.0
    first = float(ordered[0])
    second = float(ordered[1]) if len(ordered) > 1 else 0.0
    return first, second


def gate_vector(stats, stock_units, candidates, heads):
    """Sufficiency decision from stock structure and both witness populations."""
    if len(stock_units):
        unit_scores = sigmoid(heads.witness.network.forward(stock_units)[0])[:, 0]
        unit_complete = sigmoid(heads.complete.network.forward(stock_units)[0])[:, 0]
    else:
        unit_scores = np.zeros(0, "f")
        unit_complete = np.zeros(0, "f")
    if len(candidates):
        candidate_scores = sigmoid(heads.witness.network.forward(candidates)[0])[:, 0]
        candidate_complete = sigmoid(heads.complete.network.forward(candidates)[0])[:, 0]
    else:
        candidate_scores = np.zeros(0, "f")
        candidate_complete = np.zeros(0, "f")
    s1, s2 = _top2(unit_scores)
    o1, o2 = _top2(candidate_scores)
    c1, c2 = _top2(unit_complete)
    d1, _ = _top2(candidate_complete)
    return np.concatenate(
        (
            stats,
            np.asarray(
                [
                    s1,
                    s2,
                    float(np.mean(unit_scores)) if len(unit_scores) else 0.0,
                    float(np.mean(unit_scores >= 0.50)) if len(unit_scores) else 0.0,
                    float(np.mean(unit_scores >= 0.80)) if len(unit_scores) else 0.0,
                    o1,
                    o2,
                    float(np.mean(candidate_scores)) if len(candidate_scores) else 0.0,
                    float(np.mean(candidate_scores >= 0.50)) if len(candidate_scores) else 0.0,
                    o1 - s1,
                    c1,
                    c2,
                    float(np.mean(unit_complete >= 0.50)) if len(unit_complete) else 0.0,
                    d1,
                    float(np.mean(candidate_complete >= 0.50)) if len(candidate_complete) else 0.0,
                ],
                dtype="f",
            ),
        )
    )



def facet_features(scope, ids, semantic):
    frame = scope.edits.frame
    ids = sorted(ids)
    if not ids:
        return np.zeros(6, "f")
    values = []
    for facet in frame.ph:
        cos = semantic.cosines(facet, frame.history)
        values.append(max(float(cos[i]) for i in ids))
    if not values:
        return np.zeros(6, "f")
    array = np.asarray(values, dtype="f")
    return np.asarray(
        [
            float(array.mean()),
            float(array.max()),
            float(array.min()),
            float(np.mean(array >= 0.50)),
            float(np.mean(array < 0.30)),
            float(len(array)),
        ],
        dtype="f",
    )


def collective_vector(scope, ids, semantic, heads):
    if heads.collective is None or not ids:
        return None
    stats = stock_stats(scope, ids, semantic)
    units = candidate_matrix(
        scope, ids, [frozenset([i]) for i in sorted(ids)], semantic, roles=True
    )
    return np.concatenate(
        (
            gate_vector(
                stats,
                units,
                np.zeros((0, units.shape[1]), "f"),
                heads,
            ),
            facet_features(scope, ids, semantic),
        )
    )


def collective_pair_probability(stock_vector, final_vector, heads):
    if heads.collective is None or stock_vector is None or final_vector is None:
        return 1.0
    vector = np.concatenate(
        (stock_vector, final_vector, final_vector - stock_vector)
    ).astype("f")
    return float(
        sigmoid(heads.collective.network.forward(np.asarray([vector]))[0])[0, 0]
    )


@dataclass
class Prepared:
    frame: object
    edits: object
    scope: object
    stock: frozenset
    options: list
    features: np.ndarray
    witness: np.ndarray
    complete: np.ndarray
    sem: np.ndarray
    risk: dict
    protected: frozenset
    gate: float
    stock_witness_max: float
    old_stock_score: float
    collective_stock: object
    stock_witness: np.ndarray


def proposal_priority(witness, complete, semantic):
    return 0.4 * witness + 0.2 * complete + 0.4 * semantic


def normalized_relevance(features):
    relevance = features[:, features.shape[1] - 10]
    if len(relevance) <= 1:
        return np.ones_like(relevance)
    return (relevance - relevance.min()) / max(1e-8, float(relevance.max() - relevance.min()))


def preservation_policy(prepared, *, matched_tokens):
    """Apply the verified SEL7 edit and preservation settings."""
    return {
        "mode": "witness",
        "max_edits": 8,
        "max_removals": 6,
        "gate_threshold": 1.10 if matched_tokens else 0.75,
        "add_threshold": 0.50,
        "complete_threshold": 0.50,
        "protect_threshold": 0.50,
        "verify": True,
        "safe_gate": 0.0,
        "priority_scores": proposal_priority(prepared.witness, prepared.complete, prepared.sem),
        "accept_scores": np.maximum(prepared.witness, prepared.sem),
        "old_protect": matched_tokens,
    }


def prepare(
    frame,
    bank,
    stock_ids,
    count,
    limit,
    semantic: SemanticFeatures,
    heads: Heads,
    *,
    candidate_limit=32,
    gate_outside=True,
    source_sessions=None,
    diversify=False,
):
    edits = Edits(frame, bank, measure=count, limit=limit)
    scope = Scope(edits, focused=True)
    stock = frozenset(frame.ids[m] for m in stock_ids if m in frame.ids)
    stats = stock_stats(scope, stock, semantic) if stock else np.zeros(0, "f")
    options = []
    for unit in option_units(frame, source_sessions=source_sessions):
        option = frozenset(unit - stock)
        if option:
            options.append(option)
    if not options:
        gate = 0.0
        if stock:
            units = candidate_matrix(
                scope,
                stock,
                [frozenset([i]) for i in sorted(stock)],
                semantic,
                roles=True,
            )
            gate = float(
                sigmoid(
                    heads.stock.network.forward(
                        np.asarray(
                            [
                                gate_vector(
                                    stats,
                                    units,
                                    np.zeros((0, heads.witness.network.first.shape[0]), "f"),
                                    heads,
                                )
                            ]
                        )
                    )[0]
                )[0, 0]
            )
        return Prepared(
            frame,
            edits,
            scope,
            stock,
            [],
            np.zeros((0, 0), "f"),
            np.zeros(0, "f"),
            np.zeros(0, "f"),
            np.zeros(0, "f"),
            {},
            frozenset(),
            gate,
            0.0,
            0.0,
            collective_vector(scope, stock, semantic, heads)
            if stock and COLLECTIVE_ENABLED
            else None,
            np.zeros(0, "f"),
        )
    if candidate_limit and len(options) > candidate_limit:
        cos = semantic.cosines(frame.question.text, frame.history)
        if diversify:
            options = diverse_options(options, cos, candidate_limit)
        else:
            options = sorted(
                options,
                key=lambda option: (-max(float(cos[i]) for i in option), min(option)),
            )[:candidate_limit]
    features = candidate_matrix(scope, stock, options, semantic)
    witness = sigmoid(heads.witness.network.forward(features)[0])[:, 0]
    complete = sigmoid(heads.complete.network.forward(features)[0])[:, 0]
    sem = normalized_relevance(features)
    if stock:
        stock_features = candidate_matrix(
            scope, stock, [frozenset([i]) for i in sorted(stock)], semantic, roles=False
        )
        removal_probability = sigmoid(heads.remove.network.forward(stock_features)[0])[:, 0]
        risk = dict(zip(sorted(stock), removal_probability, strict=True))
        units = candidate_matrix(
            scope,
            stock,
            [frozenset([i]) for i in sorted(stock)],
            semantic,
            roles=True,
        )
        stock_witness_scores = sigmoid(heads.witness.network.forward(units)[0])[:, 0]
        stock_witness_max = float(stock_witness_scores.max())
        outside = features if gate_outside else np.zeros(
            (0, heads.witness.network.first.shape[0]), "f"
        )
        gate = float(
            sigmoid(
                heads.stock.network.forward(
                    np.asarray([gate_vector(stats, units, outside, heads)])
                )[0]
            )[0, 0]
        )
    else:
        risk = {}
        stock_witness_scores = np.zeros(0, "f")
        stock_witness_max = 0.0
        gate = 0.0
    old_stock = None
    from research.context_development.compact import stock_complete_score

    if stock:
        old_stock = stock_complete_score(edits, stock, None)
    return Prepared(
        frame,
        edits,
        scope,
        stock,
        options,
        features,
        witness,
        complete,
        sem,
        risk,
        frozenset(),
        gate,
        stock_witness_max,
        float(old_stock) if old_stock is not None else 0.0,
        collective_vector(scope, stock, semantic, heads)
        if stock and COLLECTIVE_ENABLED
        else None,
        stock_witness_scores if stock else np.zeros(0, "f"),
    )


def apply_case(
    prepared: Prepared,
    heads: Heads,
    semantic: SemanticFeatures,
    count,
    limit,
    *,
    gate_threshold=GATE_THRESHOLD,
    add_threshold=ADD_THRESHOLD,
    complete_threshold=COMPLETE_THRESHOLD,
    protect_threshold=PROTECT_THRESHOLD,
    max_edits=MAX_EDITS,
    max_removals=MAX_REMOVALS,
    mode="witness",
    semantic_top=4,
    verify=True,
    safe_gate=0.0,
    safe_add=0.30,
    safe_removals=12,
    priority_scores=None,
    accept_scores=None,
    protect_strong=1.10,
    old_protect=True,
    stock_guard=True,
    strong_removal_cap=10**9,
):
    stock = prepared.stock
    meta = {
        "gate": prepared.gate,
        "added": 0,
        "removed": 0,
        "assessed": len(prepared.options),
    }
    if prepared.gate >= gate_threshold:
        return stock, meta
    if not prepared.options:
        return stock, meta
    witness = prepared.witness
    complete = prepared.complete
    sem = prepared.sem
    options = prepared.options
    if mode == "semantic":
        order = np.argsort(-sem, kind="stable")
        cutoff = 1.0 - semantic_top / max(1, len(options))
        budget = semantic_top
    else:
        if priority_scores is None:
            priority = 0.6 * witness + 0.3 * complete + 0.1 * sem
        else:
            priority = np.asarray(priority_scores, dtype="f")
        order = np.argsort(-priority, kind="stable")
        cutoff = None
        budget = max_edits
    protected = frozenset(i for i in stock if prepared.risk.get(i, 1.0) >= protect_threshold)
    safe = prepared.gate < safe_gate
    if safe:
        protected = frozenset()
        max_removals = max(max_removals, safe_removals)
    removal_cap = (
        strong_removal_cap if strong_removal_cap < 10**8 else max_removals
    )
    if prepared.stock_witness_max >= protect_strong:
        protected = frozenset(stock)
    if (
        stock_guard
        and prepared.stock_witness_max >= 0.75
        and len(prepared.stock_witness)
        and len(prepared.stock_witness) == len(stock)
    ):
        ordered = sorted(stock)
        high = {
            i
            for i, score in zip(ordered, prepared.stock_witness, strict=True)
            if score >= 0.40
        }
        top = {
            ordered[int(k)]
            for k in np.argsort(-prepared.stock_witness, kind="stable")[:3]
        }
        protected = protected | high | top
    if old_protect and stock:
        from research.context_development.compact import witness_protection

        protected = protected | witness_protection(prepared.scope, stock)
    selected = set(stock)
    removed_total = set()
    added = 0
    for k in order:
        if added >= budget:
            break
        if mode == "semantic":
            if sem[k] < cutoff:
                continue
        elif (
            (accept_scores[k] if accept_scores is not None else witness[k])
            < (safe_add if safe else add_threshold)
            and complete[k] < complete_threshold
        ):
            continue
        option = options[k]
        delta = option - selected
        if not delta:
            continue
        trial = selected | delta
        removed = set(removed_total)
        if prepared.edits.occupancy(frozenset(trial)) > 1.0:
            candidates = sorted(
                (i for i in stock if i in selected and i not in option),
                key=lambda i: (prepared.risk.get(i, 1.0), -prepared.frame.costs[i], i),
            )
            for i in candidates:
                if prepared.edits.occupancy(frozenset(trial)) <= 1.0:
                    break
                group = {j for j in trial if i in prepared.edits.units[j]}
                if group & option or group & protected:
                    continue
                if len(removed | (group - option)) > removal_cap:
                    continue
                trial -= group
                removed |= group
        if prepared.edits.occupancy(frozenset(trial)) > 1.0:
            continue
        selected = trial
        removed_total |= removed
        added += 1
    if verify and stock - selected:
        from research.context_development.compact import stock_complete_score

        if heads.collective is not None and os.environ.get("UNIFIED_COLLECTIVE", "0") == "1":
            final_vector = collective_vector(
                prepared.scope, frozenset(selected), semantic, heads
            )
            pair_probability = collective_pair_probability(
                prepared.collective_stock, final_vector, heads
            )
            meta["collective_pair"] = pair_probability
            if pair_probability < 0.50:
                meta["reverted"] = "collective"
                return stock, meta
        old_final = stock_complete_score(prepared.edits, frozenset(selected), None)
        if (
            old_final is not None
            and prepared.old_stock_score >= 0.65
            and prepared.stock_witness_max >= 0.50
            and prepared.gate < 0.18
            and old_final < prepared.old_stock_score
        ):
            meta["reverted"] = "old-complete"
            return stock, meta
        final_probe = candidate_matrix(
            prepared.scope,
            frozenset(selected),
            [frozenset([i]) for i in sorted(selected)],
            semantic,
            roles=True,
        )
        final_witness = float(sigmoid(heads.witness.network.forward(final_probe)[0])[:, 0].max())
        meta["stock_witness"] = prepared.stock_witness_max
        meta["final_witness"] = final_witness
        if final_witness + 0.025 < prepared.stock_witness_max:
            meta["reverted"] = "witness"
            return stock, meta
    meta["added"] = added
    meta["removed"] = len(stock - selected)
    return frozenset(selected), meta


def select_case(
    frame,
    bank,
    stock_ids,
    count,
    limit,
    semantic: SemanticFeatures,
    heads: Heads,
    **options,
):
    prepared = prepare(
        frame,
        bank,
        stock_ids,
        count,
        limit,
        semantic,
        heads,
        candidate_limit=options.pop("candidate_limit", 32),
        source_sessions=options.pop("source_sessions", None),
        diversify=options.pop("diversify", False),
    )
    return apply_case(prepared, heads, semantic, count, limit, **options)
