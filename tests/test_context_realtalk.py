import json
from types import SimpleNamespace

from llm_memory_lab.store import Message
from research.context_development import validate_realtalk
from research.context_development.attribution import competing_accounts
from research.context_development.event_occurrences import event_scope


def test_parallel_experience_requires_adjacent_named_role_and_keeps_stock():
    originals = (
        Message("0", "session", "", "assistant", "What brought you here?", "speaker"),
        Message("1", "session", "", "user", "I moved because my lease ended."),
        Message("2", "session", "", "assistant", "My old lease ran out too.", "speaker"),
    )
    question = "Why did the second speaker move?"
    assert competing_accounts(question, originals, {1, 2}, {2}, originals) == {2}
    assert competing_accounts(question, originals, {1, 2}, set(), originals) == set()
    assert competing_accounts(question, originals, {2}, {2}, originals) == set()
    assert competing_accounts("Why did they move?", originals, {1, 2}, {2}, originals) == set()


def test_held_out_sampler_rejects_missing_original_evidence(tmp_path, monkeypatch):
    monkeypatch.setattr(validate_realtalk, "TARGET", 10)
    for i in range(10):
        document = {
            "conversation": {
                "session_2": [{"speaker": "Sam", "clean_text": "second day", "dia_id": "D2:1"}],
                "session_2_date_time": "2024-02-02",
                "session_1": [
                    {"speaker": "Pat", "text": "first day", "dia_id": "D1:1"},
                    {"speaker": "Sam", "blip_caption": "generated", "dia_id": "D1:2"},
                ],
                "session_1_date_time": "2024-02-01",
            },
            "qa": [
                {"question": f"What occurred during trip {i}?", "category": 1,
                 "evidence": ["D1:1; D2:1.", ""]},
                {"question": f"What was shown during trip {i}?", "category": 2,
                 "evidence": ["D1:2"]},
            ],
        }
        (tmp_path / f"Chat_{i + 1}.json").write_text(json.dumps(document), encoding="utf-8")
    cases, counts, hashes = validate_realtalk.sample(tmp_path)
    assert len(cases) == len(hashes) == 10
    assert counts["evidence_unavailable_as_original_text"] == 10
    assert all(len(case["groups"]) == 2 for case in cases)
    assert [m["text"] for m in cases[0]["history"]] == ["Pat: first day", "Sam: second day"]


def test_occurrence_scope_keeps_activity_and_speaker_together():
    question = Message("q", "thread", "", "user", "How many times did Pat visit the museum?")
    originals = (
        Message("0", "session", "", "user", "Pat: I visited the museum on Tuesday."),
        Message("1", "session", "", "assistant", "Sam: I visited the museum on Monday.", "speaker"),
        Message("2", "session", "", "user", "Pat: I visited the library on Sunday."),
        Message("3", "session", "", "user", "Pat: We visited the museum again on Friday."),
    )
    assert event_scope(SimpleNamespace(question=question, history=originals)) == {0, 3}
