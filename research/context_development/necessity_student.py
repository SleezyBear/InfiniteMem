"""Non-generative scoring of whole original-message selections."""

import json
from pathlib import Path

import numpy as np
import onnxruntime as ort
from tokenizers import Tokenizer

from llm_memory_lab.semantic import MODEL_DIR as MINILM_DIR

FOUNDATION = Path(".model-cache/mxbai-edge-colbert-17m")
WINDOW = 512


class ContextEncoder:
    """Contextualize neighboring originals with the prompt, once per request."""

    def __init__(self, artifact=None):
        self.tokenizer = Tokenizer.from_file(str(FOUNDATION / "tokenizer.json"))
        options = ort.SessionOptions()
        options.intra_op_num_threads = 1
        options.inter_op_num_threads = 1
        self.model = ort.InferenceSession(
            str(FOUNDATION / "model_int8.onnx" if artifact is None else artifact),
            sess_options=options,
            providers=["CPUExecutionProvider"],
        )
        self.start = self.tokenizer.token_to_id("[CLS]")
        self.end = self.tokenizer.token_to_id("[SEP]")
        self.window = WINDOW
        self.width = 48
        self.use_types = False

    def tokens(self, text):
        return self.tokenizer.encode(text, add_special_tokens=False).ids

    def windows(self, question, messages, *, prompt=None, mark_request_links=False):
        if prompt is None:
            prompt = self.tokens(f"[Q] {question.timestamp}\n{question.text}")
        messages = tuple(messages)
        positions = {message.id: i + 1 for i, message in enumerate(messages)}
        conversations = {}
        evidence, owners = [], []
        for i, message in enumerate(messages, 1):
            session = conversations.setdefault(message.conversation_id, len(conversations) + 1)
            record = json.dumps(
                [
                    i,
                    session,
                    message.timestamp,
                    message.role,
                    message.model,
                    positions.get(message.reply_to),
                ],
                ensure_ascii=False,
                separators=(",", ":"),
            )
            links = ""
            if mark_request_links:
                if message.conversation_id == question.conversation_id:
                    links += " [current conversation]"
                if message.id == question.reply_to:
                    links += " [current reply target]"
            tokens = self.tokens(f"\n[D] {record}{links}\n{message.text}")
            evidence.extend(tokens)
            owners.extend([i] * len(tokens))
        boundary = self.window // 2
        if len(prompt) > boundary:
            for start in range(0, len(prompt), self.window - 2):
                piece = prompt[start : start + self.window - 2]
                yield [self.start, *piece, self.end], [-1, *([0] * len(piece)), -1]
        prefix = prompt[:boundary]
        room = self.window - len(prefix) - 3
        for start in range(0, max(len(evidence), 1), room):
            piece = evidence[start : start + room]
            yield (
                [self.start, *prefix, self.end, *piece, self.end],
                [-1, *([0] * len(prefix)), -1, *owners[start : start + room], -1],
            )

    def encode(self, question, messages):
        messages = tuple(messages)
        accum = np.zeros((len(messages) + 1, self.width), dtype="f")
        counts = np.zeros(len(accum), dtype="i")
        for vectors, indices in self.token_batches(question, messages):
            np.add.at(accum, indices, vectors)
            np.add.at(counts, indices, 1)
        return (accum / np.maximum(1, counts[:, None])).astype("f")

    def token_batches(self, question, messages):
        for tokens, source in self.windows(question, messages):
            ids = np.asarray([tokens], dtype="int64")
            payload = {"input_ids": ids, "attention_mask": np.ones_like(ids)}
            if self.use_types:
                payload["token_type_ids"] = np.zeros_like(ids)
            (vectors,) = self.model.run(None, payload)
            indices = np.asarray(source, dtype=int)
            kept = indices >= 0
            yield vectors[0, kept], indices[kept]


class MiniLMContextEncoder(ContextEncoder):
    """Use token states from the already loaded retrieval encoder."""

    def __init__(self, native):
        # A separate tokenizer avoids changing the retrieval encoder's settings.
        self.tokenizer = Tokenizer.from_file(str(MINILM_DIR / "tokenizer.json"))
        self.model = native.session
        self.start = self.tokenizer.token_to_id("[CLS]")
        self.end = self.tokenizer.token_to_id("[SEP]")
        self.window = 256
        self.width = native.dimensions
        self.use_types = True


def membership(options, count):
    mask = np.zeros((len(options), count), dtype="f")
    for row, choice in zip(mask, options, strict=True):
        row[sorted(choice)] = 1
    return mask


class NecessityStudent:
    """Learn message interactions and an exact-versus-incomplete set preference."""

    def __init__(self, weights, normalization=None):
        self.weights = weights
        self.normalization = normalization

    @classmethod
    def create(cls, seed, width=48):
        rng = np.random.default_rng(seed)
        return cls(
            {
                "message": rng.normal(0, 0.20 * np.sqrt(48 / width), (width, 48)).astype("f"),
                "message_bias": np.zeros(48, dtype="f"),
                "set": rng.normal(0, 0.07, (193, 32)).astype("f"),
                "set_bias": np.zeros(32, dtype="f"),
                "output": rng.normal(0, 0.10, 32).astype("f"),
                "output_bias": np.zeros(1, dtype="f"),
            }
        )

    def forward(self, inputs, mask):
        if self.normalization is not None:
            inputs = self.standardize(inputs)
        w = self.weights
        h = np.tanh(inputs @ w["message"] + w["message_bias"])
        logits, state = self.score_hidden(h, mask)
        return logits, (inputs, *state)

    def score_hidden(self, h, mask):
        features, sizes = self._set_features(h, mask)
        logits, active = self._score_features(features)
        return logits, (h, features, active, *sizes)

    def _set_features(self, h, mask):
        question, rows = h[0], h[1:]
        complement = 1 - mask
        count = mask.sum(axis=1, keepdims=True)
        size, other_size = (
            np.maximum(1, count),
            np.maximum(1, complement.sum(axis=1, keepdims=True)),
        )
        total = mask @ rows
        pair_count = np.maximum(1, count * (count - 1) * 0.5)
        interactions = 0.5 * (total**2 - mask @ (rows**2)) / pair_count
        features = np.concatenate(
            (
                np.broadcast_to(question, total.shape),
                total / size,
                interactions,
                (complement @ rows) / other_size,
                np.log1p(count),
            ),
            axis=1,
        )
        return features, (total, size, other_size, pair_count)

    def _score_features(self, features):
        w = self.weights
        active = np.tanh(features @ w["set"] + w["set_bias"])
        return active @ w["output"] + w["output_bias"], active

    def _feature_gradient(self, features, active, d):
        w = self.weights
        d_set = (d[:, None] * w["output"]) * (1 - active**2)
        return d_set @ w["set"].T, {
            "set": features.T @ d_set,
            "set_bias": d_set.sum(axis=0),
            "output": active.T @ d,
            "output_bias": np.asarray([d.sum()], dtype="f"),
        }

    def calibrate(self, inputs):
        questions = np.stack([rows[0] for rows in inputs])
        local = np.concatenate([rows[1:] - rows[1:].mean(axis=0) for rows in inputs])
        self.normalization = (questions.mean(axis=0), questions.std(axis=0), local.std(axis=0))

    def standardize(self, inputs):
        center, question_scale, message_scale = self.normalization
        question = (inputs[0] - center) / np.maximum(question_scale, 1e-5)
        messages = inputs[1:]
        if len(messages) <= 1:
            relative = np.zeros_like(messages)
        else:
            relative = (messages - messages.mean(axis=0)) / np.maximum(message_scale, 1e-5)
        # Maintain information about an isolated message as well as differences
        # between messages that have been encoded in the same window.
        absolute = (messages - center) / np.maximum(question_scale, 1e-5)
        return np.clip(np.vstack((question, 0.5 * (relative + absolute))), -5, 5)

    def scores(self, inputs, mask):
        return self.forward(inputs, mask)[0]

    def gradient(self, inputs, mask, grade):
        scores, state = self.forward(inputs, mask)
        # A correct equivalent selection is a positive. A complete selection
        # with extras still outranks proposals known to omit necessary evidence.
        probability, log_sum = distribution(scores)
        d = probability * 2
        loss = 2 * log_sum
        for positive in (grade == 2, grade >= 1):
            values, good_sum = distribution(scores[positive])
            d[positive] -= values
            loss -= good_sum
        return float(loss), self.backward(mask, state, d)

    def ordered_gradient(self, inputs, mask, grade):
        """Train the decision between the strongest verified alternatives in each tier."""
        scores, state = self.forward(inputs, mask)
        d = np.zeros_like(scores)
        loss = 0.0

        def strongest(level):
            options = np.flatnonzero(grade == level)
            return options[np.argmax(scores[options])] if len(options) else None

        exact, extra, missing = (strongest(level) for level in (2, 1, 0))
        if exact is None:
            raise ValueError("A reviewed exact selection is required for ordered training")
        comparisons = []
        if extra is not None:
            comparisons.append((exact, extra, 1.0))
        if missing is not None:
            comparisons.append((extra if extra is not None else exact, missing, 2.0))
        for better, worse, priority in comparisons:
            gap = float(scores[worse] - scores[better])
            potential = np.logaddexp(0.0, gap)
            slope = priority * np.exp(gap - potential)
            loss += priority * potential
            d[better] -= slope
            d[worse] += slope
        return float(loss), self.backward(mask, state, d)

    def winning_set_gradient(self, inputs, mask, grade, *, matched_counts=False):
        """Penalize verified winner mistakes, with an additional charge for omissions."""
        scores, state = self.forward(inputs, mask)
        loss, d = self._winning_upstream(scores, mask, grade, matched_counts)
        return loss, self.backward(mask, state, d)

    def _winning_upstream(self, scores, mask, grade, matched_counts=False):
        d = np.zeros_like(scores)
        loss = 0.0

        def highest(eligible):
            choices = np.flatnonzero(eligible)
            return choices[np.argmax(scores[choices])] if len(choices) else None

        exact = highest(grade == 2)
        if exact is None:
            raise ValueError("A verified exact choice is required to supervise the winning set")
        comparisons = (
            (exact, highest((grade == 0) | (grade == 1)), 1.0),
            (highest(grade >= 1), highest(grade == 0), 2.0),
        )
        for keep, reject, factor in comparisons:
            if reject is None:
                continue
            violation = float(1 + scores[reject] - scores[keep])
            if violation > 0:
                loss += factor * violation
                d[keep] -= factor
                d[reject] += factor
        if matched_counts:
            sizes = mask.sum(axis=1)
            match_loss, match_gradient = matched_count_loss(scores, grade, sizes)
            loss += match_loss
            d += match_gradient
        return loss, d

    def backward(self, mask, state, d):
        inputs, *hidden_state = state
        h = hidden_state[0]
        rows, gradients = self.hidden_gradient(mask, hidden_state, d)
        d_rows = rows * (1 - h**2)
        return gradients | {"message": inputs.T @ d_rows, "message_bias": d_rows.sum(axis=0)}

    def hidden_gradient(self, mask, state, d):
        h, features, active, total, size, other_size, pair_count = state
        update, gradients = self._feature_gradient(features, active, d)
        return self._set_gradient(mask, h, total, size, other_size, pair_count, update), gradients

    def _set_gradient(self, mask, h, total, size, other_size, pair_count, update):
        prompt, mean, pairs, complement = np.split(update[:, :192], 4, axis=1)
        row_update = mask.T @ (mean / size + pairs * total / pair_count)
        row_update -= h[1:] * (mask.T @ (pairs / pair_count))
        row_update += (1 - mask).T @ (complement / other_size)
        return np.vstack((prompt.sum(axis=0), row_update))

    def save(self, path):
        with path.open("xb") as destination:
            if self.normalization is None:
                np.savez_compressed(destination, **self.weights)
            else:
                np.savez_compressed(destination, normalization=self.normalization, **self.weights)

    @classmethod
    def load(cls, path):
        with np.load(path, allow_pickle=False) as data:
            signature = data["normalization"] if "normalization" in data.files else None
            return cls(
                {name: data[name] for name in data.files if name != "normalization"}, signature
            )


def distribution(scores):
    peak = scores.max()
    mass = np.exp(scores - peak)
    return mass / mass.sum(), peak + np.log(mass.sum())


def matched_count_loss(scores, grade, sizes):
    """Compare verified exact sets against same-count substitutions during fitting."""
    d = np.zeros_like(scores)
    loss, groups = 0.0, 0
    for size in np.unique(sizes[grade == 2]):
        exact = (sizes == size) & (grade == 2)
        omitted = (sizes == size) & (grade == 0)
        if not np.any(omitted):
            continue
        group = exact | omitted
        all_probability, all_mass = distribution(scores[group])
        exact_probability, exact_mass = distribution(scores[exact])
        loss += float(all_mass - exact_mass)
        d[group] += all_probability
        d[exact] -= exact_probability
        groups += 1
    return (loss / groups, d / groups) if groups else (loss, d)
