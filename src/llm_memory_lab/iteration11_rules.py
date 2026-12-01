"""Offline admission and prioritization ablations for the frozen unified scorer."""

from itertools import groupby

from .iteration9_scoring import fusion_scores
from .iteration10_admission import CUTOFF, METHOD, configurations, ranked

COMPRESSION_RULES = ("compression", "terminal", "corroborated")


def compression_boundaries(channels, scores, admitted):
    """Return whole-block boundaries whose duplicate mass dominates the observed diversity."""
    result = dict.fromkeys(COMPRESSION_RULES, len(admitted))
    corroborated = channels["bm25"].keys() | channels["anchors"].keys()
    head = 0
    for _, tied in groupby(admitted, scores.__getitem__):
        block = list(tied)
        end = head + len(block)
        if head and corroborated.isdisjoint(block):
            unique = len({channels["semantic"][seq] for seq in block})
            if len(block) - unique >= head + unique:
                result["compression"] = min(result["compression"], head)
                if end == len(admitted):
                    result["terminal"] = head
                    if not corroborated.isdisjoint(admitted[:head]):
                        result["corroborated"] = head
        head = end
    return result


def original_admission(channels, calibration):
    scores = fusion_scores(channels, calibration, METHOD)
    return scores, [seq for seq in ranked(scores) if scores[seq] >= CUTOFF]


def policy_orders(channels, calibration, previous, rule):
    references, scores = configurations(
        channels, calibration, previous["width_ratio"], previous["repetition_share"]
    )
    control = references["control"]
    rescues = {seq for seq in references["B"] if scores[seq] < CUTOFF}
    original = sorted(rescues, key=lambda seq: (-scores[seq], seq))
    semantic = sorted(rescues, key=lambda seq: (-channels["semantic"][seq], -scores[seq], seq))
    scalar = [
        seq
        for seq in ranked(scores)
        if scores[seq] >= previous["fusion_scale_control"]["cutoff_frozen_scores"]
    ]
    compressed = control[: compression_boundaries(channels, scores, control)[rule]]
    combined = set(compressed) | rescues
    return references | {
        "scalar-matched": scalar,
        "compress": compressed,
        "rescue-original": control + original,
        "rescue-tail": control + semantic,
        "combined-original": compressed + original,
        "combined-tail": compressed + semantic,
        "combined-promote": [seq for seq in references["B"] if seq in combined],
    }
