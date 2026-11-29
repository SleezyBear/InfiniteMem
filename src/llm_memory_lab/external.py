"""Offline retrieval evaluation with isolated histories and local checkpoints."""

import json
import platform
import sqlite3
from collections import Counter, defaultdict
from contextlib import contextmanager
from dataclasses import asdict
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter_ns

from .breadth import BREADTH_CONFIGS, candidate_reach
from .derived import DerivedIndexes
from .external_data import (
    PARTITIONS,
    SPLIT_VERSION,
    Adapter,
    Case,
    ExternalStore,
    History,
    Labels,
    LoCoMo,
    LongMemEval,
    pinned_file,
    stable_rank,
)
from .memory import (
    COMBINED_POLICY,
    GRAPH_POLICIES,
    POLICIES,
    PROTECTED_POLICY,
    SEMANTIC_POLICIES,
    VERSION,
    RetrievalConfig,
    Source,
    _serialize,
    query_matches,
)
from .replay import elapsed_ms, retrieve_trace
from .resource_bench import MemorySampler
from .semantic import MiniLM
from .store import Message

EXTERNAL_POLICIES = POLICIES[:5]
ITERATION5_POLICIES = (*EXTERNAL_POLICIES, PROTECTED_POLICY)
RELEASES = {
    ("longmemeval", "oracle"): "longmemeval_oracle.json",
    ("longmemeval", "small"): "longmemeval_s_cleaned.json",
    ("longmemeval", "medium"): "longmemeval_m_cleaned.json",
    ("locomo", "10"): "locomo10.json",
}
REPORT_VERSION = 1


def add_arguments(parser):
    parser.add_argument("--dataset", choices=("longmemeval", "locomo"), required=True)
    parser.add_argument("--variant", choices=("oracle", "small", "medium", "10"), required=True)
    parser.add_argument(
        "--policy", choices=(*ITERATION5_POLICIES, "all", "iteration5"), default=VERSION
    )
    parser.add_argument(
        "--breadth",
        nargs="+",
        choices=("sweep", "frozen", *BREADTH_CONFIGS),
        help="Explicit offline breadth configurations",
    )
    parser.add_argument("--partition", choices=(*PARTITIONS, "all"), default="all")
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--smoke", action="store_true")
    mode.add_argument("--full", action="store_true")
    parser.add_argument("--resume", action="store_true")
    parser.add_argument(
        "--reuse-checkpoints",
        "--reuse-smoke",
        type=Path,
        action="append",
        default=[],
        help="Import completed histories from compatible LongMemEval runs",
    )
    parser.add_argument(
        "--verify-reuse",
        action="store_true",
        help="Compare one shared history to independently prepared indexes (smoke).",
    )
    parser.add_argument(
        "--limit-histories", type=int, help="Checkpoint after this many new histories"
    )
    parser.add_argument(
        "--development-sample",
        type=int,
        help="Select a fixed-size, category-stratified LongMemEval development cohort",
    )
    parser.add_argument(
        "--sample-order",
        choices=("category-first", "release", "pending-first"),
        default="category-first",
        help="Execution order for a bounded development sample run",
    )
    parser.add_argument("--output", type=Path, required=True)


def eligibility(labels: Labels) -> dict:
    reasons = []
    if labels.abstention:
        reasons.append("abstention")
    if labels.adversarial:
        reasons.append("adversarial")
    if labels.unresolved:
        reasons.append("unresolved_evidence")
    if labels.ambiguous:
        reasons.append("ambiguous_evidence")
    if labels.malformed:
        reasons.append("malformed_evidence")
    if labels.turn_uncertain:
        reasons.append("annotated_turn_excluded_by_chronology")
    turn = not reasons and bool(labels.turn_ids)
    session = not labels.abstention and bool(labels.session_ids) and not labels.session_unresolved
    if not labels.turn_ids:
        reasons.append("no_mapped_turns")
    if labels.session_unresolved:
        reasons.append("unavailable_supporting_session")
    if labels.cohort != "text":
        reasons.append(labels.cohort)
    return {
        "turn": turn,
        "session": session,
        "primary": turn and labels.cohort == "text",
        "reasons": reasons,
    }


def score_case(history: History, case: Case, trace: dict, budget: int, raw_chars: int) -> dict:
    labels = case.labels
    included = set(trace["included_ids"])
    gold = set(labels.turn_ids)
    hit = included & gold
    supporting_sessions = {history.original_turns[mid].session_id for mid in included}
    candidates = {c["id"] for path in trace["candidate_paths"] for c in path["candidates"]}
    seeds = set(trace["selected_ids"])
    structural = {x["to"] for x in trace["expansion_links"] if "association" not in x}
    graph = {x["to"] for x in trace["expansion_links"] if "association" in x}
    semantic = {
        c["id"]
        for path in trace["candidate_paths"]
        if path["name"] == "semantic"
        for c in path["candidates"]
    }
    budget_omitted = set(trace["limits"]["budget_omitted_ids"])
    stages = Counter()
    for item in sorted(gold - hit):
        if item in budget_omitted:
            stages["packing"] += 1
        elif item in candidates or item in seeds or item in structural or item in graph:
            stages["selection_or_expansion"] += 1
        else:
            stages["candidate_discovery"] += 1
    selected = [message for message in history.messages if message.id in included]
    support = {
        message.id: Source(i, message)
        for i, message in enumerate(history.messages)
        if message.id in gold
    }
    needed = len(_serialize(case.question, support)[1])
    return {
        "hits": len(hit),
        "turns": len(gold),
        "session_hits": len(supporting_sessions & labels.session_ids),
        "sessions": len(labels.session_ids),
        "source_fraction": len(included) / len(history.messages) if history.messages else 0,
        "history_character_fraction": sum(len(m.text) for m in selected) / raw_chars
        if raw_chars
        else 0,
        "unannotated_sources": len(included - gold),
        "gold_context_characters": needed,
        "gold_exceeds_budget": bool(gold) and needed > budget,
        "by_stage": {
            "candidates": len(candidates & gold),
            "seeds": len(seeds & gold),
            "structural_expansions": len(structural & gold),
            "graph_expansions": len(graph & gold),
            "semantic_candidates": len(semantic & gold),
            "structural_included": len(structural & hit),
            "graph_included": len(graph & hit),
            "final": len(hit),
        },
        "missed_by_stage": dict(stages),
        "missed_ids": sorted(gold - hit),
    }


def development_trace(store: ExternalStore, case: Case, trace: dict) -> dict:
    missed = set(case.labels.turn_ids) - set(trace["included_ids"])
    if not missed:
        return {}
    seeds = set(trace["selected_ids"])
    with store.snapshot() as db:
        ranks = {
            candidate.source.message.id: index
            for index, candidate in enumerate(
                query_matches(db, trace["candidate_paths"][0]["fts_expression"], -1), start=1
            )
            if candidate.source.message.id in missed
        }
        graph_links = []
        if store.derived and store.derived.graph:
            for target in sorted(missed):
                for seed in sorted(seeds):
                    relation = db.execute(
                        """
                        SELECT 1 FROM memory_edges e
                        JOIN messages a ON a.sequence=e.newer
                        JOIN messages b ON b.sequence=e.older
                        WHERE (a.id=? AND b.id=?) OR (a.id=? AND b.id=?)
                        """,
                        (seed, target, target, seed),
                    ).fetchone()
                    if relation:
                        graph_links.append({"seed": seed, "evidence": target})
    return {
        "available_missing_ids": sorted(missed),
        "uncapped_bm25_rank": ranks,
        "potential_one_hop_from_seed": graph_links,
    }


def prepare(path: Path, messages, policies, encoder) -> tuple[ExternalStore, dict]:
    graph = any(policy in GRAPH_POLICIES for policy in policies)
    semantic = any(policy in SEMANTIC_POLICIES for policy in policies)
    if semantic and encoder is None:
        raise ValueError("A semantic policy requires the pinned local encoder.")
    derived = (
        DerivedIndexes(graph=graph, encoder=encoder if semantic else None)
        if (graph or semantic)
        else None
    )
    start = perf_counter_ns()
    store = ExternalStore(path, derived, measure_writes=True)
    if derived:
        store.rebuild_derived()
    schema_ms = elapsed_ms(start)
    start = perf_counter_ns()
    store.ingest(messages)
    timings = {
        "guarded_ingestion_ms": elapsed_ms(start),
        "schema_ms": schema_ms,
        "source_and_fts_ms": store.last_source_ms,
        "index_bytes": path.stat().st_size,
    }
    if derived:
        timings.update({f"{key}_ms": value for key, value in derived.last_update_ms.items()})
    return store, timings


def _stable_trace(trace: dict) -> dict:
    return {
        key: value
        for key, value in trace.items()
        if key
        not in (
            "timings_ms",
            "derived_profile",
        )
    }


def evaluate_history(
    history, cases, policies, encoder, scratch, sampler, check_independent, *, breadth=False
):
    began_history = perf_counter_ns()
    config = (
        policies
        if isinstance(policies, dict)
        else {policy: RetrievalConfig(policy=policy) for policy in policies}
    )
    algorithms = tuple(setting.policy for setting in config.values())
    with TemporaryDirectory(prefix="history-", dir=scratch) as directory:
        database = Path(directory) / "shared.sqlite3"
        with sampler.during("preparation"):
            store, preparation = prepare(database, history.messages, algorithms, encoder)
        rows = []
        raw_chars = sum(len(m.text) for m in history.messages)
        for case in cases:
            meta = asdict(case.labels)
            # Expected answers stay evaluator-side and are unnecessary in a retrieval report.
            meta.pop("answer")
            meta["turn_ids"] = sorted(case.labels.turn_ids)
            meta["session_ids"] = sorted(case.labels.session_ids)
            screen = eligibility(case.labels)
            for policy, setting in config.items():
                profile = {} if breadth else None
                with sampler.during("inference_free_retrieval"):
                    trace, _ = retrieve_trace(store, case.question, setting, profile=profile)
                began = perf_counter_ns()
                score = score_case(history, case, trace, setting.max_context_chars, raw_chars)
                score["evaluation_ms"] = elapsed_ms(began)
                if check_independent:
                    independent, _ = prepare(
                        Path(directory) / f"{policy}.sqlite3",
                        history.messages,
                        (setting.policy,),
                        encoder,
                    )
                    comparison, _ = retrieve_trace(independent, case.question, setting)
                    if _stable_trace(comparison) != _stable_trace(trace):
                        raise ValueError("Shared and independently prepared indexes differ.")
                detail = (
                    development_trace(store, case, trace)
                    if history.partition == ("development")
                    else {}
                )
                if breadth:
                    trace["phase_ms"] = profile
                    if (
                        policy == COMBINED_POLICY
                        and screen["primary"]
                        and history.partition == "development"
                    ):
                        trace["candidate_reach"] = candidate_reach(
                            store, trace, set(score["missed_ids"])
                        )
                rows.append(
                    {
                        "question": case.question.id,
                        "policy": policy,
                        "labels": meta,
                        "eligibility": screen,
                        "score": score,
                        "development_diagnostics": detail,
                        **trace,
                    }
                )
            check_independent = False
    return {
        "history": history.key,
        "partition": history.partition,
        "audit": history.audit,
        "turns_available": len(history.messages),
        "history_characters": raw_chars,
        "parsing_ms": history.parsing_ms,
        "adaptation_ms": history.adaptation_ms,
        "history_evaluation_wall_ms": elapsed_ms(began_history),
        "original_turn_mapping": {
            key: asdict(turn) for key, turn in history.original_turns.items()
        },
        "preparation": preparation,
        "rows": rows,
    }


def safe_output(path: Path) -> Path:
    output = path.resolve()
    if not output.is_relative_to(Path("outputs").resolve()):
        raise ValueError("External reports must be below the ignored outputs/ directory.")
    output.mkdir(parents=True, exist_ok=True)
    return output


def write_json(path: Path, data: dict, *, pretty: bool = False):
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(".partial")
    temporary.write_text(
        json.dumps(data, ensure_ascii=False, indent=2 if pretty else None) + "\n", encoding="utf-8"
    )
    temporary.replace(path)


def _choose_smoke(plan, partition, dataset):
    if dataset == "locomo":
        return None  # One QA per category in each selected conversation.
    strata = defaultdict(list)
    for key, item in plan.items():
        if partition in ("all", item["partition"]):
            strata[(item["partition"], item["category"], item["abstention"])].append(key)
    return {min(keys, key=stable_rank) for keys in strata.values()}


def _cases(history, smoke, chosen):
    if not smoke:
        return history.cases
    if chosen is not None:
        return [case for case in history.cases if case.labels.original_question in chosen]
    strata = defaultdict(list)
    for case in history.cases:
        strata[case.labels.category].append(case)
    return [min(cases, key=lambda item: stable_rank(item.question.id)) for cases in strata.values()]


@contextmanager
def sampling():
    sampler = MemorySampler()
    sampler.worker.start()
    try:
        yield sampler
    finally:
        sampler.stopped.set()
        sampler.worker.join()


def development_sample(plan: dict, size: int) -> dict:
    strata = defaultdict(list)
    for identity, info in plan.items():
        if info["partition"] == "development":
            strata[info["category"]].append(identity)
    total = sum(map(len, strata.values()))
    if not len(strata) <= size <= total:
        raise ValueError("Development sample size must cover all categories and fit the partition.")
    quotas = {category: max(1, size * len(ids) // total) for category, ids in strata.items()}
    while sum(quotas.values()) != size:
        direction = 1 if sum(quotas.values()) < size else -1
        category = max(
            (key for key in strata if 1 <= quotas[key] + direction <= len(strata[key])),
            key=lambda key: (direction * (size * len(strata[key]) - quotas[key] * total), key),
        )
        quotas[category] += direction
    return {
        identity: category
        for category, ids in sorted(strata.items())
        for identity in sorted(ids, key=lambda key: stable_rank("iteration5:" + key))[
            : quotas[category]
        ]
    }


def checkpoint_data(sources, split, filename, cases, policies):
    expected = {case.question.id for case in cases}
    existing = {}
    for source in sources:
        path = source / split / "histories" / filename
        if not path.is_file():
            continue
        detail = json.loads(path.read_text(encoding="utf-8"))
        for policy in policies:
            if policy in existing:
                continue
            rows = [row for row in detail["rows"] if row["policy"] == policy]
            if (
                len(rows) == len(expected)
                and {row["question"] for row in rows} == expected
                and all(row["configuration"] == asdict(policies[policy]) for row in rows)
            ):
                existing[policy] = detail, rows
    return existing


def run_external(args):
    from .external_report import render_summary, summarize

    key = args.dataset, args.variant
    if key not in RELEASES:
        raise ValueError("Unsupported dataset and variant combination.")
    if args.verify_reuse and not args.smoke:
        raise ValueError("--verify-reuse requires --smoke.")
    if args.reuse_checkpoints and (not args.full or args.dataset != "longmemeval"):
        raise ValueError("--reuse-checkpoints requires a full LongMemEval run.")
    if args.limit_histories is not None and args.limit_histories < 0:
        raise ValueError("--limit-histories must be nonnegative.")
    if args.development_sample is not None and (
        args.dataset != "longmemeval"
        or args.partition != "development"
        or not args.full
        or args.development_sample < 1
    ):
        raise ValueError("--development-sample requires a positive full development cohort size.")
    output = safe_output(args.output)
    scratch = output / ".scratch"
    scratch.mkdir(exist_ok=True)
    policies = {"all": EXTERNAL_POLICIES, "iteration5": ITERATION5_POLICIES}.get(
        args.policy, (args.policy,)
    )
    config = {policy: RetrievalConfig(policy=policy) for policy in policies}
    if args.breadth:
        if args.policy != VERSION or not args.full or args.partition == "all":
            raise ValueError("Use --breadth in one explicit partition with --full.")
        config = {}
        for name in args.breadth:
            if name == "sweep":
                config.update(BREADTH_CONFIGS)
            elif name == "frozen":
                config.update(
                    {policy: RetrievalConfig(policy=policy) for policy in ITERATION5_POLICIES}
                )
            else:
                config[name] = BREADTH_CONFIGS[name]
        if args.partition == "reserved" and len(config) != 1:
            raise ValueError("Reserved breadth evaluation permits one frozen configuration.")
        policies = tuple(config)
    began = perf_counter_ns()
    with sampling() as sampler:
        with sampler.during("pin_verification"):
            path, pin = pinned_file(args.dataset, RELEASES[key])
            adapter: Adapter
            if args.dataset == "longmemeval":
                oracle, oracle_pin = (
                    (path, pin)
                    if args.variant == "oracle"
                    else pinned_file(args.dataset, RELEASES["longmemeval", "oracle"])
                )
                adapter = LongMemEval(path, oracle)
            else:
                oracle_pin = None
                adapter = LoCoMo(path)
        verify_ms = elapsed_ms(began)
        began_plan = perf_counter_ns()
        with sampler.during("partition_planning"):
            plan = adapter.plan()
        plan_ms = elapsed_ms(began_plan)
        began_model = perf_counter_ns()
        with sampler.during("encoder_load"):
            encoder = (
                MiniLM() if any(c.policy in SEMANTIC_POLICIES for c in config.values()) else None
            )
        model_ms = elapsed_ms(began_model) if encoder else 0
        descriptor = {
            "report_version": REPORT_VERSION,
            "dataset": args.dataset,
            "variant": args.variant,
            "source": pin,
            "oracle_pairing_source": oracle_pin,
            "total_released_questions": 500 if args.dataset == "longmemeval" else 1986,
            "partition": args.partition,
            "split_version": SPLIT_VERSION,
            "mode": "smoke" if args.smoke else "full",
            "verify_reuse": args.verify_reuse,
            "policies": {policy: asdict(setting) for policy, setting in config.items()},
            "semantic_signature": encoder.signature if encoder else None,
            "environment": {
                "python": platform.python_version(),
                "platform": platform.platform(),
                "sqlite": sqlite3.sqlite_version,
                "processor": platform.processor(),
            },
            "methodology": "docs/EXTERNAL_EVALUATION.md",
        }
        selected = None
        if args.development_sample is not None:
            selected = development_sample(plan, args.development_sample)
            descriptor["development_sample"] = len(selected)
        candidate_ids = output / "development-cohort.json"
        manifest = output / "run.json"
        if manifest.exists():
            if not args.resume or json.loads(manifest.read_text(encoding="utf-8")) != descriptor:
                raise ValueError(
                    "Use --resume with the original configuration, or a new output path."
                )
            if json.loads((output / "partitions.json").read_text(encoding="utf-8")) != plan:
                raise ValueError("The saved partition plan differs from the regenerated plan.")
            if (
                selected is not None
                and json.loads(candidate_ids.read_text(encoding="utf-8")) != selected
            ):
                raise ValueError(
                    "The saved development cohort differs from the regenerated cohort."
                )
        else:
            if args.resume:
                raise ValueError("There is no saved run to resume.")
            write_json(output / "partitions.json", plan, pretty=True)
            if selected is not None:
                write_json(candidate_ids, selected, pretty=True)
            write_json(manifest, descriptor, pretty=True)
        checkpoint_sources = []
        for source in args.reuse_checkpoints:
            source = source.resolve()
            if source == output or not source.is_relative_to(Path("outputs").resolve()):
                raise ValueError("Use a separate run under the ignored outputs/ directory.")
            previous = json.loads((source / "run.json").read_text(encoding="utf-8"))
            configurations = previous.pop("policies")
            ignored = ("partition", "verify_reuse", "mode", "development_sample", "policies")
            if (
                {key: value for key, value in previous.items() if key not in ignored}
                != {key: value for key, value in descriptor.items() if key not in ignored}
                or not any(
                    descriptor["policies"].get(name) == value
                    for name, value in configurations.items()
                )
                or json.loads((source / "partitions.json").read_text(encoding="utf-8")) != plan
            ):
                raise ValueError(
                    "Checkpoint sources must match the full run's dataset and policies."
                )
            checkpoint_sources.append(source)
        chosen = _choose_smoke(plan, args.partition, args.dataset) if args.smoke else None
        counts = defaultdict(Counter)
        audit = defaultdict(Counter)
        chronological_anomalies = defaultdict(dict)
        paths = []
        new = 0
        imported = 0
        largest = 0
        adapt_ms = 0
        reused = False
        interrupted = False
        failure = None
        history = None
        if (
            selected is not None
            and args.sample_order == "pending-first"
            and isinstance(adapter, LongMemEval)
        ):
            known = set()
            for source in checkpoint_sources:
                for path in (source / args.partition / "histories").glob("*.json"):
                    saved = json.loads(path.read_text(encoding="utf-8"))
                    known.update(row["labels"]["original_question"] for row in saved["rows"])
            iterator = adapter.scheduled_histories(plan, args.partition, set(selected) - known)
        elif (
            selected is not None
            and args.sample_order == "category-first"
            and isinstance(adapter, LongMemEval)
        ):
            first = {}
            for identity, category in selected.items():
                first.setdefault(category, identity)
            iterator = adapter.scheduled_histories(plan, args.partition, set(first.values()))
        else:
            iterator = adapter.histories(plan, args.partition)
        try:
            while True:
                with sampler.during("dataset_parsing_and_adapter"):
                    history = next(iterator, None)
                if history is None:
                    break
                split = history.partition
                adapt_ms += history.adaptation_ms
                audit[split].update(
                    {
                        name: value
                        for name, value in history.audit.items()
                        if type(value) is int and name != "conversation_number"
                    }
                )
                audit[split].update(histories=1, original_turns=len(history.messages))
                anomalies = {
                    field: history.audit[field]
                    for field in (
                        "future_occurrences",
                        "repeated_session_occurrences",
                        "unknown_session_dates",
                        "unknown_question_date",
                    )
                    if history.audit.get(field)
                }
                if anomalies:
                    chronological_anomalies[split][history.key] = {
                        "original_question": history.cases[0].labels.original_question,
                        **anomalies,
                    }
                cases = _cases(history, args.smoke, chosen)
                if selected is not None:
                    cases = [case for case in cases if case.labels.original_question in selected]
                for case in history.cases:
                    screen = eligibility(case.labels)
                    tags = [
                        ("overall", "all"),
                        ("category", case.labels.category),
                        ("cohort", case.labels.cohort),
                    ]
                    if "conversation_number" in history.audit:
                        tags.append(("conversation", str(history.audit["conversation_number"])))
                    tags.extend(("eligibility_reason", reason) for reason in screen["reasons"])
                    planned = case in cases
                    for group, label in tags:
                        count = counts[split, group, label]
                        count.update(
                            released=1,
                            primary_eligible=int(screen["primary"]),
                            turn_eligible=int(screen["turn"]),
                            session_eligible=int(screen["session"]),
                            planned=int(planned),
                            planned_primary=int(planned and screen["primary"]),
                        )
                        count.update(f"reason:{reason}" for reason in screen["reasons"])
                        count.update(
                            unresolved_refs=len(case.labels.unresolved),
                            malformed_refs=len(case.labels.malformed),
                            ambiguous_refs=len(case.labels.ambiguous),
                        )
                if not cases:
                    continue
                checkpoint = output / split / "histories" / f"{history.key}.json"
                if checkpoint.is_file():
                    paths.append(checkpoint)
                    continue
                existing = checkpoint_data(
                    checkpoint_sources, split, checkpoint.name, cases, config
                )
                missing = tuple(policy for policy in policies if policy not in existing)
                if not missing:
                    detail = next(iter(existing.values()))[0].copy()
                    detail["rows"] = [row for policy in policies for row in existing[policy][1]]
                    write_json(checkpoint, detail)
                    imported += 1
                    paths.append(checkpoint)
                    continue
                if args.limit_histories is not None and new >= args.limit_histories:
                    continue
                detail = evaluate_history(
                    history,
                    cases,
                    {name: config[name] for name in missing},
                    encoder,
                    scratch,
                    sampler,
                    args.verify_reuse and not reused,
                    breadth=bool(args.breadth),
                )
                if existing:
                    detail["rows"].extend(row for _, rows in existing.values() for row in rows)
                    detail["policies_reused"] = list(existing)
                if args.verify_reuse:
                    reused = True
                with sampler.during("report_writing"):
                    write_json(checkpoint, detail)
                    if split == "development" and detail["history_characters"] > largest:
                        largest = detail["history_characters"]
                        fixture = output / "development" / "resource-input.json"
                        if fixture.exists():
                            largest = max(
                                largest,
                                json.loads(fixture.read_text(encoding="utf-8"))[
                                    "history_characters"
                                ],
                            )
                        if largest == detail["history_characters"]:
                            write_json(
                                fixture,
                                {
                                    "history_characters": largest,
                                    "history": history.key,
                                    "messages": [asdict(message) for message in history.messages],
                                    "question": asdict(cases[0].question),
                                },
                            )
                paths.append(checkpoint)
                new += 1
                if new in (1, 5) or new % 25 == 0:
                    print(f"{args.dataset}/{args.variant} saved {new} new histories", flush=True)
        except KeyboardInterrupt:
            interrupted = True
            paths = sorted(output.glob("*/histories/*.json"))
        except (ValueError, RuntimeError, OSError, sqlite3.Error) as exc:
            failure = {"history": history.key if history else None, "error": type(exc).__name__}
            print(f"External evaluation stopped: {exc}", flush=True)
        finally:
            iterator.close()
        with sampler.during("report_aggregation"):
            summary = summarize(paths, counts, audit, descriptor)
        starts = output / "invocations"
        write_json(
            starts / f"{len(list(starts.glob('*.json'))) + 1:04d}.json",
            {
                "elapsed_ms": elapsed_ms(began),
                "pin_verification_ms": verify_ms,
                "partition_planning_ms": plan_ms,
                "encoder_load_ms": model_ms,
                "dataset_parsing_ms": adapter.parsing_ms,
                "adapter_conversion_ms": adapt_ms,
                "new_histories": new,
                "imported_checkpoint_histories": imported,
                "checkpoint_sources": [str(path) for path in checkpoint_sources],
                "sample_order": args.sample_order if selected is not None else None,
                "interrupted": interrupted,
                "failure": failure,
                "full_population_scan": not interrupted and not failure,
                "sampled_rss_bytes": sampler.peaks,
                "memory": sampler.sample(),
            },
        )
        summary["invocations"] = [
            json.loads(report.read_text(encoding="utf-8"))
            for report in sorted(starts.glob("*.json"))
        ]
        summary["full_population_scan"] = not interrupted and not failure
        planned = sum(
            count["planned"] for (_, group, _), count in counts.items() if group == "overall"
        )
        evaluated = {
            policy: sum(
                split.get(policy, {})
                .get("overall", {})
                .get("all", {})
                .get("counts_and_sums", {})
                .get("evaluated", 0)
                for split in summary["results"].values()
            )
            for policy in policies
        }
        summary["planned_questions_per_policy"] = planned
        summary["evaluated_questions_by_policy"] = evaluated
        summary["status"] = (
            "complete"
            if summary["full_population_scan"] and all(n == planned for n in evaluated.values())
            else "partial"
        )
        write_json(output / "summary.json", summary, pretty=True)
        for split, entries in chronological_anomalies.items():
            write_json(output / split / "chronology-audit.json", entries, pretty=True)
        (output / "summary.md").write_text(render_summary(summary), encoding="utf-8")
    print(f"Saved {len(paths)} completed history checkpoints to {output}", flush=True)
    return 130 if interrupted else int(failure is not None)


def measure_engine(run: Path, output: Path, policy: str):
    fixture_path = run.resolve() / "development" / "resource-input.json"
    if not fixture_path.is_relative_to(Path("outputs").resolve()):
        raise ValueError("Use a development fixture from the ignored outputs/ directory.")
    output = safe_output(output)
    with sampling() as sampler, TemporaryDirectory(dir=output) as directory:
        began = perf_counter_ns()
        with sampler.during("adapted_input_read"):
            fixture = json.loads(fixture_path.read_text(encoding="utf-8"))
            history, raw_chars = fixture["history"], fixture["history_characters"]
            messages = [Message(**row) for row in fixture["messages"]]
            question = Message(**fixture["question"])
            del fixture
        load_ms = elapsed_ms(began)
        began = perf_counter_ns()
        with sampler.during("encoder_load"):
            encoder = MiniLM() if policy in SEMANTIC_POLICIES else None
        encoder_ms = elapsed_ms(began)
        with sampler.during("preparation"):
            store, preparation = prepare(
                Path(directory) / "measure.sqlite3", messages, (policy,), encoder
            )
        with sampler.during("inference_free_retrieval"):
            trace, _ = retrieve_trace(store, question, RetrievalConfig(policy=policy))
        engine_os_peak = sampler.sample()
        # The production insert trigger already maintains FTS. This separate rebuild measures
        # FTS in isolation on the identical source without counting that work as ingestion.
        began = perf_counter_ns()
        with sampler.during("isolated_fts_rebuild"):
            store.rebuild_index()
        fts_ms = elapsed_ms(began)
        write_json(
            output / f"{policy}.json",
            {
                "history": history,
                "source_turns": len(messages),
                "history_characters": raw_chars,
                "longest_message_characters": max(len(message.text) for message in messages),
                "policy": policy,
                "adapted_input_load_ms": load_ms,
                "encoder_load_ms": encoder_ms,
                "preparation": preparation,
                "retrieval_phases_ms": trace["timings_ms"],
                "isolated_fts_rebuild_ms": fts_ms,
                "engine_process_memory": engine_os_peak,
                "sampled_rss_bytes": sampler.peaks,
            },
            pretty=True,
        )
