"""Check that the experimental reservation stays conditional and intact."""
import sys
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from iteration61_packing import reserve  # noqa: E402

from llm_memory_lab.iteration12 import char_measure  # noqa: E402
from llm_memory_lab.memory import Source  # noqa: E402
from llm_memory_lab.store import Message  # noqa: E402


def fixture():
    q = Message("q", "query", "2026-01-01", "user", "When is my class?")
    p = {}
    for i, (key, value, parent) in enumerate(
        [
            ("old", "I booked the yoga studio class for 7 AM.", None),
            ("optional", "A discussion of unrelated content. " * 155, None),
            ("support", "The studio is referring to the same booking.", None),
            ("new", "I moved that booking to 6 PM.", "support"),
            ("separate", "My Monday painting class is at 6 PM.", None),
        ],
        1,
    ):
        p[key] = Source(i, Message(key, "thread", "2026-01-01", "user", value, reply_to=parent))
    return q, p


def test_reservation_keeps_old_new_and_exact_reply_parent():
    q, p = fixture()
    base = SimpleNamespace(evidence=[p[k].message for k in ("old", "optional")])
    cost = char_measure(q, p)
    selected, reason, mandatory = reserve(
        q, p, base, [["old"], ["optional"]], cost, [("old", "new", "support")]
    )
    assert reason == "reserved"
    assert mandatory == ["old", "support", "new"]
    assert selected == {"old", "support", "new"}


def test_no_reservation_when_only_the_newer_state_is_selected():
    q, p = fixture()
    base = SimpleNamespace(evidence=[p[k].message for k in ("new", "separate")])
    chosen, reason, required = reserve(
        q, p, base, [["new"], ["separate"]], char_measure(q, p),
        [("old", "new")],
    )
    assert chosen == {"new", "separate"}
    assert reason == "unchanged"
    assert required == []


def test_unavailable_correction_does_not_expand_the_pool():
    q, p = fixture()
    base = SimpleNamespace(evidence=[p["old"].message])
    chosen, reason, required = reserve(
        q, p, base, [["old"]], char_measure(q, p), [("old", "missing")]
    )
    assert chosen == {"old"}
    assert reason == "dependency_outside_pool"
    assert required == []
