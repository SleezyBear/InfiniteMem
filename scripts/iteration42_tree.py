"""Fixed, dependency-free shallow CART and runtime feature summaries."""

from collections import Counter

CLASSES = ("beneficial", "harmful", "neutral")
MAX_DEPTH = 3
MIN_LEAF = 12
HARM_COST = 3
SUMMARIES = (
    ("bm25", -1.0, max),
    ("semantic", -2.0, max),
    ("fused", -1.0, max),
    ("stock_order", -1.0, min),
    ("question_word_overlap", -1.0, max),
    ("max_retained_word_jaccard", -1.0, max),
    ("nearest_retained_same_conversation_turns", -1.0, min),
    ("explicit_group_size", -1.0, max),
    ("sequence", -1.0, max),
)
FEATURES = (
    ("added_count", "removed_count", "after_chars", "chars_delta")
    + tuple(f"{side}.{key}" for side in ("added", "removed") for key, _, _ in SUMMARIES)
    + ("added.verbatim", "removed.verbatim")
)


def vector(row):
    """Consume the recorded operational feature shape, with missing-channel sentinels."""
    groups = row["added"], row["removed"]
    values = [
        len(groups[0]),
        len(groups[1]),
        row["after_chars"],
        row["after_chars"] - row["before_chars"],
    ]
    for group in groups:
        for name, absent, aggregate in SUMMARIES:
            values.append(
                aggregate(
                    (item[name] for item in group if item.get(name) is not None), default=absent
                )
            )
    values.extend(
        sum(bool(x.get("verbatim_retained_in_same_conversation")) for x in g) for g in groups
    )
    return tuple(values)


def class_name(verdict):
    return "neutral" if verdict == "no_change" else verdict


def weights(rows):
    """Equal class mass and equal family mass within each observed class."""
    count = Counter((label, component) for _, label, component in rows)
    families = Counter(label for label, _ in count)
    return [
        (features, CLASSES.index(label), 1 / (families[label] * count[label, component]))
        for features, label, component in rows
    ]


def impurity(counts):
    total = sum(counts)
    return total - sum(value * value for value in counts) / total if total else 0.0


def split(rows, totals):
    best = None
    best_cost = impurity(totals)
    for feature in range(len(FEATURES)):
        ordered = sorted(rows, key=lambda row: row[0][feature])
        left = [0.0] * len(CLASSES)
        right = totals.copy()
        for i, (value, label, weight) in enumerate(ordered[:-1], 1):
            left[label] += weight
            right[label] -= weight
            low, high = value[feature], ordered[i][0][feature]
            if i < MIN_LEAF or len(ordered) - i < MIN_LEAF or low == high:
                continue
            cost = impurity(left) + impurity(right)
            if cost < best_cost - 1e-12:
                best = feature, (low + high) / 2, ordered[:i], ordered[i:]
                best_cost = cost
    return best


def fit(rows):
    def node(records, depth):
        counts = [0.0] * len(CLASSES)
        for _, label, weight in records:
            counts[label] += weight
        total = sum(counts)
        result = {"samples": len(records), "class_scores": [value / total for value in counts]}
        if depth < MAX_DEPTH and len(records) >= 2 * MIN_LEAF:
            winning = split(records, counts)
            if winning is not None:
                feature, edge, left, right = winning
                result.update(
                    feature=feature,
                    threshold=edge,
                    left=node(left, depth + 1),
                    right=node(right, depth + 1),
                )
        return result

    if not rows:
        raise ValueError("No definitive training data")
    return node(weights(rows), 0)


def predict(model, features):
    while "feature" in model:
        branch = "left" if features[model["feature"]] <= model["threshold"] else "right"
        model = model[branch]
    return model["class_scores"]


def choose(model, options):
    """Keep the original unless an operational choice beats its zero utility."""
    choice, best = None, 0.0
    for option in options:
        good, bad, _ = predict(model, vector(option))
        score = good - HARM_COST * bad
        if score > best:
            choice, best = option["pair_id"], score
    return choice, best
