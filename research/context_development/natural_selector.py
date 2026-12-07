"""Content-only witness-first selector shared by natural-conversation evaluations."""

import numpy as np

from research.context_development.compact import Edits, Model, Scope
from research.context_development.data import OUT
from research.context_interaction.model import sigmoid

WITNESS_MODEL = OUT / "general-natural-witness.npz"
STOCK_MODEL = OUT / "general-natural-stock.npz"
STOCK_THRESHOLD = 0.50
ADD_THRESHOLD = 0.50
PROTECT_THRESHOLD = 0.50
MAX_ADD = 4
_CACHE = {}


def _load(path):
    stamp = (str(path), path.stat().st_mtime_ns)
    model = _CACHE.get(stamp)
    if model is None:
        model = Model.load(path)
        _CACHE[stamp] = model
    return model


def select_case(frame, bank, stock_ids, count, limit):
    """Return selected indices for one question."""
    edits = Edits(frame, bank, measure=count, limit=limit)
    scope = Scope(edits, focused=True)
    stock = frozenset(frame.ids[i] for i in stock_ids if i in frame.ids)
    witness_model = _load(WITNESS_MODEL)
    stock_model = _load(STOCK_MODEL)
    stock_score = float(
        sigmoid(stock_model.network.forward(np.asarray([scope.role_view(frozenset(), stock)]))[0])[
            0, 0
        ]
    )
    if stock_score > STOCK_THRESHOLD:
        return stock
    options = []
    for unit in edits.units:
        option = frozenset(unit - stock)
        if option:
            options.append(option)
    if not options:
        return stock
    features = np.asarray([scope.role_view(stock, option) for option in options])
    scores = sigmoid(witness_model.network.forward(features)[0])[:, 0]
    order = np.argsort(-scores, kind="stable")
    stock_scores = {}
    for i in stock:
        feature = scope.role_view(stock, frozenset([i]))
        stock_scores[i] = float(
            sigmoid(witness_model.network.forward(np.asarray([feature]))[0])[0, 0]
        )
    protected = {i for i in stock if stock_scores.get(i, 0.0) > PROTECT_THRESHOLD}
    selected = set(stock)
    added = 0
    for k in order:
        if float(scores[k]) < ADD_THRESHOLD or added >= MAX_ADD:
            break
        option = options[k]
        delta = option - selected
        if not delta:
            continue
        trial = selected | delta
        if count(frozenset(trial)) > limit:
            removable = sorted(
                (i for i in selected if i not in protected and i not in delta),
                key=lambda i: (stock_scores.get(i, 0.0), i),
            )
            for i in removable:
                if count(frozenset(trial)) <= limit:
                    break
                trial.discard(i)
        if count(frozenset(trial)) > limit:
            continue
        selected = trial
        added += 1
    return frozenset(selected)
