"""Offline transcript replay, evidence scoring, and timing reports."""

import json
from dataclasses import asdict, replace
from hashlib import sha256
from pathlib import Path
from random import Random
from shutil import copyfile
from statistics import median
from tempfile import TemporaryDirectory
from time import perf_counter_ns

from .derived import Encoder
from .experimental import EXTRA_LIMIT, indexes_for, retrieve_for_policy
from .memory import (
    ADDITIVE_EXPERIMENT,
    ANCHOR_CANDIDATE_CAP,
    ANCHOR_LIMIT,
    ANCHOR_VERSION,
    PROTECTED_POLICY,
    VERSION,
    Assembly,
    Bundle,
    RetrievalConfig,
    assemble,
    broad_expression,
    retrieve,
)
from .retrieval_diagnostics import diagnose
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


def retrieve_trace(
    store: MessageStore,
    question: Message,
    config: RetrievalConfig,
    *,
    profile: dict | None = None,
    bundle_capture: list[Bundle] | None = None,
) -> tuple[dict, Assembly]:
    start = perf_counter_ns()
    with store.snapshot() as db:
        retrieved = retrieve_for_policy(db, question, config, store.derived, profile=profile)
    if bundle_capture is not None:
        bundle_capture.extend(retrieved.bundles)
    retrieval_ms = elapsed_ms(start)
    start = perf_counter_ns()
    assembled: Assembly = assemble(question, retrieved.bundles, config.max_context_chars)
    assembly_ms = elapsed_ms(start)
    candidates = [
        {"id": candidate.source.message.id, "bm25": candidate.score}
        for candidate in retrieved.candidates
    ]
    selected = [bundle.seed.message.id for bundle in retrieved.bundles]
    paths = [
        {
            "name": "broad",
            "fts_expression": broad_expression(retrieved.terms),
            "cap": config.candidate_cap,
            "count": len(candidates),
            "candidates": candidates,
            "saturated": retrieved.candidate_cap_reached,
        }
    ]
    paths.extend(
        {
            "name": path.name,
            "fts_expression": path.expression,
            "cap": path.cap,
            "count": len(path.candidates),
            "saturated": path.saturated,
            "candidates": [{"id": item.source.message.id} for item in path.candidates],
        }
        for path in retrieved.anchor_paths
    )
    semantic = retrieved.semantic_path
    if semantic is not None:
        paths.append(
            {
                "name": "semantic",
                "fts_expression": "",
                "cap": semantic.cap,
                "count": len(semantic.candidates),
                "saturated": semantic.saturated,
                "candidates": [
                    {"id": item.source.message.id, "cosine": item.score, "source_span": item.span}
                    for item in semantic.candidates
                ],
            }
        )
    provenance = {
        source_id: [
            path["name"]
            for path in paths
            if any(candidate["id"] == source_id for candidate in path["candidates"])
        ]
        for source_id in selected
    }
    expansions = [
        {
            "from": bundle.seed.message.id,
            "to": item.source.message.id,
            "reason": item.reason,
            **({"association": item.evidence} if item.evidence else {}),
        }
        for bundle in retrieved.bundles
        for item in bundle.expansions
    ]
    trace = {
        "algorithm": config.policy,
        "derived_profile": json.loads(store.derived.profile) if store.derived else None,
        "configuration": asdict(config),
        "terms": retrieved.terms,
        "candidates": candidates,
        "candidate_paths": paths,
        "selected_ids": selected,
        "selection_reasons": {
            source_id: "reserved_anchor_slot"
            if source_id == retrieved.anchor_seed_id
            else "semantic_slot"
            if source_id in retrieved.semantic_seed_ids
            else "bm25_top_k"
            for source_id in selected
        },
        "seed_provenance": provenance,
        "anchor_state": retrieved.anchor_state,
        "anchor_limits": (
            {"max_anchors": ANCHOR_LIMIT, "candidates_per_anchor": ANCHOR_CANDIDATE_CAP}
            if retrieved.anchor_state != "disabled"
            else None
        ),
        "expansion_links": expansions,
        "expansion_count": len({link["to"] for link in expansions} - set(selected)),
        "included_ids": [message.id for message in assembled.evidence],
        "source_count": len(assembled.evidence),
        "context_json": assembled.context_json,
        "size": {
            "characters": assembled.characters,
            "utf8_bytes": assembled.utf8_bytes,
            "model_tokens": None,
        },
        "limits": {
            "candidate_cap_excluded_matches": retrieved.candidate_cap_reached,
            "top_k_excluded_ids": [
                candidate["id"] for candidate in candidates if candidate["id"] not in selected
            ],
            "anchor_limit_saturated": retrieved.anchor_limit_saturated,
            "extra_expansion_allowance": EXTRA_LIMIT if retrieved.graph_work_ms is not None else 0,
            "extra_expansion_saturated": retrieved.extra_limit_saturated,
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
        "timings_ms": {
            "retrieval": retrieval_ms,
            "assembly": assembly_ms,
            "broad_candidate_generation": retrieved.broad_work_ms,
            "anchor_candidate_generation": retrieved.anchor_work_ms,
            "semantic_candidate_generation": retrieved.semantic_work_ms,
            "extra_traversal": retrieved.graph_work_ms,
        },
    }
    if config.policy == PROTECTED_POLICY and candidates:
        trace["protected_broad_id"] = candidates[0]["id"]
    if config.policy == ADDITIVE_EXPERIMENT:
        lexical = list(dict.fromkeys(item["id"] for item in candidates))[:2]
        trace["additive_broad_ids"] = lexical
        for source_id in selected:
            if source_id in lexical:
                trace["selection_reasons"][source_id] = "preserved_broad"
            elif (
                source_id not in retrieved.semantic_seed_ids
                and source_id != retrieved.anchor_seed_id
            ):
                trace["selection_reasons"][source_id] = "combined_seed"
    return trace, assembled


def _evaluate(
    store: MessageStore,
    question: Message,
    query: dict,
    config: RetrievalConfig,
    paired_assembler=None,
) -> dict:
    bundles = [] if paired_assembler is not None else None
    trace, assembled = retrieve_trace(store, question, config, bundle_capture=bundles)
    result = {
        "query": query["id"],
        **trace,
        "quality": score_evidence(assembled.evidence, query["groups"], query.get("irrelevant", [])),
    }
    if paired_assembler is not None:
        decisions = []
        packed = paired_assembler(
            question, bundles, config.max_context_chars, baseline=assembled, decisions=decisions
        )
        result["paired_assembly"] = {
            "included_ids": [source.id for source in packed.evidence],
            "source_count": len(packed.evidence),
            "size": {
                "characters": packed.characters,
                "utf8_bytes": packed.utf8_bytes,
                "model_tokens": None,
            },
            "quality": score_evidence(
                packed.evidence, query["groups"], query.get("irrelevant", [])
            ),
            "context_json": packed.context_json,
            "omitted_ids": packed.omitted_ids,
            "limits": {
                **trace["limits"],
                "budget_overflow": packed.over_budget,
                "budget_omitted_ids": packed.omitted_ids,
                "budget_excluded_seed_bundles": packed.budget_excluded_seeds,
            },
            "decisions": decisions,
        }
    return result


def replay_fixture(
    path: Path,
    config: RetrievalConfig,
    *,
    diagnostics: bool = False,
    encoder: Encoder | None = None,
    paired_assembler=None,
) -> list[dict]:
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
        indexes = indexes_for(config.policy, encoder)
        store = MessageStore(Path(directory) / "replay.sqlite3", indexes)
        if indexes is not None:
            store.rebuild_derived()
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
            result = _evaluate(store, question, query, config, paired_assembler)
            result.update(fixture=path.stem, records_available=position)
            result["selected_history_fraction"] = (
                result["source_count"] / position if position else 0
            )
            result["seed_history_fraction"] = (
                len(result["selected_ids"]) / position if position else 0
            )
            quality = result["quality"]
            quality["complete_question"] = (
                not quality["missing_groups"] if quality["required_groups"] else None
            )
            result["timings_ms"]["ingestion_indexing"] = ingest_ms
            if diagnostics:
                with store.snapshot() as db:
                    result["gold_diagnostics"] = diagnose(db, result, config)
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
        "explicitly_irrelevant_count": sum(
            len(row["quality"]["explicitly_irrelevant_included"]) for row in results
        ),
        "unlabelled_count": sum(len(row["quality"]["unlabelled_included"]) for row in results),
        "sources_selected": sum(row["source_count"] for row in results),
        "context_characters": sum(row["size"]["characters"] for row in results),
        "context_utf8_bytes": sum(row["size"]["utf8_bytes"] for row in results),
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


def _timed_retrieval(store: MessageStore, question: Message, config: RetrievalConfig) -> dict:
    start = perf_counter_ns()
    with store.snapshot() as db:
        result = retrieve(db, question, config)
    retrieval_ms = elapsed_ms(start)
    start = perf_counter_ns()
    assemble(question, result.bundles, config.max_context_chars)
    return {
        "retrieval": retrieval_ms,
        "assembly": elapsed_ms(start),
        "broad_candidates": result.broad_work_ms,
        "anchor_candidates": result.anchor_work_ms,
    }


def _timed_increment(
    store: MessageStore, update: Message, question: Message, config: RetrievalConfig
) -> dict:
    start = perf_counter_ns()
    store.ingest([update])
    ingestion = elapsed_ms(start)
    sample = _timed_retrieval(store, question, config)
    total = elapsed_ms(start)
    return {"ingestion": ingestion, **sample, "total": total}


def _medians(samples: list[dict]) -> dict:
    return {
        name: median(sample[name] for sample in samples) if samples[0][name] is not None else None
        for name in samples[0]
    }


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
            root = Path(directory)
            store = MessageStore(root / "timing.sqlite3")
            start = perf_counter_ns()
            store.ingest(records)
            initial_ms = elapsed_ms(start)
            initial_bytes = store.path.stat().st_size
            template = root / "before-update.sqlite3"
            copyfile(store.path, template)
            first = _timed_increment(store, update, question, config)
            final_bytes = store.path.stat().st_size
            warm = [_timed_retrieval(store, question, config) for _ in range(WARM_REPEATS)]
            increments = []
            for index in range(WARM_REPEATS):
                sample_path = root / f"repeat-{index}.sqlite3"
                copyfile(template, sample_path)
                sample_store = MessageStore(sample_path)
                increments.append(_timed_increment(sample_store, update, question, config))
        results.append(
            {
                "initial_records": size,
                "incremental_records": 1,
                "distractor_seed": DISTRACTOR_SEED,
                "initial_ingestion_indexing_ms": initial_ms,
                "incremental_ingestion_indexing_ms": first["ingestion"],
                "first_retrieval_ms": first["retrieval"],
                "warm_retrieval_samples_ms": [sample["retrieval"] for sample in warm],
                "warm_retrieval_median_ms": median(sample["retrieval"] for sample in warm),
                "database_initial_bytes": initial_bytes,
                "database_after_increment_bytes": final_bytes,
                "first_increment_ms": first,
                "warm_retrieval_phases_ms": warm,
                "warm_retrieval_phase_medians_ms": _medians(warm),
                "repeated_increment_samples_ms": increments,
                "repeated_increment_medians_ms": _medians(increments),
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
                f"Also measured {WARM_REPEATS} guarded increments on copies of the initial store.",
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
        lines.extend(["", "~~~json", json.dumps(report["timing"], indent=2), "~~~"])
        lines.append("")
    return "\n".join(lines)


def run_suite(
    fixtures: Path,
    output: Path,
    config: RetrievalConfig,
    *,
    timing: bool,
    diagnostics: bool = False,
    encoder: Encoder | None = None,
) -> dict:
    if timing and config.policy not in (VERSION, ANCHOR_VERSION):
        raise ValueError("Use memory-bench to time experimental policies in isolated processes.")
    paths = sorted(fixtures.glob("*.json"))
    if not paths:
        raise ValueError(f"No replay fixtures found in {fixtures}.")
    results = [
        result
        for path in paths
        for result in replay_fixture(path, config, diagnostics=diagnostics, encoder=encoder)
    ]
    report = {
        "algorithm": config.policy,
        "configuration": asdict(config),
        "fixture_sha256": {path.name: sha256(path.read_bytes()).hexdigest() for path in paths},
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


def _case_comparison(before: dict, after: dict) -> dict:
    old_ids = before["included_ids"]
    new_ids = after["included_ids"]
    sizes = before["size"], after["size"]
    return {
        "fixture": before["fixture"],
        "query": before["query"],
        "records_available": before["records_available"],
        "context_changed": before["context_json"] != after["context_json"],
        "added_ids": [source_id for source_id in new_ids if source_id not in old_ids],
        "removed_ids": [source_id for source_id in old_ids if source_id not in new_ids],
        "source_count_delta": after["source_count"] - before["source_count"],
        "characters_delta": sizes[1]["characters"] - sizes[0]["characters"],
        "utf8_bytes_delta": sizes[1]["utf8_bytes"] - sizes[0]["utf8_bytes"],
        "seed_selection_changed": before["selected_ids"] != after["selected_ids"],
        "expansion_count_delta": after["expansion_count"] - before["expansion_count"],
        "baseline": before,
        "experiment": after,
    }


def _comparison_markdown(report: dict) -> str:
    lines = [
        "# Offline retrieval comparison",
        "",
        "[Baseline details](baseline/replay.md) · [Anchor details](anchors/replay.md)",
        "",
        "| Fixture / query | Groups baseline → anchors | Sources of available | Δ characters |",
        "|---|---:|---:|---:|",
    ]
    for case in report["queries"]:
        before, after = case["baseline"], case["experiment"]
        required = len(before["quality"]["required_groups"])
        groups = [len(row["quality"]["recovered_groups"]) for row in (before, after)]
        recall = f"{groups[0]} → {groups[1]} of {required}" if required else "No memory needed"
        lines.append(
            f"| {case['fixture']} / {case['query']} | {recall} | "
            f"{before['source_count']} → {after['source_count']} of {case['records_available']} | "
            f"{case['characters_delta']:+} |"
        )
    for case in report["queries"]:
        if case["context_changed"]:
            lines.extend(["", f"## {case['fixture']} / {case['query']}"])
            for key, label in (("baseline", "Baseline"), ("experiment", "Anchors")):
                row = case[key]
                missing = ", ".join(group["id"] for group in row["quality"]["missing_groups"])
                lines.extend(
                    [
                        "",
                        f"### {label}",
                        "",
                        f"Missing groups — {missing or 'none'}",
                        "",
                        "~~~json",
                        row["context_json"],
                        "~~~",
                    ]
                )
    return "\n".join([*lines, ""])


def run_comparison(
    fixtures: Path, output: Path, config: RetrievalConfig, *, timing: bool, diagnostics: bool
) -> dict:
    before = run_suite(
        fixtures,
        output / "baseline",
        replace(config, policy=VERSION),
        timing=timing,
        diagnostics=diagnostics,
    )
    after = run_suite(
        fixtures,
        output / "anchors",
        replace(config, policy=ANCHOR_VERSION),
        timing=timing,
        diagnostics=diagnostics,
    )
    if before["fixture_sha256"] != after["fixture_sha256"]:
        raise ValueError("Comparison fixtures changed between policy runs.")
    pairs = zip(before["queries"], after["queries"], strict=True)
    cases = [_case_comparison(old, new) for old, new in pairs]
    report = {
        "fixture_sha256": before["fixture_sha256"],
        "baseline_aggregate": before["aggregate"],
        "experiment_aggregate": after["aggregate"],
        "queries": cases,
        "summary": {
            "contexts_changed": sum(case["context_changed"] for case in cases),
            "seed_selections_changed": sum(case["seed_selection_changed"] for case in cases),
            "contexts_with_more_sources": sum(case["source_count_delta"] > 0 for case in cases),
            "contexts_with_more_expansions": sum(
                case["expansion_count_delta"] > 0 for case in cases
            ),
            "net_characters_delta": sum(case["characters_delta"] for case in cases),
        },
        "timing": {"baseline": before["timing"], "experiment": after["timing"]},
    }
    (output / "comparison.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    (output / "comparison.md").write_text(_comparison_markdown(report), encoding="utf-8")
    return report
