from llm_memory_lab.store import Message
from research.context_development.factual_recall import factual_units, uses_factual_recall


def test_factual_scope_preserves_personal_and_ordinal_paths():
    assert uses_factual_recall("What decision did the committee confirm?")
    assert not uses_factual_recall("Can you suggest something for my party?")
    assert not uses_factual_recall("Who did the first speaker describe as kind?")


def test_selected_question_and_attributed_numeric_echo_form_one_unit():
    history = (
        Message("earlier", "meeting", "", "user", "Rosa: I have just checked the draft."),
        Message("question", "meeting", "", "assistant",
                "Dane: Are you 100% sure this is the same draft?", model="human speaker: Dane"),
        Message("answer", "meeting", "", "user", "Rosa: 100%"),
    )
    offers = factual_units("How sure was Rosa about the same draft?", history, {"question"})
    assert [pair for _, pair in offers] == [("question", "answer")]


def test_confirmation_cannot_cross_an_intervening_question():
    history = (
        Message("question", "meeting", "", "user", "Do we still have two rooms reserved?"),
        Message("interrupt", "meeting", "", "assistant", "Did you email the venue?", model="a"),
        Message("answer", "meeting", "", "user", "Yes."),
    )
    assert factual_units("Are the rooms still reserved?", history, {"question"}) == []
