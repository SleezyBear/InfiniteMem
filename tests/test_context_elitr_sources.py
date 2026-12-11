import json
from zipfile import ZipFile

import pytest

from research.context_development.elitr_sources import dialogue_acts, reviewed_cases, source_review
from research.context_selector.data import witnesses


def test_elitr_transcript_inherits_author_and_keeps_original_line_ids():
    turns = dialogue_acts(
        "Opening noise\n\n(PERSON4) Can we use Tuesday?\nIt would suit me.\n(PERSON7) Yes.\n",
        "elitr:meeting",
    )
    assert [turn["id"] for turn in turns] == [
        "elitr:meeting:L1", "elitr:meeting:L3", "elitr:meeting:L4", "elitr:meeting:L5",
    ]
    assert [turn["role"] for turn in turns] == ["assistant", "user", "user", "assistant"]
    assert turns[0]["model"] == "human speaker: unattributed"
    assert turns[2]["text"] == "PERSON4: It would suit me."
    assert turns[-1]["model"] == "human speaker: PERSON7"


def test_elitr_source_review_prioritizes_multisection_and_checks_full_history(tmp_path):
    questions, transcripts = tmp_path / "questions.zip", tmp_path / "transcripts.zip"

    def entry(identity, position, question):
        return {"id": identity, "answer-position": position, "question-type": "what",
                "question": question, "groundtruth-answer": "What the authors recorded"}

    with ZipFile(questions, "w") as archive:
        archive.writestr("data/elitr-bench-qa_dev.json", json.dumps({
            "split": "dev", "meetings": [{"id": "meeting1", "questions": [
                entry(1, "B", "What was initially agreed?"),
                entry(2, "S", "What changed during the meeting?"),
            ]}],
        }))
        archive.writestr("data/elitr-bench-qa_test2.json", json.dumps({
            "split": "test2", "meetings": [{"id": "meeting2", "questions": [
                entry(1, "E", "What is the decision?"),
            ]}],
        }))
    with ZipFile(transcripts, "w") as archive:
        archive.writestr("english/dev/meeting1/transcript_MAN1_annot00.txt",
                         "(PERSON1) " + "A longer detail. " * 440)
        archive.writestr("english/test2/meeting2/transcript_MAN1_annot00.txt",
                         "(PERSON1) A short meeting.")

    class TestCapacity:
        limit = 8064

        def exact(self, question, sources, selected):
            return 9000

    selected, histories, totals = source_review(questions, transcripts, TestCapacity())
    assert [row["case_id"] for row in selected] == ["elitr:meeting1:2", "elitr:meeting1:1"]
    assert list(histories) == ["elitr:meeting1"]
    assert totals["history_within_an_allowance"] == 1


def test_elitr_review_uses_only_original_ids_from_the_registered_history():
    history = dialogue_acts("(PERSON1) The launch is on Friday.\n(PERSON2) Confirmed.", "meeting")
    candidate = {"case_id": "meeting:2", "family": "meeting", "question": "When is the launch?",
                 "answer_position": "S", "source_split": "dev"}
    histories = {"meeting": {"originals": history}}
    with pytest.raises(ValueError, match="Missing source-only review"):
        reviewed_cases([candidate], histories, {}, target=1)

    with pytest.raises(ValueError, match="Invalid source obligation"):
        reviewed_cases([candidate], histories, {"meeting:2": {
            "groups": [["other_meeting:L1"]], "reason": "The decision and confirmation.",
        }}, target=1)

    [case] = reviewed_cases([candidate], histories, {"meeting:2": {
        "groups": [["meeting:L1", "meeting:L2"]], "reason": "The decision and confirmation.",
    }}, target=1)
    assert witnesses(case) == [frozenset({"meeting:L1", "meeting:L2"})]
