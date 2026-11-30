from collections import Counter

from llm_memory_lab.iteration9_scoring import fusion_scores
from llm_memory_lab.iteration10_admission import (
    METHOD,
    adaptive_size,
    configurations,
    corrected_scores,
    plateaus,
    ranked,
)
from llm_memory_lab.iteration10_experiment import roster, volume_match


def calibration():
    return {
        "bm25": [0.1] * 10 + [0.8] * 10,
        "semantic": [0.1] * 10 + [0.5] * 9 + [0.9],
        "anchors": [1.0] * 20,
        "weights": {"bm25": 4, "semantic": 1, "anchors": 1},
    }


def test_correction_preserves_missing_strong_and_nonqualifying_votes():
    channels = {
        "bm25": {1: 0.1, 3: 0.9, 4: 0.1, 5: 0.1, 6: 0.1},
        "anchors": {5: 1},
        "semantic": {1: 0.4, 2: 0.4, 3: 0.4, 4: -0.4, 5: 0.4},
    }
    frozen = fusion_scores(channels, calibration(), METHOD)
    assert frozen[1] < 0.2
    assert corrected_scores(channels, calibration(), frozen) == frozen | {1: frozen[2]}
    assert channels["bm25"][1] == 0.1


def test_adaptive_boundary_excludes_entire_tie_and_falls_back_on_mixed_support():
    channels = {"bm25": {}, "anchors": {}, "semantic": {1: 0.99, 2: 0.5, 3: 0.5, 4: 0.6}}
    scores = fusion_scores(channels, calibration(), METHOD)
    ordered = ranked(scores)
    blocks = list(plateaus(channels, scores, ordered))
    assert blocks == [(1, 3, 2, 0.5)]
    assert adaptive_size(scores, ordered, blocks, 3, 0.5) == 1
    assert adaptive_size(scores, ordered, blocks, 3, 1) == 4
    assert configurations(channels, calibration(), 3, 0.5)[0] == {
        "control": [1, 2, 3, 4],
        "A": [1],
        "B": [1, 2, 3, 4],
        "C": [1],
    }
    channels["semantic"][5] = 0.5
    channels["bm25"][5] = 0.1
    cases, _ = configurations(channels, calibration(), 3, 0.5)
    assert cases["A"] == [1]
    assert cases["C"] == [1, 2, 3, 4, 5]


def test_no_head_means_no_pruning_or_candidate_cap():
    channels = {"bm25": {}, "anchors": {}, "semantic": dict.fromkeys(range(500), 0.5)}
    cases, _ = configurations(channels, calibration(), 1, 0.25)
    assert all(seeds == list(range(500)) for seeds in cases.values())


def test_scalar_match_keeps_complete_score_ties():
    histogram = Counter({0.9: 2, 0.3: 20, 0.19: 3})
    assert volume_match(histogram, 23, 0.2) == (22, 0.3)
    assert volume_match(histogram, 25, 0.2) == (25, 0.19)


def test_grouped_roster_preserves_all_variants():
    previous = {
        "units": {
            "one": {"fold": "dev", "track": "synthetic", "cases": ["a", "b"]},
            "two": {"fold": "validation", "track": "synthetic", "cases": ["a", "b"]},
        }
    }
    assert set(roster(previous, "dev")) == {("one", "a"), ("one", "b")}
    assert set(roster(previous, "validation")) == {("two", "a"), ("two", "b")}
