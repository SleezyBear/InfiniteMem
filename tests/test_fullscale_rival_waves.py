from research.context_development.requirement_binding_fullscale import rival_conflicts, waves


def case(case_id, conversation, texts, question, gold_turns):
    history = [{"id": f"{conversation}:{i}", "conversation_id": conversation, "text": t}
               for i, t in enumerate(texts)]
    return ("retained", {
        "case_id": case_id, "history": history,
        "question": {"conversation_id": "sgd-service:Flights_3", "text": question},
        "accepted_selections": [[f"{conversation}:{i}" for i in gold_turns]],
    })


def cases():
    return [
        case("a", "sgd:1_1", ["Fly March 3rd please", "Booked"],
             "For the flight request with departure date March 3rd, what was the origin city?",
             [0]),
        case("b", "sgd:1_2", ["I leave on March 3rd", "Done"],
             "For the flight request with departure date March 3rd, what was the return date?",
             [0]),
        case("c", "sgd:1_3", ["Fly May 9th please", "Booked"],
             "For the flight request with departure date May 9th, what was the origin city?",
             [0]),
    ]


def test_rival_cases_conflict_and_v1_is_unchanged():
    conflict = rival_conflicts(cases())
    assert conflict["a"] == {"b"} and conflict["b"] == {"a"}
    assert "c" not in conflict
    assert len(waves(cases())) == 1


def test_rival_policy_separates_conflicting_cases_only():
    plan = waves(cases(), "rival")
    placement = {c["case_id"]: n for n, w in enumerate(plan) for _, c in w["cases"]}
    assert placement["a"] != placement["b"]
    assert len(plan) == 2
