"""Development-only regressions for the isolated relationship experiment."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import iteration19 as experiment  # noqa: E402


def demo(name, monkeypatch, tmp_path):
    monkeypatch.setattr(experiment, "OUT", tmp_path)
    row = next(row for row in experiment.read(experiment.FILES["histories"]) if row["id"] == name)
    assert row["fold"] == "dev"
    probe = next(row for row in experiment.read(experiment.FILES["probes"]) if row["id"] == name)
    return experiment.mock_run(row, probe, profile=False)["outcomes"]


def test_typed_relationship_recovers_clarification_without_breaking_dependency(
    monkeypatch, tmp_path
):
    result = demo("shorthand", monkeypatch, tmp_path)
    assert result["A"]["assembly"]["hits"] == result["B"]["assembly"]["hits"] == [0]
    assert result["C"]["paired_vs_A"] == {"gained": [1], "lost": [], "new_broken": []}
    assert result["B"]["link_targets"] == ["x"]
    assert result["C"]["link_targets"] == ["b"]
    assert result["C"]["counts"]["known_support_newly_packed"] == 1


def test_links_outside_pool_are_counted_without_delivering_them(monkeypatch, tmp_path):
    result = demo("commons", monkeypatch, tmp_path)
    assert result["C"]["outside_pool_targets"] == ["b"]
    assert result["C"]["outside_pool_new_groups"] == [0]
    assert result["A"]["packed_source_ids"] == result["C"]["packed_source_ids"]


def test_tied_anchor_abstains(monkeypatch, tmp_path):
    result = demo("unclear", monkeypatch, tmp_path)
    assert all(method["anchor"] is None for method in result.values())
    assert result["A"]["packed_source_ids"] == result["B"]["packed_source_ids"]
    assert result["A"]["packed_source_ids"] == result["C"]["packed_source_ids"]
