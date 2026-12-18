import pytest

pytest.importorskip("torch")

from research.context_development.counterfactual_verified_scale import audited_pairs  # noqa: E402
from research.context_development.requirement_value_swap import comparison, groups  # noqa: E402


def message(dialogue, turn, text):
    return {"id": f"sgd:{dialogue}:{turn}", "conversation_id": f"sgd:{dialogue}",
            "timestamp": f"2025-01-01T00:00:{turn:02d}Z", "role": "user", "text": text,
            "model": None, "reply_to": None}


HISTORY = [message("1_00001", 0, "I'm flying to Chicago on the 4th."),
           message("1_00001", 1, "From Phoenix."),
           message("1_00002", 0, "I'm flying to Denver on the 9th."),
           message("1_00002", 1, "From Boston.")]


def case(case_id, value, primary, other, gold):
    return {"case_id": case_id, "family": "fam", "status": "sufficient",
            "source_dialogues": [primary, other], "source_service": "Flights_1",
            "source_row": f"sgd:{primary}:destination_city-origin_city",
            "question": {"id": case_id + "-q", "conversation_id": "sgd-service:Flights_1",
                         "timestamp": "", "role": "user", "model": None, "reply_to": None,
                         "text": "Use what I said in that conversation. For the flight request "
                                 f"with departure date {value}, what were the final "
                                 "destination city and origin city?"},
            "history": HISTORY, "accepted_selections": [gold], "required_facts": gold,
            "supporting_originals": [], "verified_distractors": [], "verified_unnecessary": []}


def test_same_history_rows_that_differ_only_in_identifying_value_pair_up():
    a = case("a", "the 4th", "1_00001", "1_00002", ["sgd:1_00001:0", "sgd:1_00001:1"])
    b = case("b", "the 9th", "1_00002", "1_00001", ["sgd:1_00002:0", "sgd:1_00002:1"])
    unrelated = case("c", "the 4th", "1_00001", "1_00002", ["sgd:1_00001:0"]) | {
        "history": HISTORY[:2] + HISTORY[3:]}
    found = groups([a, b, unrelated])
    assert len(found) == 1
    (members,) = found.values()
    assert set(members) == {"1_00001", "1_00002"}


def test_value_swap_comparison_moves_evidence_between_dialogues_and_passes_audit():
    a = case("a", "the 4th", "1_00001", "1_00002", ["sgd:1_00001:0", "sgd:1_00001:1"])
    b = case("b", "the 9th", "1_00002", "1_00001", ["sgd:1_00002:0", "sgd:1_00002:1"])
    edge = comparison(a, b)
    assert edge["became_necessary"] == ["sgd:1_00002:0", "sgd:1_00002:1"]
    assert edge["became_unnecessary"] == ["sgd:1_00001:0", "sgd:1_00001:1"]
    approved, audit = audited_pairs([a, b], [edge])
    assert approved == [edge], audit
