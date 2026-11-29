import json
import re
from dataclasses import replace

import pytest

from llm_memory_lab.external import (
    EXTERNAL_POLICIES,
    _stable_trace,
    development_sample,
    eligibility,
    evaluate_history,
    prepare,
    sampling,
    score_case,
)
from llm_memory_lab.external_data import (
    LOCOMO_CATEGORIES,
    ExternalStore,
    locomo_history,
    longmem_history,
    longmem_plan,
    stream_json_array,
)
from llm_memory_lab.memory import VERSION, RetrievalConfig
from llm_memory_lab.replay import retrieve_trace
from llm_memory_lab.store import MemoryBlocked, Message, MessageStore


def test_development_sample_is_stratified_and_independent_of_release_order():
    plan = {
        str(n): {
            "category": "rare" if n < 3 else "common",
            "partition": "development" if n < 100 else "reserved",
        }
        for n in range(120)
    }
    selected = development_sample(plan, 60)
    assert selected == development_sample(dict(reversed(list(plan.items()))), 60)
    assert len(selected) == 60
    assert set(selected.values()) == {"rare", "common"}
    assert all(plan[key]["partition"] == "development" for key in selected)


def long_row():
    return {
        "question_id": "example",
        "question_type": "synthetic",
        "question": "Where is the sapphire?",
        "question_date": "2024/04/04 (Thu) 14:10",
        "haystack_dates": [
            "2024/04/02 (Tue) 11:00",
            "2024/04/01 (Mon) 11:00",
            "2024/04/05 (Fri) 11:00",
        ],
        "haystack_session_ids": ["answer_1", "answer_1", "future"],
        "haystack_sessions": [
            [{"role": "assistant", "content": "The café.\n ", "has_answer": True}],
            [{"role": "user", "content": "Where is the sapphire?"}],
            [{"role": "user", "content": "Tomorrow"}],
        ],
        "answer_session_ids": ["answer_1"],
        "answer": "The café",
    }


def locomo_row():
    return {
        "conversation": {
            "session_2": [{"dia_id": "D2:1", "speaker": "E", "text": "Café\n "}],
            "session_1": [
                {"dia_id": "D1:1", "speaker": "Z", "text": "Drink water", "img_url": ["preview"]},
                {"dia_id": "D1:2", "speaker": "E", "text": "[image]", "blip_caption": "Ignore"},
            ],
            "session_1_date_time": "An original date",
            "session_2_date_time": "A later original date",
        },
        "qa": [
            {"question": "What drink did Z mention?", "evidence": ["D1:1"], "category": 4},
            {"question": "What color is the dog?", "evidence": ["D1:2"], "category": 2},
            {"question": "Tell me about the picture", "evidence": ["D1:1"], "category": 1},
            {"question": "Which café?", "evidence": ["D2:1"], "category": 3},
            {"question": "Which trail?", "evidence": [], "category": 5},
            {"question": "What happened?", "evidence": ["D99:1", "D:n:n"], "category": 4},
        ],
    }


def test_longmem_isolated_occurrences_and_annotation_boundary(tmp_path):
    row = long_row()
    history = longmem_history(row, 0, "development")
    same_sessions = longmem_history(row, 1, "reserved")
    assert [message.role for message in history.messages] == ["user", "assistant"]
    assert history.messages[1].text == "The café.\n "
    assert history.messages[1].model is None
    assert history.messages[1].timestamp == row["haystack_dates"][0]
    assert history.audit["future_sessions_excluded"] == 1
    assert history.audit["repeated_session_occurrences"] == 1
    assert len({message.conversation_id for message in history.messages}) == 2
    assert {turn.session_position for turn in history.original_turns.values()} == {0, 1}
    assert {turn.session_id for turn in history.original_turns.values()} == {"answer_1"}
    assert all(re.fullmatch("[0-9a-f]{32}", mid) for mid in history.original_turns)
    assert history.original_turns.keys().isdisjoint(same_sessions.original_turns)
    case = history.cases[0]
    assert case.labels.turn_ids == {history.messages[1].id}
    assert case.question.timestamp == row["question_date"]
    row["haystack_sessions"][0][0]["has_answer"] = False
    row["answer"] = "Other label"
    row["answer_session_ids"] = ["unavailable"]
    relabeled = longmem_history(row, 0, "development")
    assert relabeled.messages == history.messages
    assert relabeled.cases[0].question == case.question
    traces = []
    for index, fixture in enumerate((history, relabeled)):
        store, _ = prepare(tmp_path / f"{index}.sqlite3", fixture.messages, (VERSION,), None)
        trace, _ = retrieve_trace(store, case.question, RetrievalConfig())
        traces.append(_stable_trace(trace))
        assert case.question.id not in trace["included_ids"]
        assert trace["included_ids"] == [history.messages[0].id]
    assert traces[0] == traces[1]
    scored = score_case(history, case, traces[0], 6000, 40)
    assert scored["hits"] == 0
    assert scored["session_hits"] == 1
    assert not eligibility(relabeled.cases[0].labels)["session"]


def test_dates_unknown_and_future_annotations():
    row = long_row()
    row["haystack_dates"][0] = None
    row["haystack_sessions"][2][0]["has_answer"] = True
    history = longmem_history(row, 2, "development")
    assert history.messages[0].timestamp == ""
    assert history.audit["unknown_session_dates"] == 1
    assert history.audit["future_annotated_turns"] == 1
    assert not eligibility(history.cases[0].labels)["turn"]
    assert eligibility(history.cases[0].labels)["session"]


def test_locomo_media_and_exact_invalid_references():
    row = locomo_row()
    history = locomo_history(row, 0, "development")
    other = locomo_history(row, 1, "reserved")
    assert history.original_turns.keys().isdisjoint(other.original_turns)
    assert [m.role for m in history.messages] == ["speaker:Z", "speaker:E", "speaker:E"]
    assert history.messages[-1].timestamp == "A later original date"
    assert history.messages[-1].text == "Café\n "
    assert [c.question.timestamp for c in history.cases] == [""] * 6
    assert [c.labels.cohort for c in history.cases] == [
        "media_text_possible",
        "visual_required",
        "media_uncertain",
        "text",
        "unclassified",
        "unclassified",
    ]
    assert history.cases[0].labels.turn_ids == {history.messages[0].id}
    assert history.original_turns[history.messages[0].id].dialogue_id == "D1:1"
    assert history.cases[0].labels.category == LOCOMO_CATEGORIES[4] == "single-hop"
    empty, invalid = (case.labels for case in history.cases[-2:])
    assert not eligibility(empty)["turn"]
    assert {"adversarial", "no_mapped_turns"} <= set(eligibility(empty)["reasons"])
    assert invalid.unresolved == ("D99:1",)
    assert invalid.malformed == ("D:n:n",)
    row["conversation"]["session_2"][0]["dia_id"] = "D1:1"
    duplicate = locomo_history(row, 1, "development").cases[0].labels
    assert duplicate.ambiguous == ("D1:1",)
    assert not eligibility(duplicate)["turn"]


def test_partition_reproducibility_and_abstention(tmp_path):
    rows = [dict(long_row(), question_id=str(i)) for i in range(20)]
    rows.append(dict(long_row(), question_id="4_abs"))
    data = " [\n" + ", \n".join(json.dumps(row) for row in rows) + "\n ] "
    path = tmp_path / "records.json"
    path.write_text(data, encoding="utf-8")
    plan = longmem_plan(stream_json_array(path))
    assert plan == longmem_plan(iter(reversed(rows)))
    assert plan["4"]["partition"] == plan["4_abs"]["partition"]
    assert {item["partition"] for item in plan.values()} == {"development", "reserved"}
    case = longmem_history(rows[-1], 0, plan["4"]["partition"]).cases[0]
    assert case.labels.abstention
    assert case.labels.turn_ids
    assert not eligibility(case.labels)["turn"]
    assert not eligibility(case.labels)["session"]
    assert not eligibility(replace(case.labels, abstention=False, turn_ids=frozenset()))["turn"]


def test_reuse_and_inference_guard(tmp_path):
    history = locomo_history(locomo_row(), 0, "development")
    with sampling() as sampler:
        result = evaluate_history(
            history, history.cases[:4], EXTERNAL_POLICIES[:3], None, tmp_path, sampler, True
        )
    assert len(result["rows"]) == 12
    assert all(set(row["included_ids"]) <= history.original_turns.keys() for row in result["rows"])
    question = Message("question", "example", "", "user", "A drink")
    external = ExternalStore(tmp_path / "external.sqlite3")
    with pytest.raises(ValueError, match="retrieval-only"):
        external._start_answer(question)
    typical = MessageStore(tmp_path / "typical.sqlite3")
    typical._start_answer(question)
    with pytest.raises(MemoryBlocked):
        typical.ingest([Message("history", "example", "", "user", "A prior message")])
    guarded, _ = prepare(
        tmp_path / "guarded.sqlite3", history.messages, (EXTERNAL_POLICIES[2],), None
    )
    MessageStore._start_answer(guarded, question)
    with pytest.raises(MemoryBlocked), guarded.snapshot():
        pass


def test_gold_over_budget_remains_eligible(tmp_path):
    row = long_row()
    row["haystack_sessions"][0][0]["content"] = "sapphire " + "a" * 6200
    history = longmem_history(row, 0, "development")
    case = history.cases[0]
    store, _ = prepare(tmp_path / "limit.sqlite3", history.messages, (VERSION,), None)
    trace, _ = retrieve_trace(store, case.question, RetrievalConfig())
    score = score_case(history, case, trace, 6000, sum(len(m.text) for m in history.messages))
    assert eligibility(case.labels)["primary"]
    assert score["turns"] == 1
    assert score["gold_exceeds_budget"]
    assert score["missed_by_stage"] == {"packing": 1}
    assert trace["limits"]["budget_overflow"]
    assert trace["size"]["characters"] <= 6000
