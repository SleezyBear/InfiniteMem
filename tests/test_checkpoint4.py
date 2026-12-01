import pytest
from test_assembly import source

from llm_memory_lab.checkpoint4_eval import POLICIES, Evidence, aggregate_panel, judge_delivery
from llm_memory_lab.iteration8_threshold_eval import Labels


def case(*, hits=(), sources=10, seeds=10):
    measurement = {
        "hits": list(hits),
        "sources": sources,
        "broken_dependencies": [],
        "irrelevant": 0,
        "irrelevant_chars": 0,
    }
    return {
        "seeds": seeds,
        "pre": measurement,
        "packed": measurement | {"chars": 200, "bytes": 200, "omitted": 0},
    }


def setup():
    roster = {"one": {"source": "fixture", "strict": False, "growth25000": True, "groups": 1}}
    measured = {"one": {"milliseconds": dict.fromkeys(POLICIES, 10), "peak_bytes": 100_000_000}}
    policies = dict.fromkeys(POLICIES, case()) | {"corrected": case(hits=[0], sources=2, seeds=2)}
    return roster, measured, policies


def test_positive_fixture_passes_all_frozen_gates():
    roster, measured, policies = setup()
    report, private = aggregate_panel(roster, [("one", policies)], ["one"], measured)
    assert report["decision"] == "passed"
    assert report["growth_reductions"] == {"direct": 0.8, "expanded": 0.8}
    assert private and all("one" == entry[0] for entry in private)


def test_no_reports_from_duplicate_or_incomplete_inventories():
    roster, measured, policies = setup()
    with pytest.raises(ValueError, match="Incomplete case roster"):
        aggregate_panel(roster, [], ["one"], measured)
    with pytest.raises(ValueError, match="Unexpected case"):
        aggregate_panel(roster, [("one", policies)] * 2, ["one"], measured)
    with pytest.raises(ValueError, match="Incomplete frozen resource"):
        aggregate_panel(roster, [("one", policies)], ["one", "two"], measured)


def test_one_paired_loss_cannot_be_hidden_by_other_gains():
    roster, measured, policies = setup()
    roster["two"] = roster["one"] | {"growth25000": False}
    loss = policies | {"control": case(hits=[0]), "corrected": case()}
    result, _ = aggregate_panel(roster, [("one", policies), ("two", loss)], ["one"], measured)
    assert result["decision"] == "failed"
    assert result["paired"]["control"]["packed_lost"] == 1


def test_absent_growth_stratum_prevents_an_unqualified_pass():
    roster, measured, policies = setup()
    roster["one"]["growth25000"] = False
    result, _ = aggregate_panel(roster, [("one", policies)], ["one"], measured)
    assert result["decision"] == "unevaluable"
    assert result["conditions"]["growth25000"] is None


def test_engine_evidence_is_joined_to_labels_only_by_the_separate_judge():
    parent, child = source(1, "Reason"), source(2, "Decision", reply_to="1")
    outcome = Evidence(("2",), ("1", "2"), ("2",), 400, 400, 1, 1)
    labels = Labels([["2"]], dependencies=(("2", "1"),))
    result = judge_delivery(outcome, [parent.message, child.message], labels)
    assert result["packed"]["hits"] == [0]
    assert result["packed"]["broken_dependencies"] == [["2", "1"]]
    with pytest.raises(ValueError, match="out-of-scope"):
        judge_delivery(outcome, [child.message], labels)
