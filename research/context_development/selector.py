"""Learn the value and preservation cost of edits to the actual stock context."""

from dataclasses import dataclass

import numpy as np

from research.context_interaction.model import Network, sigmoid
from research.context_selection.engine import CAP

PARAMETERS = ("mean", "scale", "first", "bias", "last", "final")


class Edits:
    def __init__(self, frame, bank, measure=None, limit=CAP):
        self.frame = frame
        self.measure = measure or frame.price
        self.limit = limit
        self.budget_usage = {}
        self.retained_state = None
        self.cues = bank[:, :, [0, 1, 3]]
        self.inputs = np.column_stack(
            (
                bank[:, 0],
                bank.max(axis=1),
                frame.lex,
                frame.dense,
                frame.tags,
                np.log1p(frame.costs) / 10,
            )
        )
        self.units = [frame.closure((i,)) for i in range(len(frame.history))]
        self.indices = np.arange(len(frame.history))
        self.parents = [frame.ids.get(m.reply_to, -1) for m in frame.history]
        self.conversation = np.asarray([m.conversation_id for m in frame.history])
        self.roles = np.asarray([m.role for m in frame.history])
        self.meaning = frame.vec / np.maximum(
            np.linalg.norm(frame.vec, axis=1, keepdims=True), 1e-7
        )
        self.values = [
            set(w for w in s if any(ch.isdigit() for ch in w)) for s in frame.source_words
        ]

    def occupancy(self, members):
        key = frozenset(members)
        if key not in self.budget_usage:
            self.budget_usage[key] = self.measure(key) / self.limit
        return self.budget_usage[key]

    def view(self, members, candidates=None):
        """Read the candidate against the most similar retained originals and query facets."""
        if candidates is None:
            candidates = self.indices
        n = len(candidates)
        orig = self.inputs[candidates]
        aux = np.zeros((n, 33), dtype="f")
        occupied = np.log1p(len(members)) / 5
        cost = self.occupancy(members)
        state = np.column_stack((np.full(n, occupied), np.full(n, cost)))
        if not members:
            return np.column_stack((orig, aux, state)).astype("f")
        if self.retained_state is None or self.retained_state[0] != members:
            ids = np.asarray(sorted(members))
            retained_cues = self.cues[ids]
            coverage = retained_cues.max(axis=0)
            retained_parents = {self.parents[i] for i in ids}
            self.retained_state = (
                frozenset(members), ids, retained_cues, coverage, retained_parents,
            )
        _, ids, retained_cues, coverage, retained_parents = self.retained_state
        sim = self.meaning[candidates] @ self.meaning[ids].T
        sim[candidates[:, None] == ids] = -2
        nearest = ids[np.argmax(sim, axis=1)]
        available = np.any(sim > -1.5, axis=1)
        f = self.frame
        same = self.conversation[candidates] == self.conversation[nearest]
        roles = self.roles[candidates] == self.roles[nearest]
        in_members = np.isin(candidates, ids)
        native = np.asarray(
            [
                self.parents[i] in members or i in retained_parents
                for i in candidates
            ]
        )
        overlap = [
            f.source_words[i] & f.source_words[j] for i, j in zip(candidates, nearest, strict=True)
        ]
        local = [
            (
                len(words) / max(1, len(f.source_words[i] | f.source_words[j])),
                len(words & f.query_anchors) / max(1, len(f.query_anchors)),
                len(self.values[i] - self.values[j]),
                len(self.values[i] & self.values[j]),
            )
            for i, j, words in zip(candidates, nearest, overlap, strict=True)
        ]
        covered = np.broadcast_to(coverage, (n, *self.cues.shape[1:])).copy()
        if in_members.any():
            # For each removal, compare against the context that remains.
            rank = np.argsort(retained_cues, axis=0, kind="stable")
            if len(ids) > 1:
                second = np.take_along_axis(retained_cues, rank[-2:-1], axis=0)[0]
            else:
                second = np.zeros(self.cues.shape[1:])
            covers = ids[rank[-1]]
            covered = np.where(candidates[:, None, None] == covers, second, covered)
        residual = self.cues[candidates] - covered
        aux[:] = np.column_stack(
            (
                sim.max(axis=1),
                same & available,
                roles & available,
                native,
                in_members,
                local,
                residual.mean(axis=1),
                residual.max(axis=1),
                residual.min(axis=1),
                self.cues[nearest, 0],
                self.cues[candidates, 0] - self.cues[nearest, 0],
                np.asarray(f.tags)[nearest],
                f.lex[nearest],
                f.dense[nearest],
                np.full(n, f.current),
                np.full(n, f.past),
            )
        ).astype("f")
        return np.column_stack((orig, aux, state)).astype("f")


@dataclass
class Model:
    network: Network

    def save(self, path):
        np.savez_compressed(path, **vars(self.network))

    @classmethod
    def load(cls, path):
        with np.load(path, allow_pickle=False) as a:
            return cls(Network(*(a[k] for k in PARAMETERS)))

    def probabilities(self, view):
        return sigmoid(self.network.forward(view)[0])


def exchange(edits, model, incumbent, *, count=None, limit=CAP, constructor_units=()):
    """Keep protected originals and search a sufficient same-budget alternative."""
    frame = edits.frame
    price = count or frame.price
    chosen = frozenset(frame.ids[s] for s in incumbent)
    if price(chosen) > limit:
        raise ValueError("Stock exceeds the comparison budget")
    moves = []
    considered = set(chosen)
    conditioned = model.network.last.shape[1] == 4
    while len(considered) < len(frame.history):
        values = model.probabilities(edits.view(chosen))
        importance = values[:, 0] * (1 - values[:, 2])
        if conditioned:
            importance *= values[:, 3]
        ranked = sorted(
            set(range(len(values))) - considered,
            key=lambda i: (-(importance[i] if conditioned else values[i, 0] - values[i, 2]), i),
        )
        for i in ranked:
            considered.add(i)
            gain, _, harmful = values[i, :3]
            if gain <= 0.5 or harmful >= gain:
                continue
            selected_unit = edits.units[i]
            if conditioned:
                # The retained constructor can offer multiple components.
                # Include a proposed complement only if it independently
                # passes the learned conditional contribution check and
                # remains useful with the anchor visible.
                complements = {
                    j
                    for s in constructor_units
                    if i in s
                    for j in (s - chosen - considered)
                    if values[j, 0] > 0.5 and values[j, 2] < values[j, 0]
                }
                if complements:
                    peers = np.asarray(sorted(complements))
                    after_anchor = model.probabilities(edits.view(chosen | selected_unit, peers))
                    for j, p in sorted(
                        zip(peers, after_anchor, strict=True),
                        key=lambda pair: (-importance[pair[0]], pair[0]),
                    ):
                        pair_unit = selected_unit | edits.units[j]
                        if (
                            p[0] > 0.5
                            and p[0] > p[2]
                            and any(pair_unit <= s for s in constructor_units)
                            and price(chosen | pair_unit) <= limit
                        ):
                            selected_unit = pair_unit
            added = selected_unit - chosen
            proposed = chosen | added
            removed = frozenset()
            if price(proposed) > limit:
                # Each retained child protects its original antecedents;
                # removing a complete native unit cannot create a broken link.
                from_candidates = sorted(chosen - selected_unit, key=lambda k: (values[k, 1], k))
                for k in from_candidates:
                    if k not in proposed:
                        continue
                    unit = frozenset(j for j in proposed if k in edits.units[j])
                    if unit & selected_unit or any(values[j, 1] >= 0.5 for j in unit):
                        continue
                    removed |= unit
                    proposed -= unit
                    if price(proposed) <= limit:
                        break
            if price(proposed) > limit:
                continue
            # Compare information conditional on the retained portion. An
            # edit should still contribute once its competing context is gone.
            if removed:
                rechecked = model.probabilities(edits.view(chosen - removed, np.asarray([i])))[0]
                if rechecked[0] <= 0.5 or rechecked[2] >= rechecked[0]:
                    continue
                if conditioned:
                    removal = np.asarray(sorted(removed))
                    restore = model.probabilities(edits.view(proposed, removal))
                    if np.any((restore[:, 0] > 0.5) & (restore[:, 0] > restore[:, 2])):
                        continue
            moves.append((int(i), sorted(added), sorted(removed)))
            chosen = proposed
            considered.update(added)
            break
        else:
            break
    return chosen, moves
