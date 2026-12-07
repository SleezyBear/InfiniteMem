"""Run a joint contextual verifier on non-dominated repair candidates."""

import numpy as np

from .contextual import prompt


def non_dominated(values, identities):
    """Return candidates that another candidate does not dominate on every signal."""
    front = []
    for location, i in enumerate(identities):
        candidate = values[location]
        improved = values > candidate
        if not np.any(improved.any(axis=1) & (values >= candidate).all(axis=1)):
            front.append(int(i))
    return front


def nearby(edits, before, offered, reader, scoped=False):
    f = edits.frame
    group = offered if isinstance(offered, frozenset) else frozenset([offered])
    active = [f.history[k] for k in sorted(group)]
    sessions = {m.conversation_id for m in active}
    parents = {edits.parents[k] for k in group}
    scope = f.query_anchors | set().union(*(f.source_words[k] for k in group))
    # Read complete originals with direct source relations or with the
    # strongest shared question words. Do not rewrite any source text.
    ordered = sorted(
        before - group,
        key=lambda i: (
            i not in parents and edits.parents[i] not in group,
            f.history[i].conversation_id not in sessions,
            -len(f.source_words[i] & scope),
            -max(float(edits.meaning[k] @ edits.meaning[i]) for k in group),
            i,
        ),
    )
    material = []
    covered = set()
    wanted = f.query_anchors & set().union(*(f.source_words[k] for k in group))
    for i in ordered:
        m = f.history[i]
        native = i in parents or edits.parents[i] in group
        shared = f.source_words[i] & wanted
        update = bool(shared and m.conversation_id in sessions and f.tags[i][-1])
        if scoped and not (native or update or shared - covered):
            continue
        pairs = prompt(f.question.text, [*material, m], active)
        measured = reader.tokenizer.encode(*pairs)
        if measured.overflowing:
            break
        if len(measured.ids) >= 512:
            break
        material.append(m)
        covered.update(shared)
    return prompt(f.question.text, material, active)


def contextual_scores(edits, chosen, indices, reader, model, *, scoped=False):
    if not len(indices):
        return np.zeros((0, 3), "f")
    forms = [nearby(edits, chosen, i, reader, scoped) for i in indices]
    states = [reader.representations(forms[n : n + 8]) for n in range(0, len(forms), 8)]
    return model.probabilities(np.concatenate(states))


def choose_contextual(edits, nodes, student, reader, contextual, base, count, limit):
    f = edits.frame
    stock = frozenset(f.ids[k] for k in base)
    already = stock
    raw = nodes.probabilities(edits.view(stock))
    direct = student.probabilities(edits.view(frozenset()))
    candidates = np.asarray(sorted(set(range(len(f.history))) - stock), dtype=int)
    if not len(candidates):
        return stock, [], 0
    # Cost and directed relevance are both considered. A candidate can survive
    # with a low score on one channel if it contributes on another.
    estimates = np.column_stack(
        (
            raw[candidates, 0],
            1 - raw[candidates, 2],
            direct[candidates],
            [-(f.price(stock | edits.units[i]) - f.price(stock)) for i in candidates],
        )
    )
    frontier = np.asarray(non_dominated(estimates, candidates), dtype=int)
    predicted = contextual_scores(edits, stock, frontier, reader, contextual)
    valid = [
        (int(i), p) for i, p in zip(frontier, predicted, strict=True) if p[0] > 0.5 and p[0] > p[2]
    ]
    order = sorted(valid, key=lambda entry: (-entry[1][0] * (1 - entry[1][2]), entry[0]))
    moves = []
    checked = len(frontier)
    for i, p in order:
        if i in already:
            continue
        offered = edits.units[i]
        new = offered | already
        removed = frozenset()
        if already != stock:
            p = contextual_scores(edits, already, [i], reader, contextual)[0]
            checked += 1
            if p[0] <= 0.5 or p[0] <= p[2]:
                continue
        if count(new) > limit:
            retain = nodes.probabilities(edits.view(already))[:, 1]
            drop = sorted(already - offered, key=lambda k: (retain[k], k))
            for k in drop:
                if k not in new:
                    continue
                block = frozenset(j for j in new if k in edits.units[j])
                if block & offered or any(retain[j] >= 0.5 for j in block):
                    continue
                retained_proof = contextual_scores(
                    edits, already, np.asarray(sorted(block)), reader, contextual
                )
                checked += len(block)
                if np.any(retained_proof[:, 1] >= 0.5):
                    continue
                new -= block
                removed |= block
                if count(new) <= limit:
                    break
        if count(new) > limit:
            continue
        if removed:
            restore = contextual_scores(edits, new, np.asarray(sorted(removed)), reader, contextual)
            checked += len(removed)
            if np.any((restore[:, 0] > 0.5) & (restore[:, 0] > restore[:, 2])):
                continue
        moves.append((i, sorted(new - already), sorted(removed)))
        already = new
    return already, moves, checked


def choose_packages(edits, nodes, student, reader, contextual, base, count, limit, options):
    f = edits.frame
    stock = frozenset(f.ids[k] for k in base)
    readout = nodes.probabilities(edits.view(stock))
    directed = student.probabilities(edits.view(frozenset()))
    known_units = set(edits.units)
    known_units.update(f.closure(s - stock) for s in options if s - stock)
    offered = sorted(
        {unit - stock for unit in known_units if unit - stock},
        key=lambda s: (len(s), sorted(s)),
    )
    vectors = []
    for option in offered:
        ids = sorted(option)
        vectors.append(
            [
                float(readout[ids, 0].mean()),
                float(1 - readout[ids, 2].max()),
                *directed[ids].max(axis=0),
                -len(option),
                -(count(stock | option) - count(stock)),
            ]
        )
    anchors = non_dominated(np.asarray(vectors), range(len(offered))) if offered else []
    front = [offered[k] for k in anchors]
    observed = contextual_scores(edits, stock, front, reader, contextual, scoped=True)
    order = sorted(
        zip(front, observed, strict=True), key=lambda s: (-s[1][0], len(s[0]), sorted(s[0]))
    )
    assessed = len(front)
    for unit, p in order:
        if p[0] <= 0.5 or p[0] <= p[2]:
            continue
        # Make the offered correction as small as its verified contribution
        # permits before considering a displacement from the baseline.
        candidates = sorted(unit, key=lambda i: (directed[i, 0], i))
        for i in candidates:
            if i not in unit or len(unit) <= 1 or any(i in edits.units[j] for j in unit - {i}):
                continue
            shorter = unit - {i}
            checks = contextual_scores(edits, stock, [shorter], reader, contextual, scoped=True)[0]
            marginal = contextual_scores(
                edits, stock | shorter, [i], reader, contextual, scoped=True
            )[0]
            assessed += 2
            if checks[0] > 0.5 and checks[0] > checks[2] and marginal[0] <= 0.5:
                unit = shorter
        after = stock | unit
        removed = frozenset()
        if count(after) > limit:
            for i in sorted(stock - unit, key=lambda k: (readout[k, 1], k)):
                if i not in after:
                    continue
                group = frozenset(k for k in after if i in edits.units[k])
                if group & unit or any(readout[k, 1] >= 0.5 for k in group):
                    continue
                check = contextual_scores(
                    edits, stock, np.asarray(sorted(group)), reader, contextual, scoped=True
                )
                assessed += len(group)
                if any(check[:, 1] >= 0.5):
                    continue
                after -= group
                removed |= group
                if count(after) <= limit:
                    break
        if count(after) > limit:
            continue
        if removed:
            restored = contextual_scores(
                edits, after, np.asarray(sorted(removed)), reader, contextual, scoped=True
            )
            assessed += len(removed)
            if np.any((restored[:, 0] > 0.5) & (restored[:, 0] > restored[:, 2])):
                continue
        i = max(unit, key=lambda k: (directed[k, 0], -k))
        return after, [(i, sorted(after - stock), sorted(removed))], assessed
    return stock, [], assessed
