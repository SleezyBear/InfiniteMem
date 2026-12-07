"""Verify that priority probes are permutations and keep independent lexical evidence."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from iteration57_priority import lexical_screen, priorities  # noqa: E402


def test_single_broad_term_screen_preserves_distinctive_evidence():
    channels = {"anchors": {3: 1.0}, "semantic": dict.fromkeys(range(1, 7), 0.25)}
    contributions = {
        1: {"like": -2.0},
        2: {"coffee": -4.0},
        3: {"like": -1.0},
        4: {"like": -1.0, "coffee": -0.5},
        5: {"like": -5.0},
        6: {},
    }
    assert list(
        lexical_screen(range(1, 7), channels, {"like": 40, "coffee": 3}, contributions)
    ) == [1]
    assert not lexical_screen(range(1, 7), channels, {"like": 40, "coffee": 40}, contributions)


def test_plateau_addresses_cross_fusion_order_and_combined_keeps_strong_slots():
    admission = [1, 2, 3, 4]
    channels = {
        "anchors": {4: 1.0},
        "semantic": {1: 0.21, 2: 0.39, 3: 0.30, 4: 0.26},
        "bm25": {1: 0.3, 3: 0.9},
    }
    fused = {1: 0.60, 2: 0.50, 3: 0.45, 4: 0.40}
    calibration = {"semantic": [0.5] * 20}
    terms = {1: {"like": -2.0}, 3: {"coffee": -7.0}}
    variants, flags = priorities(
        admission, fused, channels, calibration, {"like": 40, "coffee": 3}, terms
    )
    assert list(flags) == [1]
    assert variants["B_semantic_plateau"] == [2, 3, 1, 4]
    assert variants["E_exact_fused_ties"] == admission
    assert variants["D_combined"].index(3) == variants["C_weak_lexical"].index(3)
    assert variants["D_combined"].index(4) == variants["C_weak_lexical"].index(4)
    assert all(sorted(order) == admission for order in variants.values())
