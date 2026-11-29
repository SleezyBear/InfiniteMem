"""Offline comparison of all frozen and newly registered fixture directories."""

import json
from pathlib import Path

from .memory import POLICIES, PROTECTED_POLICY, SEMANTIC_POLICIES, RetrievalConfig
from .replay import run_suite
from .semantic import MiniLM

SUITES = {
    "original": Path("tests/fixtures"),
    "iteration2-development": Path("tests/fixtures/retrieval/development"),
    "iteration2-challenge": Path("tests/fixtures/retrieval/challenge"),
    "iteration3-development": Path("tests/fixtures/iteration3/development"),
    "iteration3-challenge": Path("tests/fixtures/iteration3/challenge"),
}
LABELS = ("BM25", "Anchors", "Graph", "Semantic", "Combined", "Adjacency+", "Semantic adjacency+")


def compare_iteration(output: Path, model_dir: Path, *, protected: bool = False) -> None:
    encoder = MiniLM(model_dir)
    summary = {}
    policies = tuple(policy for policy in POLICIES if protected or policy != PROTECTED_POLICY)
    labels = (*LABELS, "BM25-protected Combined") if protected else LABELS
    title = "Iteration 5" if protected else "Iteration 3"
    lines = [f"# {title} offline comparison", ""]
    for suite, fixtures in SUITES.items():
        rows = []
        summaries = []
        for policy in policies:
            report = run_suite(
                fixtures,
                output / suite / policy,
                RetrievalConfig(policy=policy),
                timing=False,
                encoder=encoder if policy in SEMANTIC_POLICIES else None,
            )
            rows.append(report["queries"])
            summaries.append(report["aggregate"])
        summary[suite] = dict(zip(policies, summaries, strict=True))
        lines.extend(
            [
                f"## {suite}",
                "",
                "| Policy | Groups | Complete memory | No-memory with evidence |"
                " Explicitly irrelevant | Unlabelled | Sources | Characters / UTF-8 bytes |",
                "|---|---:|---:|---:|---:|---:|---:|---:|",
            ]
        )
        for label, policy, stats in zip(labels, policies, summaries, strict=True):
            lines.append(
                f"| [{label}]({suite}/{policy}/replay.md) | {stats['groups_recovered']}/"
                f"{stats['groups_required']} | {stats['queries_with_all_groups']}/"
                f"{stats['queries_requiring_memory']} | {stats['no_memory_queries_with_evidence']}/"
                f"{stats['no_memory_queries']} | {stats['explicitly_irrelevant_count']} | "
                f"{stats['unlabelled_count']} | {stats['sources_selected']} | "
                f"{stats['context_characters']} / {stats['context_utf8_bytes']} |"
            )
        lines.extend(
            [
                "",
                "| Fixture / question | " + " | ".join(labels) + " |",
                "|---|" + "---:|" * len(labels),
            ]
        )
        for cases in zip(*rows, strict=True):
            first = cases[0]
            counts = []
            for case in cases:
                if (first["fixture"], first["query"]) != (case["fixture"], case["query"]):
                    raise ValueError("Policies evaluated different queries.")
                quality = case["quality"]
                total = len(quality["required_groups"])
                counts.append(
                    f"{len(quality['recovered_groups'])}/{total}"
                    if total
                    else f"extra {case['source_count']}"
                )
            lines.append(f"| {first['fixture']} / {first['query']} | " + " | ".join(counts) + " |")
        lines.append("")
    (output / "comparison.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    (output / "comparison.md").write_text("\n".join(lines), encoding="utf-8")
