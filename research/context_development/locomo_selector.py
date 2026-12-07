"""Content-only witness-first selector for natural LoCoMo conversations.

The selector was trained on three development conversations and is frozen
before the seven independent conversations are opened. It uses no dataset id
or provenance metadata: the stock decision, candidate ranking, and protection
all come from the question, message text, speaker, session, and context state.
"""

import os

import numpy as np

from research.context_development.compact import Edits, Model, Scope
from research.context_development.data import OUT
from research.context_interaction.model import sigmoid

WITNESS_MODEL = OUT / "locomo-witness-verifier.npz"
STOCK_MODEL = OUT / "locomo-stock-verifier.npz"
STOCK_THRESHOLD = float(os.environ.get("LOCOMO_STOCK", "0.50"))
ADD_THRESHOLD = float(os.environ.get("LOCOMO_ADD", "0.50"))
PROTECT_THRESHOLD = float(os.environ.get("LOCOMO_PROTECT", "0.50"))
MAX_ADD = int(os.environ.get("LOCOMO_MAX_ADD", "4"))
_CACHE = {}


def _load(path):
    stamp = (str(path), path.stat().st_mtime_ns)
    model = _CACHE.get(stamp)
    if model is None:
        model = Model.load(path)
        _CACHE[stamp] = model
    return model


def _scores(model, features):
    return sigmoid(model.network.forward(features)[0])[:, 0]


def select_case(frame, bank, stock_ids, count, limit):
    """Return (selected indices, moves, assessments) for one question."""
    edits = Edits(frame, bank, measure=count, limit=limit)
    scope = Scope(edits, focused=True)
    stock = frozenset(frame.ids[i] for i in stock_ids if i in frame.ids)
    witness_model = _load(WITNESS_MODEL)
    stock_model = _load(STOCK_MODEL)
    stock_score = float(_scores(stock_model, np.asarray([scope.role_view(frozenset(), stock)]))[0])
    if stock_score > STOCK_THRESHOLD:
        return stock, [], 0
    options = []
    for unit in edits.units:
        option = frozenset(unit - stock)
        if option:
            options.append(option)
    if not options:
        return stock, [], 0
    features = np.asarray([scope.role_view(stock, option) for option in options])
    scores = _scores(witness_model, features)
    order = np.argsort(-scores, kind="stable")
    stock_scores = {}
    for i in stock:
        feature = scope.role_view(stock, frozenset([i]))
        stock_scores[i] = float(_scores(witness_model, np.asarray([feature]))[0])
    protected = {i for i in stock if stock_scores.get(i, 0.0) > PROTECT_THRESHOLD}
    selected = set(stock)
    moves = []
    for k in order:
        if float(scores[k]) < ADD_THRESHOLD or len(moves) >= MAX_ADD:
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
        moves.append(
            {
                "source": frame.history[min(delta)].id,
                "added": [frame.history[i].id for i in sorted(delta)],
                "removed": [frame.history[i].id for i in sorted(selected - trial)],
            }
        )
        selected = trial
    return frozenset(selected), moves, 0
