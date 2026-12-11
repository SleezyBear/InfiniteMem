"""Score complete original-message contexts with matched evidence perturbations."""

import numpy as np

from research.context_interaction.model import Network
from research.context_selection.engine import source_cues, tokens


def distribution(values):
    best = np.sort(values, axis=0)[-2:]
    return (*best[-1], *best.mean(axis=0))


class EvidenceState:
    def __init__(self, frame, semantic):
        self.frame = frame
        text = frame.question.text
        self.question_words = tokens(text)
        messages = frame.history
        self.similarity = semantic.cosines(text, messages)
        self.facets = frame.vec @ frame.qv[1:].T
        self.session = [m.conversation_id for m in messages]
        self.roles = np.asarray([m.role == "user" for m in messages])
        self.cues = np.asarray([source_cues(m.text) for m in messages], dtype="f").reshape(-1, 3)
        vocabulary = sorted(self.question_words)
        self.lexical = np.asarray(
            [[word in words for word in vocabulary] for words in frame.source_words],
            dtype="f",
        ).reshape(len(messages), len(vocabulary))
        self.lex_weight = 1 / np.sqrt(1 + self.lexical.sum(axis=0))
        self.lex_weight /= self.lex_weight.sum() or 1.0
        self.parent = {i: frame.ids[m.reply_to] for i, m in enumerate(messages)
                       if m.reply_to in frame.ids}

    def features(self, selected):
        ids = np.asarray(sorted(selected), dtype=int)
        if len(ids):
            sim = np.maximum(self.similarity[ids], 0.0)
            facets = np.maximum(self.facets[ids], 0.0)
            lex = self.lexical[ids]
            weighted = lex @ self.lex_weight
            covered = lex.max(axis=0)
            focal = facets.max(axis=0)
            cue = (self.cues[ids] * sim[:, None]).max(axis=0)
        else:
            sim, weighted = np.zeros(1, dtype="f"), np.zeros(1, dtype="f")
            focal = np.zeros(self.facets.shape[1], dtype="f")
            covered = np.zeros_like(self.lex_weight)
            cue = np.zeros(3, dtype="f")
        pair = [0.0, 0.0, 0.0]
        if len(ids) > 1:
            strongest = ids[np.argsort(-sim, kind="stable")[:12]]
            a, b = np.triu_indices(len(strongest), 1)
            left, right = strongest[a], strongest[b]
            support = np.maximum(0.0, np.minimum(self.similarity[left], self.similarity[right]))
            joint = (self.lexical[left] != self.lexical[right]) @ self.lex_weight
            within = np.asarray([self.session[i] for i in strongest])
            same = within[a] == within[b]
            pair = [
                (support * same).max(),
                (support * joint * same).max(),
                (support * joint * (self.roles[left] != self.roles[right])).max(),
            ]
        role_scores = [
            max((max(0.0, float(self.similarity[i])) for i in ids if self.roles[i] == user),
                default=0.0)
            for user in (True, False)
        ]
        satisfied = sum(p in selected for i, p in self.parent.items() if i in selected)
        broken = sum(p not in selected for i, p in self.parent.items() if i in selected)
        return np.asarray(
            [
                *distribution(np.stack((sim, weighted), axis=1)),
                float(covered @ self.lex_weight),
                float(focal.min()), float(focal.mean()), float(focal.max()),
                *cue, *pair, *role_scores,
                np.log1p(satisfied), np.log1p(broken),
                np.log1p(len(ids)),
                np.log1p(len({self.session[i] for i in ids})),
            ],
            dtype="f",
        )

    def proposal_order(self, candidates, selected):
        """Offer semantic evidence with unmet query facets before redundant matches."""
        if not selected:
            return sorted(candidates, key=lambda i: (-self.similarity[i], i))
        stock = sorted(selected)
        residual = 1 - self.lexical[stock].max(axis=0)
        dense_floor = self.facets[stock].max(axis=0)
        ordered = sorted(candidates)
        remaining = self.lexical[ordered] @ (self.lex_weight * residual)
        facet_gain = np.maximum(0.0, self.facets[ordered] - dense_floor).mean(axis=1)
        utility = self.similarity[ordered] + 0.35 * remaining + 0.50 * facet_gain
        return [ordered[i] for i in np.argsort(-utility, kind="stable")]


def train(batches, *, seed=14087, epochs=180):
    """Use only within-question pairs sharing the same unreviewed stock originals."""
    rows, labels, weights, pairs = [], [], [], []
    for proposals in batches:
        offset = len(rows)
        positives = [i + offset for i, (_, good) in enumerate(proposals) if good]
        negatives = [i + offset for i, (_, good) in enumerate(proposals) if not good]
        if not positives or not negatives:
            continue
        rows.extend(row for row, _ in proposals)
        labels.extend(float(good) for _, good in proposals)
        weights.extend(1 / (len(positives) if good else len(negatives)) for _, good in proposals)
        pairs.extend((i, j) for i in positives for j in negatives)
    if not rows:
        raise ValueError("No matched sufficient and incomplete contexts")
    inputs = np.asarray(rows, dtype="f")
    targets = np.asarray(labels, dtype="f")[:, None]
    model = Network.create(inputs, 1, seed, hidden=24)
    model.fit(inputs, targets, epochs, np.asarray(weights, dtype="f"), match=pairs)
    return model, {"rows": len(rows), "pairs": len(pairs), "epochs": epochs, "seed": seed}


def matched_contexts(state, stock, groups, count, limit, *, represent=True):
    """Perturb verified evidence only, holding unrelated originals fixed within each pair."""
    contextual = state.frame.closure(stock)
    if count(contextual) > limit:
        return ()
    options = {contextual}
    for group in groups:
        complete = state.frame.closure(contextual | group)
        needed = state.frame.closure(group | (contextual & frozenset().union(*groups)))
        for i in sorted(complete - needed, key=lambda i: (state.similarity[i], i)):
            if count(complete) <= limit:
                break
            retained = frozenset(i2 for i2 in complete if i not in state.frame.closure((i2,)))
            if needed <= retained:
                complete = retained
        if count(complete) > limit:
            continue
        options.add(complete)
        for missing in group:
            # Omit all dependents that cannot be serialized without this original.
            retained = frozenset(i for i in complete if missing not in state.frame.closure((i,)))
            options.add(retained)
    return [
        (
            state.features(selection) if represent else selection,
            any(group <= selection for group in groups),
        )
        for selection in sorted(options, key=lambda option: (len(option), sorted(option)))
    ]


def select(state, stock, incumbent, count, limit, model, *, depth=3, width=3):
    """Search verified-capacity alternatives with a score recomputed for each context."""
    frame = state.frame
    canonical = frozenset(incumbent)
    stock = frozenset(stock)
    features = {}

    def value(options):
        missing = [ids for ids in options if ids not in features]
        if missing:
            rows = np.stack([state.features(ids) for ids in missing])
            scores = model.forward(rows)[0][:, 0]
            features.update(zip(missing, map(float, scores), strict=True))
        return sorted(options, key=lambda ids: (-features[ids], len(ids ^ canonical), sorted(ids)))

    ranked = value(dict.fromkeys((canonical, stock)))
    best = ranked[0]
    seen = set(ranked)
    candidates = set(range(len(frame.history)))
    units = [frame.closure((i,)) for i in range(len(frame.history))]
    for _ in range(depth):
        proposals = set()
        for existing in ranked[:width]:
            remove = {}
            for i in existing:
                retained = frozenset(k for k in existing if i not in units[k])
                if retained != existing:
                    remove[retained] = i
            drop_order = [remove[retained] for retained in value(remove)]
            for i in state.proposal_order(candidates - existing, existing)[:12]:
                new = units[i] - existing
                trial = existing | new
                if not new:
                    continue
                if count(trial) > limit:
                    for j in drop_order:
                        removed = frozenset(k for k in trial if j in units[k])
                        if removed & units[i]:
                            continue
                        trial -= removed
                        if count(trial) <= limit:
                            break
                if trial not in seen and count(trial) <= limit:
                    proposals.add(trial)
        if not proposals:
            break
        seen.update(proposals)
        ranked = value(proposals)
        best = value((best, ranked[0]))[0]
    return best, {
        "states_scored": len(features),
        "score_change": features[best] - features[canonical],
    }
