"""Checks for the experimental ordering, preservation and dependency semantics."""

import sys
from pathlib import Path

from llm_memory_lab.memory import Bundle, Expansion, Source
from llm_memory_lab.store import Message

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import iteration55_packing as packing  # noqa: E402
from iteration53_wire import Wire  # noqa: E402


def source(seq, identity, text, parent=None):
    return Source(seq, Message(identity, "thread", "", "user", text, reply_to=parent))


def test_direct_candidates_get_room_before_optional_neighbor(monkeypatch):
    fixed = source(1, "fixed", "The fact already retained.")
    optional = source(2, "neighbor", "optional " * 50)
    direct = source(3, "seed", "Current answer.")
    wire = Wire(
        Message("q", "q", "", "user", "Question?"),
        {s.message.id: s for s in (fixed, optional, direct)},
    )
    limit = wire.measure({"fixed", "neighbor"})[0]
    monkeypatch.setattr(packing, "CAP", limit)
    chosen, events = packing.direct_first(
        wire,
        [Bundle(fixed, (Expansion(optional, "adjacency_after"),), ()), Bundle(direct, (), ())],
        {"fixed"},
        audit=True,
    )
    assert chosen == {"fixed", "seed"}
    assert [(e["phase"], e["trigger"], e["result"]) for e in events] == [
        ("direct", "seed", "accepted"),
        ("structural", "neighbor", "capacity"),
    ]


def test_unaffordable_or_unavailable_parent_does_not_stop_next_candidate(monkeypatch):
    parent = source(1, "support", "required support " * 80)
    too_big = source(2, "dependent", "Late answer.", "support")
    missing = source(3, "missing-parent", "Reply to unavailable source.", "missing")
    subsequent = source(4, "next", "Independent evidence.")
    pool = {s.message.id: s for s in (parent, too_big, missing, subsequent)}
    wire = Wire(Message("q", "q", "", "user", "Question?"), pool)
    monkeypatch.setattr(packing, "CAP", wire.measure({"dependent", "next"})[0])
    chosen, events = packing.direct_first(
        wire, [Bundle(s, (), ()) for s in (too_big, missing, subsequent)], set(), audit=True
    )
    assert chosen == {"next"}
    assert events[0]["unit"] == ["dependent", "support"]
    assert [event["result"] for event in events] == ["capacity", "no_valid_parent", "accepted"]


def test_parent_admission_is_atomic_and_remains_in_original_order():
    parent = source(1, "support", "Original.")
    child = source(2, "dependent", "Clarification.", "support")
    wire = Wire(Message("q", "q", "", "user", "Question?"), {"support": parent, "dependent": child})
    chosen, events = packing.direct_first(wire, [Bundle(child, (), ())], set(), audit=True)
    assert chosen == {"support", "dependent"}
    assert events[0]["added"] == ["dependent", "support"]
    assert [r[0] for r in wire.render(chosen)[0]["messages"]] == [1, 2]
