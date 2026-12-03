"""Check the fixed-tier diagnostics without running external histories."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from iteration21 import judge, rank_method, top_tier  # noqa: E402


def test_equal_scores_keep_all_tied_sources():
    assert top_tier([1, 2, 3], {1: 0.8, 2: 0.9, 3: 0.9}) == (2, 3)


def test_raw_and_link_refinements_preserve_fused_band():
    seeds = [1, 2, 3]
    args = (
        seeds,
        {1: 1.0, 2: 1.0, 3: 0.5},
        {
            "semantic": {1: 0.1, 2: 0.2, 3: 0.95},
            "bm25": {},
        },
        {1: {3}, 2: {1}, 3: set()},
    )
    assert rank_method("fused_raw_semantic", *args) == (2,)
    assert rank_method("fused_raw_bm25", *args) == (1, 2)
    assert rank_method("raw_semantic", *args) == (3,)
    assert rank_method("fixed_links", *args) == (1,)


def test_judge_credits_a_direct_answer_and_separates_known_wrong_from_unknown():
    out = judge(
        (1, 2, 3),
        {1: {4}, 2: set(), 3: set()},
        {1: {0}, 2: set(), 3: set(), 4: {1}},
        False,
        {"anchors": [], "direct": [1], "separate": [2], "other": [], "status": "answerable"},
    )
    assert out["gold_top"] == [0] and out["gold_reached"] == [0, 1]
    assert out["review"]["has_direct"] and out["review"]["incorrect"] == 1
    assert out["review"]["unjudged"] == 1
