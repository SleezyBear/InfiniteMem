"""Context-conditional protection of individual load-bearing originals."""

from dataclasses import replace

import numpy as np

from research.context_interaction.model import Network, sigmoid

from .attribution import actor_scores, competing_accounts
from .evidence_state import EvidenceState, matched_contexts
from .unified import apply_case


class RetentionView(EvidenceState):
    def row(self, original, before, remaining):
        adjacent = sorted(remaining)
        overlap = self.lexical[original] @ self.lex_weight
        similarity = self.similarity[original]
        facet = self.facets[original]
        if adjacent:
            retained_lex = self.lexical[adjacent].max(axis=0)
            retained_facets = self.facets[adjacent].max(axis=0)
            semantic = np.maximum(0, self.frame.vec[adjacent] @ self.frame.vec[original])
            same_session = np.asarray([self.session[i] == self.session[original] for i in adjacent])
            same_role = self.roles[adjacent] == self.roles[original]
            continuation = np.maximum(0, self.similarity[adjacent])
            nearby = np.asarray([abs(i - original) <= 2 for i in adjacent])
            episode = (semantic * same_session).max()
            repetition = (semantic * same_role * same_session).max()
            other_episode = (semantic * ~same_session).max()
            counterpart = (continuation * same_session * ~same_role * nearby).max()
            omitted_words = self.lexical[original] @ ((1 - retained_lex) * self.lex_weight)
            facet_decrease = np.maximum(0, facet - retained_facets)
        else:
            episode = repetition = other_episode = counterpart = 0
            omitted_words = overlap
            facet_decrease = np.maximum(0, facet)
        direct_children = sum(p == original for i, p in self.parent.items() if i in before)
        return np.asarray(
            [
                similarity, overlap, float(facet.max()), float(facet.mean()),
                *self.cues[original], self.roles[original],
                np.log1p(len(self.frame.history[original].text)),
                original in self.parent, np.log1p(direct_children),
                omitted_words, float(facet_decrease.max()), float(facet_decrease.mean()),
                episode, repetition, other_episode, counterpart,
            ],
            dtype="f",
        )

    def replacements(self, selected):
        members = self.frame
        return {
            i: frozenset(j for j in selected if i not in members.closure((j,)))
            for i in sorted(selected)
        }

    def training_rows(self, stock, groups, count, limit):
        if not groups:
            return []
        contexts = matched_contexts(
            self, stock, groups, count, limit, represent=False
        )
        rows = []
        for before, sufficient in contexts:
            if not sufficient:
                continue
            for original, remaining in self.replacements(before).items():
                breaks_all = not any(group <= remaining for group in groups)
                rows.append((self.row(original, before, remaining), breaks_all))
        return rows

    def delivered_rows(self, stock, delivered, groups, count, limit):
        """Label removals proposed by an actual capacity-feasible selector."""
        before = [group for group in groups if group <= stock]
        if not before or count(delivered) > limit:
            return []
        sufficient = any(group <= delivered for group in groups)
        reviewed = frozenset().union(*before)
        return [
            (
                self.row(i, delivered | self.frame.closure((i,)), delivered),
                not sufficient,
            )
            for i in sorted(stock - delivered)
            if sufficient or i in reviewed
        ]


class AnchoredRetentionView(RetentionView):
    """Add attributable question and antecedent signals from actual nearby turns."""

    def __init__(self, frame, semantic, sessions):
        super().__init__(frame, semantic)
        self.nearby = {}
        for originals in sessions.values():
            for j, identity in enumerate(originals):
                index = frame.ids.get(identity)
                if index is not None:
                    self.nearby[index] = tuple(
                        frame.ids[m] for m in originals[max(0, j - 2):j]
                        if m in frame.ids
                    )

    def row(self, original, before, remaining):
        base = super().row(original, before, remaining)
        nearby = self.nearby.get(original, ())
        antecedents = [
            i for i in nearby if self.roles[i] != self.roles[original]
            and self.frame.history[i].text.rstrip().endswith("?")
        ]
        event = [i for i in nearby if self.roles[i] == self.roles[original]]
        referent = (self.lexical[original] @ self.lex_weight).item()
        if nearby:
            evidence = self.lexical[list(nearby)].max(axis=0)
            grounded = float(evidence @ ((1 - self.lexical[original]) * self.lex_weight))
        else:
            grounded = 0.0
        return np.concatenate(
            (
                base,
                np.asarray(
                    [
                        max((self.similarity[i] for i in antecedents), default=0),
                        max((self.similarity[i] for i in event), default=0),
                        any(i in remaining for i in antecedents),
                        any(i in remaining for i in event),
                        grounded,
                        grounded * (1 - referent),
                    ],
                    dtype="f",
                ),
            )
        )


class AttributedRetentionView(AnchoredRetentionView):
    def __init__(self, frame, semantic, sessions, originals, *, first_person=False):
        super().__init__(frame, semantic, sessions)
        self.originals = tuple(originals)
        self.actor = actor_scores(
            frame.question.text, self.originals, frame.history, first_person=first_person,
        )

    def row(self, original, before, remaining):
        base = super().row(original, before, remaining)
        alternatives = [self.similarity[i] for i in remaining if self.actor[i] > 0]
        binding = self.actor[original]
        return np.concatenate(
            (
                base,
                np.asarray(
                    [binding, binding * self.similarity[original], max(alternatives, default=0)],
                    dtype="f",
                ),
            )
        )


def fit(batches, *, seed=708, epochs=180):
    inputs, labels, weights, pairs = [], [], [], []
    for board in batches:
        positives = [i for i, (_, label) in enumerate(board) if label]
        negatives = [i for i, (_, label) in enumerate(board) if not label]
        if not positives or not negatives:
            continue
        offset = len(inputs)
        pairs.extend((offset + i, offset + j) for i in positives for j in negatives[:24])
        for row, necessary in board:
            inputs.append(row)
            labels.append(float(necessary))
            weights.append(1 / len(positives if necessary else negatives))
    if not inputs:
        raise ValueError("No witnessed removal counterfactuals")
    matrix = np.asarray(inputs, dtype="f")
    target = np.asarray(labels, dtype="f")[:, None]
    network = Network.create(matrix, 1, seed, hidden=24)
    network.fit(matrix, target, epochs, np.asarray(weights, dtype="f"), match=pairs)
    return network, {"rows": len(inputs), "pairs": len(pairs), "epochs": epochs, "seed": seed}


def select(view, prepared, heads, semantic, count, limit, model, policy):
    stock = prepared.stock
    counterfactuals = view.replacements(stock)
    if not counterfactuals or not prepared.options:
        return stock, {"assessed": 0}
    inputs = np.stack([view.row(i, stock, retained) for i, retained in counterfactuals.items()])
    risk = sigmoid(model.forward(inputs)[0])[:, 0]
    protection = {
        i: max(prepared.risk[i], float(score))
        for i, score in zip(counterfactuals, risk, strict=True)
    }
    retained = replace(prepared, risk=protection)
    selected, meta = apply_case(retained, heads, semantic, count, limit, **policy)
    return selected, meta | {"protected_by_counterfactual": int(np.count_nonzero(risk >= 0.50))}


def postcheck(view, prepared, incumbent, heads, semantic, count, limit, model, policy):
    """Judge each removal against the actual proposed replacement context."""
    stock = prepared.stock
    omitted = sorted(stock - incumbent)
    if not omitted:
        return incumbent, {"postchecked_removals": 0}
    rows = np.stack([
        view.row(i, incumbent | view.frame.closure((i,)), incumbent) for i in omitted
    ])
    logits = model.forward(rows)[0][:, 0]
    if not np.any(logits >= 0):
        return incumbent, {"postchecked_removals": len(omitted)}
    restricted, meta = select(view, prepared, heads, semantic, count, limit, model, policy)
    return restricted, meta | {"postchecked_removals": len(omitted), "postchecked_alternate": True}


def repack(view, prepared, incumbent, heads, semantic, count, limit, model, policy):
    """Find safe space for original evidence and a proposed addition together."""
    stock = prepared.stock
    omitted = sorted(stock - incumbent)
    if not omitted:
        return incumbent, {"protected_repacking": 0}
    replacements = view.replacements(stock)
    decorated = isinstance(view, AttributedRetentionView)
    features = [
        view.row(i, incumbent | view.frame.closure((i,)), incumbent)
        if decorated else view.row(i, stock, replacements[i])
        for i in omitted
    ]
    logits = model.forward(np.stack(features))[0][:, 0]
    protected = {i for i, risk in zip(omitted, logits, strict=True) if risk >= 0}
    if not protected:
        return incumbent, {"protected_repacking": 0}
    needed = view.frame.closure(protected | (incumbent - stock))
    selected = incumbent | needed
    remaining_steps = policy["max_removals"]
    while count(selected) > limit and remaining_steps:
        candidates = {
            i: remaining for i, remaining in view.replacements(selected).items()
            if needed <= remaining and len(selected - remaining) <= remaining_steps
        }
        if not candidates:
            break
        features = [view.row(i, selected, candidate) for i, candidate in candidates.items()]
        risks = model.forward(np.stack(features))[0][:, 0]
        best = int(np.argmin(risks))
        if risks[best] >= 0:
            break
        replacement = tuple(candidates.values())[best]
        remaining_steps -= len(selected - replacement)
        selected = replacement
    if count(selected) <= limit:
        return selected, {"protected_repacking": len(protected)}
    restricted, meta = select(view, prepared, heads, semantic, count, limit, model, policy)
    return restricted, meta | {"protected_repacking": 0}


def repack_with_attribution(
    view, prepared, incumbent, heads, semantic, count, limit, attributed, unbound, policy,
):
    attributed_view = view
    if any(view.actor != 0):
        network = attributed.network
    else:
        view = RetentionView(view.frame, semantic)
        network = unbound.network
    selected, meta = repack(
        view, prepared, incumbent, heads, semantic, count, limit, network, policy,
    )
    frame = attributed_view.frame
    rejected = competing_accounts(
        frame.question.text, frame.history, selected, selected - prepared.stock,
        attributed_view.originals,
    )
    removable = {i for i in rejected if frame.closure(selected - {i}) == selected - {i}}
    return selected - removable, meta | {"competing_accounts_removed": len(removable)}
