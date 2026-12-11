"""Experimental direct necessity selector with a trainable native FFN update."""

from dataclasses import replace
from hashlib import sha256
from math import ceil

import numpy as np
import onnxruntime as ort
from tokenizers import Tokenizer

from .necessity_final_block import normalization_backward, normalize
from .necessity_projection import TerminalProjection
from .necessity_student import FOUNDATION, ContextEncoder

FLOAT = FOUNDATION / "float-4451857.onnx"
FLOAT_SHA256 = "51e4db999ea73409628e4e871294c6110f79b81b55626a53615a9d9364ed28a2"
INT8 = FOUNDATION / "model_int8.onnx"
INT8_SHA256 = "02b670f46d27a8aa97437b0dcfdb068115c5b5e9ef10aea0925c5d96b01bb066"
FFN = "/transformer/layers.6/mlp/Mul_2_output_0"
RESIDUAL = "/transformer/layers.6/Add_1_output_0"
NATIVE_HIDDEN = "/transformer/final_norm/LayerNormalization_output_0"
DOWN = "onnx::MatMul_1378"
GAIN = "transformer.final_norm.weight"


class NecessityInput(ContextEncoder):
    """Use the same original-message and question view in training and export."""

    def initialize_tokens(self, window, request_metadata=False):
        self.tokenizer = Tokenizer.from_file(str(FOUNDATION / "tokenizer.json"))
        self.start = self.tokenizer.token_to_id("[CLS]")
        self.end = self.tokenizer.token_to_id("[SEP]")
        self.window = window
        self.use_types = False
        self.width = 256
        self.request_metadata = request_metadata

    def question_tokens(self, question, history):
        context = ""
        if self.request_metadata:
            conversations = dict.fromkeys(message.conversation_id for message in history)
            sessions = {identity: index for index, identity in enumerate(conversations, 1)}
            session = sessions.get(question.conversation_id)
            reply = next((index for index, message in enumerate(history, 1)
                          if message.id == question.reply_to), None)
            if session is not None:
                context += f" [current conversation {session}]"
            if reply is not None:
                context += f" [reply to message {reply}]"
        return self.tokens(f"[Q]{context} {question.timestamp}\n{question.text}")

    def encoded_inputs(self, question, history):
        # Model vendor and dataset provenance have no selection semantics.
        # Keep the speaker, timestamp, source order and reply relationship.
        history = [replace(message, model=None) for message in history]
        prompt = self.question_tokens(question, history)
        prompt_length = len(prompt)
        full_prompt_windows = (
            ceil(prompt_length / (self.window - 2)) if prompt_length > self.window // 2 else 1
        )
        windows = self.windows(question, history, prompt=prompt,
                               mark_request_links=self.request_metadata == "marked")
        for window_index, (ids, groups) in enumerate(windows):
            ids = np.asarray([ids], dtype="int64")
            inputs = {"input_ids": ids, "attention_mask": np.ones_like(ids)}
            groups = np.asarray(groups, dtype="int32")
            # Keep one copy of the question's encoded tokens. Keep every
            # original token supplied by each routed history window.
            keep = groups >= (0 if window_index < full_prompt_windows else 1)
            yield inputs, groups, keep


class LinguisticBackbone(NecessityInput):
    """Reuse the original seven layers and expose the inputs to the native update."""

    def __init__(self, *, threads=1, window=512, quantized=False, request_metadata=False):
        source, expected = (INT8, INT8_SHA256) if quantized else (FLOAT, FLOAT_SHA256)
        if sha256(source.read_bytes()).hexdigest() != expected:
            raise ValueError("Encoder graph differs from the pinned backbone")
        self.source_sha256 = expected
        self.initialize_tokens(window, request_metadata)
        self.graph = TerminalProjection(source)
        self.gain = self.graph.initializer(GAIN)
        self.down = None if quantized else self.graph.initializer(DOWN)
        if self.gain.shape != (self.width,) or (
            self.down is not None and self.down.shape != (384, self.width)
        ):
            raise ValueError("Unexpected dimensions for the native feedforward layer")
        self.options = ort.SessionOptions()
        self.options.intra_op_num_threads = threads
        self.options.inter_op_num_threads = 1
        self.session = ort.InferenceSession(
            self.graph.render(additional_outputs=[(FFN, 384), (RESIDUAL, self.width)]),
            sess_options=self.options,
            providers=["CPUExecutionProvider"],
        )

    def features(self, question, history):
        ff, residual, owners = [], [], []
        for inputs, groups, keep in self.encoded_inputs(question, history):
            native_ff, native_residual = self.session.run([FFN, RESIDUAL], inputs)
            ff.append(native_ff[0, keep])
            residual.append(native_residual[0, keep])
            owners.append(groups[keep])
        return np.concatenate(ff), np.concatenate(residual), np.concatenate(owners)

    def merged_model(self, weights):
        if self.down is None:
            raise ValueError("Exact float merging requires the publisher float weights")
        delta = weights.get("native_delta")
        if delta is None:
            delta = weights["native_left"] @ weights["native_right"]
        return self.graph.render(
            replacements={DOWN: self.down + delta},
            additional_outputs=[(NATIVE_HIDDEN, self.width)],
        )


class MergedLinguisticBackbone(NecessityInput):
    """Load an exact merged float checkpoint without retaining training tensors."""

    def __init__(self, artifact, *, threads=1, window=512, cpu_memory_arena=True,
                 lookup=None, lookup_name=None, lookup_dtype="<f2", disable_prepacking=False,
                 request_metadata=False):
        self.initialize_tokens(window, request_metadata)
        options = ort.SessionOptions()
        options.intra_op_num_threads = threads
        options.inter_op_num_threads = 1
        options.enable_cpu_mem_arena = cpu_memory_arena
        if disable_prepacking:
            options.add_session_config_entry("session.disable_prepacking", "1")
        self.session = ort.InferenceSession(
            str(artifact), sess_options=options, providers=["CPUExecutionProvider"]
        )
        self.lookup = None
        if lookup is not None:
            self.lookup = np.memmap(lookup, dtype=lookup_dtype, mode="r").reshape(-1, 256)
        self.lookup_name = lookup_name
        self.input_names = {tensor.name for tensor in self.session.get_inputs()}

    def run_hidden(self, inputs):
        if self.lookup is not None:
            tokens = self.lookup[inputs["input_ids"]].astype("f", copy=False)
            inputs = {key: value for key, value in inputs.items() if key in self.input_names}
            inputs[self.lookup_name] = tokens
        return self.session.run([NATIVE_HIDDEN], inputs)[0]

    def hidden_tokens(self, question, history):
        hidden, owners = [], []
        for inputs, groups, keep in self.encoded_inputs(question, history):
            result = self.run_hidden(inputs)
            hidden.append(result[0, keep])
            owners.append(groups[keep])
        return np.concatenate(hidden), np.concatenate(owners)

    def hidden_tokens_into_buffer(self, question, history, *, projection=None):
        """Collect one window at a time, optionally keeping only projected tokens."""
        windows = list(self.encoded_inputs(question, history))
        kept = [int(keep.sum()) for _, _, keep in windows]
        width = self.width if projection is None else projection.shape[1]
        hidden = np.empty((sum(kept), width), dtype="f")
        owners = np.empty(len(hidden), dtype="i")
        offset = 0
        for (inputs, groups, keep), size in zip(windows, kept, strict=True):
            result = self.run_hidden(inputs)
            selection = slice(offset, offset + size)
            values = result[0, keep]
            hidden[selection] = values if projection is None else np.tanh(values @ projection)
            owners[selection] = groups[keep]
            offset += size
        return hidden, owners


def softmax(scores):
    exp = np.exp(scores - scores.max(axis=-1, keepdims=True))
    return exp / exp.sum(axis=-1, keepdims=True)


def sigmoid(logits):
    return 1 / (1 + np.exp(-np.clip(logits, -40, 40)))


class DirectNecessity:
    """Predict membership jointly from prompt-conditioned tokens and other turns."""

    def __init__(self, gain, seed=27961, width=48, native_rank=8):
        self.gain = gain
        self.scale = np.float32(width**-0.5)
        rng = np.random.default_rng(seed)

        def matrix(a, b, stretch=1):
            return (rng.standard_normal((a, b)) * (stretch / a**0.5)).astype("f")

        self.weights = {
            "native_left": matrix(384, native_rank),
            "native_right": np.zeros((native_rank, len(gain)), dtype="f"),
            "tokens": matrix(len(gain), width),
            **{part: matrix(width, width) for part in ("q", "k", "v", "own", "other", "bind")},
            "membership": matrix(width, 1).ravel(),
            "empty": matrix(width, 1).ravel(),
            "bias": np.zeros(2, dtype="f"),
        }

    def forward(self, features):
        ff, native, owners = features
        w = self.weights
        if "native_delta" in w:
            middle = None
            update = ff @ w["native_delta"]
        else:
            middle = ff @ w["native_left"]
            update = middle @ w["native_right"]
        normal, inverse = normalize(native + update)
        return self._select(
            normal * self.gain, owners, native_state=(ff, middle, normal, inverse),
        )

    def enable_terminal_finetuning(self):
        """Continue adapting the same encoder matrix without a rank constraint."""
        left = self.weights.pop("native_left")
        right = self.weights.pop("native_right")
        self.weights = {"native_delta": left @ right, **self.weights}

    def forward_merged(self, hidden, owners):
        logits, _ = self._select(hidden, owners)
        return logits

    def forward_projected(self, tokens, owners):
        logits, _ = self._select_projected(tokens, owners)
        return logits

    def _select(self, hidden, owners, native_state=None):
        tokens = np.tanh(hidden @ self.weights["tokens"])
        return self._select_projected(tokens, owners, hidden=hidden, native_state=native_state)

    def _select_projected(self, tokens, owners, *, hidden=None, native_state=None):
        w = self.weights
        prompt = owners == 0
        query = tokens[prompt].mean(axis=0)
        groups = int(owners.max()) + 1
        scores = tokens @ query * self.scale
        maxima = np.full(groups, -np.inf, dtype="f")
        np.maximum.at(maxima, owners, scores)
        attention = np.exp(scores - maxima[owners])
        mass = np.zeros(groups, dtype="f")
        np.add.at(mass, owners, attention)
        attention /= mass[owners]
        messages = np.zeros((groups, tokens.shape[1]), dtype="f")
        np.add.at(messages, owners, tokens * attention[:, None])
        q, k, v = (messages @ w[part] for part in ("q", "k", "v"))
        inter = softmax(q @ k.T * self.scale)
        shared = inter @ v
        bound = messages * query
        final = np.tanh(
            messages @ w["own"] + shared @ w["other"] + bound @ w["bind"]
        )
        logits = np.empty(groups, dtype="f")
        logits[0] = final[0] @ w["empty"] + w["bias"][0]
        logits[1:] = final[1:] @ w["membership"] + w["bias"][1]
        return logits, (
            hidden, owners, tokens, prompt, query, attention, messages, q, k, v,
            inter, shared, bound, final, native_state,
        )

    def context_gradient(self, state, upstream):
        (
            hidden, owners, tokens, prompt, query, attention, messages, q, k, v,
            inter, shared, bound, final, _,
        ) = state
        w = self.weights
        final_grad = upstream[:, None] * w["membership"]
        final_grad[0] = upstream[0] * w["empty"]
        score_grad = final_grad * (1 - final**2)
        shared_grad = score_grad @ w["other"].T
        bound_grad = score_grad @ w["bind"].T
        inter_grad = shared_grad @ v.T
        relation_grad = inter * (inter_grad - (inter * inter_grad).sum(axis=1, keepdims=True))
        q_grad = relation_grad @ k * self.scale
        k_grad = relation_grad.T @ q * self.scale
        v_grad = inter.T @ shared_grad
        message_grad = (
            score_grad @ w["own"].T + bound_grad * query
            + q_grad @ w["q"].T + k_grad @ w["k"].T + v_grad @ w["v"].T
        )
        pooled_grad = message_grad[owners]
        attention_grad = attention * (pooled_grad * (tokens - messages[owners])).sum(axis=1)
        token_grad = pooled_grad * attention[:, None] + attention_grad[:, None] * query * self.scale
        query_grad = (bound_grad * messages).sum(axis=0) + attention_grad @ tokens * self.scale
        token_grad[prompt] += query_grad / prompt.sum()
        hidden_grad = token_grad * (1 - tokens**2)
        return hidden_grad @ w["tokens"].T, {
            "tokens": hidden.T @ hidden_grad,
            "q": messages.T @ q_grad,
            "k": messages.T @ k_grad,
            "v": messages.T @ v_grad,
            "own": messages.T @ score_grad,
            "other": shared.T @ score_grad,
            "bind": bound.T @ score_grad,
            "membership": final[1:].T @ upstream[1:],
            "empty": final[0] * upstream[0],
            "bias": np.asarray([upstream[0], upstream[1:].sum()], dtype="f"),
        }

    def backward(self, state, upstream):
        hidden_grad, context_gradients = self.context_gradient(state, upstream)
        w = self.weights
        native_state = state[-1]
        ff, middle, normal, inverse = native_state
        native_grad = normalization_backward(normal, inverse, hidden_grad * self.gain)
        if middle is None:
            gradients = {"native_delta": ff.T @ native_grad}
        else:
            gradients = {"native_left": ff.T @ (native_grad @ w["native_right"].T),
                         "native_right": middle.T @ native_grad}
        return gradients | context_gradients


def set_loss(logits, alternatives, misleading, *, focused_groups=(), selection_boundary=False,
             complete_context=False, exact_selection=False):
    """Marginalize over the verified alternative message sets."""
    truth = np.asarray(alternatives, dtype="f")
    if truth.ndim != 2 or truth.shape[1] != logits.size:
        raise ValueError("The exact alternatives and the selector view differ")
    if exact_selection:
        loss, gradient = exact_selection_loss(logits, truth)
        preservation, extra = complete_context_loss(logits[1:], truth[:, 1:])
        gradient[1:] += extra
        return loss + preservation, gradient
    costs = np.empty_like(truth)
    costs[:, 0] = 0.75
    pos = truth[:, 1:]
    neg = (1 - pos) * (1 + misleading.astype("f"))
    margins = np.where(truth == 1, -logits, logits)
    costs[:, 1:] = 0
    for group, membership, weight in (("required", pos, 1.5), ("optional", neg, 1.0)):
        mass = weight * membership / np.maximum(membership.sum(axis=1, keepdims=True), 1)
        if group in focused_groups and logits.size > 1:
            # Move half of this group's weight to its least correct score.
            present = membership > 0
            active = np.flatnonzero(present.any(axis=1))
            mistakes = np.where(present[active], margins[active, 1:], -np.inf)
            mass *= 0.5
            mass[active, np.argmax(mistakes, axis=1)] += weight * 0.5
        costs[:, 1:] += mass
    terms = np.logaddexp(0, margins) * costs
    losses = terms.sum(axis=1)
    grad = costs * (sigmoid(logits)[None, :] - truth)
    if selection_boundary:
        boundary_loss(logits[1:], pos, losses, grad[:, 1:])
    weights = softmax(-losses)
    loss = float(-np.logaddexp.reduce(-losses) + np.log(len(losses)))
    gradient = weights @ grad
    if complete_context:
        preservation, preservation_gradient = complete_context_loss(logits[1:], pos)
        loss += preservation
        gradient[1:] += preservation_gradient
    return loss, gradient


def exact_selection_loss(logits, truth):
    """Learn the probability of any admissible whole selection by the direct scorer."""
    probability = sigmoid(logits)
    if truth[0, 0] == 1:
        # The empty gate and an empty membership set behind an open gate both
        # deliver the empty context. The two alternatives are mutually exclusive.
        log_costs = np.asarray([np.logaddexp(0, -logits[0]), np.logaddexp(0, logits).sum()])
        gradient = np.broadcast_to(probability, (2, len(logits))).copy()
        gradient[0, 0] -= 1
        gradient[0, 1:] = 0
    else:
        truth = np.unique(truth, axis=0)
        log_costs = np.logaddexp(0, np.where(truth == 1, -logits, logits)).sum(axis=1)
        gradient = probability - truth
    scale = 1 / np.sqrt(len(logits))
    loss = -np.logaddexp.reduce(-log_costs)
    return float(loss * scale), (softmax(-log_costs) @ gradient) * scale


def complete_context_loss(scores, membership):
    """Penalize a likely omission from the most probable sufficient reference."""
    required = membership.astype(bool)
    if not required.any():
        return 0.0, np.zeros_like(scores)
    # The product of each option's inclusion probabilities is a lower bound
    # on retaining at least one full alternative. No alternative is required
    # when another complete choice is more likely.
    log_costs = required @ np.logaddexp(0, -scores)
    best = int(np.argmin(log_costs))
    cost = float(log_costs[best])
    probability = np.exp(-cost)
    failure = -np.expm1(-cost)
    weight = 0.5 / np.sqrt(required[best].sum())
    slope = weight * (failure + cost * probability)
    return weight * cost * failure, slope * required[best] * (sigmoid(scores) - 1)


def boundary_loss(scores, membership, losses, gradient):
    """Charge for extra admitted originals and a necessary original ranked below one."""
    probability = sigmoid(scores)
    for i, required in enumerate(membership.astype(bool)):
        optional = ~required
        if not optional.any():
            continue
        reference_count = max(1, int(required.sum()))
        expected_extras = float(probability[optional].sum())
        losses[i] += 0.2 * np.log1p(expected_extras / reference_count)
        gradient[i, optional] += (
            0.2 * probability[optional] * (1 - probability[optional])
            / (reference_count + expected_extras)
        )
        if required.any():
            needed = int(np.argmin(np.where(required, scores, np.inf)))
            extra = int(np.argmax(np.where(optional, scores, -np.inf)))
            gap = 1 + scores[extra] - scores[needed]
            losses[i] += 0.15 * np.logaddexp(0, gap)
            step = 0.15 * sigmoid(gap)
            gradient[i, extra] += step
            gradient[i, needed] -= step


def change_loss(before, after, comparisons):
    """Compare aligned originals under the two labeled counterfactual conditions."""
    left, right, direction = comparisons
    da, db = np.zeros_like(before), np.zeros_like(after)
    if len(direction) == 0:
        return 0.0, da, db
    changes = after[right] - before[left]
    flip = direction != 0
    argument = 1 - direction * changes
    loss = np.where(flip, np.logaddexp(0, argument), 0.125 * changes**2)
    derivative = np.where(flip, -direction * sigmoid(argument), 0.25 * changes) / len(loss)
    np.add.at(da, left, -derivative)
    np.add.at(db, right, derivative)
    return float(loss.mean()), da, db
