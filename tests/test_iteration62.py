"""Verify conditional tentative packing stays bounded and can decline early offers."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from iteration62_replay import tentative  # noqa: E402

from llm_memory_lab.iteration12 import char_measure  # noqa: E402
from llm_memory_lab.memory import Source  # noqa: E402
from llm_memory_lab.store import Message  # noqa: E402


def make(messages):
    q = Message("q", "query", "", "user", "When is the class?")
    pool = {
        k: Source(i, Message(k, "conversation", "", "user", body, reply_to=parent))
        for i, (k, body, parent) in enumerate(messages, 1)
    }
    return pool, char_measure(q, pool)


def test_unselected_earlier_state_never_activates():
    chosen, events = tentative(["selected"], [("unselected", "candidate", None)])
    assert chosen == {"selected"}
    assert events == []


def test_tentative_move_preserves_native_reply_parent():
    pool, size = make([
        ("old", "Class starts at 7 AM.", None),
        ("optional", "a" * 5400, None),
        ("new", "Class moved to 6 PM.", "support"),
        ("support", "I mean the class in Queen Anne.", None),
    ])
    selected, events = tentative(
        ["old", "optional"], [("old", "new", None)], pool, [["old"], ["optional"]], size,
    )
    assert selected == {"old", "new", "support"}
    assert events[0]["status"] == "accepted"


def test_tentative_offer_can_fail_and_never_changes_other_accepted_units():
    pool, size = make([
        ("optional", "a" * 5400, None),
        ("old", "Class starts at 7 AM.", None),
        ("new", "Class moved to 6 PM. " + ("b" * 300), None),
    ])
    selected, events = tentative(
        ["optional", "old"], [("old", "new", None)], pool, [["optional"], ["old"]], size,
    )
    assert selected == {"old", "optional"}
    assert events[0]["status"] == "no_room_at_offer"
