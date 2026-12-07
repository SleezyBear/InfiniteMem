"""Reconstruct frozen score math and compare diagnostic orders without repacking."""

from collections import defaultdict
from math import floor

from llm_memory_lab.iteration9_scoring import BINS, PATHS, bucket

MISSING = float("-inf")


def calibrated(channels, table, i):
    return {k: table[k][bucket(k, channels[k][i])] for k in PATHS if i in channels[k]}


def average(votes, weights):
    return sum(votes[k] * weights[k] for k in PATHS if k in votes) / sum(
        weights[k] for k in PATHS if k in votes
    )


def interpolate(channel, score, table):
    axis = (score + 1) / 2 if channel == "semantic" else score
    position = max(0, min(BINS - 1, axis * BINS - 0.5))
    low = floor(position)
    if low == BINS - 1:
        return table[low]
    blend = position - low
    return table[low] + blend * (table[low + 1] - table[low])


def diagnostic_orders(seed_order, channels, votes, fused, calibration):
    """Keep the admitted set fixed and vary one scoring or ordering component."""
    weights = calibration["weights"]
    floor_votes = {
        i: average({k: votes[i].get(k, calibration[k][0]) for k in PATHS}, weights)
        for i in seed_order
    }
    continuous = {
        i: average({k: interpolate(k, channels[k][i], calibration[k]) for k in votes[i]}, weights)
        for i in seed_order
    }
    semantic = channels["semantic"]
    lexical = channels["bm25"]
    tied_blocks = defaultdict(list)
    for i in seed_order:
        tied_blocks[fused[i]].append(i)
    tie_order = []
    for block in tied_blocks.values():
        reordered = iter(
            sorted((i for i in block if i in semantic), key=lambda i: (-semantic[i], i))
        )
        tie_order.extend(next(reordered) if i in semantic else i for i in block)

    orders = {
        "frozen": seed_order,
        "semantic_within_fused_ties": tie_order,
        "reverse_sequence_within_fused_ties": [
            i for block in tied_blocks.values() for i in reversed(block)
        ],
        "interpolated_calibration": sorted(seed_order, key=lambda i: (-continuous[i], i)),
        "missing_votes_at_calibration_floor": sorted(
            seed_order, key=lambda i: (-floor_votes[i], i)
        ),
        "semantic_calibrated_only": sorted(
            seed_order, key=lambda i: (-votes[i].get("semantic", MISSING), i)
        ),
        "semantic_raw_only": sorted(seed_order, key=lambda i: (-semantic.get(i, MISSING), i)),
        "bm25_only": sorted(seed_order, key=lambda i: (-lexical.get(i, MISSING), i)),
    }
    return {name: {i: j for j, i in enumerate(rank, 1)} for name, rank in orders.items()}


def signed(x, y):
    return (x > y) - (x < y)


def shared_vote_rank(votes, other, weights):
    common = votes.keys() & other.keys()
    if not common:
        return None
    return signed(
        average({k: votes[k] for k in common}, weights),
        average({k: other[k] for k in common}, weights),
    )


def pair(target, rival, channels, votes, fused, weights, orders):
    raw = {
        k: signed(channels[k][target], channels[k][rival])
        if target in channels[k] and rival in channels[k]
        else None
        for k in PATHS
    }
    cal = {
        k: signed(votes[target][k], votes[rival][k])
        if k in votes[target] and k in votes[rival]
        else None
        for k in PATHS
    }
    frozen = signed(fused[target], fused[rival])
    shared = shared_vote_rank(votes[target], votes[rival], weights)
    mechanisms = []
    if frozen == 0 and rival < target:
        mechanisms.append("earlier_sequence_exact_fused_tie")
    if raw["bm25"] == -1:
        mechanisms.append("rival_stronger_raw_lexical")
    if raw["semantic"] == -1:
        mechanisms.append("rival_stronger_raw_semantic")
    if "anchors" in votes[rival] and "anchors" not in votes[target]:
        mechanisms.append("unique_anchor_rival_only")
    for k in ("bm25", "semantic"):
        if raw[k] == 1 and cal[k] == 0:
            stage = (
                "same_bin"
                if bucket(k, channels[k][target]) == bucket(k, channels[k][rival])
                else "different_bins_same_calibrated_plateau"
            )
            mechanisms.append(f"{k}_{stage}")
    if 1 in cal.values() and frozen <= 0:
        mechanisms.append("fusion_overrides_favorable_calibrated_channel")
    if shared is not None and votes[target].keys() != votes[rival].keys():
        if shared == 1 and frozen <= 0:
            mechanisms.append("unequal_channel_availability_reverses_shared_votes")
        if shared == 0 and frozen < 0:
            mechanisms.append("unequal_channel_availability_breaks_shared_vote_tie")
    if 1 not in raw.values():
        mechanisms.append("no_shared_raw_channel_strictly_prefers_target")
    if target in orders["frozen"] and rival in orders["frozen"]:
        order_effect = {name: mapping[target] < mapping[rival] for name, mapping in orders.items()}
    else:
        order_effect = {}
    return {
        "rival_sequence": rival,
        "raw_target_minus_rival_sign": raw,
        "calibrated_target_minus_rival_sign": cal,
        "fusion_sign": frozen,
        "shared_channels_only_sign": shared,
        "mechanisms": mechanisms,
        "diagnostic_order_prefers_target": order_effect,
    }
