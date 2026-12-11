import pytest

from research.context_development import score_frozen_qaconv, validate_qaconv
from research.context_selection.data import digest, read, write
from research.context_selector.data import witnesses


def test_population_requires_question_specific_originals(monkeypatch):
    monkeypatch.setattr(validate_qaconv, "TARGET", 1)
    turns = [
        {"id": "first", "speaker": "Speaker A", "text": "Did the appointment move?"},
        {"id": "second", "speaker": "Speaker B", "text": "It moved to Friday."},
        {"id": "third", "speaker": "Speaker B", "text": "I will order lunch."},
    ]
    items = [{
        "id": "tst-reviewed", "question": "Which day did the appointment move to?",
        "answers": ["Friday"], "QG": False, "article_full_id": ["thread"],
        "article_segment_id": "mail-segment",
    }]
    ordered, totals = validate_qaconv.source_candidates(
        items, {"thread": turns}, {"mail-segment": {"seg_dialog": turns}},
    )
    assert totals["eligible"] == 1
    with pytest.raises(ValueError, match="Missing source-only evidence review"):
        validate_qaconv.sample(ordered, {})
    reviewed = {"qaconv:tst-reviewed": {
        "reason": "The second turn refers to the appointment in the first turn.",
        "groups": [["first", "second"]],
    }}
    [case] = validate_qaconv.sample(ordered, reviewed)
    assert witnesses(case) == [frozenset({"qaconv:thread:first", "qaconv:thread:second"})]
    assert len(case["history"]) == 3


def test_frozen_replay_resumes_only_completed_histories(tmp_path, monkeypatch):
    runner = score_frozen_qaconv
    monkeypatch.setattr(runner, "TARGET", 2)
    monkeypatch.setattr(runner, "CountOnlyCapacity", lambda path: object())
    monkeypatch.setattr(runner, "feasibility", lambda cases, capacity: [])
    scored = []

    def fake_live_records(cases, capacity, weights, semantic_path):
        for case in cases:
            scored.append(case["case_id"])
            for arm, policy in sorted(runner.EXPECTED):
                repaired = case["case_id"] == "one" and policy == runner.HELD_OUT_POLICY
                yield {"id": case["case_id"], "arm": arm, "policy": policy,
                       "before_complete": False, "complete": repaired, "gains": repaired,
                       "losses": False, "candidate_has_witness": True,
                       "new_reply_omissions": [], "known_competitor_added": []}

    monkeypatch.setattr(runner, "live_records", fake_live_records)
    freeze, release = tmp_path / "freeze.json", tmp_path / "release"
    reviews, output = tmp_path / "reviews.json", tmp_path / "result.json"
    checkpoints = tmp_path / "checkpoints"
    write(freeze, {"pins": {}, "threshold": {"gains": 1, "losses": 0},
                   "candidate": "c", "attributed": "a", "keep": "k"})
    release_file = release / "release.json"
    released = {"freeze_sha256": digest(freeze), "pins": {}}
    write(release_file, released)
    write(reviews, {"freeze_sha256": digest(freeze), "release_sha256": digest(release_file),
                    "pins": {}})
    cases = output.with_suffix(".cases.json")
    write(cases, [{"case_id": "one", "family": "first"}, {"case_id": "two", "family": "second"}])
    write(output.with_suffix(".population.json"), {
        "pins": {str(p): digest(p) for p in (cases, reviews)}, "freeze_sha256": digest(freeze),
        "release": released, "cases": 2,
    })

    runner.score(freeze, release, reviews, output, checkpoints, limit=1)
    assert scored == ["one"]
    assert not output.exists()
    first = checkpoints / "001.json"
    saved = read(first)
    write(first, saved | {"freeze_sha256": "another freeze"})
    with pytest.raises(ValueError, match="different frozen evaluation"):
        runner.score(freeze, release, reviews, output, checkpoints)
    assert scored == ["one"]

    write(first, saved)
    runner.score(freeze, release, reviews, output, checkpoints)
    assert scored == ["one", "two"]
    result = read(output)
    assert result["passed"]
    assert len(result["records"]) == 2 * len(runner.EXPECTED)
