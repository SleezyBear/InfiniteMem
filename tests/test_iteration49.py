"""Check recursive selection with deterministic synthetic scores."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from iteration49_graph import distances, traverse  # noqa: E402


def test_shorter_low_streak_reopens_node_for_an_alternate_branch():
    edges = {
        1: {2: None, 3: None},
        2: {4: None},
        3: {5: None},
        4: {6: None},
        5: {4: None},
        6: {7: None, 2: None},
    }
    high = {1, 3, 5, 7}
    visit, selected, work, _ = traverse(
        edges, [1], lambda _, node: node in high, 3, high.__contains__
    )
    assert visit == set(range(1, 8))
    assert selected == high
    assert work["reopens"] == 1
    assert work["terminations"] >= 1


def test_missing_scores_are_neither_low_votes_nor_confirmed_high_nodes():
    edges = {1: {2: None}, 2: {3: None}, 3: {4: None}, 4: {5: None}}
    scores = {1: True, 2: False, 3: None, 4: False, 5: True}
    visited, chosen, counters, _ = traverse(
        edges, [1], lambda _, n: scores[n], 2, lambda n: scores[n] is True
    )
    assert visited == {1, 2, 3, 4}
    assert chosen == {1}
    assert counters["missing_events"] == 1
    assert counters["low_events"] == 2
    assert distances(edges, [1])[5] == 4
