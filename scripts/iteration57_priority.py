"""Isolated Iteration 57 priority probes. Admission and packing stay frozen."""

from collections import defaultdict

from llm_memory_lab.iteration9_scoring import PATHS, bucket


def lexical_screen(seed_sequences, channels, frequencies, terms):
    """Find single broadest-term matches with weaker raw BM25 than a rarer match."""
    if len(frequencies) < 2:
        return {}
    broad_count = max(frequencies.values())
    broadest = [k for k, v in frequencies.items() if v == broad_count]
    if len(broadest) != 1:
        return {}
    broad = broadest[0]
    rarer = {k for k, v in frequencies.items() if 0 < v < broad_count}
    strongest_specific = max(
        (-sum(scores.values()) for scores in terms.values() if rarer & scores.keys()),
        default=0.0,
    )
    return {
        seq: {
            "term": broad,
            "document_frequency": broad_count,
            "raw_strength": -terms[seq][broad],
            "strongest_rarer_match_raw_strength": strongest_specific,
        }
        for seq in seed_sequences
        if seq in channels["semantic"]
        and seq not in channels["anchors"]
        and terms.get(seq, {}).keys() == {broad}
        and -terms[seq][broad] < strongest_specific
    }


def slot_order(ordered, strata, semantic):
    """Permute only occupied slots within each supplied stratum."""
    groups = defaultdict(list)
    for seq in ordered:
        if seq in strata:
            groups[strata[seq]].append(seq)
    variants = {
        key: iter(sorted(items, key=lambda i: (-semantic[i], i))) for key, items in groups.items()
    }
    return [next(variants[strata[seq]]) if seq in strata else seq for seq in ordered]


def priorities(seed_order, fused, channels, calibration, frequencies, contributions):
    semantic = channels["semantic"]
    anchors = channels["anchors"]
    bm25 = channels["bm25"]
    missing = float("-inf")
    weak = lexical_screen(seed_order, channels, frequencies, contributions)
    semantic_votes = {
        seq: calibration["semantic"][bucket("semantic", semantic[seq])]
        for seq in seed_order
        if seq in semantic and seq not in anchors
    }
    adjusted = fused | {seq: semantic_votes[seq] for seq in weak}
    lexical_order = sorted(seed_order, key=lambda seq: (-adjusted[seq], seq))
    combined_strata = {
        seq: vote for seq, vote in semantic_votes.items() if seq not in bm25 or seq in weak
    }
    return {
        "compact": seed_order,
        "B_semantic_plateau": slot_order(seed_order, semantic_votes, semantic),
        "C_weak_lexical": lexical_order,
        "D_combined": slot_order(lexical_order, combined_strata, semantic),
        "E_raw_cosine": sorted(seed_order, key=lambda seq: (-semantic.get(seq, missing), seq)),
        "E_exact_fused_ties": slot_order(
            seed_order, {seq: fused[seq] for seq in seed_order if seq in semantic}, semantic
        ),
    }, weak


def observed_votes(channels, calibration, seq):
    return {k: calibration[k][bucket(k, channels[k][seq])] for k in PATHS if seq in channels[k]}
