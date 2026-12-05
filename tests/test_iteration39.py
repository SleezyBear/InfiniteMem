"""Exercise the conservative redundancy rule on controlled exchanges."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from iteration39_redundancy import assemble_redundancy, redundancy  # noqa: E402

from llm_memory_lab.assembly import assemble_provenance, available_sources  # noqa: E402
from llm_memory_lab.iteration12 import char_measure  # noqa: E402
from llm_memory_lab.memory import Bundle, Source, assemble  # noqa: E402
from llm_memory_lab.store import Message  # noqa: E402


def turn(n, text, *, role="user", episode="main", timestamp="2026-01-01", reply_to=None):
    return Source(n, Message(str(n), episode, timestamp, role, text, reply_to=reply_to))


def test_verbatim_echo_and_repeated_request_keep_original_attribution():
    request = "Could we move the site inspection to Thursday after lunch?"
    actual = "We moved it to Thursday because the inspector is away Wednesday."
    rows = [
        turn(1, request),
        turn(2, request),
        turn(3, actual),
        turn(4, f'You said: "{actual}"', role="assistant"),
    ]
    pool = {x.message.id: x for x in rows}
    assert redundancy([x.message for x in rows], pool, set()) == {
        "2": ("consecutive_verbatim_repeat", "1"),
        "4": ("attributed_verbatim_echo", "3"),
    }


def test_similar_events_updates_and_expanded_echo_are_preserved():
    state = "The inspection is booked for 9 AM at the warehouse."
    rows = [
        turn(1, state),
        turn(2, state, episode="other inspection"),
        turn(3, state, episode="other inspection", timestamp="2026-01-08"),
        turn(4, f'You said: "{state}" Bring the visitor pass.', role="assistant"),
        turn(5, "Actually it's 10 AM; the loading crew needs the first hour."),
        turn(6, "Thanks, I'll let the loading crew know.", role="assistant"),
    ]
    pool = {x.message.id: x for x in rows}
    assert redundancy([x.message for x in rows], pool, set()) == {}


def test_fallback_uses_freed_space_and_preserves_reply_support():
    courtesy = turn(1, "You're welcome! Happy to help. Have a good day!", role="assistant")
    identity = turn(2, "I mean the west-side branch.")
    dependent = turn(3, "It opens Friday.", reply_to="2")
    detail = turn(4, "Opening day pickup starts at noon.")
    question = turn(5, "When can I pick up my order?").message
    bundles = [Bundle(x, (), ()) for x in [courtesy, identity, dependent, detail]]
    pool = available_sources(bundles)
    measure = char_measure(question, pool)
    cap = measure({"1", "2", "3"})
    first = assemble(question, bundles, cap, measure=measure)
    baseline = assemble_provenance(question, bundles, cap, baseline=first, measure=measure)
    candidate, deferred = assemble_redundancy(
        question, bundles, cap, baseline=baseline, first=first, measure=measure
    )
    assert [x.id for x in baseline.evidence] == ["1", "2", "3"]
    assert [x.id for x in candidate.evidence] == ["2", "3", "4"]
    assert deferred == {"1": ("courtesy", None)}


def test_courtesy_parent_is_protected_and_deferred_turns_still_get_a_try():
    greeting = turn(1, "Hello!", role="assistant")
    dependent = turn(2, "That was the opening of the training call.", reply_to="1")
    courtesy = turn(3, "You're welcome.", role="assistant")
    oversized = turn(4, "An unrelated meeting took quite a long time. " * 200)
    question = turn(5, "Which call?").message
    bundles = [Bundle(x, (), ()) for x in [greeting, dependent, courtesy, oversized]]
    pool = available_sources(bundles)
    measure = char_measure(question, pool)
    cap = measure({"1", "2", "3"})
    first = assemble(question, bundles, cap, measure=measure)
    baseline = assemble_provenance(question, bundles, cap, baseline=first, measure=measure)
    candidate, deferred = assemble_redundancy(
        question, bundles, cap, baseline=baseline, first=first, measure=measure
    )
    assert candidate.evidence == baseline.evidence
    assert deferred == {"3": ("courtesy", None)}
