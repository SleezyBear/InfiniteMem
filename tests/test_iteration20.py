"""Regression coverage for the experimental anchor and dependency separation."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from iteration20 import restrict_pack, top_anchor  # noqa: E402

from llm_memory_lab.memory import Source  # noqa: E402
from llm_memory_lab.store import Message  # noqa: E402


def message(key, sequence, body):
    return Source(sequence, Message(key, "history", "", "user", body))


def test_automatic_anchor_abstains_on_exact_fused_tie():
    assert top_anchor([1, 2, 3], {1: 0.5, 2: 0.5, 3: 0.1}) == (None, "tied", [1, 2])
    assert top_anchor([2, 1], {2: 0.6, 1: 0.5}) == (2, "unique", [2])
    assert top_anchor([], {}) == (None, "empty", [])


def test_relationship_pack_drops_indivisible_dependency_group_if_too_large():
    question = Message("query", "query", "", "user", "What did that mean?")
    view = {
        "root": message("root", 1, "Context " * 780),
        "child": message("child", 2, "An explanation " * 40),
        "other": message("other", 3, "A smaller complete message."),
    }
    selected, chars = restrict_pack(question, view, ["child", "other"], {"child": {"root"}})
    assert selected == ["other"]
    assert chars < 6000


def test_overlapping_dependencies_keep_earlier_component_priority_and_chronology():
    question = Message("query", "query", "", "user", "What did that mean?")
    view = {
        "base": message("base", 1, "An earlier event." * 160),
        "extra": message("extra", 2, "A detail." * 300),
        "link": message("link", 3, "It was difficult." * 35),
    }
    selected, _ = restrict_pack(question, view, ["base", "extra", "link"], {"link": {"base"}})
    assert selected == ["base", "link"]
