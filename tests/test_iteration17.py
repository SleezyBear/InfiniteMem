"""Regression checks for the isolated Iteration 17 priority experiment."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from iteration17_priority import interpret, order  # noqa: E402

from llm_memory_lab.assembly import assemble_provenance  # noqa: E402
from llm_memory_lab.memory import Bundle, Source  # noqa: E402
from llm_memory_lab.store import Message  # noqa: E402


def item(index, text, *, episode="recorded", parent=None, timestamp="", role="user"):
    message = Message(str(index), episode, timestamp, role, text, reply_to=parent)
    return Bundle(Source(index, message), (), ())


def query(text, **kwargs):
    return item(0, text, episode="query", **kwargs).seed.message


def classify(question, pool):
    before, after, responsive = order(question, pool, interpret(question))
    assert set(before) == set(after)
    return before, after, responsive


def test_same_pump_topic_requests_different_facts():
    pool = [
        item(1, "We discussed the pump inspections on Monday."),
        item(2, "We moved the pump because the floor was flooding."),
        item(3, "The pump was moved to Bay 4."),
    ]
    _, reason, _ = classify(query("Why did the team move the pump?"), pool)
    _, location, _ = classify(query("Where did the team move the pump?"), pool)
    assert reason[0][1] == "2"
    assert location[0][1] == "3"


def test_linked_reason_inherits_scope_and_enters_with_its_parent():
    pool = [
        item(1, "News and schedules. " * 280),
        item(2, "The team moved the pump."),
        item(3, "Because the floor was flooding.", parent="2"),
    ]
    question = query("Why did the team move the pump?")
    _, priority, responsive = classify(question, pool)
    assert responsive == {"2", "3"}
    baseline = assemble_provenance(question, pool, 6000)
    packed = assemble_provenance(question, pool, 6000, fallback_priority=priority)
    assert {m.id for m in baseline.evidence} == {"1"}
    assert {m.id for m in packed.evidence} == {"2", "3"}
    assert any(m.text == pool[-1].seed.message.text for m in packed.evidence)


def test_indirect_question_uses_a_reply_and_leaves_unresolved_context_in_order():
    pool = [item(1, "Maintenance notice."), item(2, "Because the water rose.")]
    text = "Why was it moved?"
    old, new, responsive = classify(query(text), pool)
    assert old == new and not responsive
    _, new, responsive = classify(query(text, parent="2"), pool)
    assert new[0][1] == "2" and responsive == {"2"}


def test_explicit_date_and_attribution_constrain_promotion():
    pool = [
        item(1, "Because the pump leaked.", timestamp="2025-03-02T12:00", role="assistant"),
        item(2, "Because the pump was loud.", timestamp="2025-03-01T12:00", role="user"),
        item(3, "Because the pump was broken.", timestamp="2025-03-01T12:00", role="assistant"),
    ]
    question = query("Why did you say the pump moved on 2025-03-01?")
    _, ranked, responsive = classify(question, pool)
    assert ranked[0][1] == "3" and responsive == {"3"}


def test_arithmetic_signal_does_not_change_candidate_membership():
    pool = [item(1, "Archived totals"), item(2, "An unrelated note")]
    literal = query("Calculate 20 + 5.")
    referential = query("Calculate 20 + 5, then apply the adjustment we discussed earlier.")
    assert interpret(literal).supplied_arithmetic
    assert not interpret(referential).supplied_arithmetic
    assert not interpret(query("What is the history on 2025-03-01?")).supplied_arithmetic
    assert classify(literal, pool)[0] == classify(literal, pool)[1]
