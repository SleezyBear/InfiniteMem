"""Regression checks for the offline provenance experiment."""

import sys
from pathlib import Path

import pytest

from llm_memory_lab.memory import Source
from llm_memory_lab.store import Message

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from iteration52_selection import enrich, pack_units, render  # noqa: E402


def source(seq, text, role="user", conversation="a", reply_to=None):
    return Source(
        seq, Message(str(seq), conversation, f"2026-01-{seq:02d}", role, text, reply_to=reply_to)
    )


@pytest.fixture
def originals():
    intro = source(1, "Hi, my name is Alice.")
    wrong = source(2, "Hi, my name is Alice.", conversation="b")
    parent = source(3, "We moved the 7 AM registration to the evening event.", "assistant")
    direct = source(4, "I booked that one for 6 PM.", reply_to="3")
    question = source(5, "When is the registration?").message
    pool = {s.message.id: s for s in (intro, wrong, parent, direct)}
    names = {"1": "Alice", "2": "Jamie", "3": "Taylor", "4": "Alice"}
    return question, pool, {"4": direct}, names


def test_metadata_uses_only_exact_role_and_conversation_and_fits(originals):
    q, pool, baseline, names = originals
    selected = baseline | {"2": pool["2"]}
    metadata, blocked = enrich(q, selected, names, 6000, 7400)
    assert metadata == {"a": {"user": "Alice"}, "b": {"user": "Jamie"}}
    assert not blocked
    assert render(q, selected, metadata)[0] == [pool["2"].message, pool["4"].message]
    assert enrich(q, selected, names, render(q, selected, {})[1], 7400) == ({}, True)
    assert enrich(q, baseline | {"1": pool["1"]}, {"4": "Alice"}, 6000, 7400) == ({}, False)


def test_units_preserve_originals_and_do_not_add_cross_conversation_names(originals):
    q, pool, baseline, names = originals
    chosen, decisions = pack_units(q, pool, baseline, names, {"a": "Alice"}, {}, 6000, 7400)
    assert set(chosen) == {"1", "3", "4"}
    assert ("4", "reply", "placed", ["3"]) in decisions
    assert ("4", "identity", "placed", ["1"]) in decisions
    metadata, _ = enrich(q, baseline, names, 6000, 7400)
    combined, _ = pack_units(q, pool, baseline, names, {"a": "Alice"}, metadata, 6000, 7400)
    assert set(combined) == {"3", "4"}


def test_units_do_not_evict_or_guess_missing_parent(originals):
    q, pool, baseline, names = originals
    budget = render(q, baseline, {})[1]
    selected, decisions = pack_units(q, pool, baseline, names, {"a": "Alice"}, {}, budget, 7400)
    assert selected == baseline
    assert {x[2] for x in decisions} == {"space"}
    selected, decisions = pack_units(q, baseline, baseline, names, {}, {}, 6000, 7400)
    assert selected == baseline
    assert decisions == [("4", "reply", "unavailable", [])]
