import json

import pytest

from llm_memory_lab.iteration8 import (
    gold_args,
    gold_cost,
    load_scenarios,
    materialize,
    register,
    report,
)
from llm_memory_lab.iteration8_external import Dialogue, lufy_rows, partition, rumba_rows
from llm_memory_lab.iteration8_nolima import DocumentStore, Specification, document_units
from llm_memory_lab.iteration8_nolima import materialize as document_history
from llm_memory_lab.store import Message


def jsonl(path, records):
    path.write_text("".join(json.dumps(record) + "\n" for record in records), encoding="utf-8")
    return path


def test_starter_growth_is_nested_and_labels_cannot_change_stored_messages():
    rows = {row["id"]: row for row in load_scenarios()}
    row = rows["pump-calibration"]
    small, question, groups, *_ = materialize(row, "growth-250")
    medium, repeated_question, repeated_groups, *_ = materialize(row, "growth-2500")
    assert len(small) == 250 and len(medium) == 2500
    assert medium[:250] == small
    assert question == repeated_question and groups == repeated_groups
    relabeled = {**row, "groups": [[1]], "irrelevant": [0, 2, 3]}
    assert materialize(relabeled, "growth-250")[:2] == (small, question)
    assert gold_cost(*gold_args(materialize(rows["inspection-releases"], "base"))) > 6000


def test_unfrozen_validation_outcomes_are_rejected(tmp_path):
    rows = load_scenarios()
    plan = register(tmp_path, rows)
    family = next(row["id"] for row in rows if row["p"] == "B")
    path = tmp_path / "synthetic" / family / "base.json"
    path.parent.mkdir(parents=True)
    path.write_text("{}", encoding="utf-8")
    with pytest.raises(ValueError, match="before a freeze"):
        report(tmp_path, rows, plan)


def test_rumba_excludes_evidence_at_the_cutoff_and_deduplicates(tmp_path):
    conversation = [
        {
            "session_idx": index,
            "session_datetime": f"2024-01-0{index}T08:00:00Z",
            "conversation": [{"role": "user", "message": f"Exact source {index}\n"}],
        }
        for index in (1, 2)
    ]
    base = {
        "conversation_idx": 10,
        "user_id": "p",
        "question": "Where was the costume?",
        "question_date": "2024-01-02T08:00:00Z",
        "conversation": conversation,
    }
    sample = [
        {**base, "id": "a", "evidence": [1]},
        {**base, "id": "b", "evidence": [2]},
        {**base, "id": "c", "evidence": [1]},
    ]
    [dialogue] = rumba_rows(jsonl(tmp_path / "rumba.jsonl", sample))
    assert [q.status for q in dialogue.queries] == [
        "eligible",
        "missing_or_outside_history",
        "duplicate_question_in_dialogue",
    ]
    assert dialogue.queries[0].scope == 1
    assert dialogue.messages[0].text == "Exact source 1\n"


def test_lufy_does_not_repair_missing_evidence_from_another_conversation(tmp_path):
    base = {"user_name": "Human", "assistant_name": "Persona", "conversation_date": "2024-01-01"}
    turns = jsonl(
        tmp_path / "turns.jsonl",
        [
            {**base, "conversation_id": 1, "turn_id": "0", "role": "system", "content": "Prompt"},
            {
                **base,
                "conversation_id": 1,
                "turn_id": "1",
                "role": "assistant",
                "content": "Answer",
            },
            {**base, "conversation_id": 2, "turn_id": "2", "role": "user", "content": "Other"},
        ],
    )
    qa = jsonl(
        tmp_path / "qa.jsonl",
        [
            {
                **base,
                "conversation_id": 1,
                "question": f"Question {ref}?",
                "evidence_turn_ids": [ref],
            }
            for ref in ("0", "1", "2")
        ],
    )
    first, second = lufy_rows(turns, qa)
    assert first.messages[0].model is None
    assert [q.status for q in first.queries] == [
        "missing_or_ambiguous_turn",
        "eligible",
        "missing_or_ambiguous_turn",
    ]
    original = first.messages[0]
    overlapping = Dialogue("different", "third", "overlap", [original], {original.id: "oth"}, [])
    split = partition([first, second, overlapping])
    assert split[first.identity] == split[second.identity] == split[overlapping.identity]


def test_document_adapter_preserves_source_units_and_disallows_inference(tmp_path):
    raw = "A bright opening.\r\n  The next paragraph.\nLast line "
    units = list(document_units(raw, size=23))
    releases = {
        "release": [
            {
                "id": "1234",
                "tests": {"t": {"input_args": ["carpenter"]}},
                "character_set": ["Sam"],
                "needle": "{CHAR} is the {1}.",
                "questions": {"onehop": "Who works with wood?"},
                "distractors": {"onehop": "The {1}'s tools are sharp."},
            }
        ]
    }
    spec = Specification("release", "1234", "t", "onehop", 0, 0, 1)
    messages, question, evidence = document_history(spec, releases, [units])
    assert messages[1].id == evidence and messages[1].text == "Sam is the carpenter."
    assert "".join(message.text for message in messages if message.text in units) == raw
    assert all(m.role == "document" and m.reply_to is None for m in messages)
    assert "Sam" not in question.text
    store = DocumentStore(tmp_path / "documents.sqlite3")
    store.ingest(messages)
    assert store.messages(messages[0].conversation_id) == messages
    with pytest.raises(ValueError, match="retrieval-only"):
        store._start_answer(Message.new("test", "user", "Ask the language model"))
