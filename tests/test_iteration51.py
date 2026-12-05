"""Check experimental graph rules without loading any model or data."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from iteration51_parser import construct, frozen  # noqa: E402

from llm_memory_lab.store import Message  # noqa: E402


def frame(*, change=False):
    return frozen(
        {
            "content": ["record"],
            "subjects": [],
            "actions": ["schedule"],
            "objects": ["appointment"],
            "attributes": [],
            "anchors": ["id:#a123"],
            "cues": {
                "change": change,
                "correction": False,
                "reason": False,
                "reference": False,
                "negative": False,
            },
        }
    )


def test_explicit_record_and_revision_create_a_directed_link():
    history = [
        Message("old", "earlier", "", "user", "Record #A123 was scheduled at 7."),
        Message("new", "today", "", "user", "Rescheduled #A123 to 9."),
    ]
    links, _ = construct(history, {1: frame(), 2: frame(change=True)})
    assert links == [(2, 1, "supersedes", ["id:#a123"])]


def test_two_earlier_episodes_with_reused_reference_cause_abstention():
    history = [
        Message("old", "earlier", "", "user", "Record #A123 was scheduled at 7."),
        Message("other", "separate", "", "user", "Record #A123 was scheduled at 8."),
        Message("new", "today", "", "user", "Rescheduled #A123 to 9."),
    ]
    links, work = construct(history, {1: frame(), 2: frame(), 3: frame(change=True)})
    assert not links and work["ambiguous"] == 1
