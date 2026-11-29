"""Candidate-level score normalization, fusion and threshold curves."""

from bisect import bisect_left
from collections import defaultdict
from itertools import product

from .iteration8_thresholds import merge

PATHS = ("bm25", "anchors", "semantic")
BINS = 20


def original_channels(trace):
    bm25 = trace["bm25"]
    best = -bm25[0][1] if bm25 else 0
    return {
        "bm25": {seq: -score / best if best else 1.0 for seq, score in bm25},
        "anchors": {matches[0][0]: 1.0 for _, matches in trace["anchors"] if len(matches) == 1},
        "semantic": {-seq: score for score, seq, _, _ in trace["semantic"]},
    }


def add_context(original, context):
    combined = {path: values.copy() for path, values in original.items()}
    for path in PATHS:
        for key, projected in context[path].items():
            seq = int(key)
            score = 1.0 if path == "anchors" else projected[0]
            if seq not in combined[path] or score > combined[path][seq]:
                combined[path][seq] = score
    return combined


def bucket(path, score):
    axis = (score + 1) / 2 if path == "semantic" else score
    return max(0, min(BINS - 1, int(axis * BINS)))


def calibration_histogram(channels, positive, negative, totals):
    """Count each known class with at most unit weight per query."""
    for path, rows in channels.items():
        for label, identities in enumerate((negative, positive)):
            if identities:
                weight = 1 / len(identities)
                for seq in identities.intersection(rows):
                    totals[path][bucket(path, rows[seq])][label] += weight


def fit_monotone(histogram):
    """Monotone bin calibration by pooling adjacent inversions."""
    blocks = []
    for i, (negative, positive) in enumerate(histogram):
        # A small fixed pseudocount keeps unseen bins defined.
        blocks.append((i, i + 1, positive + 0.05, positive + negative + 0.1))
        while len(blocks) >= 2 and blocks[-2][2] / blocks[-2][3] > blocks[-1][2] / blocks[-1][3]:
            left, right = blocks[-2:]
            blocks[-2:] = [(left[0], right[1], left[2] + right[2], left[3] + right[3])]
    return [
        numerator / denominator for lo, hi, numerator, denominator in blocks for _ in range(lo, hi)
    ]


def reliability(histogram, calibrated):
    """Use development class separation as a nonzero relative channel weight."""
    weighted = [
        sum(row[label] * prediction for row, prediction in zip(histogram, calibrated, strict=True))
        for label in (0, 1)
    ]
    totals = [sum(row[label] for row in histogram) for label in (0, 1)]
    separation = weighted[1] / totals[1] - weighted[0] / totals[0] if all(totals) else 0.0
    return 0.05 + max(0.0, separation)


def ranks(values):
    ordered = sorted(values, key=lambda seq: (-values[seq], seq))
    previous = None
    rank = 0
    output = {}
    for i, seq in enumerate(ordered, 1):
        score = values[seq]
        if i == 1 or score != previous:
            rank = i
        output[seq] = 1 / rank
        previous = score
    return output


def fusion_scores(channels, calibration, method):
    votes = defaultdict(list)
    for path in PATHS:
        values = channels[path]
        if method.startswith("rank-"):
            normalized = ranks(values)
        else:
            normalized = {
                seq: calibration[path][bucket(path, score)] for seq, score in values.items()
            }
        weight = calibration["weights"][path] if method.endswith("-weighted") else 1.0
        for seq, score in normalized.items():
            votes[seq].append((score, weight))
    if method.endswith("-max"):
        return {seq: max(score for score, _ in scores) for seq, scores in votes.items()}
    return {
        seq: sum(score * weight for score, weight in scores) / sum(weight for _, weight in scores)
        for seq, scores in votes.items()
    }


def independent(channels, lexical, semantic):
    allowed = (lexical, 1, semantic)
    return merge(
        {
            path: {
                seq: value
                for seq, value in sorted(channels[path].items(), key=lambda x: (-x[1], x[0]))
                if value >= cutoff
            }
            for path, cutoff in zip(PATHS, allowed, strict=True)
        }
    )


def unified(channels, calibration, method, cutoff):
    scores = fusion_scores(channels, calibration, method)
    return {
        seq: {path: channels[path][seq] for path in PATHS if seq in channels[path]}
        for seq in sorted(scores, key=lambda seq: (-scores[seq], seq))
        if scores[seq] >= cutoff
    }


def independent_curve(channels, reach, grid):
    all_axes = tuple(product(grid["lexical"], grid["semantic"]))
    lex, anchor, sem = (channels[path] for path in PATHS)
    by_lex = {cut: {s for s in lex if lex[s] >= cut} for cut in grid["lexical"]}
    by_sem = {cut: {s for s in sem if sem[s] >= cut} for cut in grid["semantic"]}
    anchored = set(anchor)
    for a, b in all_axes:
        selected = by_lex[a] | by_sem[b] | anchored
        hits = sum(bool(group & selected) for group in reach)
        yield f"{a:g}/{b:g}", (len(selected), hits)


def unified_curve(channels, reach, calibration, grid):
    for method in grid["fusion"]:
        scores = fusion_scores(channels, calibration, method)
        counted = sorted(scores.values())
        group_max = sorted(
            max((scores.get(seq, -1) for seq in group), default=-1) for group in reach
        )
        for cutoff in grid[method.split("-")[0]]:
            yield (
                f"{method}/{cutoff:g}",
                (
                    len(counted) - bisect_left(counted, cutoff),
                    len(group_max) - bisect_left(group_max, cutoff),
                ),
            )
