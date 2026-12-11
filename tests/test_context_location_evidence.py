from types import SimpleNamespace

from llm_memory_lab.store import Message
from research.context_development.claim_preservation import retains_claims
from research.context_development.experienced_activity import activity_units
from research.context_development.explicit_fact_evidence import fact_units
from research.context_development.location_evidence import location_units
from research.context_development.semantic_evidence import explicit_support


def originals(turns):
    return [Message(f"source-{i}", session, stamp, role, text)
            for i, (session, stamp, role, text) in enumerate(turns)]


def test_location_reply_needs_an_original_clarification_from_the_same_session():
    turns = originals([
        ("session", "", "user", "I met my new colleague Morgan on Tuesday."),
        ("other", "", "assistant", "How did you find the bookstore?"),
        ("session", "", "assistant", "How did you and Morgan meet?"),
        ("session", "", "user", "It happened at the library."),
    ])
    question = "Where did Avery meet the new colleague Morgan?"
    selected = {"source-0"}
    assert len(location_units(question, turns, selected)) == 1
    assert location_units(question, turns, selected)[0][1] == (
        "source-0", "source-2", "source-3",
    )
    without_clarification = [turn for turn in turns if turn.id != "source-2"]
    assert location_units(question, without_clarification, selected) == []


def test_itinerary_reply_needs_the_requested_booking_date():
    turns = originals([
        ("trip", "2025-03-04", "user", "I bought train tickets to Lyon."),
        ("trip", "2025-03-04", "assistant", "Will you only stay there, or explore elsewhere?"),
        ("trip", "2025-03-04", "user", "I will also visit Marseille."),
    ])
    selected = {"source-0", "source-1"}
    assert location_units("Which country did Lee book tickets for in March 2025?", turns, selected)
    assert not location_units(
        "Which country did Lee book tickets for in April 2025?", turns, selected,
    )


def test_firsthand_food_constraint_needs_the_requested_demonstrated_speaker():
    turns = originals([
        ("shared", "", "assistant", "Hey Avery! I am allergic to raspberries."),
        ("shared", "", "user", "I can't have peanuts, so no satay for me."),
        ("elsewhere", "", "user", "I am also allergic to the tree pollen this week."),
    ])
    assert fact_units("What is Avery allergic to?", turns, set()) == [(1, ("source-1",))]
    assert fact_units("What is Robin allergic to?", turns, set()) == []
    assert fact_units("What is Avery allergic to?", turns, {"source-1"}) == []


def test_collective_constraints_require_a_named_participant_shared_with_the_incumbent():
    turns = originals([
        ("first", "", "assistant", "Hey Avery! What would you like for dinner?"),
        ("first", "", "user", "Hey Blake! I'm allergic to almonds."),
        ("second", "", "assistant", "Hey Avery! Have you tried that bakery?"),
        ("second", "", "user", "Hey Blake! I can't have wheat, so no bread for me."),
        ("other", "", "assistant", "Hey Avery! Would you like an apple?"),
        ("other", "", "user", "Hey Jordan! I am allergic to apples."),
    ])
    assert fact_units("What is Avery allergic to?", turns, {"source-1"}) == [
        (2, ("source-1", "source-3")),
    ]


def test_direct_preference_statement_is_preserved_over_related_description():
    frame = SimpleNamespace(
        question=Message("q", "music", "", "user", "Which group was Avery's favorite?"),
        history=originals([
            ("music", "", "user", "I went to the show last month. The venue was crowded."),
            ("music", "", "user", "If I had to pick a favorite, it would be that quartet."),
        ]),
        closure=frozenset,
    )
    assert explicit_support(frame, {0, 1}, (1, 1)) == {1}


def test_preservation_checks_direct_reports_in_the_requested_time():
    frame = SimpleNamespace(
        question=Message("q", "meal", "", "user", "How did Avery feel on May 3, 2025?"),
        history=originals([
            ("meal", "2025-05-01", "user", "I was happy with Monday's meal."),
            ("meal", "2025-05-03", "user", "I was disappointed with the meal."),
            ("meal", "2025-05-03", "assistant", "You are welcome. Change can be exciting."),
        ]),
        closure=frozenset,
    )
    assert not retains_claims(frame, {0, 1}, {0, 2})
    assert retains_claims(frame, {0, 1}, {1, 2})


def test_activity_offer_requires_the_users_earlier_participation():
    turns = originals([
        ("family", "", "assistant", "People can enjoy a family gathering at a game night."),
        ("family", "", "user", "I hope to organize a family gathering later in the year."),
        ("family", "", "user", "I hosted a family gathering last spring with a puzzle exchange."),
    ])
    question = "We're looking for suggestions for a memorable family gathering."
    assert activity_units(question, turns, {"source-0"})[0][1] == ("source-2",)
    assert activity_units(question, turns, {"source-2"}) == []
