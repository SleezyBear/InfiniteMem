"""Predict the contribution of an original relative to the context already selected."""

import numpy as np

from research.context_interaction.model import sigmoid

from .evidence_state import matched_contexts
from .retention import RetentionView
from .retention import fit as fit_counterfactual


class MarginalView(RetentionView):
    def additions(self, original, selected):
        trial = selected | self.frame.closure((original,))
        return np.concatenate(
            (self.row(original, trial, selected), self.features(trial) - self.features(selected))
        ).astype("f")

    def training_rows(self, stock, groups, count, limit, competitors):
        if not groups:
            return []
        contexts = matched_contexts(self, stock, groups, count, limit, represent=False)
        annotated = frozenset().union(*groups)
        rows = []
        for selected, sufficient in contexts:
            best = max(len(group & selected) / len(group) for group in groups)
            for i in sorted((annotated | competitors) - selected):
                closed = selected | self.frame.closure((i,))
                if count(closed) > limit:
                    continue
                progress = max(len(group & closed) / len(group) for group in groups)
                if progress > best:
                    rows.append((self.additions(i, selected), True))
                elif sufficient or i in competitors:
                    rows.append((self.additions(i, selected), False))
        return rows


def fit(batches, *, seed=17523, epochs=180):
    return fit_counterfactual(batches, seed=seed, epochs=epochs)


def select(view, prepared, incumbent, count, limit, model, removal_model, *, depth=8):
    stock = prepared.stock
    selected = frozenset(incumbent)
    protected = set()
    if stock:
        perturb = view.replacements(stock)
        rows = np.stack([view.row(i, stock, retained) for i, retained in perturb.items()])
        removal = sigmoid(removal_model.forward(rows)[0])[:, 0]
        for i, hazard in zip(perturb, removal, strict=True):
            if max(prepared.risk.get(i, 0.0), hazard) >= 0.5:
                protected.add(i)
    units = [view.frame.closure((i,)) for i in range(len(view.frame.history))]
    seen = {selected}
    moves = 0
    scored = 0
    for _ in range(depth):
        shortlist = view.proposal_order(set(range(len(units))) - selected, selected)[:24]
        if not shortlist:
            break
        features = np.stack([view.additions(i, selected) for i in shortlist])
        scores = model.forward(features)[0][:, 0]
        scored += len(scores)
        changed = False
        for j in np.argsort(-scores, kind="stable"):
            if scores[j] <= 0.0:
                break
            original = shortlist[j]
            trial = selected | units[original]
            if count(trial) > limit:
                alternatives = view.replacements(trial)
                removable = {
                    i: remainder for i, remainder in alternatives.items()
                    if (trial - remainder).isdisjoint(protected | units[original])
                    and count(remainder) <= limit
                }
                if not removable:
                    continue
                risk = removal_model.forward(
                    np.stack([view.row(i, trial, r) for i, r in removable.items()])
                )[0][:, 0]
                k = int(np.argmin(risk))
                if risk[k] >= 0.0:
                    continue
                trial = tuple(removable.values())[k]
            if trial not in seen:
                selected = trial
                seen.add(trial)
                moves += 1
                changed = True
                break
        if not changed:
            break
    return selected, {"accepted_edits": moves, "marginal_states_scored": scored}


def restore(view, stock, chosen, count, limit, model):
    """Compare incoming and outgoing original evidence in the resulting context."""
    selected = frozenset(chosen)
    repaired = 0
    remaining = set(stock - selected)
    while remaining:
        candidates = sorted(remaining)
        scores = model.forward(
            np.stack([view.additions(i, selected) for i in candidates])
        )[0][:, 0]
        winner = int(np.argmax(scores))
        incoming = candidates[winner]
        utility = scores[winner]
        if utility <= 0.0:
            break
        remaining.remove(incoming)
        protected = stock | view.frame.closure((incoming,))
        trial = selected | view.frame.closure((incoming,))
        if count(trial) > limit:
            exchanges = {
                j: candidate for j, candidate in view.replacements(trial).items()
                if (trial - candidate).isdisjoint(protected)
                and count(candidate) <= limit
            }
            if not exchanges:
                continue
            losses = model.forward(
                np.stack([view.additions(j, candidate) for j, candidate in exchanges.items()])
            )[0][:, 0]
            loser = int(np.argmin(losses))
            if losses[loser] >= utility:
                continue
            trial = tuple(exchanges.values())[loser]
        selected = trial
        remaining.difference_update(selected)
        repaired += 1
    return selected, repaired


def add_discovered(view, incumbent, candidates, count, limit, model, *, max_edits=8):
    """Use newly discovered originals only when they add predicted evidence within budget."""
    selected = frozenset(incumbent)
    added = 0
    for _ in range(max_edits):
        offered = view.proposal_order(candidates - selected, selected)[:24]
        options = [
            (i, selected | view.frame.closure((i,))) for i in offered
        ]
        eligible = [
            (i, trial) for i, trial in options if trial != selected and count(trial) <= limit
        ]
        if not eligible:
            break
        rows = np.stack([view.additions(i, selected) for i, _ in eligible])
        scores = model.forward(rows)[0][:, 0]
        best = int(np.argmax(scores))
        if scores[best] <= 0:
            break
        selected = eligible[best][1]
        added += 1
    return selected, {"discovered_edits": added}
