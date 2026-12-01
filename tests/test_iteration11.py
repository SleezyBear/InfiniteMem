from llm_memory_lab.iteration11 import reuse_unchanged
from llm_memory_lab.iteration11_rules import compression_boundaries, policy_orders


def test_compression_combines_duplicate_mass_across_raw_atoms():
    semantic = {1: 0.95}
    semantic.update({seq: float(seq % 5) / 10 for seq in range(2, 27)})
    channels = {"bm25": {1: 1}, "anchors": {}, "semantic": semantic}
    scores = dict.fromkeys(semantic, 0.5) | {1: 0.9}
    boundaries = compression_boundaries(channels, scores, list(semantic))
    assert boundaries == dict.fromkeys(boundaries, 1)


def test_diverse_or_mixed_terminal_tie_is_preserved():
    semantic = {seq: seq / 100 for seq in range(1, 20)}
    channels = {"bm25": {1: 1}, "anchors": {}, "semantic": semantic}
    scores = dict.fromkeys(semantic, 0.5) | {1: 0.9}
    boundaries = compression_boundaries(channels, scores, list(semantic))
    assert boundaries == dict.fromkeys(boundaries, len(semantic))
    channels["anchors"][5] = 1
    channels["semantic"] = dict.fromkeys(semantic, 0.5)
    assert compression_boundaries(channels, scores, list(semantic)) == boundaries


def test_terminal_and_corroboration_guards_are_independent():
    semantic = dict.fromkeys(range(1, 10), 0.3)
    channels = {"bm25": {}, "anchors": {}, "semantic": semantic}
    scores = dict.fromkeys(semantic, 0.5) | {1: 0.9, 9: 0.3}
    assert compression_boundaries(channels, scores, list(semantic)) == {
        "compression": 1,
        "terminal": 9,
        "corroborated": 9,
    }
    del semantic[9]
    assert compression_boundaries(channels, scores, list(semantic)) == {
        "compression": 1,
        "terminal": 1,
        "corroborated": 8,
    }


def test_rescue_membership_is_independent_of_the_priority_choice():
    channels = {
        "bm25": {1: 1, 2: 0.01, 3: 0.01},
        "anchors": {},
        "semantic": {1: 0.4, 2: 0.2, 3: 0.6},
    }
    calibration = {
        "bm25": [0.1] * 10 + [0.8] * 10,
        "semantic": [0.5] * 20,
        "anchors": [1.0] * 20,
        "weights": {"bm25": 4, "semantic": 1, "anchors": 1},
    }
    prior = {
        "width_ratio": 1,
        "repetition_share": 0.25,
        "fusion_scale_control": {"cutoff_frozen_scores": 0.18},
    }
    orders = policy_orders(channels, calibration, prior, "corroborated")
    assert orders["control"] == [1]
    assert orders["rescue-original"] == [1, 2, 3]
    assert orders["rescue-tail"] == [1, 3, 2]
    assert set(orders["B"]) == set(orders["rescue-original"]) == set(orders["rescue-tail"])
    assert orders["combined-original"] == orders["rescue-original"]


def test_reuse_requires_sequence_equality_even_with_identical_membership():
    outcome = {"seeds": 2, "unrestricted": {}, "packed": {}}
    history = {n: outcome for n in ("control", "A", "B", "C")}
    same = dict.fromkeys((*history, "extra"), [1, 2])
    results, diffs, runs = reuse_unchanged(same, history)
    assert results["extra"] is outcome and runs == 0
    assert diffs["extra"]["admitted_B_membership_identical"]
    assert reuse_unchanged(same | {"extra": [2, 1]}, history) is None
