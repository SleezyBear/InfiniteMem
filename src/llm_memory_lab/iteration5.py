"""Offline diagnostics and measurements for the protected seed experiment."""

import argparse
import json
from collections import Counter, defaultdict
from dataclasses import asdict, replace
from datetime import datetime
from pathlib import Path
from statistics import median
from tempfile import TemporaryDirectory
from time import perf_counter_ns, process_time_ns

from .experimental import _extend
from .external import RELEASES, eligibility, prepare, safe_output, sampling, write_json
from .external_data import LoCoMo, _long_date, opaque, pinned_file, stream_json_array
from .memory import (
    ANCHOR_VERSION,
    COMBINED_POLICY,
    GRAPH_POLICY,
    PROTECTED_POLICY,
    VERSION,
    RetrievalConfig,
    assemble,
    retrieve,
)
from .replay import elapsed_ms, retrieve_trace
from .semantic import MiniLM
from .store import Message


def _read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def _date(value):
    # Independently parse numeric fields and compare them with the adapter result.
    day, weekday, clock = value.split()
    normalized = datetime.fromisoformat(day.replace("/", "-") + "T" + clock)
    return normalized, int(
        normalized.weekday()
        != ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun").index(weekday[1:-1])
    )


def chronology(output, runs):
    records = {}
    for variant in ("oracle", "small"):
        path, pin = pinned_file("longmemeval", RELEASES["longmemeval", variant])
        counts = Counter()
        questions = {}
        for row in stream_json_array(path):
            question_date, weekday = _date(row["question_date"])
            counts.update(
                question_weekday_mismatch=weekday,
                parser_disagreements=int(question_date != _long_date(row["question_date"])),
            )
            supporting = set(row["answer_session_ids"])
            evidence = []
            available_sessions = set()
            previous = None
            future_marked = 0
            for raw, identity, messages in zip(
                row["haystack_dates"],
                row["haystack_session_ids"],
                row["haystack_sessions"],
                strict=True,
            ):
                stamp, weekday = _date(raw)
                future = stamp > question_date
                marked = sum(turn.get("has_answer") is True for turn in messages)
                counts.update(
                    sessions=1,
                    session_weekday_mismatch=weekday,
                    parser_disagreements=int(stamp != _long_date(raw)),
                    descending_adjacent=int(previous is not None and stamp < previous),
                    same_minute=int(stamp == question_date),
                    future_sessions=int(future),
                    future_annotated_turns=marked if future else 0,
                )
                previous = stamp
                if not future:
                    available_sessions.add(identity)
                if identity in supporting or marked:
                    fingerprint = opaque(
                        json.dumps(
                            [
                                (m["role"], m["content"], m.get("has_answer") is True)
                                for m in messages
                            ],
                            ensure_ascii=False,
                        )
                    )
                    evidence.append((identity, fingerprint, stamp - question_date, future))
                if not row["question_id"].endswith("_abs"):
                    counts.update(
                        released_annotated_turns=marked,
                        available_annotated_turns=marked if not future else 0,
                    )
                    future_marked += marked if future else 0
            if not row["question_id"].endswith("_abs"):
                counts.update(
                    released_support_sessions=len(supporting),
                    available_support_sessions=len(supporting & available_sessions),
                    questions_with_unavailable_annotated_turns=int(future_marked > 0),
                    questions_with_unavailable_support=int(bool(supporting - available_sessions)),
                )
            questions[row["question_id"]] = (
                row["question_date"],
                question_date,
                sorted(evidence),
                row["question"],
                row["question_type"],
            )
        records[variant] = (pin, dict(counts), questions)
    a, b = (records[name][2] for name in ("oracle", "small"))
    paired = Counter()
    for key in a.keys() & b.keys():
        raw_a, qa, words_a, text_a, kind_a = a[key]
        raw_b, qb, words_b, text_b, kind_b = b[key]
        paired.update(
            paired=1,
            raw_question_date_equal=int(raw_a == raw_b),
            normalized_question_date_equal=int(qa == qb),
            calendar_day_equal=int(qa.date() == qb.date()),
            question_text_and_category_equal=int((text_a, kind_a) == (text_b, kind_b)),
            supporting_occurrences_and_content_equal=int(
                [x[:2] for x in words_a] == [x[:2] for x in words_b]
            ),
            support_content_and_relative_times_equal=int(words_a == words_b),
        )
    write_json(
        output / "chronology.json",
        {
            "variants": {
                key: {"pin": pin, "counts": counts} for key, (pin, counts, _) in records.items()
            },
            "matched": dict(paired),
            "checkpoint_coverage": {str(run): _annotation_coverage(run) for run in runs},
        },
        pretty=True,
    )


def _annotation_coverage(run):
    result = {}
    for partition in ("development", "reserved"):
        totals = defaultdict(Counter)
        for path in (run / partition / "histories").glob("*.json"):
            checkpoint = _read(path)
            unavailable = checkpoint["audit"].get("future_annotated_turns", 0)
            for row in checkpoint["rows"]:
                labels, score = row["labels"], row["score"]
                if labels["abstention"]:
                    continue
                total = totals[row["policy"]]
                total.update(
                    evaluated_non_abstention=1,
                    released_turns=score["turns"] + unavailable,
                    available_turns=score["turns"],
                    unavailable_turns=unavailable,
                    recovered_turns=score["hits"],
                    released_sessions=score["sessions"],
                    available_sessions=score["sessions"] - len(labels["session_unresolved"]),
                    recovered_sessions=score["session_hits"],
                )
                if row["eligibility"]["turn"]:
                    total.update(strict_turns=score["turns"], strict_turn_hits=score["hits"])
                if row["eligibility"]["session"]:
                    total.update(
                        strict_sessions=score["sessions"], strict_session_hits=score["session_hits"]
                    )
        result[partition] = totals
    return result


def _rows(run, split):
    rows = {}
    for path in sorted((run / split / "histories").glob("*.json")):
        for row in _read(path)["rows"]:
            rows.setdefault(row["question"], {})[row["policy"]] = row
    return rows


def _trace(row):
    keys = (
        "candidate_paths",
        "selected_ids",
        "selection_reasons",
        "seed_provenance",
        "expansion_links",
        "limits",
        "included_ids",
        "protected_broad_id",
    )
    return {key: row[key] for key in keys if key in row}


def _lost_cause(mid, bm, anchors, old):
    top = bm["selected_ids"][0] if bm["selected_ids"] else None
    selected = set(old["selected_ids"])
    candidates = {c["id"] for path in old["candidate_paths"] for c in path["candidates"]}
    graph = old["development_diagnostics"].get("potential_one_hop_from_seed", [])
    labels = []
    if mid in old["limits"]["budget_omitted_ids"]:
        labels.append("packing_excluded")
    if mid not in selected and mid in candidates:
        labels.append("candidate_not_selected")
    if mid in bm["selected_ids"] and mid not in anchors["selected_ids"]:
        labels.append("broad_seed_displaced_at_anchor_merge")
    if mid in anchors["selected_ids"] and mid not in selected:
        labels.append("presemantic_seed_displaced_at_semantic_merge")
    if mid == top or any(
        link["from"] == top and link["to"] == mid for link in bm["expansion_links"]
    ):
        labels.append("reachable_under_bm25_from_top_broad_seed")
    outside = set(bm["selected_ids"]) - selected
    if any(link["to"] == mid and link["from"] in outside for link in bm["expansion_links"]):
        if not any(
            link["to"] == mid and link["from"] in selected for link in bm["expansion_links"]
        ):
            labels.append("bm25_expansion_from_displaced_seed")
    if any(link["evidence"] == mid for link in graph):
        labels.append("direct_graph_edge_from_selected_seed")
        if old["limits"]["extra_expansion_saturated"]:
            labels.append("graph_edge_present_with_saturated_expansion")
    if (
        mid not in candidates
        and mid not in selected
        and not any(link["to"] == mid for link in old["expansion_links"])
    ):
        labels.append("absent_from_combined_candidates_and_expansions")
    return labels


def compare(output, baseline, development, reserved):
    base_manifest = _read(baseline / "run.json")
    frozen_metrics = _read(baseline / "summary.json")["results"]
    summary = {}
    metrics = {}
    details = {}
    for split, run in (("development", development), ("reserved", reserved)):
        compared = _read(run / "run.json")
        for key in (
            "source",
            "split_version",
            "report_version",
            "semantic_signature",
            "dataset",
            "variant",
            "mode",
            "methodology",
        ):
            if compared[key] != base_manifest[key]:
                raise ValueError(f"Benchmark provenance differs on {key}.")
        if _read(run / "partitions.json") != _read(baseline / "partitions.json"):
            raise ValueError("Benchmark partitions differ.")
        expected = asdict(replace(RetrievalConfig(), policy=COMBINED_POLICY))
        if base_manifest["policies"][COMBINED_POLICY] != expected or compared["policies"][
            PROTECTED_POLICY
        ] != asdict(RetrievalConfig(policy=PROTECTED_POLICY)):
            raise ValueError("Combined configuration differs.")
        before, after = _rows(baseline, split), _rows(run, split)
        protected_metrics = _read(run / "summary.json")["results"][split][PROTECTED_POLICY]
        metrics[split] = {**frozen_metrics[split], PROTECTED_POLICY: protected_metrics}
        all_questions, text, causes = Counter(), Counter(), Counter()
        for identity, rows in after.items():
            references = before[identity]
            bm, old, new = (
                references[VERSION],
                references[COMBINED_POLICY],
                rows[PROTECTED_POLICY],
            )
            if (
                new["eligibility"] != old["eligibility"]
                or new["labels"]["turn_ids"] != old["labels"]["turn_ids"]
            ):
                raise ValueError("Compared cases have different annotation denominators.")
            if new["candidate_paths"] != old["candidate_paths"]:
                raise ValueError("Protection altered a candidate path.")
            broad_path = old["candidate_paths"][0]["candidates"]
            top_broad = broad_path[0]["id"] if broad_path else None
            if top_broad is not None and top_broad not in new["selected_ids"]:
                raise ValueError("The strongest broad candidate was displaced.")
            if top_broad is None or top_broad in old["selected_ids"]:
                if (
                    new["selected_ids"] != old["selected_ids"]
                    or new["context_json"] != old["context_json"]
                ):
                    raise ValueError("Protection changed an unconstrained Combined selection.")
            if COMBINED_POLICY in rows:
                for name, fresh in rows.items():
                    if name != PROTECTED_POLICY and (
                        _trace(fresh) != _trace(references[name])
                        or fresh["context_json"] != references[name]["context_json"]
                    ):
                        raise ValueError("A frozen policy differs from its saved decision path.")
            changed_seeds = old["selected_ids"] != new["selected_ids"]
            changed_context = old["context_json"] != new["context_json"]
            all_questions.update(
                evaluated=1,
                changed_seeds=int(changed_seeds),
                changed_context=int(changed_context),
                additional_chars=new["size"]["characters"] - old["size"]["characters"],
                additional_bytes=new["size"]["utf8_bytes"] - old["size"]["utf8_bytes"],
                additional_sources=new["source_count"] - old["source_count"],
            )
            if not new["eligibility"]["primary"]:
                continue
            gold = set(new["labels"]["turn_ids"])
            bm_hits, old_hits, new_hits = (gold & set(r["included_ids"]) for r in (bm, old, new))
            original_loss = bm_hits - old_hits
            pool = {c["id"] for path in old["candidate_paths"] for c in path["candidates"]}
            text.update(
                eligible=1,
                changed_seeds=int(changed_seeds),
                changed_context=int(changed_context),
                shared_with_bm25=len(new_hits & bm_hits),
                bm25_only=len(bm_hits - new_hits),
                protected_only_vs_bm25=len(new_hits - bm_hits),
                lost_from_combined=len(old_hits - new_hits),
                added_to_combined=len(new_hits - old_hits),
                rescued_original_bm25_losses=len(original_loss & new_hits),
                original_bm25_losses=len(original_loss),
                original_losses_still_candidates=len(original_loss & pool),
                protected_seed_unannotated=int(
                    bool(new.get("protected_broad_id")) and new["protected_broad_id"] not in gold
                ),
            )
            for name, other in (("bm25", bm_hits), ("combined", old_hits)):
                text.update(
                    {
                        f"complete_improved_vs_{name}": int(new_hits == gold and other != gold),
                        f"complete_regressed_vs_{name}": int(new_hits != gold and other == gold),
                    }
                )
            if split == "development" and original_loss:
                annotated = {
                    mid: _lost_cause(mid, bm, references[ANCHOR_VERSION], old)
                    for mid in sorted(original_loss)
                }
                for reasons in annotated.values():
                    causes.update(reasons)
                causes["rescued_among_top_broad_reachable"] += sum(
                    mid in new_hits and "reachable_under_bm25_from_top_broad_seed" in reasons
                    for mid, reasons in annotated.items()
                )
                details[identity] = {
                    "original_losses": annotated,
                    "rescued": sorted(original_loss & new_hits),
                    "bm25": _trace(bm),
                    "anchors": _trace(references[ANCHOR_VERSION]),
                    "combined": _trace(old),
                    "protected": _trace(new),
                }
        summary[split] = {
            "all_questions": dict(all_questions),
            "primary": dict(text),
            "development_diagnostic_occurrences": dict(causes),
        }
    write_json(output / "paired-policies.json", summary, pretty=True)
    write_json(output / "policy-metrics.json", metrics, pretty=True)
    write_json(output / "development" / "original-loss-traces.json", details)


def resources(output, fixture_path):
    with sampling() as sampler, TemporaryDirectory(dir=output) as directory:
        with sampler.during("adapted_input"):
            fixture = _read(fixture_path)
            messages = [Message(**row) for row in fixture["messages"]]
            question = Message(**fixture["question"])
            del fixture
        with sampler.during("shared_preparation"):
            wall_start, cpu_start = perf_counter_ns(), process_time_ns()
            encoder = MiniLM()
            store, preparation = prepare(
                Path(directory) / "shared.sqlite3",
                messages,
                (COMBINED_POLICY, PROTECTED_POLICY),
                encoder,
            )
            preparation.update(
                wall_ms=elapsed_ms(wall_start), cpu_ms=(process_time_ns() - cpu_start) / 1e6
            )
        samples = defaultdict(list)
        policies = COMBINED_POLICY, PROTECTED_POLICY
        for repeat in range(13):
            # Balance read order after the two first reads against the fresh index.
            for policy in policies[:: 1 if repeat % 2 == 0 else -1]:
                name = f"{'first' if repeat == 0 else 'warm'}:{policy}"
                with sampler.during(name):
                    profile = {}
                    wall_start, cpu_start = perf_counter_ns(), process_time_ns()
                    trace, _ = retrieve_trace(
                        store, question, RetrievalConfig(policy=policy), profile=profile
                    )
                    samples[name].append(
                        {
                            "wall_ms": elapsed_ms(wall_start),
                            "cpu_ms": (process_time_ns() - cpu_start) / 1e6,
                            **trace["timings_ms"],
                            **profile,
                        }
                    )
        write_json(
            output / "paired-resources.json",
            {
                "source_turns": len(messages),
                "history_characters": sum(len(m.text) for m in messages),
                "longest_turn_characters": max(len(m.text) for m in messages),
                "shared_preparation": preparation,
                "peak_sampled_working_set_bytes": sampler.peaks,
                "process_memory": sampler.sample(),
                "medians_ms": {
                    name: {
                        key: median(s[key] for s in runs)
                        for key in runs[0]
                        if runs[0][key] is not None
                    }
                    for name, runs in samples.items()
                },
                "observations_ms": dict(samples),
            },
            pretty=True,
        )


def broad_control(output, baseline):
    """Hold both broad seeds fixed while applying the unchanged graph expansion."""
    path, pin = pinned_file("locomo", RELEASES["locomo", "10"])
    adapter = LoCoMo(path)
    plan = adapter.plan()
    reference = _read(baseline / "run.json")
    config = RetrievalConfig()
    if (
        reference["source"] != pin
        or _read(baseline / "partitions.json") != plan
        or reference["policies"][VERSION] != asdict(config)
    ):
        raise ValueError("Broad control and reference protocol differ.")
    counters = defaultdict(Counter)
    with TemporaryDirectory(dir=output) as store_dir:
        for history in adapter.histories(plan, "development"):
            store, _ = prepare(
                Path(store_dir) / (history.key + ".sqlite3"),
                history.messages,
                (GRAPH_POLICY,),
                None,
            )
            rows = _read(baseline / "development" / "histories" / (history.key + ".json"))["rows"]
            broad = {row["question"]: row for row in rows if row["policy"] == VERSION}
            for case in history.cases:
                with store.snapshot() as db:
                    initial = retrieve(db, case.question, config)
                    if [b.seed.message.id for b in initial.bundles] != (
                        broad[case.question.id]["selected_ids"]
                    ):
                        raise ValueError("Broad seeds changed for the expansion control.")
                    bundles, _ = _extend(db, initial.bundles, config, graph=True)
                context = assemble(case.question, bundles, config.max_context_chars)
                gold = case.labels.turn_ids
                hits = len(gold.intersection(message.id for message in context.evidence))
                for key in ("all", case.labels.category):
                    stats = counters[key]
                    stats.update(
                        evaluated=1,
                        chars=context.characters,
                        sources=len(context.evidence),
                        utf8_bytes=context.utf8_bytes,
                    )
                    if eligibility(case.labels)["primary"]:
                        stats.update(
                            eligible=1,
                            gold=len(gold),
                            hits=hits,
                            macro_sum=hits / len(gold),
                            any=int(hits > 0),
                            complete=int(hits == len(gold)),
                        )
    write_json(output / "broad-seeds-graph.json", dict(counters), pretty=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    subcommands = parser.add_subparsers(dest="command", required=True)
    chronology_parser = subcommands.add_parser("chronology")
    chronology_parser.add_argument("--run", type=Path, action="append", default=[])
    paired = subcommands.add_parser("compare")
    for name in ("baseline", "development", "reserved"):
        paired.add_argument("--" + name, type=Path, required=True)
    benchmark = subcommands.add_parser("resources")
    benchmark.add_argument("--fixture", type=Path, required=True)
    control = subcommands.add_parser("broad-control")
    control.add_argument("--baseline", type=Path, required=True)
    args = parser.parse_args()
    output = safe_output(args.output)
    if args.command == "chronology":
        chronology(output, args.run)
    elif args.command == "compare":
        compare(output, args.baseline, args.development, args.reserved)
    elif args.command == "broad-control":
        broad_control(output, args.baseline)
    else:
        resources(output, args.fixture)


if __name__ == "__main__":
    main()
