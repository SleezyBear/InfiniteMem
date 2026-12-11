import numpy as np

from research.context_development.counterfactual_data import add_pair
from research.context_development.counterfactual_exchange_supervision import build
from research.context_development.counterfactual_scoped_supervision import (
    Request,
    candidates,
    make_case,
    same_question_prefix,
    verify,
)
from research.context_development.counterfactual_training import changed_membership_loss


def message(identity, text, role="user"):
    return {"id": identity, "role": role, "text": text}


def test_recollects_all_scoped_statements_and_accepts_equivalent_originals():
    history = [
        message("a", "I like classical music."),
        message("wrong_speaker", "I like silent films.", "assistant"),
        message("b", "I enjoy talking about music. I like restoring old cars."),
        message("c", "I like classical music."),
    ]
    request = Request("all", "user", "I like", "preference")
    case = make_case(history, (request,), "family", "session")
    assert case["accepted_selections"] == [["a", "b"], ["b", "c"]]
    assert verify(case, history)
    wrong = case | {"accepted_selections": [["a"]]}
    assert not verify(wrong, history)
    prefix = same_question_prefix(history, (request,), case, "family", "session")
    assert prefix["accepted_selections"] == [["a"]]
    assert prefix["question"]["text"] == case["question"]["text"]
    assert verify(prefix, history)


def test_distinguishes_a_reported_cause_from_a_direct_statement():
    from collections import Counter

    history = [
        message("reported", "I heard the show was canceled because the studio lost money."),
        message("direct", "I stopped watching the series because the new plot was confusing."),
    ]
    reasons = [r for r in candidates(history, Counter()) if r.mode == "causal_clause"]
    assert [r.cue for r in reasons] == ["I stopped watching the series because"]
    case = make_case(history, reasons, "family", "session")
    assert verify(case, history)
    assert case["accepted_selections"] == [["direct"]]


def test_counterfactual_does_not_treat_interchangeable_witness_as_necessary():
    history = [message(identity, identity) for identity in "abcd"]
    before = {"case_id": "before", "history": history,
              "accepted_selections": [["a", "b"], ["a", "c"]]}
    after = {"case_id": "after", "history": history,
             "accepted_selections": [["d", "b"], ["d", "c"]]}
    edges = []
    add_pair(edges, before, after, "same_history_changed_requirement")
    assert len(edges) == 1
    assert edges[0]["became_unnecessary"] == ["a"]
    assert edges[0]["became_necessary"] == ["d"]
    assert edges[0]["mass_delta"] == 0


def test_exchange_preserves_antecedent_and_declines_a_competing_answer():
    from collections import Counter

    first = message("a", "We were discussing films. Do you like old movies?")
    reply = message("b", "Yes, I do.", "assistant")
    history = [first, reply]
    [(case, prefix)] = build(history, "family", "session", Counter())
    assert case["accepted_selections"] == [["a", "b"]]
    assert case["supporting_originals"] == ["a"]
    assert prefix["accepted_selections"] == [["a"]]
    assert prefix["status"] == "insufficient"
    assert prefix["question"]["text"] == case["question"]["text"]

    repeated = [*history, first | {"id": "c"}, message("d", "Some of them.", "assistant")]
    assert build(repeated, "family", "session", Counter()) == []


def test_changed_membership_loss_requires_crossing_zero():
    transition = (np.array([1, 2]), np.array([1, 2]), np.array([1, 0]))
    before = np.array([-1.0, 1.0, 2.0], dtype="f")
    after = np.array([-1.0, 3.0, 1.0], dtype="f")
    loss, left, right = changed_membership_loss(before, after, transition)
    corrected, *_ = changed_membership_loss(
        np.array([-1.0, -1.0, 2.0], dtype="f"), after, transition,
    )
    assert corrected < loss
    assert left[1] > 0 and right[1] < 0
    assert left[2] == right[2] == 0
