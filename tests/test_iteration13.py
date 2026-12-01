from llm_memory_lab.iteration13 import cell_summary, question_signals, transfer, vote_signature
from llm_memory_lab.iteration13_losses import witness


def test_question_cues_depend_only_on_current_text():
    _, signal = question_signals("What did we decide earlier?")
    assert signal[1:] == ("what", True, True)
    _, signal = question_signals("Which option works?")
    assert signal[1:] == ("which", False, False)


def test_calibrated_cells_ignore_source_identity_but_preserve_missing_paths():
    calibration = {"bm25": [0.0] * 20, "anchors": [0.5] * 20, "semantic": [0.7] * 20}
    first = {"bm25": {1: 0.1}, "anchors": {}, "semantic": {1: 0.3, 2: 0.4}}
    renamed = {"bm25": {15: 0.1}, "anchors": {}, "semantic": {19: 0.4, 15: 0.3}}
    assert vote_signature(first, calibration) == vote_signature(renamed, calibration)
    renamed["bm25"][19] = 0.0
    assert vote_signature(first, calibration) != vote_signature(renamed, calibration)


def test_mixed_cells_keep_both_cohorts_in_collision_counts():
    rows = [
        {"strict": strict, "signatures": {"shape": (key,)}}
        for strict, key in ((True, 1), (False, 1), (True, 2))
    ]
    summary = cell_summary(rows, "shape")
    assert summary["strict_in_mixed"] == summary["positive_in_mixed"] == 1
    assert summary["strict_in_strict_only_cells"] == 1


def test_development_pure_cell_can_be_mixed_on_exposed_validation():
    dev = [{"strict": True, "signatures": {"shape": (3,)}}]
    val = [{"strict": False, "signatures": {"shape": (3,)}}]
    assert transfer(dev, val, "shape") == {
        "strict_on_development_strict_only_signature": 0,
        "positive_on_development_strict_only_signature": 1,
    }


def test_exact_witness_accounts_for_parent_costs_and_unavailable_evidence():
    links = {"child": {"parent"}, "other": set(), "parent": set()}
    costs = {"child": 1, "other": 4, "parent": 5}
    measure = lambda ids: sum(costs[key] for key in ids)  # noqa: E731
    assert witness([["child", "other"]], links, measure) == (4, ["other"])
    assert witness([["child"], ["parent"]], links, measure) == (6, ["child", "parent"])
    assert witness([[]], links, measure) is None
    assert witness([["child"]], {"child": {"parent"}}, measure) is None
