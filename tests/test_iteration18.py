"""Development regression tests for the subject diagnostic."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from iteration18 import FIXTURE, controlled, fixture_view  # noqa: E402
from iteration18_subject import assess  # noqa: E402

from llm_memory_lab.assembly import available_sources  # noqa: E402
from llm_memory_lab.iteration8 import read  # noqa: E402
from llm_memory_lab.store import Message  # noqa: E402


def demo(name):
    rows = read(FIXTURE)
    return next(row for row in rows if row["fold"] == "dev" and row["id"] == name)


def result(name, method="clause_reply"):
    return controlled(demo(name))["outcomes"][method]


def test_binds_fact_to_actor_and_keeps_reported_speech_uncertain():
    assert result("vendor-choice")["relations"] == {"1": "match", "2": "other", "3": "unknown"}
    assert result("two-presenters")["relations"] == {"1": "unknown", "2": "unknown", "3": "match"}


def test_competing_object_in_same_message_stays_separate():
    assert result("garage-van")["relations"] == {"1": "match", "2": "other", "3": "other"}


def test_event_and_event_date_are_not_inferred_from_message_date():
    for name in ("night-drill", "calendar-walk"):
        assert result(name)["relations"] == {"1": "match", "2": "other", "3": "unknown"}


def test_indirect_subject_uses_prior_explicit_reply_and_records_support():
    old = result("indirect-bag", "clause")
    linked = result("indirect-bag")
    assert old["relations"]["2"] == "unknown" and not old["support_recognized"]
    assert linked["relations"]["2"] == "match" and linked["support_recognized"] == ["1"]
    assert all(state == "unknown" for state in result("unlinked-it")["relations"].values())


def test_unresolved_second_subject_is_not_inferred():
    _, pool = fixture_view(demo("garage-van"))
    question = Message("q", "garage-van", "", "user", "Where did Nadia park the red van?")
    decisions, support = assess(question, available_sources(pool), replies=True)
    assert set(decisions.values()) == {"unknown"}
    assert not support
