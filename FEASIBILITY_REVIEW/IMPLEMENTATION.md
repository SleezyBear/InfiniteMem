# Implementation at review

The blocks below reproduce source with its original comments. Line ranges are one-based and inclusive. Each SHA-256 covers the entire source file. The training entry points are historical evidence. Only the joint, decision-matched path and the recorded options described in the report apply.

## requirement_binding_joint

`research/context_development/requirement_binding_joint.py`  
SHA-256 `6a296e5dcbfa357aced7d3aec358b4581a4ef89a0469e8ca16011f10f98de6e2`

Lines 1 through 144

```python
"""Request-conditioned requirement binding: the request shares every encoder window.

The earlier requirement-binding implementation encoded the request and each original
independently, so the adapted backbone layers could never condition an original's token
states on what the request asks. The authorized direct-selection lineage encoded
``[CLS] request [SEP] originals... [SEP]`` windows. This module restores that joint input
for the same backbone, the same adapted layers and the same binding head and decoder.
Only the inputs to the existing encoder change; no parameter is added.

Window construction depends only on the request and the routed originals, never on labels.
"""

import json
from pathlib import Path

import numpy as np

from .requirement_binding import BindingTokens, EncodedBinding

PREFIX_LIMIT = 192
# A checkpoint trained with conversation-relation records carries this file beside its head.
RENDERING = "rendering.json"


def relation_marks(question, history):
    """Each original's conversation relative to the request, from conversation ids only.

    The request's own conversation is named as such; other conversations are numbered in
    routed order; the original the request explicitly replies to is marked. These are the
    stored ``conversation_id`` and ``reply_to`` fields. Nothing here depends on labels.
    """
    others, marks = {}, []
    for message in history:
        if message.conversation_id == question.conversation_id:
            mark = "this conversation"
        else:
            mark = f"conversation {others.setdefault(message.conversation_id, len(others) + 1)}"
        if question.reply_to is not None and message.id == question.reply_to:
            # The request is an explicit reply to this original (production reply metadata).
            mark += ", replied to"
        marks.append(mark)
    return marks


class JointTokens(BindingTokens):
    """Pack whole original records after a shared request prefix in each window."""

    def prompt(self, question):
        text = f"[Q] {question.timestamp} {question.role}\n{question.text}"
        return self.tokenizer.encode(text, add_special_tokens=False).ids

    relation = False

    def original(self, message, mark=None):
        lead = f"[D] {mark} | " if mark else "[D] "
        text = f"{lead}{message.timestamp} {message.role}\n{message.text}"
        return self.tokenizer.encode(text, add_special_tokens=False).ids

    def windows(self, question, history):
        """Yield (ids, owners) with owner -1 for boundaries, 0 for request, i + 1 for original i.

        The first window keeps the request tokens; later windows repeat a bounded request
        prefix purely as conditioning context.
        """
        prompt = self.prompt(question)
        prefix = prompt[:PREFIX_LIMIT]
        room = self.window - len(prefix) - 3
        marks = relation_marks(question, history) if self.relation else [None] * len(history)
        records = [(i + 1, self.original(m, mark))
                   for i, (m, mark) in enumerate(zip(history, marks, strict=True))]
        windows, current, owners = [], [], []
        for owner, ids in records:
            while ids:
                space = room - len(current)
                if space <= 0:
                    windows.append((current, owners))
                    current, owners = [], []
                    continue
                # Start a long original in a fresh window instead of splitting it early.
                if len(ids) > space and current and len(ids) <= room:
                    windows.append((current, owners))
                    current, owners = [], []
                    continue
                piece, ids = ids[:space], ids[space:]
                current.extend(piece)
                owners.extend([owner] * len(piece))
        if current or not windows:
            windows.append((current, owners))
        for index, (ids, groups) in enumerate(windows):
            yield ([self.start, *prefix, self.end, *ids, self.end],
                   [-1, *([0 if index == 0 else -1] * len(prefix)), -1, *groups, -1])

    def batches(self, windows, *, batch_size=8):
        by_length = {}
        for index, (ids, groups) in enumerate(windows):
            by_length.setdefault((len(ids) + 31) // 32, []).append((index, ids, groups))
        for batch in by_length.values():
            for start in range(0, len(batch), batch_size):
                items = batch[start:start + batch_size]
                length = max(len(ids) for _, ids, _ in items)
                tokens = np.full((len(items), length), self.pad, dtype="int64")
                mask = np.zeros_like(tokens)
                order = []
                for row, (index, ids, groups) in enumerate(items):
                    tokens[row, :len(ids)] = ids
                    mask[row, :len(ids)] = 1
                    order.append((index, np.asarray(groups, dtype=np.int64)))
                yield {"input_ids": tokens, "attention_mask": mask}, order


def joined(parts, concatenate, select=lambda values, mask: values[mask]):
    """Order kept tokens as request first, then each original's pieces in routed order."""
    request, states, owners = [], [], []
    for values, groups in parts:
        request.append(select(values, groups == 0))
        history = groups > 0
        states.append(select(values, history))
        owners.append(groups[history] - 1)
    owners = np.concatenate(owners)
    # Stable ordering keeps the pieces of a long original in window order.
    order = np.argsort(owners, kind="stable")
    prompt, history = concatenate(request), concatenate(states)
    return concatenate([prompt, select(history, order)]), len(prompt), owners[order]


class EncodedJointBinding(EncodedBinding):
    """CPU inference with the exported encoder and request-conditioned windows."""

    def __init__(self, artifact, head, *, threads=2):
        super().__init__(artifact, head, threads=threads)
        self.tokenizer = JointTokens.load()
        rendering = Path(head).with_name(RENDERING)
        if rendering.exists():
            self.tokenizer.relation = json.loads(rendering.read_text())["conversation_relation"]

    def encode(self, question, history):
        windows = list(self.tokenizer.windows(question, history))
        parts = [None] * len(windows)
        for inputs, order in self.tokenizer.batches(windows):
            hidden = self.encoder.run_hidden(inputs)
            for row, (index, groups) in enumerate(order):
                values = np.tanh(hidden[row, :len(groups)] @ self.weights["tokens"])
                parts[index] = (values, groups)
        return joined(parts, np.concatenate)
```

## requirement_binding

`research/context_development/requirement_binding.py`  
SHA-256 `1356a839aee0abbd55dbaee4d87521402f84dfbede1de34a3c3c1d0667b6801d`

Lines 1 through 260

```python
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
```

## counterfactual_deep_encoder

`research/context_development/counterfactual_deep_encoder.py`  
SHA-256 `5af1604b511f22d9f6d5d9d39c6f188289fff89622cf34a574213346f9211282`

Lines 23 through 87

```python
class EncoderPrefix(NecessityInput):
    """Expose only the frozen computation needed by the selected trainable blocks."""

    def __init__(self, graph, layers, threads, *, merged=None):
        self.initialize_tokens(window=512, request_metadata="marked")
        options = ort.SessionOptions()
        options.intra_op_num_threads, options.inter_op_num_threads = threads, 1
        if layers:
            rotary = ("batch_size", 1, "sequence_length", HEAD_WIDTH)
            mask = ("batch_size", 1, "queries", "keys")
            self.outputs = {
                layers[0].input: self.width,
                COSINE: rotary,
                SINE: rotary,
                **{layer.mask: mask for layer in layers},
            }
            tokens = ("batch_size", "sequence_length")
            binary = graph.training_view(dict.fromkeys(("input_ids", "attention_mask"), tokens),
                                         self.outputs)
        else:
            self.outputs = {NATIVE_HIDDEN: self.width}
            binary = merged
        self.session = ort.InferenceSession(
            binary, sess_options=options, providers=["CPUExecutionProvider"],
        )

    def features(self, question, history):
        windows, owners = [], []
        for inputs, groups, keep in self.encoded_inputs(question, history):
            state = self.session.run(list(self.outputs), inputs)
            windows.append((dict(zip(self.outputs, state, strict=True)), keep))
            owners.append(groups[keep])
        return windows, None, np.concatenate(owners)


class EncoderLayer:
    """Bind the six native weights and attention mask from the published ONNX graph."""

    def __init__(self, index, nodes):
        self.index = index
        layer = f"/transformer/layers.{index}/"
        self.names = tuple(nodes[layer + suffix][1] for suffix in (
            "attn_norm/LayerNormalization", "attn/Wqkv/MatMul", "attn/Wo/MatMul",
            "mlp_norm/LayerNormalization", "mlp/Wi/MatMul", "mlp/Wo/MatMul",
        ))
        self.mask = nodes[layer + "attn/Add_2"][1]
        self.input = f"/transformer/layers.{index - 1}/Add_1_output_0"

    def forward(self, hidden, cosine, sine, mask, weights):
        attn_gain, qkv, attn_out, mlp_gain, up, down = (weights[name] for name in self.names)
        batch, length, width = hidden.shape
        normalized = F.layer_norm(hidden, (width,), attn_gain, eps=1e-5)
        values = (normalized @ qkv).reshape(batch, length, 3, HEADS, HEAD_WIDTH)
        query, key, value = values.permute(0, 3, 2, 1, 4).unbind(dim=2)
        query = query * cosine + rotate(query) * sine
        key = key * cosine + rotate(key) * sine
        attended = F.scaled_dot_product_attention(query, key, value, attn_mask=mask)
        hidden = hidden + attended.transpose(1, 2).reshape(batch, length, width) @ attn_out
        gate, signal = (F.layer_norm(hidden, (width,), mlp_gain, eps=1e-5) @ up).chunk(2, dim=-1)
        return hidden + (F.gelu(gate) * signal) @ down


def rotate(values):
    first, second = values.chunk(2, dim=-1)
    return torch.cat((-second, first), dim=-1)
```

## requirement_binding_training

`research/context_development/requirement_binding_training.py`  
SHA-256 `83ee0ccfaf1044def5985ffe31caae02e77293e616cbc032cc91ee6c63d42b06`

Lines 50 through 337

```python
class TorchOps:
    tanh = staticmethod(torch.tanh)

    @staticmethod
    def mean(values):
        return values.mean(dim=0)

    @staticmethod
    def request_owners(length, owners):
        return torch.cat((owners.new_zeros(length), owners + 1))

    @staticmethod
    def softmax(scores):
        return torch.softmax(scores, dim=-1)

    @staticmethod
    def grouped_tokens(scores, tokens, owners, count):
        index = owners.expand(len(scores), -1)
        peak = scores.new_full((len(scores), count), -torch.inf)
        peak = peak.scatter_reduce(1, index, scores.detach(), reduce="amax")
        mass = (scores - peak[:, owners]).exp()
        totals = scores.new_zeros(peak.shape).scatter_add(1, index, mass)
        attention = mass / totals[:, owners]
        values = torch.stack([
            tokens.new_zeros((count, tokens.shape[1])).index_add(
                0, owners, weight[:, None] * tokens,
            )
            for weight in attention
        ])
        return values

    @staticmethod
    def with_exclusion(scores):
        return torch.cat((torch.zeros_like(scores[..., :1]), scores), dim=-1)

    @staticmethod
    def stack_roles(fact, support):
        return torch.stack((fact, support), dim=-1)

    @staticmethod
    def mixture(probabilities, values):
        return (probabilities[..., None] * values).sum(dim=1, keepdim=True)


class TrainableBinding:
    def __init__(self, slots, threads, *, direct=False, decision_matched=False):
        self.backbone = DeepNecessity(warm_model(), 4, threads)
        parent = read(PARENT / "receipt.json")
        restore(self.backbone, AdaptationAdam(self.backbone), PARENT, parent)
        self.tokenizer = BindingTokens.load()
        self.direct = direct
        self.decision_matched = decision_matched
        head = self.backbone.weights if direct else initial_weights(slots, self.backbone.weights)
        self.head = {
            name: torch.from_numpy(value).requires_grad_()
            for name, value in head.items()
            if not name.startswith("native_")
        }
        self.parameters = tuple(self.head.values()) + tuple(self.backbone.native.values())

    def encode(self, question, history):
        prefix = self.backbone.encoder
        records = [self.tokenizer.record(question, request=True)]
        records.extend(self.tokenizer.record(m) for m in history)
        chunks = [piece for record in records for piece in record]
        ordered = [None] * len(chunks)
        for inputs, order in self.tokenizer.batches(chunks):
            frozen = prefix.session.run(list(prefix.outputs), inputs)
            state = {k: torch.from_numpy(v) for k, v in zip(prefix.outputs, frozen, strict=True)}
            hidden = state[self.backbone.layers[0].input]
            for layer in self.backbone.layers:
                hidden = layer.forward(hidden, state[COSINE], state[SINE], state[layer.mask],
                                       self.backbone.native)
            hidden = F.layer_norm(hidden, (prefix.width,), self.backbone.native[GAIN], eps=1e-5)
            projected = torch.tanh(hidden @ self.head["tokens"])
            for row, (position, stop) in enumerate(order):
                ordered[position] = projected[row, 1:stop]
        sizes = [sum(map(len, record)) for record in records]
        owners = torch.repeat_interleave(torch.arange(len(history)), torch.tensor(sizes[1:]).long())
        return torch.cat(ordered), sizes[0], owners

    def scores(self, question, history):
        projected, size, owners = self.encode(question, history)
        if self.direct:
            return direct_scores(projected, size, owners, len(history), self.head, TorchOps)
        metadata, parents = request_metadata(question, history)
        return binding_scores(projected, size, owners, torch.from_numpy(metadata),
                              torch.from_numpy(parents), self.head, TorchOps)


def assignment(cost):
    """Match requirements to distinct slots using an exact rectangular assignment."""
    requirements, slots = cost.shape
    if requirements > slots:
        raise ValueError(f"Requirement capacity exceeded: {requirements} > {slots}")

    @lru_cache(None)
    def best(row, used):
        if row == requirements:
            return 0.0, ()
        options = []
        for slot in range(slots):
            if not used & (1 << slot):
                loss, path = best(row + 1, used | (1 << slot))
                options.append((loss + cost[row, slot], (slot, *path)))
        return min(options)

    return best(0, 0)[1]


def known_loss(prob, positive, negative):
    terms = []
    if positive:
        terms.append(-prob[sorted(positive)].clamp_min(1e-6).log().mean())
    if negative:
        terms.append(-torch.log1p(-prob[sorted(negative)].clamp_max(1 - 1e-6)).mean())
    return sum(terms, start=prob.new_zeros(()))


def alternatives_loss(losses):
    alternatives = torch.stack(losses)
    return np.log(len(alternatives)) - torch.logsumexp(-alternatives, dim=0)


def binding_decision_margin(state, roles):
    """Score the same any-active-slot and fact-or-support test as inference."""
    if roles is None:
        return state.new_empty((0,))
    active = state[:, [AVAILABLE, PARTIAL]].amax(dim=-1)
    inactive = state[:, [INACTIVE, UNAVAILABLE]].amax(dim=-1)
    bound = roles[..., [FACT, SUPPORT]].amax(dim=-1) - roles[..., EXCLUDE]
    # A message needs at least one slot where both categorical decisions agree.
    return torch.minimum((active - inactive)[:, None], bound).amax(dim=0)


def annotated_loss(model, scores, annotation, history):
    if model.direct:
        empty, admission = scores
        probability = (torch.minimum(-empty, admission).sigmoid() if model.decision_matched
                       else (-empty).sigmoid() * admission.sigmoid())
        terms, positions = [], {m.id: i for i, m in enumerate(history)}
        certified = frozenset().union(*annotation.selections) if annotation.complete else set()
        for option in annotation.selections:
            excluded = annotation.excluded | (certified - option)
            terms.append(known_loss(
                probability, {positions[mid] for mid in option},
                {positions[mid] for mid in excluded if mid in positions},
            ))
        return alternatives_loss(terms) + F.softplus(
            -empty if annotation.no_history else empty,
        ), probability, {}
    state, roles, context = scores
    state_log = state.log_softmax(-1)
    present = {m.id: i for i, m in enumerate(history)}
    exclusion = {present[i] for i in annotation.excluded if i in present}
    if roles is None:
        role_log = state.new_zeros((len(state), 0, 3))
    else:
        role_log = roles.log_softmax(-1)
    if getattr(model, "decision_matched", False):
        inclusion = binding_decision_margin(state, roles).sigmoid()
    else:
        available = state_log[:, AVAILABLE].exp() + state_log[:, PARTIAL].exp()
        inclusion = 1 - (1 - available[:, None] * (1 - role_log[..., EXCLUDE].exp())).prod(dim=0)
    base = -state_log[:, INACTIVE]
    certified = frozenset().union(*annotation.selections) if annotation.complete else frozenset()
    selections, extra_by_option = [], {}
    for option in annotation.selections:
        if not option <= present.keys():
            raise ValueError("Training cannot label a reference outside the supplied history")
        # Another reviewed selection's originals are redundant once this whole
        # option suffices. Unknown originals are still outside the loss.
        negatives = exclusion | {present[i] for i in certified - option}
        extra_by_option[option] = negatives
        selections.append(known_loss(inclusion, {present[i] for i in option}, negatives))
    if not annotation.bindings:
        # Weak supervision supplies evidence sets. It makes no claims about
        # requirement count or the roles of individually unjudged originals.
        return alternatives_loss(selections), inclusion, {}
    variants = []
    for binding in annotation.bindings:
        if len(binding) > len(state):
            raise ValueError("Source requirements exceed the pinned slot capacity")
        option = frozenset().union(*(req.facts | req.support for req in binding))
        optional = extra_by_option[option]
        roles_for_requirements = []
        for req in binding:
            cost = -state_log[:, req.status]
            for role, targets in ((FACT, req.facts), (SUPPORT, req.support), (EXCLUDE, optional)):
                columns = sorted(targets if role == EXCLUDE else (present[i] for i in targets))
                if columns:
                    cost = cost - role_log[:, columns, role].mean(dim=1)
            roles_for_requirements.append(cost)
        if roles_for_requirements:
            costs = torch.stack(roles_for_requirements)
            match = assignment((costs - base).detach().numpy())
            loss = base.sum() + (costs - base)[torch.arange(len(match)), list(match)].sum()
        else:
            match, loss = (), base.sum()
        mapped = {}
        for req, slot in zip(binding, match, strict=True):
            mapped[req.name] = (slot, req)
            for supporting, fact in req.dependencies:
                if supporting not in present or fact not in present:
                    raise ValueError("A verified relationship has an unavailable endpoint")
                link = relation_score(context, model.head, slot, present[supporting], present[fact])
                # Only a checked competing original can serve as a negative link.
                negatives = [
                    relation_score(context, model.head, slot, competitor, present[fact])
                    for competitor in sorted(exclusion)
                ]
                loss = loss + F.softplus(-link) / max(1, len(req.dependencies))
                if negatives:
                    loss = loss + F.softplus(torch.stack(negatives) - link).mean()
        joint = loss / len(state) + selections[annotation.selections.index(option)]
        variants.append((joint, mapped))
    losses = [entry[0] for entry in variants]
    best = min(range(len(losses)), key=lambda i: float(losses[i].detach()))
    return alternatives_loss(losses), inclusion, variants[best][1]


def counterfactual_loss(before, after, edge):
    left_scores, left_inclusion, left_match, left_positions = before
    right_scores, right_inclusion, right_match, right_positions = after
    changes = []
    left_logits = left_inclusion.clamp(1e-5, 1 - 1e-5).logit()
    right_logits = right_inclusion.clamp(1e-5, 1 - 1e-5).logit()
    aligned = {(i, i) for i in left_positions.keys() & right_positions.keys()}
    aligned.update(map(tuple, edge.get("aligned") or ()))
    gained, lost = set(edge["became_necessary"]), set(edge["became_unnecessary"])
    for old, new in sorted(aligned):
        increase = new in gained and old not in lost
        decrease = old in lost and new not in gained
        if increase or decrease:
            delta = right_logits[right_positions[new]] - left_logits[left_positions[old]]
            changes.append(F.softplus(0.5 - delta if increase else 0.5 + delta))
    for name in left_match.keys() & right_match.keys():
        a, left = left_match[name]
        b, right = right_match[name]
        if left.status != right.status:
            old, new = left_scores[0][a], right_scores[0][b]
            change = new[right.status] - new[left.status] - old[right.status] + old[left.status]
            changes.append(F.softplus(0.5 - change))

        def role_at(identity, requirement, excluded):
            if identity in requirement.facts:
                return FACT
            if identity in requirement.support:
                return SUPPORT
            return EXCLUDE if excluded else None

        for old, new in sorted(aligned):
            # A gained original is verified excluded on the earlier endpoint
            # and a lost original on the later endpoint.
            previous_role = role_at(old, left, old == new and new in gained)
            next_role = role_at(new, right, old == new and old in lost)
            if previous_role is not None and next_role is not None and previous_role != next_role:
                old_roles = left_scores[1][a, left_positions[old]]
                new_roles = right_scores[1][b, right_positions[new]]
                delta = (new_roles[next_role] - new_roles[previous_role]
                         - old_roles[next_role] + old_roles[previous_role])
                changes.append(F.softplus(0.5 - delta))
    return torch.stack(changes).mean() if changes else left_inclusion.new_zeros(())


def observed_row(row):
    return Message(**row["question"]), [Message(**message) for message in row["history"]]


def examples_for_pass(rows, pairs, epoch):
    """Keep verified contrasting endpoints adjacent without duplicating the roster."""
    by_id = {r["case_id"]: r for r in rows}
    mates = {}
    for edge in sorted(pairs, key=lambda p: key(str(epoch), p["left"], p["right"])):
        a, b = edge["left"], edge["right"]
        if a not in mates and b not in mates:
            mates[a], mates[b] = (b, edge), (a, edge)
    used = set()
    for identity in sorted(by_id, key=lambda i: key(str(epoch), i)):
        if identity in used:
            continue
        if identity in mates:
            other, edge = mates[identity]
            yield (by_id[edge["left"]], by_id[edge["right"]]), edge
            used.update((identity, other))
        else:
            yield (by_id[identity],), None
            used.add(identity)
```

Lines 345 through 375

```python
def save(directory, model, optimizer, metrics, *, export=False):
    temporary = directory.with_name(f"{directory.name}-pending-{time_ns()}")
    temporary.mkdir()
    training = temporary / "train.pt"
    torch.save({
        "native": model.backbone.native, "head": model.head, "optimizer": optimizer.state_dict(),
    }, training)
    metrics = metrics | {"state_sha256": digest(training)}
    if export:
        graph, head = temporary / "model.onnx", temporary / "head.npz"
        graph.write_bytes(model.backbone.exported())
        np.savez(head, **{name: value.detach().numpy() for name, value in model.head.items()})
        metrics |= {"graph_sha256": digest(graph), "head_sha256": digest(head)}
    write_new(temporary / "receipt.json", metrics)
    temporary.rename(directory)


def load(directory, model, optimizer):
    metrics = read(directory / "receipt.json")
    training = directory / "train.pt"
    if digest(training) != metrics["state_sha256"]:
        raise ValueError("Saved binding training state changed")
    state = torch.load(training, weights_only=True, map_location="cpu")
    with torch.no_grad():
        for name, values in (("native", model.backbone.native), ("head", model.head)):
            if set(state[name]) != values.keys():
                raise ValueError("Saved binding tensors do not match the pinned training plan")
            for label, value in values.items():
                value.copy_(state[name][label])
    optimizer.load_state_dict(state["optimizer"])
    return metrics
```

## requirement_binding_joint_training

`research/context_development/requirement_binding_joint_training.py`  
SHA-256 `65a2811d088ac028f1ed13909d46ca9a3d5c55902dd761564678dcd35a1c795f`

Lines 56 through 341

```python
def torch_select(values, mask):
    return values[torch.from_numpy(np.asarray(mask))]


class TrainableJointBinding(TrainableBinding):
    """Same backbone, adapted layers and head; the request shares each encoder window."""

    def __init__(self, slots, threads, *, relation=False):
        super().__init__(slots, threads, decision_matched=True)
        self.joint = JointTokens.load()
        self.joint.relation = relation

    def encode(self, question, history):
        prefix = self.backbone.encoder
        windows = list(self.joint.windows(question, history))
        parts = [None] * len(windows)
        for inputs, order in self.joint.batches(windows):
            frozen = prefix.session.run(list(prefix.outputs), inputs)
            state = {k: torch.from_numpy(v) for k, v in zip(prefix.outputs, frozen, strict=True)}
            hidden = state[self.backbone.layers[0].input]
            for layer in self.backbone.layers:
                hidden = layer.forward(hidden, state[COSINE], state[SINE], state[layer.mask],
                                       self.backbone.native)
            hidden = F.layer_norm(hidden, (prefix.width,), self.backbone.native[GAIN], eps=1e-5)
            projected = torch.tanh(hidden @ self.head["tokens"])
            for row, (index, groups) in enumerate(order):
                parts[index] = (projected[row, :len(groups)], groups)
        tokens, size, owners = joined(parts, torch.cat, torch_select)
        return tokens, size, torch.from_numpy(owners)


def category(row):
    service = row.get("source_service") or ""
    if service == "Topical-Chat human dialogue" and row.get("distinction") in TEMPLATE_KINDS:
        return "template_phrase"
    if service.startswith(SGD_PREFIXES):
        return "sgd_slot"
    if row["status"] == "no_history_needed" and not row.get("original_request_verified"):
        return "authored_self_contained"
    return "reviewed_or_natural"


def rebalance(rows, pairs, caps):
    """Keep whole families in a stable hash order up to each category's cap."""
    families = {}
    for row in rows:
        families.setdefault((category(row), row.get("family") or row["case_id"]), []).append(row)
    kept, used = [], Counter()
    for (kind, family), members in sorted(families.items(),
                                         key=lambda kv: key("rebalance-v1", kv[0][1])):
        cap = caps.get(kind)
        if cap is not None and used[kind] >= cap:
            continue
        kept.extend(members)
        used[kind] += len(members)
    identities = {row["case_id"] for row in kept}
    kept_pairs = [p for p in pairs if p["left"] in identities and p["right"] in identities]
    return kept, kept_pairs, dict(used)


def roster(caps, natural_files, emphasis=None, certified=None):
    prior = read(OUTPUT / "rehearsal/plan.json")
    rows, pairs, _ = materialize(prior)
    pairs, pins, _ = additional_fitting([OUTPUT / "natural-scoped-contrast-fit.json"], rows, pairs,
                                        ())
    inherited_ids = sha256("\n".join(sorted(r["case_id"] for r in rows)).encode()).hexdigest()
    before = Counter(category(r) for r in rows)
    rows, pairs, used = rebalance(rows, pairs, caps)
    existing = {r["case_id"] for r in rows}
    added = Counter()
    for path in natural_files:
        receipt = read(path.with_name(f"{path.stem}-receipt.json"))
        if digest(path) != receipt["sha256"]:
            raise ValueError(f"A natural supervision file changed: {path}")
        pins[str(path)] = receipt["sha256"]
        payload = read(path)
        if payload.get("pairs"):
            # Matched counterfactual endpoints in a reviewed file are audited like the
            # inherited pairs: the label change must be verified on both endpoints.
            approved, audit = audited_pairs(payload["cases"], payload["pairs"])
            if len(approved) != len(payload["pairs"]):
                raise ValueError(f"Unverified counterfactual pairs in {path}: {dict(audit)}")
            pairs = [*pairs, *approved]
            added["pairs:" + path.stem] += len(approved)
        for row in payload["cases"]:
            reason = reason_to_exclude(row)
            if reason or row["case_id"] in existing:
                raise ValueError(f"Invalid natural fitting row {row['case_id']}: {reason}")
            rows.append(row)
            existing.add(row["case_id"])
            added[row["distinction"]] += 1
            # A reviewed file may be emphasized: each extra copy is a distinct view of the
            # same verified row, so the pass order and annotations stay per view.
            for copy in range(2, (emphasis or {}).get(path.stem, 1) + 1):
                rows.append(row | {"case_id": f"{row['case_id']}#view{copy}"})
                added[row["distinction"] + "_emphasis"] += 1
    annotations, capacity, sources = prepare_annotations(rows, pairs)
    absolute_exclusions(rows, pairs, annotations)
    outside = read(OUTPUT / "verified-outside-scope-exclusions.json")["exclusions"]
    within = read(OUTPUT / "verified-within-scope-exclusions.json")["exclusions"]
    for case, annotation in annotations.items():
        if case in outside or case in within:
            annotations[case] = additional_exclusions(case, annotation, outside, within)
    certified_added = 0
    if certified is not None:
        record = read(certified)
        if record["roster_case_ids_sha256"] != inherited_ids:
            raise ValueError("The certified exclusions belong to a different inherited roster")
        pins[str(certified)] = digest(certified)
        for case, annotation in annotations.items():
            ids = record["exclusions"].get(case)
            if ids:
                before_count = len(annotation.excluded)
                annotations[case] = additional_exclusions(case, annotation, {case: ids}, {})
                certified_added += len(annotations[case].excluded) - before_count
    accounting = {
        "inherited_by_category": dict(before), "kept_by_category": used,
        "natural_added": dict(added), "fitting_views": len(rows), "fitting_pairs": len(pairs),
        "annotation_sources": dict(sources), "slot_capacity": capacity, "pins": pins,
        "certified_exclusions_added": certified_added,
    }
    return rows, pairs, annotations, capacity, accounting


def export(model, directory):
    graph, head = directory / "model.onnx", directory / "head.npz"
    graph.write_bytes(model.backbone.exported())
    np.savez(head, **{name: value.detach().numpy() for name, value in model.head.items()})
    if model.joint.relation:
        (directory / RENDERING).write_text(json.dumps({"conversation_relation": True}))
    return digest(graph), digest(head)


def parity(model, rows, directory, count=8):
    """Exported CPU inference must reproduce the trainable model's joint decisions."""
    graph, head = directory / "model.onnx", directory / "head.npz"
    cpu = EncodedJointBinding(graph, head, threads=1)
    largest, agreed = 0.0, 0
    with torch.no_grad():
        for row in rows[:count]:
            question, history = observed_row(row)
            train = [None if v is None else v.numpy() for v in model.scores(question, history)]
            deployed = cpu.scores(question, history)
            for a, b in zip(train, deployed, strict=True):
                if a is not None:
                    largest = max(largest, float(np.max(np.abs(a - b))))
            expected = originals_for(train[0], train[1], history)[0]
            agreed += expected == cpu.select(question, history)[0]
    return {"requests": count, "agreed": agreed, "largest_score_difference": largest}


def save(directory, model, optimizer, metrics, *, export_graph=False):
    temporary = directory.with_name(f"{directory.name}-pending-{time_ns()}")
    temporary.mkdir()
    training = temporary / "train.pt"
    torch.save({"native": model.backbone.native, "head": model.head,
                "optimizer": optimizer.state_dict()}, training)
    metrics = metrics | {"state_sha256": digest(training)}
    if export_graph:
        graph, head = export(model, temporary)
        metrics |= {"graph_sha256": graph, "head_sha256": head}
        if model.joint.relation:
            metrics |= {"conversation_relation": True}
    write_new(temporary / "receipt.json", metrics)
    temporary.rename(directory)


def latest_partial(directory, name):
    parts = sorted(directory.glob(f"{name}-[0-9][0-9][0-9][0-9][0-9][0-9]"))
    return parts[-1] if parts else None


def exactness_loss(scores, annotation, history, gamma=1.0, complete_only=False,
                   negative_only=False):
    """Set-level term for the all-or-nothing decision the decoder makes.

    The per-original selection loss averages over originals, so one known negative near
    the boundary (or one weak needed original) carries a small share of the loss although
    it alone breaks an exact selection. For each accepted option this term asks the weakest
    needed original and the strongest known negative to sit on opposite sides of the
    deployed decision threshold with margin gamma; alternatives combine as before.
    Unannotated originals stay outside the loss.

    The positive side is applied only when the row's labels cover every present original:
    only then is the exact set known. Where originals are unlabeled, lifting the weakest
    needed original also lifts its unlabeled neighbours with nothing to hold them back
    (joint-e4 over-selected unlabeled system prompts of slot dialogues this way). The
    negative side only lowers verified negatives and is always applied.
    """
    state, roles = scores[0], scores[1]
    if roles is None:
        return state.new_zeros(())
    margin = binding_decision_margin(state, roles)
    present = {m.id: i for i, m in enumerate(history)}
    exclusion = {present[i] for i in annotation.excluded if i in present}
    certified = frozenset().union(*annotation.selections) if annotation.complete else frozenset()
    labeled = {present[i] for i in frozenset().union(*annotation.selections) if i in present}
    known = len(labeled | exclusion | {present[i] for i in certified if i in present}) == len(present)
    terms = []
    for option in annotation.selections:
        positives = sorted(present[i] for i in option)
        negatives = sorted(exclusion | {present[i] for i in certified - option})
        term = margin.new_zeros(())
        if positives and not negative_only and (known or not complete_only):
            term = term + F.softplus(gamma - margin[positives].min())
        if negatives:
            term = term + F.softplus(gamma + margin[negatives].max())
        terms.append(term)
    return alternatives_loss(terms)


def train(model, optimizer, rows, pairs, annotations, directory, epochs, *, every, start,
          exactness=0.0, exactness_known_only=False, exactness_negative_only=False):
    inherited = read(start / "receipt.json")["updates"]
    for epoch in range(1, epochs + 1):
        target = directory / f"e{epoch:02d}"
        if target.is_dir():
            load(target, model, optimizer)
            continue
        parent = latest_partial(directory, target.name)
        if parent is None and epoch > 1:
            parent = directory / f"e{epoch - 1:02d}"
        previous = read(parent / "receipt.json") if parent else {}
        if parent:
            load(parent, model, optimizer)
        cursor = previous.get("seen", 0) if previous.get("epoch") == epoch else 0
        updates = previous.get("updates", inherited)
        accumulated = previous.get("loss_sum", 0.0) if cursor else 0.0
        seconds = previous.get("training_seconds", 0.0) if cursor else 0.0
        started, seen, batch, paired = perf_counter(), 0, 0, previous.get("paired", 0)
        last = cursor
        optimizer.zero_grad(set_to_none=True)

        def receipt():
            return {"epoch": epoch, "updates": updates, "seen": seen, "paired": paired,
                    "inherited_updates": inherited, "loss_sum": accumulated,
                    "training_seconds": seconds + perf_counter() - started,
                    "peak_training_bytes": peak_bytes(), "answering_calls": 0}

        def step():
            nonlocal batch, updates
            for parameter in model.parameters:
                if parameter.grad is not None:
                    parameter.grad.div_(batch)
            torch.nn.utils.clip_grad_norm_(model.parameters, 5, error_if_nonfinite=True)
            optimizer.step()
            optimizer.zero_grad(set_to_none=True)
            batch = 0
            updates += 1

        for group, edge in examples_for_pass(rows, pairs, epoch):
            seen += len(group)
            if seen <= cursor:
                continue
            results, losses = [], []
            for row in group:
                question, history = observed_row(row)
                scores = model.scores(question, history)
                loss, inclusion, matched = annotated_loss(model, scores,
                                                          annotations[row["case_id"]], history)
                if exactness:
                    loss = loss + exactness * exactness_loss(
                        scores, annotations[row["case_id"]], history,
                        complete_only=exactness_known_only,
                        negative_only=exactness_negative_only)
                losses.append(loss)
                results.append((scores, inclusion, matched,
                                {m.id: i for i, m in enumerate(history)}))
            total = sum(losses)
            if edge:
                total = total + 0.4 * counterfactual_loss(*results, edge)
                paired += 1
            total.backward()
            accumulated += float(total.detach())
            batch += len(group)
            if batch >= 8:
                step()
                if seen - last >= every:
                    save(directory / f"{target.name}-{seen:06d}", model, optimizer, receipt(),
                         export_graph=True)
                    last = seen
                    print(json.dumps(receipt()), flush=True)
        if batch:
            step()
        save(target, model, optimizer, receipt(), export_graph=True)
        print(json.dumps(receipt()), flush=True)
```

Lines 395 through 422

```python
    if args.exactness_known_only:
        plan["exactness_known_only"] = True
    if args.exactness_negative_only:
        plan["exactness_negative_only"] = True
    plan_path = args.output / "plan.json"
    if plan_path.exists() and read(plan_path) != plan:
        raise ValueError("The saved joint-binding plan differs from this invocation")
    if not plan_path.exists():
        write_new(plan_path, plan)
    print(json.dumps(accounting, indent=1)[:3000], flush=True)
    model = TrainableJointBinding(capacity, args.threads, relation=args.conversation_relation)
    optimizer = torch.optim.Adam([
        {"params": list(model.head.values()), "lr": args.head_lr},
        {"params": list(model.backbone.native.values()), "lr": args.native_lr},
    ], foreach=True)
    load(args.start, model, optimizer)
    for group, lr in zip(optimizer.param_groups, (args.head_lr, args.native_lr), strict=True):
        group["lr"] = lr
    check = args.output / "preflight.json"
    if not check.exists():
        sample = sorted(rows, key=lambda r: key("joint-preflight", r["case_id"]))[:8]
        begin = perf_counter()
        row = next(r for r in sample if annotations[r["case_id"]].bindings
                   and r["status"] != "no_history_needed")
        question, history = observed_row(row)
        loss, _, _ = annotated_loss(model, model.scores(question, history),
                                    annotations[row["case_id"]], history)
        gradients = torch.autograd.grad(loss, model.parameters)
```

## common_audit

`outputs/requirement-binding/natural-v1/feasibility/common_audit.py`  
SHA-256 `d759bb44e5e1685095b983e548c5bc238da7659315735af5fead49cae0793b0f`

Lines 58 through 91

```python
def model_cpu(ck, threads=6):
    from research.context_development.requirement_binding_joint import EncodedJointBinding

    return EncodedJointBinding(ck / "model.onnx", ck / "head.npz", threads=threads)


def training(ck):
    from audit_swap_objective import joint, torch, train

    model = joint.TrainableJointBinding(9, 3, relation=True)
    opt = torch.optim.Adam(
        [{"params": list(model.head.values())}, {"params": list(model.backbone.native.values())}],
        foreach=True,
    )
    train.load(ck, model, opt)
    assert [g["lr"] for g in opt.param_groups] == [2e-4, 2e-5]
    return model, opt


def roster():
    from audit_swap_objective import joint

    plan = read(L.parent / "plan.json")
    acc = plan["accounting"]
    paths = [
        Path(f)
        for f in acc["pins"]
        if Path(f).parent == D and not f.endswith("certified-exclusions.json")
    ]
    rows, pairs, ann, n, a = joint.roster(
        plan["caps"], paths, acc["emphasis"], D / "certified-exclusions.json"
    )
    assert n == 9 and a | {"emphasis": acc["emphasis"]} == acc
    return rows, pairs, ann
```

## method_trial

`outputs/requirement-binding/natural-v1/feasibility/method_trial.py`  
SHA-256 `e7574ae2d7ea68f3c3b10e593595d11657cdd816da7bdc142f626014b8e2f049`

Lines 55 through 141

```python
def regularizer(scores, a, h, method):
    # Identical to the f1 control unless one nonempty option and verified exclusions exist.
    if method == "boundary" and len(a.selections) == 1 and a.selections[0] and a.excluded:
        cols = {m.id: i for i, m in enumerate(h)}
        neg = sorted(cols[k] for k in a.excluded if k in cols)
        if neg:
            margin = joint.binding_decision_margin(*scores[:2])
            pos = sorted(cols[k] for k in a.selections[0])
            worst = torch.maximum(-margin[pos].min(), margin[neg].max())
            return torch.nn.functional.softplus(1 + worst)
    return joint.exactness_loss(scores, a, h, negative_only=True)


def digest_grad(model):
    return {str(i): digest_tensor(p.grad) for i, p in enumerate(model.parameters)}


def one_step(model, opt, examples, anns, batch, method, audit=False):
    stats = Counter()
    record = []
    opt.zero_grad(set_to_none=True)
    size = 0
    for ids, edge in batch:
        results = []
        losses = []
        for i in ids:
            q, h = examples[i]
            t = now()
            scores = model.scores(q, h)
            stats["forward"] += now() - t
            t = now()
            a = anns[i]
            base, p, m = train.annotated_loss(model, scores, a, h)
            exact = regularizer(scores, a, h, method)
            losses.append(base + 0.5 * exact)
            results.append((scores, p, m, {msg.id: n for n, msg in enumerate(h)}))
            stats["loss"] += now() - t
            picked = originals_for(
                scores[0].detach().numpy(), scores[1].detach().numpy() if h else None, h
            )[0]
            record.append(
                dict(
                    case=i,
                    endpoint=float(base.detach()),
                    reg=float(exact.detach()),
                    picked=picked,
                    score_hash=digest_tensor(scores) if audit else None,
                )
            )
        loss = sum(losses)
        if edge:
            t = now()
            paired = train.counterfactual_loss(*results, edge)
            stats["loss"] += now() - t
            loss = loss + (0 if method == "no-pair" else 0.4) * paired
            record[-1]["pair"] = float(paired.detach())
            stats["pairs"] += 1
        t = now()
        loss.backward()
        stats["backward"] += now() - t
        stats["total_loss"] += float(loss.detach())
        size += len(ids)
        del results, losses, loss, scores
    assert size == 8
    t = now()
    for p in model.parameters:
        if p.grad is not None:
            p.grad.div_(size)
    before = digest_grad(model) if audit else None
    norm = torch.nn.utils.clip_grad_norm_(model.parameters, 5, error_if_nonfinite=True)
    after = digest_grad(model) if audit else None
    stats["clip_s"] += now() - t
    t = now()
    opt.step()
    opt.zero_grad(set_to_none=True)
    stats["update"] += now() - t
    stats["views"] = size
    result = dict(
        rows=record, norm=float(norm), objective=stats["total_loss"], before=before, after=after
    )
    if audit:
        result.update(
            parameters=[digest_tensor(p) for p in model.parameters],
            adam=digest_tensor(opt.state_dict()),
            rng=sig(rng()),
        )
    return stats, result
```

## requirement_binding_live

`research/context_development/requirement_binding_live.py`  
SHA-256 `7c8f37165191cfd3d04821e072ce9dca47230392688d781ba9b05930de5bd22b`

Lines 1 through 64

```python
"""Opt-in binding delivery through the unchanged research routing and assembly."""

from time import perf_counter

from .requirement_binding import INACTIVE


class BindingCapacityFailure(ValueError):
    def __init__(self, originals, cost, allowance, routed=()):
        self.originals = originals
        self.cost = cost
        self.allowance = allowance
        self.routed = routed
        super().__init__(f"Required original union costs {cost} against allowance {allowance}")


def live_binding(runtime, question, settings, capacity, semantic, model, *, matched_tokens,
                 route_additions=None):
    """Select after the established live route, preserving its staged fallback."""
    from .live_continuation import request_with_continuation
    from .packet_proposals import direct_visible_originals

    constructor, calibration, heads, weights = settings
    result = {}

    def pick(frame, history, count, limit):
        started = perf_counter()
        originals, states = model.select(question, history)
        result["binding_wall_ms"] = (perf_counter() - started) * 1000
        if hasattr(model, "last_timing"):
            result["binding_stages"] = model.last_timing
        result["routed"] = tuple(m.id for m in history)
        result["active_slots"] = None if states is None else int((states != INACTIVE).sum())
        result["raw_union"] = originals
        closure = frame.closure(frame.ids[mid] for mid in originals)
        price = count(closure)
        if price > limit:
            raise BindingCapacityFailure(originals, price, limit, result["routed"])
        result["exact_cost"] = price
        return closure

    def direct(frame, count, limit):
        return pick(frame, frame.history, count, limit)

    def expanded(view, incumbent, reference, stock, routed, count, limit, prepared, removal):
        del removal
        visible = direct_visible_originals(
            view, incumbent, reference, stock, routed, count, limit, prepared,
        )
        return pick(view.frame, visible, count, limit)

    started = perf_counter()
    output, stages = request_with_continuation(
        runtime, question, constructor, calibration, capacity, semantic, heads, *weights,
        matched_tokens=matched_tokens, complete_routed_semantic=True,
        routed_semantic_mode="fitted-reconciliation", packet_selector=expanded,
        direct_routed_selector=direct, route_additions=route_additions,
    )
    return result | {
        "delivered": tuple(output["selected"]), "compression": tuple(output["stock"]),
        "wall_ms": (perf_counter() - started) * 1000, "stages": stages,
        "route_additions": output.get("meta", {}).get("route_additions", 0),
        "answering_calls": 0,
    }
```

## requirement_supervision

`research/context_development/requirement_supervision.py`  
SHA-256 `51dc1e3073d33f4d6f8b3595cd64cb9be26666de07744e11a39851b4588d7209`

Lines 1 through 226

```python
"""Convert checked source evidence into scoped requirement supervision."""

from collections import Counter, defaultdict
from dataclasses import dataclass
from itertools import product

from .requirement_binding import AVAILABLE, PARTIAL, UNAVAILABLE


@dataclass(frozen=True)
class Requirement:
    name: tuple
    status: int
    facts: frozenset
    support: frozenset
    dependencies: frozenset


@dataclass(frozen=True)
class Annotation:
    selections: tuple
    bindings: tuple
    excluded: frozenset
    complete: bool
    no_history: bool
    provenance: str


def proof_bindings(row, expected=()):
    """Use source-verified proof locations, including equivalent originals."""
    sources = {m["id"]: m for m in row["history"]}
    grouped = defaultdict(list)
    wanted = defaultdict(set)
    for proof in expected:
        name = proof["mode"], proof["speaker"], proof["opening"]
        wanted[name].add(proof["completion"])
    for proof in row.get("source_proof") or ():
        mode, speaker, opening = name = proof["mode"], proof["speaker"], proof["opening"]
        options = []
        for alternative in proof["original_sets"]:
            if not set(alternative) <= sources.keys():
                raise ValueError("Proof original is missing from the recorded history")
            facts = frozenset(i for i in alternative if sources[i]["role"] == speaker)
            support = frozenset(alternative) - facts
            if not facts or (support and mode != "exchange"):
                raise ValueError("Proof roles disagree with the source annotations")
            dependencies = frozenset((i, j) for i in support for j in facts)
            options.append((facts, support, dependencies))
        grouped[name].append((proof["completion"], options))
    groups = []
    for name in dict.fromkeys((*grouped, *wanted)):
        present = grouped[name]
        missing = wanted[name] - {value for value, _ in present}
        availability = (PARTIAL if present else UNAVAILABLE) if missing else AVAILABLE
        # This cartesian product is over the checked fitting annotations only.
        # It never constructs candidate contexts from runtime messages.
        variants = []
        for combination in product(*(options for _, options in present)):
            facts, support, dependencies = (
                frozenset().union(*(choice[index] for choice in combination)) for index in range(3)
            )
            variants.append(Requirement(name, availability, facts, support - facts, dependencies))
        groups.append(tuple(dict.fromkeys(variants)))
    return tuple(product(*groups))


def references(row):
    return tuple(dict.fromkeys(frozenset(ids) for ids in row["accepted_selections"]))


def retained_selection(binding):
    return frozenset().union(*(req.facts | req.support for req in binding))


def explicit_bindings(row, selections):
    """Read reviewed requirements assembled from the original source records."""
    original_ids = {message["id"] for message in row["history"]}
    options = []
    for alternative in row["requirement_bindings"]:
        needs, labels = [], set()
        for target in alternative:
            name = ("reviewed", target["requirement"])
            facts, support = (frozenset(target.get(k, ())) for k in ("facts", "support"))
            status = {"available": AVAILABLE, "partial": PARTIAL, "unavailable": UNAVAILABLE}[
                target["availability"]
            ]
            if name in labels or facts & support or not (facts | support) <= original_ids:
                raise ValueError("A reviewed requirement has ambiguous labels or unknown originals")
            if ((status == AVAILABLE and not facts)
                    or (status == PARTIAL and not (facts or support))
                    or (status == UNAVAILABLE and (facts or support))):
                raise ValueError("A reviewed requirement has inconsistent availability")
            links = frozenset(tuple(link) for link in target.get("dependencies", ()))
            if any(a not in support or b not in facts | support or a == b for a, b in links):
                raise ValueError("An annotated support relationship does not have both originals")
            labels.add(name)
            needs.append(Requirement(name, status, facts, support, links))
        options.append(tuple(needs))
    if {retained_selection(option) for option in options} != set(selections):
        raise ValueError("Reviewed requirements disagree with the accepted evidence selections")
    return tuple(options)


def published_request_bindings(row, selections):
    """Transfer typed fields from the verified request-first source compiler."""
    detail = row.get("source_check")
    kind = row.get("distinction")
    if len(selections) != 1 or not isinstance(detail, dict):
        return ()
    facts = frozenset(row.get("required_facts") or ())
    support = frozenset(row.get("supporting_originals") or ()) - facts
    if selections[0] != facts | support:
        return ()
    if kind == "followup_to_named_offer" and not facts and support:
        needs = tuple(Requirement(
            ("offer", field), PARTIAL, frozenset(), support, frozenset(),
        ) for field in detail["unanswered_slots"])
    elif kind == "accept_offer" and detail.get("subject") and len(facts) == 1 and not support:
        needs = (Requirement(("offer", "identity"), AVAILABLE, facts, support, frozenset()),)
    elif kind in {"confirmation", "confirmation_with_prior_fields"} and len(facts) == 1:
        fields = detail.get("confirmation_fields", detail)
        prior = detail.get("prior_fields", {})
        if not fields or not all(isinstance(values, list) and values for values in fields.values()):
            return ()
        by_turn = {int(mid.rsplit(":", 1)[-1]): mid for mid in support}
        if set(prior.values()) != set(by_turn):
            return ()
        needs = tuple(Requirement(
            ("confirmation", field), AVAILABLE, facts, frozenset(), frozenset(),
        ) for field in fields)
        needs += tuple(Requirement(
            ("confirmation", field), AVAILABLE, frozenset((by_turn[at],)), facts,
            frozenset((anchor, by_turn[at]) for anchor in facts),
        ) for field, at in prior.items())
    else:
        return ()
    return (needs,) if needs and retained_selection(needs) == selections[0] else ()


def verified_single(row, selections):
    """Use existing original-grounded, individually reviewed single-need requests."""
    kind = row.get("distinction")
    supported = {
        "short_reply_dependency", "reason_dependency", "historical_reply_dependency",
        "human_reviewed_topic_reason_or_dependency", "explicit_reason_and_antecedent",
    }
    proof = row.get("literal_witnesses") or ()
    if kind not in supported and (len(proof) != 1 or kind == "joint_facts"):
        return ()
    facts = frozenset(row.get("required_facts") or ())
    support = frozenset(row.get("supporting_originals") or ()) - facts
    if kind == "historical_reply_dependency" and row["source_row"] in selections[0]:
        facts = frozenset((row["source_row"],))
    if (len(facts) != 1 or len(selections) != 1 or selections[0] != facts | support
            or row["status"] != "sufficient"):
        return ()
    return ((Requirement(
        ("reviewed", kind or "literal"),
        AVAILABLE, facts, support, frozenset((i, j) for i in support for j in facts),
    ),),)


def prepare_annotations(rows, pairs):
    by_id = {r["case_id"]: r for r in rows}
    complete_pairs = defaultdict(list)
    for edge in pairs:
        a, b = (by_id[edge[side]] for side in ("left", "right"))
        if a["status"] == b["status"] or a["question"]["text"] != b["question"]["text"]:
            continue
        if a["status"] == "sufficient":
            a, b = b, a
        if a["status"] == "insufficient" and b["status"] == "sufficient":
            complete_pairs[a["case_id"]].append(b)
    annotations = {}
    counts = Counter()
    maximum = 0
    for row in rows:
        selections = references(row)
        no_history = row["status"] == "no_history_needed"
        needs = ()
        provenance = "verified_whole_selection"
        if no_history:
            needs = ((),)
            provenance = "self_contained"
        elif "requirement_bindings" in row:
            needs = explicit_bindings(row, selections)
            provenance = "reviewed_requirement_bindings"
        elif row.get("source_proof"):
            expected = ()
            partners = complete_pairs[row["case_id"]]
            if row["status"] == "insufficient":
                partners = [other for other in partners if other.get("source_proof")]
                if len(partners) == 1:
                    expected = partners[0]["source_proof"]
            if row["status"] == "sufficient" or expected:
                options = proof_bindings(row, expected)
                needs = tuple(b for b in options if retained_selection(b) in selections)
                if {retained_selection(b) for b in needs} != set(selections):
                    needs = ()
                if needs:
                    provenance = "source_proof"
        else:
            needs = published_request_bindings(row, selections)
            if needs:
                provenance = "verified_published_request_fields"
            else:
                needs = verified_single(row, selections)
                if needs:
                    provenance = "reviewed_single_requirement"
        if needs:
            maximum = max(maximum, max(map(len, needs)))
        history_ids = {m["id"] for m in row["history"]}
        excluded = frozenset(
            history_ids if no_history else row.get("verified_distractors") or (),
        ) & history_ids
        unnecessary = frozenset(row.get("verified_unnecessary") or ())
        if not unnecessary <= history_ids:
            raise ValueError("A verified excluded original is absent from the recorded history")
        excluded |= unnecessary
        if excluded & frozenset().union(*selections):
            raise ValueError("An accepted original is also a verified exclusion")
        annotations[row["case_id"]] = Annotation(
            selections, needs, excluded, row["status"] == "sufficient", no_history, provenance,
        )
        counts[provenance] += 1
    return annotations, maximum, counts
```

## requirement_value_swap

`research/context_development/requirement_value_swap.py`  
SHA-256 `eb23aac6872a33752028aac84aa827d30c7a263a351b6e66077504b0a38c28a8`

Lines 49 through 121

```python
def groups(cases):
    """Same family, identical history, same request template; keyed per primary dialogue."""
    found = defaultdict(dict)
    for case in sorted(cases, key=lambda c: key("value-swap-v1", c["case_id"])):
        if case.get("status") != "sufficient" or case.get("quarantine"):
            continue
        match = TEMPLATE.match(case["question"]["text"])
        if not match or len(case.get("source_dialogues") or ()) != 2:
            continue
        if len({m["conversation_id"] for m in case["history"]}) != 2:
            continue
        lead = case["question"]["text"].split(match.group(1))[0]
        group = (case["family"], tuple(m["id"] for m in case["history"]), lead,
                 match.group(1), match.group(3))
        found[group].setdefault(case["source_dialogues"][0], case)
    return {g: rows for g, rows in found.items() if len(rows) == 2}


def endpoint(case, dialogues, audit):
    row = {**case, "case_id": key("value-swap-v1", case["case_id"]),
           "distinction": "sgd_value_swap", "source_row": case["source_row"],
           "masked_possible_restatements": case.get("masked_possible_restatements", [])}
    row["question"] = {**case["question"], "id": row["case_id"] + "-q"}
    certified = slot_exclusions(row, dialogues, audit)
    gold = set().union(*map(set, row["accepted_selections"]))
    if set(certified) & gold:
        raise ValueError(f"A certified exclusion is evidence in {row['case_id']}")
    rival = {m["id"] for m in row["history"]
             if m["conversation_id"] == f"sgd:{row['source_dialogues'][1]}"}
    certifiable = bool(rival) and rival <= set(certified)
    row["verified_unnecessary"] = list(case.get("verified_unnecessary", ()))
    return row, certifiable


def comparison(left, right):
    lset = set.intersection(*map(set, left["accepted_selections"]))
    rset = set.intersection(*map(set, right["accepted_selections"]))
    lall = set.union(*map(set, left["accepted_selections"]))
    rall = set.union(*map(set, right["accepted_selections"]))
    return {"left": left["case_id"], "right": right["case_id"],
            "type": "same_history_value_swap",
            "became_necessary": sorted(rset - lall), "became_unnecessary": sorted(lset - rall),
            "stable_necessary": sorted(lset & rset), "aligned": []}


def build(fit):
    dialogues, _, release = source_inputs("train")
    audit, rows, pairs = Counter(), [], []
    for group, members in sorted(groups(fit["cases"]).items(),
                                 key=lambda kv: key("value-swap-v1", *kv[1])):
        a, b = (members[k] for k in sorted(members))
        if {a["source_dialogues"][0], b["source_dialogues"][0]} != set(a["source_dialogues"]):
            audit["dialogue_mismatch"] += 1
            continue
        (left, left_ok), (right, right_ok) = endpoint(a, dialogues, audit), endpoint(
            b, dialogues, audit)
        if not (left_ok and right_ok):
            # Keep only pairs where each rival provably cannot be the identified dialogue.
            audit["rival_not_certifiable_pair_dropped"] += 1
            continue
        edge = comparison(left, right)
        if not edge["became_necessary"] or not edge["became_unnecessary"]:
            audit["no_label_change"] += 1
            continue
        if reason_to_exclude(left) or reason_to_exclude(right):
            audit["invalid_endpoint"] += 1
            continue
        rows += [left, right]
        pairs.append(edge)
    approved, check = audited_pairs(rows, pairs)
    if len(approved) != len(pairs):
        raise ValueError(f"Unverified comparisons: {dict(check)}")
    return rows, pairs, audit, release
```

## requirement_certified_exclusions

`research/context_development/requirement_certified_exclusions.py`  
SHA-256 `179dfacb2b662523220987f12a3fb30ffe15ebd62d40cbd24fcac1812bf93b15`

Lines 90 through 209

```python
def frame_fields(turn, service):
    """Fields a turn touches through spans and actions in the requested service."""
    fields = set()
    for frame in turn["frames"]:
        if frame["service"] != service:
            continue
        fields |= {span["slot"] for span in frame["slots"]}
        fields |= {action["slot"] for action in frame["actions"] if action.get("slot")}
    return fields


def state_changes(turns, service):
    """Fields whose published state value changes at each user turn."""
    previous, changes = {}, {}
    for i, turn in enumerate(turns):
        if turn["speaker"] != "USER":
            continue
        current = {}
        for frame in turn["frames"]:
            if frame["service"] == service:
                current = {k: sorted(map(sgd.identity, v))
                           for k, v in frame["state"]["slot_values"].items()}
        changes[i] = {k for k in current.keys() | previous.keys()
                      if current.get(k) != previous.get(k)}
        previous = current
    return changes


def field_values(turns, service):
    values = defaultdict(set)
    for turn in turns:
        for frame in turn["frames"]:
            if frame["service"] != service:
                continue
            for span in frame["slots"]:
                values[span["slot"]].add(sgd.identity(
                    turn["utterance"][span["start"]:span["exclusive_end"]]))
            for action in frame["actions"]:
                if action.get("slot"):
                    values[action["slot"]] |= set(map(sgd.identity, action.get("values", ())))
            for name, items in frame.get("state", {}).get("slot_values", {}).items():
                values[name] |= set(map(sgd.identity, items))
    return {k: {v for v in vs if v} for k, vs in values.items()}


def canonical(turns, service, fields):
    """Publisher-normalized values, so differently worded equal values still collide."""
    return {
        (action["slot"], sgd.identity(value))
        for turn in turns for frame in turn["frames"] if frame["service"] == service
        for action in frame["actions"] if action.get("slot") in fields
        for value in action.get("canonical_values", ())
    }


def contains(text, value):
    return f" {value} " in f" {sgd.identity(text)} "


def slot_exclusions(row, dialogues, audit):
    primary = row["source_dialogues"][0]
    if primary not in dialogues:
        audit["slot_source_unavailable"] += 1
        return []
    service = row["source_service"]
    turns = dialogues[primary]["turns"]
    stem = f"sgd:{primary}:"
    gold = set().union(*map(set, row["accepted_selections"]))
    question = sgd.identity(row["question"]["text"])
    values = field_values(turns, service)
    requested = set(row["source_row"].rsplit(":", 1)[-1].split("-"))
    if not requested <= values.keys():
        audit["slot_requested_field_unknown"] += 1
        return []
    quoted = {k for k, vs in values.items() if any(f" {v} " in f" {question} " for v in vs)}
    selected = set()
    for identity in gold:
        if not identity.startswith(stem):
            audit["slot_selection_outside_primary"] += 1
            return []
        tail = identity[len(stem):]
        if not tail.isdigit():
            # A rewritten original names its source turn before the rewrite marker.
            tail = tail.split(":", 1)[0]
        selected |= frame_fields(turns[int(tail)], service)
    protected = requested | quoted | selected
    protected_values = set().union(*(values.get(k, set()) for k in protected))
    changes = state_changes(turns, service)
    certified = []
    present = {m["id"]: m for m in row["history"]}
    for identity, message in present.items():
        if identity in gold or not identity.startswith(stem):
            continue
        tail = identity[len(stem):]
        if not tail.isdigit() or turns[int(tail)]["utterance"] != message["text"]:
            audit["slot_rewritten_kept_masked"] += 1
            continue
        i = int(tail)
        turn = turns[i]
        touched = frame_fields(turn, service) | changes.get(i, set())
        if touched & protected or any(contains(turn["utterance"], v) for v in protected_values):
            continue
        if turn["speaker"] == "USER" and i and any(
            action["act"] in CONSENT for frame in turn["frames"] if frame["service"] == service
            for action in frame["actions"]
        ) and frame_fields(turns[i - 1], service) & protected:
            continue
        certified.append(identity)
    if len(row["source_dialogues"]) > 1:
        other = row["source_dialogues"][1]
        others = [m for m in row["history"] if m["conversation_id"] == f"sgd:{other}"]
        scope_values = set().union(*(values.get(k, set()) for k in quoted))
        if other in dialogues and scope_values and not any(
            contains(t["utterance"], v) for t in dialogues[other]["turns"] for v in scope_values
        ) and not (canonical(turns, service, quoted)
                   & canonical(dialogues[other]["turns"], service, quoted)):
            certified.extend(m["id"] for m in others if m["id"] not in gold)
        elif others:
            audit["slot_second_conversation_kept_masked"] += 1
    return certified
```

## requirement_cross_conversation

`research/context_development/requirement_cross_conversation.py`  
SHA-256 `b7f56ac2b20760fe3dd99ac37eb800b211c73c2f5abcdf07483c79495e7457d8`

Lines 123 through 138

```python
def content(texts):
    strong, plain = set(), set()
    for text in texts:
        strong |= proper_nouns(text)
        for w in words(text):
            if not w or w in STOP:
                continue
            if any(c.isdigit() for c in w):
                strong.add(w)
            elif len(w) >= 4:
                plain.add(w)
    return strong | plain


def disjoint(text, vocabulary):
    return not (set(words(text)) & vocabulary)
```

Lines 161 through 171

```python
def natural_units():
    units = []
    for row in read(NATURAL / "natural-requests-fit.json")["cases"]:
        if row["status"] != "sufficient":
            continue
        units.append({"unit": row["case_id"], "conversation": row["question"]["conversation_id"],
                      "text": row["question"]["text"], "gold": row["accepted_selections"],
                      "negative": sorted(set(row["verified_unnecessary"])
                                         | set(row["verified_distractors"])),
                      "kind": row.get("request_kind")})
    return units
```

Lines 548 through 621

```python
def label(raw, episode, routed, units, wave_messages):
    """Return (accepted options, negatives, accounting) for one routed episode, or None."""
    ids = [m["id"] for m in routed]
    conversation_of = {m["id"]: m["conversation_id"] for m in routed}
    current = episode["question"]["conversation_id"]
    scenario, scope = episode["scenario"], episode["scope"]
    negatives, reasons = set(), Counter()
    if scenario in ("phrase_scope", "reply"):
        p = episode["phrase"]
        if scenario == "reply":
            target = episode["question"]["reply_to"]
            options = [{target}]
            in_scope = {target}
            negatives = {i for i in ids if i != target}
            reasons["reply_scope"] += len(negatives)
            vocabulary_texts = [p["cue"]]
        else:
            if scope == "current":
                scope_messages = [m for m in wave_messages if m["conversation_id"] == current]
            else:
                scope_messages = [m for m in wave_messages if m["conversation_id"] != current]
            options, containing = phrase_gold(scope_messages, p["role"], p["cue"])
            if not options:
                return None, Counter({"no_scope_evidence": 1})
            in_scope_conversations = ({current} if scope == "current"
                                      else set(conversation_of.values()) - {current})
            for i in ids:
                if conversation_of[i] not in in_scope_conversations:
                    negatives.add(i)
                    reasons["phrase_out_of_scope"] += 1
                elif i not in containing and not any(i in o for o in options):
                    negatives.add(i)
                    reasons["phrase_rescan"] += 1
        return options, negatives, reasons
    texts = [episode["question"]["text"]]
    options, own_negative, owned = [set()], set(), set()
    for unit_id in episode["units"]:
        u = units[unit_id]
        gold = [set(o) for o in u["gold"]]
        options = [a | b for a in options for b in gold]
        own_negative |= set(u["negative"])
        owned.add(u["conversation"])
        texts += [m["text"] for m in routed if any(m["id"] in o for o in gold)]
    vocabulary = content(texts)
    union = set().union(*options)
    # Another unit's conversation originals are only certified for the unit that owns them;
    # for every other part of a joint request they must also be salient-disjoint.
    unit_texts = {}
    for unit_id in episode["units"]:
        u = units[unit_id]
        unit_texts[u["conversation"]] = content([u["text"]] + [
            m["text"] for m in routed if any(m["id"] in set(o) for o in u["gold"])])
    for m in routed:
        i, c = m["id"], m["conversation_id"]
        if i in union:
            continue
        if c in owned:
            if i in own_negative and all(disjoint(m["text"], v) for cc, v in unit_texts.items()
                                         if cc != c):
                negatives.add(i)
                reasons["unit_verified"] += 1
            continue
        if scope == "continuation" or (scope == "current" and c != current):
            negatives.add(i)
            reasons["scope_current"] += 1
        elif scope == "earlier" and c == current:
            negatives.add(i)
            reasons["scope_earlier_excludes_current"] += 1
        elif disjoint(m["text"], vocabulary):
            negatives.add(i)
            reasons["salient_disjoint"] += 1
        else:
            reasons["unlabeled_overlap"] += 1
    return options, negatives, reasons
```

## requirement_binding_rehearsal

`research/context_development/requirement_binding_rehearsal.py`  
SHA-256 `53323db7a4cdf4443462d2a9883b9c8edff14a56737118e9edfa7d3dd34a9ad2`

Lines 69 through 98

```python
def absolute_exclusions(rows, pairs, annotations):
    """Keep verified transition negatives even when absolute admission is high."""
    by_id = {row["case_id"]: row for row in rows}
    counts, records = Counter(), []
    for edge in pairs:
        if edge["type"] not in REQUEST_INTERVENTIONS:
            continue
        left, right = by_id[edge["left"]], by_id[edge["right"]]
        if left["history"] != right["history"]:
            continue
        a, b = (annotations[row["case_id"]] for row in (left, right))
        if not (a.bindings and b.bindings and a.complete and b.complete):
            continue
        for row, annotation, ids in (
            (left, a, edge["became_necessary"]), (right, b, edge["became_unnecessary"]),
        ):
            certified = frozenset(ids)
            if certified & frozenset().union(*annotation.selections):
                raise ValueError("A scoped transition negative is an accepted alternative")
            current = annotations[row["case_id"]]
            added = certified - current.excluded
            if not added:
                continue
            counts[edge["type"]] += len(added)
            annotations[row["case_id"]] = replace(current, excluded=current.excluded | added)
            records.append({
                "case_id": row["case_id"], "source_pair": [edge["left"], edge["right"]],
                "type": edge["type"], "verified_excluded": sorted(added),
            })
    return counts, records
```

## freeze_panel

`outputs/requirement-binding/natural-v1/feasibility/freeze_panel.py`  
SHA-256 `83cf4d09dfb145c70f9c65471b3cf23b4339249b56c1665583b88648ddf5749e`

Lines 108 through 206

```python
def main():
    torch.set_num_threads(3)
    rows, pairs, ann = roster()
    leakage(rows)
    pool = defaultdict(list)
    for r in rows:
        i = r["case_id"]
        if "#view" in i:
            continue
        for k in categories(r):
            pool[k].append(r)
    print("eligible", {k: len(v) for k, v in pool.items()})
    groups = []
    selected = {}
    sources = set()
    evidence_used = set()
    names = {}

    def admit(cases, name, edge=None):
        conv = set.union(*(fsets(c) for c in cases))
        evidence = {
            m["conversation_id"]
            for c in cases
            for m in c["history"]
            if m["id"] in set.union(*map(set, c["accepted_selections"]))
        }
        evidence = evidence or conv
        if evidence & evidence_used or any(r["case_id"] in selected for r in cases):
            return False
        evidence_used.update(evidence)
        sources.update(conv)
        keys = []
        for r in cases:
            i = r["case_id"]
            assert i not in selected
            selected[i] = r
            names[i] = name
            keys.append(i)
        groups.append([keys, edge])
        return True

    for name, rr in sorted(pool.items(), key=lambda kv: len(kv[1])):
        for c in sorted(rr, key=lambda c: sig(["feasibility-v1", c["case_id"]])):
            admit([c], name)
            if list(names.values()).count(name) >= 8:
                break
    swap = read(D / "value-swap-fit.json")
    by = {r["case_id"]: r for r in swap["cases"]}
    tok = joint.JointTokens.load()
    tok.relation = True
    seen = Counter()
    for edge in sorted(swap["pairs"], key=lambda p: sig(["feasibility-v1", p["left"]])):
        cases = [by[edge[side]] for side in ["left", "right"]]
        diff = []
        for c in cases:
            q, h = joint.observed_row(c)
            lit = literal_ids(q, h)
            assert lit
            windows = defaultdict(set)
            for w, (_, owners) in enumerate(tok.windows(q, h)):
                for i in set(owners):
                    if i > 0:
                        windows[h[i - 1].id].add(w)
            literal = set.union(*(windows[i] for i in lit))
            diff.append(any(windows[i].isdisjoint(literal) for i in c["accepted_selections"][0]))
        key = "cross window" if any(diff) else "same window"
        if seen[key] < 12 and admit(cases, key, edge):
            seen[key] += 1
        if sum(seen.values()) == 24:
            break
    print("selected", Counter(names.values()), len(groups), len(sources))
    assert len(selected) == 144
    structure = {}
    inputs = {}
    for i, r in selected.items():
        inputs[i] = dict(question=r["question"], history=r["history"])
        structure[i] = dict(
            row={k: v for k, v in r.items() if k not in ("question", "history")},
            annotation=serialize(asdict(ann[i])),
            category=names[i],
        )
    out = OUT / "panel"
    out.mkdir(exist_ok=True)
    for key, data in [("observations", inputs), ("targets", structure), ("groups", groups)]:
        p = out / (key + ".json")
        if p.exists():
            assert sig(read(p)) == sig(data)
        else:
            save(p, data)
    manifest = dict(
        seconds=now() - start,
        counts=Counter(names.values()),
        sources=len(sources),
        evidence_sources=len(evidence_used),
        families=len({r["family"] for r in selected.values()}),
        pins={p.name: sha(p) for p in out.glob("*.json")},
    )
    save(OUT / "panel.json", manifest)
    print(manifest)
```

## requirement_binding_average

`research/context_development/requirement_binding_average.py`  
SHA-256 `da43e7a61a60457858a03bdee2aabd6d33e69bcb1309509ba4b388662bdd9a7a`

```python
"""Uniform weight average of snapshots of one joint-binding run (same architecture and plan).

Snapshot-to-snapshot oscillation is large on the open and full-scale boards. Averaging the
adapted layers and the head of consecutive snapshots of the same run is a standard way to
reduce that variance; it changes no architecture, data or objective. The optimizer state of
the latest snapshot is kept so the result can also serve as a training start. Writes
train.pt, model.onnx, head.npz (and the relation rendering marker) plus a receipt naming
every source snapshot and hash.

usage: python run_module.py research.context_development.requirement_binding_average \
           OUTPUT_DIR SNAPSHOT [SNAPSHOT ...]
"""
import argparse
import json
from pathlib import Path

import torch

from research.context_selection.data import digest, read

from .counterfactual_data import write_new
from .requirement_binding_joint_training import TrainableJointBinding, export


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("snapshots", type=Path, nargs="+")
    parser.add_argument("--threads", type=int, default=2)
    args = parser.parse_args()
    if args.output.exists():
        raise FileExistsError(args.output)
    receipts = [read(s / "receipt.json") for s in args.snapshots]
    plans = {str(s.parent / "plan.json") for s in args.snapshots}
    if len(plans) != 1:
        raise ValueError("Average snapshots of one run only")
    plan = read(Path(next(iter(plans))))
    relation = bool(plan.get("conversation_relation"))
    if any(bool(r.get("conversation_relation")) != relation for r in receipts):
        raise ValueError("Snapshots disagree on relation rendering")
    states = []
    for snapshot, receipt in zip(args.snapshots, receipts, strict=True):
        if digest(snapshot / "train.pt") != receipt["state_sha256"]:
            raise ValueError(f"{snapshot} does not match its receipt")
        states.append(torch.load(snapshot / "train.pt", weights_only=True, map_location="cpu"))
    model = TrainableJointBinding(plan["accounting"]["slot_capacity"], args.threads,
                                  relation=relation)
    with torch.no_grad():
        for part, values in (("native", model.backbone.native), ("head", model.head)):
            for name, value in values.items():
                value.copy_(torch.stack([s[part][name].float() for s in states]).mean(0)
                            .to(value.dtype))
    latest = max(range(len(receipts)), key=lambda i: receipts[i]["seen"])
    pending = args.output.with_name(args.output.name + "-pending")
    pending.mkdir(parents=True)
    torch.save({"native": model.backbone.native, "head": model.head,
                "optimizer": states[latest]["optimizer"]}, pending / "train.pt")
    graph, head = export(model, pending)
    receipt = {k: receipts[latest][k] for k in ("epoch", "updates", "seen", "paired",
                                                "inherited_updates")} | {
        "average_of": [str(s) for s in args.snapshots],
        "source_state_sha256": [r["state_sha256"] for r in receipts],
        "state_sha256": digest(pending / "train.pt"), "graph_sha256": graph,
        "head_sha256": head, "answering_calls": 0}
    if relation:
        receipt["conversation_relation"] = True
    write_new(pending / "receipt.json", receipt)
    pending.rename(args.output)
    print(json.dumps(receipt, indent=1))


if __name__ == "__main__":
    main()

```

## model

`research/context_selection_phase2/model.py`  
SHA-256 `5028c5bfbde98ecc731674d3ea9428d0035f163a70316af700af137570548c50`

Lines 125 through 133

```python
    def closure(self, indices):
        seen = set(indices)
        queue = list(seen)
        while queue:
            parent = self.ids.get(self.history[queue.pop()].reply_to)
            if parent is not None and parent not in seen:
                seen.add(parent)
                queue.append(parent)
        return frozenset(seen)
```

## requirement_binding_evaluation

`research/context_development/requirement_binding_evaluation.py`  
SHA-256 `664c4bfa4574ed9404fb239f50946c934ea8c067959521af5d1424c19f14a4c5`

Lines 49 through 59

```python
def native_budget(frame, capacity):
    if capacity is None:
        return frame.price, CAP
    from research.context_repair.runtime import source_map

    meter = capacity.meter(frame.question, source_map(frame))

    def count(group):
        return meter.count(frame.history[i].id for i in group)

    return count, capacity.limit
```

Lines 62 through 69

```python
def context_outcome(frame, selected, capacity):
    unsupported = [mid for mid in selected if mid not in frame.ids]
    if unsupported:
        raise ValueError("The model selected a message outside the routed originals")
    closure = frame.closure(frame.ids[mid] for mid in selected)
    measure, limit = native_budget(frame, capacity)
    cost = measure(closure)
    return ([frame.history[i].id for i in sorted(closure)], cost, limit)
```

Lines 72 through 90

```python
def score_delivery(counts, predicted, failure, expected, support, misleading, stock):
    delivered = set(predicted) if not failure else set()
    exact = not failure and delivered in expected
    complete = not failure and any(ref <= delivered for ref in expected)
    stock_complete = any(ref <= stock for ref in expected)
    missed = min(expected, key=lambda ref: (len(ref - delivered), len(delivered - ref)))
    counts.update({
        "requests": 1, "exact": exact, "complete": complete,
        "capacity_failure": failure, "missing_originals": len(missed - delivered),
        "missing_support": len((missed & support) - delivered),
        "missing_facts_or_untyped_originals": len((missed - delivered) - support),
        "surplus_originals": len(delivered - missed),
        "verified_misleading": len(misleading & delivered),
        "false_empty": not predicted and set() not in expected,
        "correct_empty": exact and not delivered,
        "compression_complete": stock_complete,
        "gains": complete and not stock_complete,
        "losses": not complete and stock_complete,
    })
```
