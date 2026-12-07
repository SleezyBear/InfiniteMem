"""Predict evidence membership, relationships, and the next unfinished action."""

from dataclasses import dataclass

import numpy as np

from research.context_interaction.model import Network, sigmoid
from research.context_selection.engine import CAP

ROLES = ("direct", "support", "competing")
EDGES = ("support", "complement", "equivalent", "separate", "supersedes")
FIELDS = ("mean", "scale", "first", "bias", "last", "final")


def node_inputs(bank):
    return np.concatenate((bank[:, 0], bank.max(axis=1), bank.mean(axis=1)), axis=1)


class Evidence:
    """Ephemeral request state. Relationship rows are computed only for selected originals."""

    def __init__(self, frame, bank, model, *, contextual=True):
        self.frame = frame
        self.features = node_inputs(bank)
        self.full = bank[:, 0]
        self.roles = sigmoid(model.nodes.forward(self.features)[0])
        self.model = model
        self.contextual = contextual
        self.links = {}
        self.units = [frame.closure([i]) for i in range(len(frame.history))]
        self.costs = np.asarray([sum(frame.costs[k] for k in u) for u in self.units])
        self.parents = [frame.ids.get(m.reply_to) for m in frame.history]
        self.length = len(frame.history)
        self.indices = np.arange(self.length)
        self.speakers = np.asarray([m.role for m in frame.history])
        self.tags = np.asarray(frame.tags, dtype="f")
        self.query_fit = np.column_stack(
            (bank[:, 0, 0], bank[:, :, 0].max(axis=1), frame.dense, frame.lex)
        )
        self.cues = bank[:, :, [0, 1, 3]]

    def pair(self, left, right):
        frame = self.frame
        # A matching conversation can corroborate evidence but supplies no identity
        # feature. Operational metadata is limited to an explicit reply pointer.
        info = frame.relation(left, right)
        return np.concatenate(
            (
                info[1:],
                self.roles[left],
                self.roles[right],
                self.query_fit[left],
                self.query_fit[right],
            )
        )

    def relationships(self, member):
        if member not in self.links:
            f = self.frame
            words = f.source_words[member]
            shared = [words & right for right in f.source_words]
            n = self.length
            features = np.column_stack(
                (
                    self.speakers == self.speakers[member],
                    member < self.indices,
                    np.log1p(np.abs(member - self.indices)) / 8,
                    f.vec @ f.vec[member],
                    [
                        len(s) / max(1, len(words) + len(w) - len(s))
                        for s, w in zip(shared, f.source_words, strict=True)
                    ],
                    [len(s & f.query_anchors) / max(1, len(f.query_anchors)) for s in shared],
                    [member == p or self.parents[member] == i for i, p in enumerate(self.parents)],
                    np.broadcast_to(self.tags[member], self.tags.shape),
                    self.tags,
                    np.full(n, f.current),
                    np.full(n, f.past),
                    f.proj[member] * f.proj,
                    np.broadcast_to(self.roles[member], self.roles.shape),
                    self.roles,
                    np.broadcast_to(self.query_fit[member], self.query_fit.shape),
                    self.query_fit,
                )
            ).astype("f")
            self.links[member] = sigmoid(self.model.edges.forward(features)[0])
        return self.links[member]

    def actions(self, selected, *, residual=False):
        selected_ids = sorted(selected)
        n = self.length
        extra = np.zeros((n, 2 * len(EDGES)), dtype="f")
        if selected_ids and self.contextual:
            adjacent = np.stack([self.relationships(i) for i in selected_ids])
            extra = np.concatenate((adjacent.max(axis=0), adjacent.mean(axis=0)), axis=1)
        claimed = self.roles[selected_ids].max(axis=0) if selected_ids else np.zeros(len(ROLES))
        global_state = np.asarray(
            [*claimed, np.log1p(len(selected)), self.frame.price(selected) / CAP], dtype="f"
        )
        components = (
            self.roles,
            self.query_fit,
            self.full,
            extra,
            self.costs / CAP,
            [int(parent in selected) for parent in self.parents],
            np.broadcast_to(global_state, (n, len(global_state))),
            np.zeros(n),
        )
        if residual:
            coverage = (
                self.cues[selected_ids].max(axis=0)
                if selected_ids
                else np.zeros(self.cues.shape[1:], dtype="f")
            )
            difference = self.cues - coverage
            remaining = np.maximum(0, difference)
            state = np.concatenate(
                (
                    coverage.min(axis=0),
                    coverage.mean(axis=0),
                    coverage.max(axis=0),
                )
            ).astype("f")
            gains = np.concatenate(
                (
                    difference[:, 0, :],
                    remaining.mean(axis=1),
                    remaining.max(axis=1),
                    self.cues[np.arange(n)[:, None], coverage.argmin(axis=0), np.arange(3)],
                ),
                axis=1,
            )
            components = (
                *components[:-2],
                gains,
                np.broadcast_to(state, (n, len(state))),
                *components[-2:],
            )
        rows = np.column_stack(components).astype("f")
        stop = np.zeros(rows.shape[1], dtype="f")
        stop[-len(global_state) - 1 : -1] = global_state
        if residual:
            end = -len(global_state) - 1
            stop[end - len(state) : end] = state
        stop[-1] = 1
        return np.vstack((rows, stop))


@dataclass
class Model:
    nodes: Network
    edges: Network
    step: Network
    residual: bool = False

    def save(self, path):
        np.savez_compressed(
            path,
            residual=self.residual,
            **{
                f"{name}_{field}": getattr(getattr(self, name), field)
                for name in ("nodes", "edges", "step")
                for field in FIELDS
            },
        )

    @classmethod
    def load(cls, path):
        with np.load(path, allow_pickle=False) as f:
            networks = [
                Network(*(f[f"{name}_{field}"] for field in FIELDS))
                for name in ("nodes", "edges", "step")
            ]
            return cls(*networks, residual=bool(f["residual"]) if "residual" in f else False)


def pack(evidence, incumbent, *, variant="joint"):
    """Decode unfinished evidence one action at a time, preserving native replies."""
    frame = evidence.frame
    core = frozenset()
    chosen = []
    pending = np.ones(evidence.length, dtype=bool)
    while pending.any():
        if variant == "nodes":
            # Ablation keeps the same initials but removes learned set actions.
            values = evidence.roles[:, 0]
            stop = evidence.roles[:, 2]
            ranked = np.argsort(-values, kind="stable")
        else:
            logits = evidence.model.step.forward(
                evidence.actions(core, residual=evidence.model.residual)
            )[0][:, 0]
            values, stop = logits[:-1], logits[-1]
            ranked = np.argsort(-values, kind="stable")
        for i in ranked:
            cutoff = stop[i] if variant == "nodes" else stop
            if not pending[i] or values[i] <= cutoff:
                continue
            option = core | evidence.units[i]
            if frame.price(option) <= CAP:
                chosen.append(int(i))
                core = option
                pending[sorted(core)] = False
                break
        else:
            break
    # Retain already delivered originals if affordable. No new optional messages
    # are offered to fill unused space.
    previous = frozenset(frame.ids[k] for k in incumbent)
    context = core | previous
    if frame.price(context) > CAP:
        context = core
        for i in sorted(previous, key=lambda i: (-evidence.roles[i, :2].max(), i)):
            group = context | evidence.units[i]
            if frame.price(group) <= CAP:
                context = group
    return core, context, chosen
