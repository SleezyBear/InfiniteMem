"""Small, deterministic CPU ranking models using the installed NumPy."""

import numpy as np

KINDS = {
    "linear": ((0.02,), (0.15,)),
    "tree": ((2, 12), (4, 10), (5, 18)),
    "forest": ((9, 3), (17, 4)),
    "boosted": ((8, 2), (16, 2)),
    "pairwise": ((0.02,), (0.15,)),
}
POLICIES = [(h, m, r) for h in (3, 7) for m in (0.08, 0.25) for r in (0.20, 0.40)]


def sigmoid(x):
    return 1 / (1 + np.exp(-np.clip(x, -25, 25)))


def softmax(x):
    scores = np.exp(x - np.max(x, axis=1, keepdims=True))
    return scores / scores.sum(axis=1, keepdims=True)


def normalize(x):
    center = np.mean(x, axis=0)
    scale = np.std(x, axis=0)
    scale[scale < 1e-8] = 1
    return center, scale


def linear(x, y, w, reg):
    coeff = np.zeros((x.shape[1], y.shape[1]))
    intercept = np.zeros(y.shape[1])
    for _ in range(100):
        diff = (softmax(x @ coeff + intercept) - y) * w[:, None]
        # The normalized input and unit total sample mass bound this update.
        coeff -= 0.16 * (x.T @ diff + reg * coeff)
        intercept -= 0.16 * diff.sum(axis=0)
    return coeff.tolist(), intercept.tolist()


def tree(x, y, w, depth, min_leaf, requested=None):
    total = w.sum()
    mean = (y * w[:, None]).sum(axis=0) / total
    best = None
    best_gain = 1e-12
    if depth and len(w) >= 2 * min_leaf and np.any(np.abs(y - mean) > 1e-10):
        wanted = range(x.shape[1]) if requested is None else requested
        for j in wanted:
            order = np.argsort(x[:, j], kind="stable")
            seq = x[order, j]
            cuts = np.flatnonzero(seq[:-1] != seq[1:]) + 1
            cuts = cuts[(cuts >= min_leaf) & (cuts <= len(w) - min_leaf)]
            if not len(cuts):
                continue
            if len(cuts) > 18:
                cuts = cuts[np.linspace(0, len(cuts) - 1, 18, dtype=int)]
            c = np.cumsum(w[order])[cuts - 1]
            valid = (c > 1e-12) & (total - c > 1e-12)
            if not np.any(valid):
                continue
            cuts, c = cuts[valid], c[valid]
            sum_left = np.cumsum(y[order] * w[order, None], axis=0)[cuts - 1]
            sum_right = total * mean - sum_left
            gains = (
                (sum_left**2).sum(axis=1) / c
                + (sum_right**2).sum(axis=1) / (total - c)
                - total * (mean**2).sum()
            )
            p = np.argmax(gains)
            if gains[p] > best_gain:
                split = cuts[p]
                best = (
                    int(j),
                    float((seq[split - 1] + seq[split]) / 2),
                    order[:split],
                    order[split:],
                )
                best_gain = gains[p]
    if best is None:
        return mean.tolist()
    j, edge, left, right = best
    return {
        "j": j,
        "edge": edge,
        "left": tree(x[left], y[left], w[left], depth - 1, min_leaf, requested),
        "right": tree(x[right], y[right], w[right], depth - 1, min_leaf, requested),
    }


def eval_tree(value, x, width=3):
    if isinstance(value, list):
        return np.broadcast_to(value, (len(x), width))
    groups = x[:, value["j"]] <= value["edge"]
    out = np.empty((len(x), width))
    out[groups] = eval_tree(value["left"], x[groups], width)
    out[~groups] = eval_tree(value["right"], x[~groups], width)
    return out


def fit_pairwise(x, y, w, groups, reg, sensitive):
    vectors, weights = [], []
    labels = y.argmax(axis=1)
    value = np.where(labels == 0, 1, np.where(labels == 1, -4 if sensitive else -1, 0))
    for indices in groups:
        groups_by_value = {}
        for i in indices:
            groups_by_value.setdefault(value[i], []).append(i)
        picks = sorted(groups_by_value, reverse=True)
        choices = [
            (i, j)
            for a, better in enumerate(picks)
            for worse in picks[a + 1 :]
            for i in groups_by_value[better][:3]
            for j in groups_by_value[worse][:3]
        ]
        if choices:
            mass = sum(w[indices]) / len(choices)
            for i, j in choices:
                vectors.append(x[i] - x[j])
                weights.append(mass * (abs(value[i] - value[j]) if sensitive else 1))
    rank = np.zeros(x.shape[1])
    if vectors:
        data, mass = np.asarray(vectors), np.asarray(weights)
        mass /= mass.sum()
        for _ in range(100):
            err = (sigmoid(data @ rank) - 1) * mass
            rank -= 0.12 * (data.T @ err + reg * rank)
    return rank.tolist(), len(vectors)


def fit(kind, settings, x, y, w, families, groups, sensitive):
    center, scale = normalize(x)
    scaled = np.clip((x - center) / scale, -8, 8)
    model = {"kind": kind, "settings": settings, "center": center.tolist(), "scale": scale.tolist()}
    if kind in ("linear", "pairwise"):
        model["coeff"], model["intercept"] = linear(scaled, y, w, settings[0])
        if kind == "pairwise":
            model["rank"], model["pairs"] = fit_pairwise(
                scaled, y, w, groups, settings[0], sensitive
            )
    elif kind == "tree":
        model["tree"] = tree(scaled, y, w, *settings)
    elif kind == "forest":
        rng = np.random.default_rng(44)
        ids = sorted(set(families))
        lookup = {f: np.flatnonzero(np.asarray(families) == f) for f in ids}
        forest = []
        for _ in range(settings[0]):
            local = np.concatenate([lookup[f] for f in rng.choice(ids, len(ids))])
            wanted = sorted(rng.choice(x.shape[1], max(3, x.shape[1] // 2), replace=False))
            forest.append(tree(scaled[local], y[local], w[local], settings[1], 10, wanted))
        model["forest"] = forest
    else:
        mean = np.log(np.clip((y * w[:, None]).sum(axis=0), 1e-4, 1))
        raw = np.broadcast_to(mean, y.shape).copy()
        forest = []
        for _ in range(settings[0]):
            stage = tree(scaled, y - softmax(raw), w, settings[1], 12)
            raw += 0.25 * eval_tree(stage, scaled)
            forest.append(stage)
        model.update(boosted=forest, intercept=mean.tolist())
    return model


def predict(model, x, keep_x=None):
    scaled = np.clip((x - model["center"]) / model["scale"], -8, 8)
    k = model["kind"]
    if k in ("linear", "pairwise"):
        p = softmax(scaled @ model["coeff"] + model["intercept"])
        if k == "pairwise":
            keep = np.clip((keep_x - model["center"]) / model["scale"], -8, 8)
            margin = (scaled - keep) @ model["rank"]
            p[:, 0] = np.maximum(0, 2 * sigmoid(margin) - 1)
        return p
    if k == "tree":
        return eval_tree(model["tree"], scaled)
    if k == "forest":
        return np.mean([eval_tree(t, scaled) for t in model["forest"]], axis=0)
    return softmax(
        np.asarray(model["intercept"]) + 0.25 * sum(eval_tree(t, scaled) for t in model["boosted"])
    )
