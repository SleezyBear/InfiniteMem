"""Parallel requirement slots and categorical links to intact originals."""

from dataclasses import dataclass
from pathlib import Path

import numpy as np

from .counterfactual_student import MergedLinguisticBackbone
from .necessity_student import FOUNDATION

INACTIVE, AVAILABLE, PARTIAL, UNAVAILABLE = range(4)
EXCLUDE, FACT, SUPPORT = range(3)
WIDTH = 48
METADATA = 11
TOKENIZER = FOUNDATION / "tokenizer.json"


def initial_weights(slots, parent, seed=18137):
    if slots < 1:
        raise ValueError("At least one verified historical requirement is required")
    rng = np.random.default_rng(seed)

    def random(rows, columns):
        return (rng.standard_normal((rows, columns)) / np.sqrt(rows)).astype("f")

    return {
        "slots": random(slots, WIDTH) * np.sqrt(np.float32(slots / WIDTH)),
        "tokens": parent["tokens"].copy(),
        **{name: parent[name].copy() for name in ("q", "k", "v", "own", "other")},
        "metadata": random(METADATA, WIDTH) * np.float32(0.1),
        "status": random(WIDTH, 4),
        "status_bias": np.zeros(4, dtype="f"),
        "role": random(WIDTH, 2),
        "role_bias": np.array([-0.5, -0.5], dtype="f"),
        "relation": random(WIDTH, 1).ravel(),
    }


class NumpyOps:
    tanh = staticmethod(np.tanh)

    @staticmethod
    def mean(values):
        return values.mean(axis=0)

    @staticmethod
    def request_owners(length, owners):
        return np.concatenate((np.zeros(length, dtype=owners.dtype), owners + 1))

    @staticmethod
    def softmax(scores):
        values = np.exp(scores - scores.max(axis=-1, keepdims=True))
        return values / values.sum(axis=-1, keepdims=True)

    @staticmethod
    def grouped_tokens(scores, tokens, owners, count):
        # Normalize across the tokens of one original for one requirement.
        peak = np.full((scores.shape[0], count), -np.inf, dtype="f")
        np.maximum.at(peak.T, owners, scores.T)
        mass = np.exp(scores - peak[:, owners])
        totals = np.zeros_like(peak)
        np.add.at(totals.T, owners, mass.T)
        attention = mass / totals[:, owners]
        values = np.zeros((*peak.shape, tokens.shape[1]), dtype="f")
        for group, weight in zip(values, attention, strict=True):
            np.add.at(group, owners, weight[:, None] * tokens)
        return values

    @staticmethod
    def with_exclusion(scores):
        return np.concatenate((np.zeros_like(scores[..., :1]), scores), axis=-1)

    @staticmethod
    def stack_roles(fact, support):
        return np.stack((fact, support), axis=-1)

    @staticmethod
    def mixture(probabilities, values):
        return (probabilities[..., None] * values).sum(axis=1, keepdims=True)


def direct_scores(projected, query_size, owners, count, weights, ops=NumpyOps):
    """Existing direct scorer, applied to the same independent token inputs."""
    owners = ops.request_owners(query_size, owners)
    query = ops.mean(projected[:query_size])
    scale = np.float32(WIDTH**-0.5)
    token_logits = (projected @ query * scale)[None, :]
    messages = ops.grouped_tokens(token_logits, projected, owners, count + 1)[0]
    q, k, v = (messages @ weights[part] for part in ("q", "k", "v"))
    shared = ops.softmax(q @ k.T * scale) @ v
    final = ops.tanh(messages @ weights["own"] + shared @ weights["other"]
                     + (messages * query) @ weights["bind"])
    empty = final[0] @ weights["empty"] + weights["bias"][0]
    membership = final[1:] @ weights["membership"] + weights["bias"][1]
    return empty, membership


def requirement_states(tokens, query_size, weights, ops):
    """Induce interacting requirements before assigning any original a category."""
    prompt, history = tokens[:query_size], tokens[query_size:]
    scale = np.float32(WIDTH**-0.5)

    def read(queries, keys, values):
        return ops.softmax((queries @ weights["q"]) @ (keys @ weights["k"]).T * scale) @ values

    slots = weights["slots"]
    slots = ops.tanh(slots + read(slots, prompt, prompt @ weights["v"]))
    slots = ops.tanh(slots + read(slots, slots, slots @ weights["v"]))
    # A prompt sentinel keeps history absence representable and supports empty routes.
    slots = ops.tanh(slots + read(slots, tokens, tokens @ weights["v"]))
    slots = ops.tanh(slots + read(slots, slots, slots @ weights["v"]))
    return slots, history


def binding_scores(projected, query_size, owners, metadata, parents, weights, ops=NumpyOps):
    slots, history = requirement_states(projected, query_size, weights, ops)
    status = slots @ weights["status"] + weights["status_bias"]
    count = len(metadata)
    if count == 0:
        return status, None, None
    scale = np.float32(WIDTH**-0.5)
    scores = (slots @ weights["q"]) @ (history @ weights["k"]).T * scale
    evidence = ops.grouped_tokens(scores, history @ weights["v"], owners, count)
    local = ops.tanh(
        evidence @ weights["own"] + evidence * slots[:, None, :]
        + (metadata @ weights["metadata"])[None, :, :],
    )
    provisional = local @ weights["role"][:, 0]
    facts = ops.mixture(ops.softmax(provisional), local)
    # Explicit reply metadata supplies a possible parent, while the learned support
    # role also considers implicit support anywhere in the entire routed history.
    anchored = local[:, parents, :] * (parents[None, :, None] >= 0)
    joint = ops.tanh(local + (local * facts + anchored) @ weights["other"])
    fact_role = joint @ weights["role"][:, 0] + weights["role_bias"][0]
    support_role = joint @ weights["role"][:, 1] + weights["role_bias"][1]
    support_role = support_role + (local * facts) @ weights["relation"]
    role = ops.with_exclusion(ops.stack_roles(fact_role, support_role))
    return status, role, local


def relation_score(context, weights, slot, supporting, fact):
    return (context[slot, supporting] * context[slot, fact]) @ weights["relation"]


def originals_for(status, roles, history):
    """Return the joint prediction and its requirement states without capacity pruning."""
    states = status.argmax(axis=-1)
    if roles is None:
        return (), states
    binds = (states[:, None] == AVAILABLE) | (states[:, None] == PARTIAL)
    selected = ((roles.argmax(axis=-1) != EXCLUDE) & binds).any(axis=0)
    originals = tuple(message.id for message, keep in zip(history, selected, strict=True) if keep)
    return originals, states


@dataclass(frozen=True)
class BindingTokens:
    tokenizer: object
    start: int
    end: int
    pad: int
    window: int = 512

    @classmethod
    def load(cls, path=TOKENIZER):
        from tokenizers import Tokenizer

        tokenizer = Tokenizer.from_file(str(path))
        specials = tuple(tokenizer.token_to_id(name) for name in ("[CLS]", "[SEP]", "[PAD]"))
        if any(value is None for value in specials):
            raise ValueError("The pinned tokenizer has no complete set of encoder boundary tokens")
        return cls(tokenizer, *specials)

    def record(self, message, *, request=False):
        marker = "[Q]" if request else "[D]"
        text = f"{marker} {message.timestamp} {message.role}\n{message.text}"
        ids = self.tokenizer.encode(text, add_special_tokens=False).ids
        room = self.window - 2
        return tuple(ids[start:start + room] for start in range(0, len(ids), room))

    def batches(self, records, *, batch_size=8):
        """Batch independent chunks. No token position or text depends on retrieval."""
        by_length = {}
        for index, ids in enumerate(records):
            bucket = (len(ids) + 33) // 32
            by_length.setdefault(bucket, []).append((index, ids))
        for batch in by_length.values():
            for start in range(0, len(batch), batch_size):
                items = batch[start:start + batch_size]
                length = max(len(ids) for _, ids in items) + 2
                tokens = np.full((len(items), length), self.pad, dtype="int64")
                mask = np.zeros_like(tokens)
                order = []
                for row, (index, ids) in enumerate(items):
                    size = len(ids) + 2
                    tokens[row, :size] = (self.start, *ids, self.end)
                    mask[row, :size] = 1
                    order.append((index, size - 1))
                yield {"input_ids": tokens, "attention_mask": mask}, order


def request_metadata(question, history):
    positions = {message.id: i for i, message in enumerate(history)}
    if len(positions) != len(history):
        raise ValueError("A routed original is repeated")
    conversations = {}
    parents = np.asarray([positions.get(m.reply_to, -1) for m in history], dtype=np.int64)
    scalars = np.empty((len(history), METADATA), dtype="f")
    for i, message in enumerate(history):
        session, first = conversations.setdefault(
            message.conversation_id, (len(conversations), i),
        )
        scalars[i] = (
            message.role == "user", message.role == "assistant", message.role == "system",
            message.conversation_id == question.conversation_id, message.id == question.reply_to,
            message.reply_to is not None, parents[i] >= 0,
            i / max(1, len(history) - 1), session / max(1, len(history) - 1),
            (i - first) / max(1, len(history) - 1),
            (i - parents[i]) / max(1, len(history) - 1) if parents[i] >= 0 else 0,
        )
    return scalars, parents


class EncodedBinding:
    """CPU inference wrapper, using the same exported encoder without PyTorch."""

    def __init__(self, artifact, head, *, threads=2):
        self.encoder = MergedLinguisticBackbone(Path(artifact), threads=threads,
                                               cpu_memory_arena=False)
        self.tokenizer = BindingTokens.load()
        with np.load(head, allow_pickle=False) as weights:
            self.weights = {name: weights[name] for name in weights.files}
        self.is_control = "slots" not in self.weights

    def encode(self, question, history):
        records = [self.tokenizer.record(question, request=True)]
        records.extend(self.tokenizer.record(m) for m in history)
        chunks = [piece for record in records for piece in record]
        ordered = [None] * len(chunks)
        for inputs, order in self.tokenizer.batches(chunks):
            hidden = self.encoder.run_hidden(inputs)
            for row, (position, stop) in enumerate(order):
                ordered[position] = np.tanh(hidden[row, 1:stop] @ self.weights["tokens"])
        sizes = [sum(map(len, record)) for record in records]
        owners = np.repeat(np.arange(len(history)), sizes[1:])
        return np.concatenate(ordered), sizes[0], owners

    def scores(self, question, history):
        metadata, parents = request_metadata(question, history)
        projected, size, owners = self.encode(question, history)
        return binding_scores(projected, size, owners, metadata, parents, self.weights)

    def select(self, question, history):
        if self.is_control:
            tokens, length, owners = self.encode(question, history)
            empty, membership = direct_scores(tokens, length, owners, len(history), self.weights)
            return tuple(m.id for m, score in zip(history, membership, strict=True)
                         if empty < 0 and score >= 0), None
        status, roles, _ = self.scores(question, history)
        return originals_for(status, roles, history)
