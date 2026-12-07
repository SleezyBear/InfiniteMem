"""Precomputed-bi-encoder semantic selector with exact capacity checks."""

import os

import numpy as np

from research.context_development.semantic_features import SemanticFeatures

PROTECT_COSINE = 0.50
TOP_K = 4
STOCK_COSINE_GATE = float(os.environ.get("SEMANTIC_STOCK_GATE", "0"))
STOCK_MARGIN = 0.10


def select_case(frame, semantic: SemanticFeatures, stock_ids, count, limit, top_k=TOP_K):
    stock = frozenset(frame.ids[i] for i in stock_ids if i in frame.ids)
    cos = semantic.cosines(frame.question.text, frame.history)
    options = []
    for i in range(len(frame.history)):
        unit = frame.closure((i,))
        option = frozenset(unit - stock)
        if not option:
            continue
        options.append((float(np.max(cos[sorted(option)])), option))
    options.sort(key=lambda item: (-item[0], sorted(item[1])))
    if stock and options and STOCK_COSINE_GATE:
        stock_max = float(np.max(cos[sorted(stock)]))
        if stock_max > STOCK_COSINE_GATE and options[0][0] <= stock_max + STOCK_MARGIN:
            return stock
    selected = set(stock)
    added = 0
    for score, option in options:
        if added >= top_k:
            break
        delta = option - selected
        if not delta:
            continue
        trial = selected | delta
        if count(frozenset(trial)) > limit:
            if os.environ.get("SEMANTIC_REMOVE", "1") != "1":
                continue
            removable = sorted(
                (i for i in selected if i not in delta and float(cos[i]) <= PROTECT_COSINE),
                key=lambda i: (float(cos[i]), i),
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
