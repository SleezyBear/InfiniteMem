"""Exercise the experimental direct-capacity swap without model inference."""

import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

pytest.importorskip("numpy")
pytest.importorskip("onnxruntime")
pytest.importorskip("tokenizers")
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from iteration24_direct import (  # noqa: E402
    channel_choice,
    corroborated_exchanges,
    direct_pairs,
    select_groups,
)


def row(key, reason):
    return {"group": [key], "trigger": key, "reason": reason, "priority": "seed_exchange"}


def test_raw_signal_disagreement_keeps_incumbent():
    assert channel_choice("old", "new", [{"old": 0.3, "new": 0.4}])
    assert not channel_choice("old", "new", [{"old": 0.3, "new": 0.4}, {"old": 0.7, "new": 0.6}])
    assert not channel_choice("old", "new", [{"old": 0.3}, {"new": 0.4}])


def test_direct_candidates_must_fit_and_share_requested_terms():
    decisions = [row("a", "fits"), row("b", "fits"), row("x", "miss"), row("y", "miss")]
    costs = {"a": 2500, "b": 3250, "x": 2400, "y": 2400}

    def measure(ids):
        return 100 + sum(costs[k] for k in ids) + max(len(ids) - 1, 0)

    def source(text):
        return SimpleNamespace(message=SimpleNamespace(text=text))

    sources = {
        k: source(t)
        for k, t in (("a", "gold is rare"), ("b", "gold coins"), ("x", "gold bar"), ("y", "silver"))
    }
    channels = [{"a": 0.1, "b": 0.2, "x": 0.8, "y": 0.9}]
    tier = [([0, 1], [2, 3])]
    pairs = direct_pairs(
        decisions, tier, {"a", "b"}, SimpleNamespace(text="gold"), sources, channels, measure
    )
    assert pairs == [(0, 2)]
    groups = [("a",), ("b",), ("x", "y")]
    assert select_groups(groups, decisions, tier, pairs, "D") == [("a",), ("x", "y")]
    keep, applied = corroborated_exchanges(decisions, pairs, {"a": 2, "x": 3}, {"a", "b"}, measure)
    assert keep == {"b", "x"} and applied == [(0, 2)]
    assert corroborated_exchanges(decisions, pairs, {"a": 3, "x": 3}, {"a", "b"}, measure) == (
        {"a", "b"},
        [],
    )
