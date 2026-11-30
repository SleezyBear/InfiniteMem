"""Label-free admission rules for the offline Iteration 10 experiment."""

from collections import Counter
from itertools import groupby

from .iteration9_scoring import bucket, fusion_scores

CUTOFF = 0.2
METHOD = "calibrated-weighted"
REPETITION_SHARES = (0.25, 0.5, 1.0)
WIDTH_RATIOS = (1, 4, 16, 64)


def corrected_scores(channels, calibration, frozen):
    """Remove only the weak lexical veto diagnosed at the operational boundary."""
    output = frozen.copy()
    for seq, lexical in channels["bm25"].items():
        if seq in channels["anchors"] or seq not in channels["semantic"]:
            continue
        lexical_vote = calibration["bm25"][bucket("bm25", lexical)]
        semantic_vote = calibration["semantic"][bucket("semantic", channels["semantic"][seq])]
        if lexical_vote == calibration["bm25"][0] and frozen[seq] < CUTOFF <= semantic_vote:
            output[seq] = semantic_vote
    return output


def ranked(scores):
    return sorted(scores, key=lambda seq: (-scores[seq], seq))


def plateaus(channels, scores, ordered):
    """Find qualifying semantic-only blocks with exactly repeated raw cosine."""
    head = 0
    for score, tied in groupby(ordered, key=scores.__getitem__):
        if score < CUTOFF:
            break
        block = tuple(tied)
        if head and all(
            seq in channels["semantic"]
            and seq not in channels["bm25"]
            and seq not in channels["anchors"]
            for seq in block
        ):
            modal = max(Counter(channels["semantic"][seq] for seq in block).values())
            if modal > 1:
                yield head, len(block), modal, score
        head += len(block)


def adaptive_size(scores, ordered, observations, width_ratio, repeat_share):
    for head, width, repeated, _ in observations:
        if width >= head * width_ratio and repeated >= width * repeat_share:
            return head
    return sum(scores[seq] >= CUTOFF for seq in ordered)


def configurations(channels, calibration, ratio, repeat):
    frozen = fusion_scores(channels, calibration, METHOD)
    corrected = corrected_scores(channels, calibration, frozen)
    original_order = ranked(frozen)
    revised_order = ranked(corrected)
    original_plateaus = list(plateaus(channels, frozen, original_order))
    revised_plateaus = list(plateaus(channels, corrected, revised_order))
    result = {}
    for name, scores, order, observations, adaptive in (
        ("control", frozen, original_order, original_plateaus, False),
        ("A", frozen, original_order, original_plateaus, True),
        ("B", corrected, revised_order, revised_plateaus, False),
        ("C", corrected, revised_order, revised_plateaus, True),
    ):
        size = (
            adaptive_size(scores, order, observations, ratio, repeat)
            if adaptive
            else sum(scores[seq] >= CUTOFF for seq in order)
        )
        result[name] = order[:size]
    # Expansion consumes ordered original sequence IDs. The channel dicts
    # remain available to archive scoring and are never changed by admission.
    return result, frozen
