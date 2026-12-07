"""Frozen unified PersonaMem selector: semantic + witness + complete."""

import os

import numpy as np

from research.context_development.compact import Edits, Model, Scope
from research.context_development.data import OUT
from research.context_development.semantic_features import SemanticFeatures
from research.context_interaction.model import sigmoid

SEMANTIC = SemanticFeatures(OUT / "diagnostics" / "personamem-semantic.npz")
GATE = os.environ.get("PERSONAMEM_GATE", "0") == "1"


def feature(scope, stock, option):
    return np.concatenate(
        (
            scope.role_view(stock, option),
            SEMANTIC.candidate_features(scope, stock, [option])[0],
        )
    )


def select_case(frame, bank, stock_ids, count, limit):
    witness = Model.load(OUT / "personamem-witness.npz")
    complete = Model.load(OUT / "personamem-complete.npz")
    stock_model = Model.load(OUT / "personamem-stock.npz")
    edits = Edits(frame, bank, measure=count, limit=limit)
    scope = Scope(edits, focused=True)
    stock = frozenset(frame.ids[m] for m in stock_ids if m in frame.ids)
    stock_feature = np.concatenate(
        (
            scope.role_view(frozenset(), stock),
            SEMANTIC.stock_features(frame, stock),
        )
    )
    stock_score = float(sigmoid(stock_model.network.forward(np.asarray([stock_feature]))[0])[0, 0])
    if GATE and stock_score > 0.5:
        return stock
    options = []
    for unit in edits.units:
        option = frozenset(unit - stock)
        if option:
            options.append(option)
    if not options:
        return stock
    features = np.asarray([feature(scope, stock, option) for option in options])
    ws = sigmoid(witness.network.forward(features)[0])[:, 0]
    cs = sigmoid(complete.network.forward(features)[0])[:, 0]
    sem = np.asarray(
        [SEMANTIC.candidate_features(scope, stock, [option])[0, 0] for option in options]
    )
    sem = (sem - sem.min()) / max(1e-8, sem.max() - sem.min())
    priority = 0.6 * ws + 0.3 * cs + 0.1 * sem
    order = np.argsort(-priority, kind="stable")
    stock_scores = {}
    for i in stock:
        f = feature(scope, stock, frozenset([i]))
        stock_scores[i] = float(sigmoid(witness.network.forward(np.asarray([f]))[0])[0, 0])
    protected = {i for i in stock if stock_scores.get(i, 0.0) > 0.5}
    selected = set(stock)
    added = 0
    for k in order:
        if added >= 4:
            break
        if ws[k] < 0.5 and cs[k] < 0.7:
            continue
        delta = options[k] - selected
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
