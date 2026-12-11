"""A controlled token-level variant of the existing necessity set scorer."""

import numpy as np

from .necessity_student import NecessityStudent


def collect_tokens(encoder, question, history):
    batches = list(encoder.token_batches(question, history))
    vectors, owners = zip(*batches, strict=True)
    return np.concatenate(vectors), np.concatenate(owners)


def mean_by_owner(vectors, owners, count):
    sums = np.zeros((count, vectors.shape[1]), dtype="f")
    np.add.at(sums, owners, vectors)
    return sums / np.maximum(1, np.bincount(owners, minlength=count)[:, None])


def apply_calibration(vectors, owners, calibration):
    center, scale = calibration
    tokens = np.clip((vectors - center) / np.maximum(scale, 1e-5), -5, 5).astype("f")
    return tokens, owners


def collapse_tokens(tokens, owners, count):
    """The matched control gets one vector per original before learning begins."""
    return mean_by_owner(tokens, owners, count).astype("f"), np.arange(count)


class TokenNecessityStudent(NecessityStudent):
    """Learn which token states matter for comparing intact-message sets."""

    def forward(self, inputs, mask):
        context, state = self._token_pool(inputs, mask.shape[1] + 1)
        logits, score_state = self.score_hidden(context, mask)
        return logits, (score_state, *state)

    def _token_pool(self, inputs, height):
        tokens, owners = inputs
        projected = np.tanh(tokens @ self.weights["message"] + self.weights["message_bias"])
        prompt = owners == 0
        question = projected[prompt].mean(axis=0)
        scale = np.float32(np.sqrt(projected.shape[1]))
        affinities = projected @ question / scale
        affinities[prompt] = 0
        peaks = np.full(height, -np.inf, dtype="f")
        np.maximum.at(peaks, owners, affinities)
        mass = np.exp(affinities - peaks[owners])
        totals = np.zeros(height, dtype="f")
        np.add.at(totals, owners, mass)
        weights = mass / totals[owners]
        context = np.zeros((height, projected.shape[1]), dtype="f")
        np.add.at(context, owners, weights[:, None] * projected)
        return context, (tokens, owners, projected, context, question, weights, prompt, scale)

    def backward(self, mask, state, d):
        _, gradients = self.token_gradient(mask, state, d)
        return gradients

    def token_gradient(self, mask, state, d):
        score_state, *tokens = state
        context_gradient, gradients = self.hidden_gradient(mask, score_state, d)
        return self._pool_gradient(tokens, context_gradient, gradients)

    def _pool_gradient(self, state, context_gradient, gradients, direct=None, salience=None):
        tokens, owners, projected, context, question, weights, prompt, scale = state
        token_gradient = weights[:, None] * context_gradient[owners]
        preference_gradient = np.einsum("ij,ij->i", projected - context[owners], token_gradient)
        if salience is not None:
            expected = np.zeros(len(context), dtype="f")
            np.add.at(expected, owners, salience * weights)
            preference_gradient += (salience - expected[owners]) * weights
        preference_gradient[prompt] = 0
        token_gradient += preference_gradient[:, None] * question / scale
        token_gradient[prompt] += (preference_gradient @ projected) / (scale * prompt.sum())
        if direct is not None:
            token_gradient += direct
        token_gradient *= 1 - projected**2
        gradients |= {
            "message": tokens.T @ token_gradient,
            "message_bias": token_gradient.sum(axis=0),
        }
        return token_gradient @ self.weights["message"].T, gradients
