"""Learn directed dependencies between tokens in different original messages."""

import numpy as np

from .necessity_student import NecessityStudent
from .necessity_tokens import TokenNecessityStudent

HEADS = 4
HIDDEN = 48
HEAD_WIDTH = HIDDEN // HEADS
KEY_WIDTH = HEAD_WIDTH // 2
TOKEN_SCALE = np.float32(np.sqrt(HEAD_WIDTH))
PAIR_SCALE = np.float32(np.sqrt(KEY_WIDTH))
PROPOSAL_BATCH = 2048


def relations(message_tokens):
    """Each latent head compares one actual token from each original."""
    keys, queries = np.split(message_tokens.transpose(1, 0, 2), 2, axis=-1)
    links = np.tanh((queries @ keys.swapaxes(-1, -2)) / PAIR_SCALE)
    diagonal = np.arange(message_tokens.shape[0])
    links[:, diagonal, diagonal] = 0
    return links


def relations_backward(message_tokens, links, upstream):
    keys, queries = np.split(message_tokens.transpose(1, 0, 2), 2, axis=-1)
    d = upstream * (1 - links**2) / PAIR_SCALE
    diagonal = np.arange(message_tokens.shape[0])
    d[:, diagonal, diagonal] = 0
    return np.concatenate((d.swapaxes(-1, -2) @ queries, d @ keys), axis=-1).transpose(1, 0, 2)


def dependency_features(mask, message_tokens, links):
    """Count an interaction only when both originals are in the proposal."""
    count = mask.sum(axis=1, keepdims=True)
    pair_count = np.maximum(1, count * (count - 1))
    supports = [(mask @ gate.T) * mask for gate in links]
    weighted = [active @ message_tokens[:, head] for head, active in enumerate(supports)]
    return np.concatenate(weighted, axis=1) / pair_count, (supports, pair_count)


def dependency_backward(mask, message_tokens, links, state, upstream):
    supports, pair_count = state
    message_gradient = np.zeros_like(message_tokens)
    link_gradient = np.empty_like(links)
    parts = np.split(upstream / pair_count, HEADS, axis=1)
    for head, (part, support) in enumerate(zip(parts, supports, strict=True)):
        message_gradient[:, head] = support.T @ part
        link_gradient[head] = (mask * (part @ message_tokens[:, head].T)).T @ mask
    return message_gradient + relations_backward(message_tokens, links, link_gradient)


class DependencyNecessityStudent(NecessityStudent):
    """Reuse shared encoder states and the existing parameter budget for set selection."""

    def _representatives(self, inputs, messages, training):
        tokens, owners = inputs
        projected = np.tanh(tokens @ self.weights["message"] + self.weights["message_bias"])
        latent = projected.reshape(-1, HEADS, HEAD_WIDTH)
        is_prompt = owners == 0
        prompt = latent[is_prompt].mean(axis=0)
        scores = np.einsum("thd,hd->th", latent, prompt) / TOKEN_SCALE
        scores[is_prompt] = 0
        peaks = np.full((messages + 1, HEADS), -np.inf, dtype="f")
        np.maximum.at(peaks, owners, scores)
        sentinel = len(owners)
        choices = np.full(peaks.shape, sentinel, dtype=np.intp)
        winning_positions = np.where(
            scores == peaks[owners], np.arange(sentinel)[:, None], sentinel
        )
        np.minimum.at(choices, owners, winning_positions)
        if np.any(choices == sentinel):
            raise ValueError("A routed original produced no encoder tokens")
        retained = latent[choices[1:], np.arange(HEADS)]
        if not training:
            return prompt.ravel(), retained

        # The forward pass retains actual token states. The gradient of token
        # choice uses a softmax relaxation over the tokens of each original.
        mass = np.exp(scores - peaks[owners])
        totals = np.zeros_like(peaks)
        np.add.at(totals, owners, mass)
        probabilities = mass / totals[owners]
        average = np.zeros((messages + 1, HEADS, HEAD_WIDTH), dtype="f")
        np.add.at(average, owners, probabilities[:, :, None] * latent)
        state = tokens, owners, latent, is_prompt, prompt, choices[1:], probabilities, average
        return prompt.ravel(), retained, state

    def _features(self, prompt, message_tokens, links, mask):
        messages = message_tokens.reshape(mask.shape[1], HIDDEN)
        count = mask.sum(axis=1, keepdims=True)
        chosen_size = np.maximum(1, count)
        rejected_size = np.maximum(1, mask.shape[1] - count)
        chosen = mask @ messages
        dependencies, state = dependency_features(mask, message_tokens, links)
        features = np.concatenate(
            (
                np.broadcast_to(prompt, chosen.shape),
                chosen / chosen_size,
                dependencies,
                (messages.sum(axis=0) - chosen) / rejected_size,
                np.log1p(count),
            ),
            axis=1,
        )
        return features, (chosen_size, rejected_size, state)

    def scores(self, inputs, mask):
        prompt, retained = self._representatives(inputs, mask.shape[1], training=False)
        links = relations(retained)
        return np.concatenate(
            [
                self._score_features(self._features(prompt, retained, links, chunk)[0])[0]
                for chunk in np.array_split(
                    mask, max(1, (len(mask) + PROPOSAL_BATCH - 1) // PROPOSAL_BATCH)
                )
            ]
        )

    def forward(self, inputs, mask):
        prompt, retained, tokens = self._representatives(inputs, mask.shape[1], training=True)
        links = relations(retained)
        features, feature_state = self._features(prompt, retained, links, mask)
        scores, active = self._score_features(features)
        return scores, (retained, tokens, links, features, active, feature_state)

    def backward(self, mask, state, upstream):
        return self._dependency_gradient(mask, state, upstream)

    def _dependency_gradient(self, mask, state, upstream, span_gradient=None):
        retained, token_state, links, features, active, feature_state = state
        chosen_size, rejected_size, interaction = feature_state
        update, gradients = self._feature_gradient(features, active, upstream)
        query, chosen, pair, rejected = np.split(update[:, : 4 * HIDDEN], 4, axis=1)
        direct = mask.T @ (chosen / chosen_size) + (1 - mask).T @ (rejected / rejected_size)
        d_retained = direct.reshape(retained.shape)
        d_retained += dependency_backward(mask, retained, links, interaction, pair)

        tokens, owners, latent, is_prompt, prompt, choices, probabilities, average = token_state
        d_latent = np.zeros_like(latent)
        d_latent[choices, np.arange(HEADS)] = d_retained
        d_rows = np.concatenate((np.zeros((1, HEADS, HEAD_WIDTH), dtype="f"), d_retained))[owners]
        d_choice = probabilities * np.einsum("thd,thd->th", latent - average[owners], d_rows)
        if span_gradient is not None:
            d_choice += span_gradient
        d_latent += d_choice[:, :, None] * prompt / TOKEN_SCALE
        d_prompt = query.sum(axis=0).reshape(HEADS, HEAD_WIDTH)
        d_prompt += np.einsum("th,thd->hd", d_choice, latent) / TOKEN_SCALE
        d_latent[is_prompt] += d_prompt / is_prompt.sum()
        d_latent *= 1 - latent**2
        d_projected = d_latent.reshape(-1, HIDDEN)
        return gradients | {
            "message": tokens.T @ d_projected,
            "message_bias": d_projected.sum(axis=0),
        }


def witness_span_loss(owners, probabilities, spans):
    """At least one head should locate each reviewed span in its original."""
    derivative = np.zeros_like(probabilities)
    if not spans:
        return 0.0, derivative
    loss = 0.0
    for indices in spans:
        owner = owners[indices[0]]
        if owner == 0 or np.any(owners[indices] != owner):
            raise ValueError("A witness span must belong to one historical original")
        mass = probabilities[indices].sum(axis=0)
        head = int(np.argmax(mass))
        located = mass[head]
        loss -= float(np.log(located))
        _witness_upstream(owners == owner, probabilities, indices, head, located, derivative)
    return loss / len(spans), derivative / len(spans)


def _witness_upstream(siblings, probabilities, indices, head, mass, derivative):
    derivative[siblings, head] += probabilities[siblings, head]
    derivative[indices, head] -= probabilities[indices, head] / mass


def joint_witness_loss(owners, probabilities, spans):
    """Give one head an evidence token in each required original so it can compare them."""
    derivative = np.zeros_like(probabilities)
    by_original = {}
    for span in spans:
        owner = owners[span[0]]
        if owner == 0 or np.any(owners[span] != owner):
            raise ValueError("A witness span must belong to one historical original")
        by_original.setdefault(owner, set()).update(span)
    if len(by_original) < 2:
        return 0.0, derivative

    locations = {owner: sorted(indices) for owner, indices in by_original.items()}
    masses = {owner: probabilities[indices].sum(axis=0) for owner, indices in locations.items()}
    log_mass = np.log(np.stack(list(masses.values()))).mean(axis=0)
    head = int(np.argmax(log_mass))
    for owner, indices in locations.items():
        _witness_upstream(
            owners == owner, probabilities, indices, head, masses[owner][head], derivative
        )
    return -float(log_mass[head]), derivative / len(locations)


class WitnessTrainingStudent(DependencyNecessityStudent):
    """Train span location without requiring spans at inference."""

    def scores(self, inputs, mask):
        shared, _ = inputs
        return super().scores(shared, mask)

    def fitting_gradient(self, inputs, mask, grade, *, use_witnesses, use_joint=False):
        shared, spans = inputs
        scores, state = self.forward(shared, mask)
        loss, upstream = self._winning_upstream(scores, mask, grade)
        span_gradient = None
        if use_witnesses and spans:
            _, token_state, *_ = state
            owners, probabilities = token_state[1], token_state[6]
            span_loss, span_gradient = witness_span_loss(owners, probabilities, spans)
            loss += span_loss
            if use_joint:
                joint_loss, joint_gradient = joint_witness_loss(owners, probabilities, spans)
                loss += joint_loss
                span_gradient += joint_gradient
        return loss, self._dependency_gradient(mask, state, upstream, span_gradient)


def token_moments(projected, owners, salience, messages):
    roles = projected.reshape(-1, HEADS, 2, KEY_WIDTH)
    products = roles[..., :, None] * roles[..., None, :]
    moments = np.zeros((messages + 1, HEADS, 2, KEY_WIDTH, KEY_WIDTH), dtype=projected.dtype)
    np.add.at(moments, owners, products * salience[:, None, None, None, None])
    return moments[1:], roles


def moment_dependencies(mask, moments):
    count = mask.sum(axis=1, keepdims=True)
    pairs = np.maximum(1, count * (count - 1)) * KEY_WIDTH
    message_keys = moments[:, :, 0].reshape(len(moments), HEADS * KEY_WIDTH**2)
    message_queries = moments[:, :, 1].reshape(len(moments), HEADS * KEY_WIDTH**2)
    keys, queries = mask @ message_keys, mask @ message_queries
    interactions = keys * queries - mask @ (message_keys * message_queries)
    support = interactions.reshape(len(mask), HEADS, KEY_WIDTH**2).sum(axis=2) / pairs
    return support, (message_keys, message_queries, keys, queries, pairs)


def moment_backward(mask, state, upstream):
    message_keys, message_queries, keys, queries, pairs = state
    derivative = np.broadcast_to(
        (upstream / pairs)[:, :, None], (len(mask), HEADS, KEY_WIDTH**2)
    ).reshape(len(mask), HEADS * KEY_WIDTH**2)
    diagonal = mask.T @ derivative
    d_keys = mask.T @ (derivative * queries) - diagonal * message_queries
    d_queries = mask.T @ (derivative * keys) - diagonal * message_keys
    return np.stack((d_keys, d_queries), axis=2).reshape(-1, HEADS, 2, KEY_WIDTH, KEY_WIDTH)


class AllTokenDependencyStudent(TokenNecessityStudent):
    """Preserve all-token interactions through the squared query–key kernel."""

    def forward(self, inputs, mask):
        h, tokens = self._token_pool(inputs, mask.shape[1] + 1)
        _, owners, projected, _, _, salience, _, _ = tokens
        features, sizes = self._set_features(h, mask)
        moments, roles = token_moments(projected, owners, salience, mask.shape[1])
        support, dependency = moment_dependencies(mask, moments)
        # Per-original averages still provide unary information. The pair
        # feature also sees squared affinities between original token states.
        chosen = features[:, HIDDEN : 2 * HIDDEN].reshape(-1, HEADS, HEAD_WIDTH)
        residual = (support[:, :, None] * chosen).reshape(-1, HIDDEN)
        features[:, 2 * HIDDEN : 3 * HIDDEN] += residual
        scores, active = self._score_features(features)
        return scores, (h, tokens, features, sizes, active, dependency, support, roles)

    def backward(self, mask, state, upstream):
        h, tokens, features, sizes, active, dependency, support, roles = state
        update, gradients = self._feature_gradient(features, active, upstream)
        pair = update[:, 2 * HIDDEN : 3 * HIDDEN].reshape(-1, HEADS, HEAD_WIDTH)
        chosen = features[:, HIDDEN : 2 * HIDDEN].reshape(-1, HEADS, HEAD_WIDTH)
        d_support = np.einsum("phd,phd->ph", pair, chosen)
        update[:, HIDDEN : 2 * HIDDEN] += (pair * support[:, :, None]).reshape(-1, HIDDEN)
        context_gradient = self._set_gradient(mask, h, *sizes, update)
        d_moments = moment_backward(mask, dependency, d_support)
        owners, salience = tokens[1], tokens[5]
        d_all = np.concatenate(
            (np.zeros_like(d_moments, shape=(1, *d_moments.shape[1:])), d_moments)
        )
        d = d_all[owners]
        d_salience = np.einsum("thrai,thra,thri->t", d, roles, roles)
        direct = np.einsum("thrai,thri->thra", d + d.swapaxes(-1, -2), roles)
        direct = direct.reshape(-1, HIDDEN) * salience[:, None]
        return self._pool_gradient(tokens, context_gradient, gradients, direct, d_salience)[1]
