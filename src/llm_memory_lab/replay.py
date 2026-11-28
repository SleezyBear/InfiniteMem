"""Offline transcript replay, evidence scoring, and timing reports."""

import json
from dataclasses import asdict
from pathlib import Path
from random import Random
from statistics import median
from tempfile import TemporaryDirectory
from time import perf_counter_ns

from .memory import VERSION, Assembly, RetrievalConfig, assemble, retrieve
from .store import Message, MessageStore

HISTORY_SIZES = (250, 2500)
WARM_REPEATS = 15
DISTRACTOR_SEED = 20261128


def elapsed_ms(start: int) -> float:
    return (perf_counter_ns() - start) / 1_000_000


def score_evidence(evidence: list[Message], groups: list[dict], irrelevant_ids: list[str]) -> dict:
    included = {message.id for message in evidence}
    relevant = {source_id for group in groups for source_id in group["any_of"]}
    irrelevant = set(irrelevant_ids)
    recognized = included & relevant
    irrelevant_included = included & irrelevant
    annotated = recognized | irrelevant_included
    recovered = [
        {"id": group["id"], "matched_ids": sorted(included.intersection(group["any_of"]))}
        for group in groups
        if included.intersection(group["any_of"])
    ]
    recovered_ids = {group["id"] for group in recovered}
    return {
        "required_groups": groups,
        "recovered_groups": recovered,
        "missing_groups": [group for group in groups if group["id"] not in recovered_ids],
        "explicitly_irrelevant_included": sorted(irrelevant_included),
        "unlabelled_included": sorted(included - relevant - irrelevant),
        "precision_on_included_labels": (
            len(recognized) / len(annotated) if irrelevant and annotated else None
        ),
    }


def _validate_labels(query: dict, prior_ids: set[str]) -> None:
    groups = query["groups"]
    group_ids = {group["id"] for group in groups}
    if len(group_ids) != len(groups) or any(not group["any_of"] for group in groups):
        raise ValueError(f"Query {query['id']!r} has duplicate or empty evidence groups.")
    relevant = {source_id for group in groups for source_id in group["any_of"]}
    irrelevant = set(query.get("irrelevant", []))
    if relevant & irrelevant or (relevant | irrelevant) - prior_ids:
        raise ValueError(f"Query {query['id']!r} has conflicting or non-historical labels.")


def _evaluate(store: MessageStore, question: Message, query: dict, config: RetrievalConfig) -> dict:
    start = perf_counter_ns()
    with store.snapshot() as db:
        retrieved = retrieve(db, question, config)
    retrieval_ms = elapsed_ms(start)
    start = perf_counter_ns()
    assembled: Assembly = assemble(question, retrieved.bundles, config.max_context_chars)
    assembly_ms = elapsed_ms(start)
    candidates = [
        {"id": candidate.source.message.id, "bm25": candidate.score}
        for candidate in retrieved.candidates
    ]
    selected = [bundle.seed.message.id for bundle in retrieved.bundles]
    expansions = [
        {"from": bundle.seed.message.id, "to": item.source.message.id, "reason": item.reason}
        for bundle in retrieved.bundles
        for item in bundle.expansions
    ]
    return {
        "query": query["id"],
        "algorithm": VERSION,
        "configuration": asdict(config),
        "terms": retrieved.terms,
        "candidates": candidates,
        "selected_ids": selected,
        "selection_reasons": {source_id: "bm25_top_k" for source_id in selected},
        "expansion_links": expansions,
        "included_ids": [message.id for message in assembled.evidence],
        "context_json": assembled.context_json,
        "size": {
            "characters": assembled.characters,
            "utf8_bytes": assembled.utf8_bytes,
            "model_tokens": None,
        },
        "limits": {
            "candidate_cap_excluded_matches": retrieved.candidate_cap_reached,
            "top_k_excluded_ids": [candidate["id"] for candidate in candidates[len(selected) :]],
            "expansion_limits": {
                bundle.seed.message.id: bundle.limited
                for bundle in retrieved.bundles
                if bundle.limited
            },
            "budget_overflow": assembled.over_budget,
            "budget_omitted_ids": assembled.omitted_ids,
            "budget_excluded_seed_bundles": assembled.budget_excluded_seeds,
        },
        "empty_retrieval_reason": retrieved.empty_reason,
        "fallback_reason": None,
        "quality": score_evidence(assembled.evidence, query["groups"], query.get("irrelevant", [])),
        "timings_ms": {"retrieval": retrieval_ms, "assembly": assembly_ms},
    }


def replay_fixture(path: Path, config: RetrievalConfig) -> list[dict]:
    fixture = json.loads(path.read_text(encoding="utf-8"))
    messages = [Message(**record) for record in fixture["transcript"]]
    positions = {message.id: index for index, message in enumerate(messages)}
    if len(positions) != len(messages):
        raise ValueError(f"Fixture {path.stem!r} repeats a transcript source ID.")
    queries = fixture["queries"]
    if not queries or len({query["id"] for query in queries}) != len(queries):
        raise ValueError(f"Fixture {path.stem!r} needs distinct evaluation query IDs.")
    queries = sorted(queries, key=lambda query: positions[query["at"]])
    results = []
    cursor = 0
    with TemporaryDirectory(prefix="infinitemem-replay-") as directory:
        store = MessageStore(Path(directory) / "replay.sqlite3")
        for query in queries:
            position = positions[query["at"]]
            question = messages[position]
            if question.role != "user":
                raise ValueError("Evaluation questions must be user messages.")
            _validate_labels(query, {message.id for message in messages[:position]})
            start = perf_counter_ns()
            if position > cursor:
                store.ingest(messages[cursor:position])
            ingest_ms = elapsed_ms(start)
            cursor = position
            result = _evaluate(store, question, query, config)
            result.update(fixture=path.stem, records_available=position)
            result["timings_ms"]["ingestion_indexing"] = ingest_ms
            results.append(result)
    return results


def aggregate(results: list[dict]) -> dict:
    evaluated = [row for row in results if row["quality"]["required_groups"]]
    empty = [row for row in results if not row["quality"]["required_groups"]]
    recovered = sum(len(row["quality"]["recovered_groups"]) for row in evaluated)
    required = sum(len(row["quality"]["required_groups"]) for row in evaluated)
    complete = sum(not row["quality"]["missing_groups"] for row in evaluated)
    return {
        "groups_recovered": recovered,
        "groups_required": required,
        "evidence_group_recall": recovered / required if required else None,
        "queries_with_all_groups": complete,
        "queries_requiring_memory": len(evaluated),
        "all_groups_query_fraction": complete / len(evaluated) if evaluated else None,
        "no_memory_queries": len(empty),
        "no_memory_queries_with_evidence": sum(bool(row["included_ids"]) for row in empty),
        "misses": [
            {
                "fixture": row["fixture"],
                "query": row["query"],
                "missing_groups": [group["id"] for group in row["quality"]["missing_groups"]],
            }
            for row in evaluated
            if row["quality"]["missing_groups"]
        ],
    }


def _distractors(count: int) -> list[Message]:
    rng = Random(DISTRACTOR_SEED)
    subjects = ("orchard", "violin", "ceramics", "weather", "garden", "bicycle", "bread")
    details = ("a spare part", "a short delay", "a workshop", "a new schedule", "a cost estimate")
    return [
        Message(
            f"noise-{index}",
            f"side-thread-{index // 10}",
            "2030-01-01T00:00:00Z",
            "user",
            f"The {rng.choice(subjects)} update mentions {rng.choice(details)}. Note {index}.",
        )
        for index in range(count)
    ]


def measure(config: RetrievalConfig) -> list[dict]:
    results = []
    for size in HISTORY_SIZES:
        evidence = Message(
            "sample-evidence",
            "timing",
            "2030-01-02T00:00:00Z",
            "user",
            "The North station schedule conflicts with evening classes.",
        )
        records = [*_distractors(size - 1), evidence]
        update = Message(
            "sample-update",
            "timing",
            "2030-01-03T00:00:00Z",
            "user",
            "The North station schedule now includes a later train.",
            reply_to=evidence.id,
        )
        question = Message(
            "sample-question",
            "timing",
            "2030-01-04T00:00:00Z",
            "user",
            "What is the North station schedule?",
        )
        with TemporaryDirectory(prefix="infinitemem-timing-") as directory:
            store = MessageStore(Path(directory) / "timing.sqlite3")
            start = perf_counter_ns()
            store.ingest(records)
            initial_ms = elapsed_ms(start)
            start = perf_counter_ns()
            store.ingest([update])
            incremental_ms = elapsed_ms(start)
            samples = []
            for _ in range(1 + WARM_REPEATS):
                start = perf_counter_ns()
                with store.snapshot() as db:
                    retrieve(db, question, config)
                samples.append(elapsed_ms(start))
        results.append(
            {
                "initial_records": size,
                "incremental_records": 1,
                "distractor_seed": DISTRACTOR_SEED,
                "initial_ingestion_indexing_ms": initial_ms,
                "incremental_ingestion_indexing_ms": incremental_ms,
                "first_retrieval_ms": samples[0],
                "warm_retrieval_samples_ms": samples[1:],
                "warm_retrieval_median_ms": median(samples[1:]),
            }
        )
    return results


def _markdown(report: dict) -> str:
    summary = report["aggregate"]
    lines = [
        "# Offline memory replay",
        "",
        "## Suite quality",
        "",
        f"Recovered {summary['groups_recovered']}/{summary['groups_required']} required groups.",
        f"All groups recovered for {summary['queries_with_all_groups']}/"
        f"{summary['queries_requiring_memory']} queries requiring memory.",
        f"Returned evidence for {summary['no_memory_queries_with_evidence']}/"
        f"{summary['no_memory_queries']} no-memory queries.",
        "",
        "| Fixture / query | Groups recovered | Missing groups | Irrelevant IDs included |",
        "|---|---:|---|---|",
    ]
    for row in report["queries"]:
        quality = row["quality"]
        required = len(quality["required_groups"])
        recovered = f"{len(quality['recovered_groups'])}/{required}" if required else "No memory"
        missing = ", ".join(group["id"] for group in quality["missing_groups"]) or "None"
        irrelevant = ", ".join(quality["explicitly_irrelevant_included"]) or "None"
        lines.append(
            f"| {row['fixture']} / {row['query']} | {recovered} | {missing} | {irrelevant} |"
        )
    lines.extend(
        [
            "",
            "Counts measure the exact serialized payload. Model token counts are unavailable.",
            "",
        ]
    )
    for row in report["queries"]:
        details = {key: value for key, value in row.items() if key != "context_json"}
        lines.extend(
            [
                f"## {row['fixture']} / {row['query']}",
                "",
                "~~~json",
                json.dumps(details, ensure_ascii=False, indent=2),
                "~~~",
                "",
                "Exact proposed context",
                "",
                "~~~json",
                row["context_json"],
                "~~~",
                "",
            ]
        )
    if report["timing"]:
        lines.extend(
            [
                "## Offline timing",
                "",
                "Each size has one initial indexing batch, one record ingested incrementally, "
                f"one first retrieval, and {WARM_REPEATS} subsequent retrievals.",
                "Each retrieval opens a fresh read connection and uses normal OS caching.",
                "",
                "| Records | Indexing (ms) | Increment (ms) | First (ms) | Warm median (ms) |",
                "|---:|---:|---:|---:|---:|",
            ]
        )
        for sample in report["timing"]:
            lines.append(
                f"| {sample['initial_records']} | {sample['initial_ingestion_indexing_ms']:.3f} | "
                f"{sample['incremental_ingestion_indexing_ms']:.3f} | "
                f"{sample['first_retrieval_ms']:.3f} | {sample['warm_retrieval_median_ms']:.3f} |"
            )
        lines.append("")
    return "\n".join(lines)


def run_suite(fixtures: Path, output: Path, config: RetrievalConfig, *, timing: bool) -> dict:
    paths = sorted(fixtures.glob("*.json"))
    if not paths:
        raise ValueError(f"No replay fixtures found in {fixtures}.")
    results = [result for path in paths for result in replay_fixture(path, config)]
    report = {
        "algorithm": VERSION,
        "configuration": asdict(config),
        "aggregate": aggregate(results),
        "queries": results,
        "timing": measure(config) if timing else [],
    }
    output.mkdir(parents=True, exist_ok=True)
    (output / "replay.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    (output / "replay.md").write_text(_markdown(report), encoding="utf-8")
    return report
