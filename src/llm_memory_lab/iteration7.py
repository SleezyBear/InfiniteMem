"""Replay fixed retrieval traces for the offline assembly experiment."""

import argparse
import json
import tracemalloc
from collections import Counter, defaultdict
from dataclasses import asdict
from math import ceil
from pathlib import Path
from statistics import median
from tempfile import TemporaryDirectory
from time import perf_counter_ns, process_time_ns

from .assembly import PROVENANCE_ASSEMBLER, assemble_provenance, available_sources
from .breadth import BREADTH_CONFIGS
from .experimental import retrieve_for_policy
from .external import (
    RELEASES,
    development_sample,
    eligibility,
    prepare,
    safe_output,
    sampling,
    score_case,
    write_json,
)
from .external_data import LoCoMo, LongMemEval, pinned_file
from .external_report import accumulate, results
from .iteration3 import SUITES
from .iteration6 import _workload
from .memory import SEMANTIC_POLICIES, Bundle, Expansion, Source, _serialize, assemble
from .replay import aggregate, elapsed_ms, replay_fixture, retrieve_trace
from .semantic import MiniLM

CONFIGS = ("fts5-bm25-dialogue-v1", "bm25-4", "bm25-6", "graph-4", "additive-2")


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def _manifest_adapter(run):
    manifest = read(run / "run.json")
    key = manifest["dataset"], manifest["variant"]
    path, pin = pinned_file(key[0], RELEASES[key])
    if manifest["source"] != pin or manifest["partition"] != "development":
        raise ValueError("Expected a development run on the pinned release.")
    if key[0] == "locomo":
        adapter = LoCoMo(path)
    else:
        oracle, oracle_pin = pinned_file("longmemeval", RELEASES["longmemeval", "oracle"])
        if manifest["oracle_pairing_source"] != oracle_pin:
            raise ValueError("LongMemEval partition source differs.")
        adapter = LongMemEval(path, oracle)
    plan = adapter.plan()
    if plan != read(run / "partitions.json"):
        raise ValueError("The saved partition plan differs.")
    if "development_sample" in manifest:
        picked = development_sample(plan, manifest["development_sample"])
        if picked != read(run / "development-cohort.json"):
            raise ValueError("The original fixed development cohort differs.")
    for name in CONFIGS:
        if manifest["policies"].get(name) != asdict(BREADTH_CONFIGS[name]):
            raise ValueError(f"Missing or different saved configuration {name}.")
    return adapter, plan


def histories(run):
    adapter, plan = _manifest_adapter(run)
    for history in adapter.histories(plan, "development"):
        path = run / "development" / "histories" / f"{history.key}.json"
        if not path.is_file():
            continue
        saved = read(path)
        if saved["turns_available"] != len(history.messages):
            raise ValueError("Available history differs from the recorded checkpoint.")
        sources = {
            message.id: Source(i, message) for i, message in enumerate(history.messages, start=1)
        }
        cases = {case.question.id: case for case in history.cases}
        rows = defaultdict(dict)
        for row in saved["rows"]:
            if row["policy"] not in CONFIGS:
                continue
            labels = cases[row["question"]].labels
            if (
                row["eligibility"] != eligibility(labels)
                or set(row["labels"]["turn_ids"]) != set(labels.turn_ids)
                or set(row["labels"]["session_ids"]) != set(labels.session_ids)
            ):
                raise ValueError("Checkpoint eligibility or annotation mapping differs.")
            rows[row["question"]][row["policy"]] = row
        yield history, sources, cases, rows


def bundles_from_trace(row, sources):
    links = defaultdict(list)
    limits = row["limits"]["expansion_limits"]
    for link in row["expansion_links"]:
        links[link["from"]].append(
            Expansion(sources[link["to"]], link["reason"], link.get("association"))
        )
    return [
        Bundle(sources[seed], tuple(links[seed]), tuple(limits.get(seed, ())))
        for seed in row["selected_ids"]
    ]


def verify_assembly(row, original):
    if (
        original.context_json != row["context_json"]
        or original.omitted_ids != row["limits"]["budget_omitted_ids"]
        or original.budget_excluded_seeds != row["limits"]["budget_excluded_seed_bundles"]
    ):
        raise ValueError("Rehydrated bundle order or exact baseline assembly differs.")


def _cost(question, sources):
    return len(_serialize(question, sources)[1])


def _parts(question, sources):
    shell = _cost(question, {})
    return shell, {key: _cost(question, {key: source}) - shell for key, source in sources.items()}


def _attempts(question, bundles, budget):
    accepted = {}
    decisions = []
    for bundle in bundles:
        additions = available_sources([bundle])
        proposed = accepted | additions
        before, after = _cost(question, accepted), _cost(question, proposed)
        decision = after <= budget
        decisions.append(
            {
                "seed": bundle.seed.message.id,
                "before": before,
                "already_accepted_sources": list(accepted),
                "wanted_sources": list(additions),
                "additional_chars": after - before,
                "remaining_before": budget - before,
                "proposed_chars": after,
                "accepted": decision,
            }
        )
        if decision:
            accepted = proposed
    return decisions


def _independent(output, history, cases, rows):
    encoder = MiniLM()
    count = 0
    with TemporaryDirectory(dir=output) as directory:
        store, _ = prepare(
            Path(directory) / "independent.sqlite3",
            history.messages,
            tuple(BREADTH_CONFIGS[name].policy for name in CONFIGS),
            encoder,
        )
        for identity, recorded in list(rows.items())[:8]:
            for name in CONFIGS:
                fresh, _ = retrieve_trace(store, cases[identity].question, BREADTH_CONFIGS[name])
                fresh = json.loads(json.dumps(fresh, ensure_ascii=False))
                for key in (
                    "configuration",
                    "candidate_paths",
                    "selected_ids",
                    "expansion_links",
                    "context_json",
                    "limits",
                ):
                    if recorded[name][key] != fresh[key]:
                        raise ValueError(f"Independent retrieval differs in {key}.")
                count += 1
    return count


def diagnose(run, output, independent):
    totals = defaultdict(Counter)
    checked = 0
    details = {}
    query_costs = {}
    for history, sources, cases, rows in histories(run):
        if independent and not checked:
            checked = _independent(output, history, cases, rows)
        for identity, recorded in rows.items():
            case = cases[identity]
            row_costs = {}
            for name in CONFIGS:
                row = recorded[name]
                bundles = bundles_from_trace(row, sources)
                question = case.question
                budget = row["configuration"]["max_context_chars"]
                original = assemble(question, bundles, budget)
                verify_assembly(row, original)
                total = totals[name]
                total.update(
                    evaluated=1,
                    queries_with_excluded_bundles=int(bool(original.budget_excluded_seeds)),
                )
                primary = row["eligibility"]["primary"]
                if not primary:
                    total.update(
                        excluded_from_primary=1,
                        without_turn_annotations=int(not row["labels"]["turn_ids"]),
                    )
                gold = set(row["labels"]["turn_ids"])
                fixed = available_sources(bundles)
                supported = gold & fixed.keys()
                included = {message.id for message in original.evidence}
                gold_sources = {key: fixed[key] for key in supported}
                shell, costs = _parts(question, gold_sources)
                gold_chars = _cost(question, gold_sources)
                cost = shell
                ceiling = 0
                for chars in sorted(costs.values()):
                    cost += chars + bool(ceiling)
                    if cost > budget:
                        break
                    ceiling += 1
                missed = supported - included
                discovered = {
                    item["id"] for path in row["candidate_paths"] for item in path["candidates"]
                }
                if primary:
                    total.update(
                        eligible=1,
                        gold=len(gold),
                        seed_hits=len(gold & set(row["selected_ids"])),
                        prepack=len(supported),
                        final=len(gold & included),
                        packing_losses=len(missed),
                        queries_with_packing_loss=int(bool(missed)),
                        ceiling=ceiling,
                        prepack_gold_exceeds_budget=int(gold_chars > budget),
                        prepack_zero_annotations=int(not supported),
                        missing_outside_prepack=len(gold - fixed.keys()),
                        discovered_outside_prepack=len((gold - fixed.keys()) & discovered),
                        absent_from_all_candidates_and_prepack=len(
                            gold - discovered - fixed.keys()
                        ),
                    )
                row_costs[name] = {
                    "primary": primary,
                    "turn_eligible": row["eligibility"]["turn"],
                    "annotations": len(gold),
                    "gold_chars": gold_chars,
                    "prepack": len(supported),
                    "final": len(gold & included),
                    "max_fitting_annotations": ceiling,
                    "no_prepack_annotations": not supported,
                }
                if missed:
                    base_chars, costs = _parts(question, fixed)
                    reverse = assemble(question, list(reversed(bundles)), budget)
                    details[f"{identity}/{name}"] = {
                        "candidate_paths": row["candidate_paths"],
                        "seed_order": row["selected_ids"],
                        "seed_provenance": row["seed_provenance"],
                        "expansion_links": row["expansion_links"],
                        "question_shell_chars": base_chars,
                        "source_object_chars": costs,
                        "bundle_attempts": _attempts(question, bundles, budget),
                        "final": row["included_ids"],
                        "omitted_gold": sorted(missed),
                        "reverse_bundle_order_recovered": sorted(
                            missed & {message.id for message in reverse.evidence}
                        ),
                        **row_costs[name],
                    }
            query_costs[identity] = row_costs
    write_json(
        output / "ceiling.json",
        {"independently_verified_retrievals": checked, "totals": totals, "queries": query_costs},
        pretty=True,
    )
    write_json(output / "packing-failures.json", details)


def _with_assembly(row, assembly):
    return {
        **row,
        "included_ids": [message.id for message in assembly.evidence],
        "source_count": len(assembly.evidence),
        "context_json": assembly.context_json,
        "size": {
            "characters": assembly.characters,
            "utf8_bytes": assembly.utf8_bytes,
            "model_tokens": None,
        },
        "limits": {
            **row["limits"],
            "budget_overflow": assembly.over_budget,
            "budget_omitted_ids": assembly.omitted_ids,
            "budget_excluded_seed_bundles": assembly.budget_excluded_seeds,
        },
    }


def _exchange_status(fixed, included):
    complete, split, excluded, absent = set(), set(), set(), set()
    for child, source in fixed.items():
        parent = source.message.reply_to
        if parent is None:
            continue
        pair = (parent, child)
        if parent not in fixed:
            if child in included:
                absent.add(pair)
        elif parent in included and child in included:
            complete.add(pair)
        elif parent in included or child in included:
            split.add(pair)
        else:
            excluded.add(pair)
    return {
        key: sorted(value)
        for key, value in (
            ("complete", complete),
            ("split", split),
            ("excluded", excluded),
            ("absent_parent", absent),
        )
    }


def _summary(total, population, sizes):
    report = results(total, population)
    chars, utf8 = zip(*sizes, strict=True)
    report["context_percentiles"] = {
        unit: {"median": median(values), "p95": sorted(values)[ceil(0.95 * len(values)) - 1]}
        for unit, values in (("characters", chars), ("utf8_bytes", utf8))
    }
    report["annotated_packing_retention"] = (
        total["prepack_retained"] / total["prepack_annotated"]
        if total["prepack_annotated"]
        else None
    )
    return report


def _marginal_record(configurations, gold):
    first = configurations[CONFIGS[0]]
    leaders = first["candidate_paths"][0]["candidates"]
    gap = (
        (leaders[1]["bm25"] - leaders[0]["bm25"]) / abs(leaders[0]["bm25"])
        if (len(leaders) >= 2 and leaders[0]["bm25"])
        else None
    )
    top = leaders[0]["id"] if leaders else None
    agree = len(configurations["additive-2"]["seed_provenance"].get(top, ())) > 1
    rows = []
    for key, old, new in (("3-4", CONFIGS[0], "bm25-4"), ("5-6", "bm25-4", "bm25-6")):
        a, b = configurations[old], configurations[new]
        prior = set(a["included_ids"]) & gold
        gained = (set(b["included_ids"]) & gold) - prior
        added_seeds = set(b["selected_ids"]) - set(a["selected_ids"])
        supported = added_seeds | {
            edge["to"] for edge in b["expansion_links"] if edge["from"] in added_seeds
        }
        rows.append(
            {
                "addition": key,
                "top_gap": gap,
                "path_agreement": agree,
                "top_turn_is_annotated": top in gold,
                "gained": len(gained),
                "gained_via_added_seeds_or_expansion": len(gained & supported),
                "lost": len(prior - set(b["included_ids"])),
                "added_chars": b["size"]["characters"] - a["size"]["characters"],
            }
        )
    return rows


def _marginal_summary(rows):
    gaps = sorted(r["top_gap"] for r in rows if r["top_gap"] is not None and r["addition"] == "3-4")
    quartile = gaps[ceil(0.75 * len(gaps)) - 1] if gaps else None
    totals = defaultdict(Counter)
    for row in rows:
        flags = {
            "top_seed_annotated": row["top_turn_is_annotated"],
            "top_gap_at_least_p75": quartile is not None
            and row["top_gap"] is not None
            and row["top_gap"] >= quartile,
            "top_source_multiple_paths": row["path_agreement"],
        }
        total = totals[row["addition"]]
        total.update(
            queries=1,
            queries_with_gains=int(row["gained"] > 0),
            gained_turns=row["gained"],
            gained_via_extra_seeds_or_expansions=row["gained_via_added_seeds_or_expansion"],
            lost_turns=row["lost"],
            more_chars_without_gain=int(row["added_chars"] > 0 and not row["gained"]),
        )
        for name, value in flags.items():
            total.update(
                {name: int(value), name + "_with_late_gain": int(value and row["gained"] > 0)}
            )
    return {"relative_bm25_top_gap_p75": quartile, "transitions": totals}


def compare(run, output):
    scores = defaultdict(Counter)
    populations = defaultdict(Counter)
    sizes = defaultdict(list)
    deltas = defaultdict(Counter)
    baseline_marginal, new_marginal = [], []
    detailed = 0
    for history, sources, cases, rows in histories(run):
        raw_chars = sum(len(message.text) for message in history.messages)
        reports = {}
        for identity, recorded in rows.items():
            case = cases[identity]
            transformed = {}
            changes = {}
            for name in CONFIGS:
                row = recorded[name]
                bundles = bundles_from_trace(row, sources)
                fixed = available_sources(bundles)
                budget = row["configuration"]["max_context_chars"]
                original = assemble(case.question, bundles, budget)
                verify_assembly(row, original)
                decisions = []
                start = perf_counter_ns()
                packed = assemble_provenance(
                    case.question, bundles, budget, baseline=original, decisions=decisions
                )
                elapsed_assembly = elapsed_ms(start)
                alternative = _with_assembly(row, packed)
                alternative["timings_ms"] = {**row["timings_ms"], "assembly": elapsed_assembly}
                start = perf_counter_ns()
                alternative["score"] = score_case(history, case, alternative, budget, raw_chars)
                alternative["score"]["evaluation_ms"] = elapsed_ms(start)
                transformed[name] = alternative
                gold = set(row["labels"]["turn_ids"])
                prepack = gold & fixed.keys()
                old_ids, new_ids = set(row["included_ids"]), set(alternative["included_ids"])
                gained, lost = new_ids - old_ids, old_ids - new_ids
                primary = row["eligibility"]["primary"]
                lost_gold, gained_gold = lost & gold, gained & gold
                deltas[name].update(
                    evaluated=1,
                    changed=int(bool(gained or lost)),
                    any_annotated_lost=len(lost_gold),
                    any_annotated_gained=len(gained_gold),
                    primary_lost=len(lost_gold) if primary else 0,
                    primary_gained=len(gained_gold) if primary else 0,
                    new_unannotated=len(gained - gold),
                    removed_unannotated=len(lost - gold),
                )
                if decisions or gained or lost:
                    changes[name] = {
                        "eligible_primary": primary,
                        "newly_recovered": sorted(gained_gold),
                        "previously_recovered_lost": sorted(lost_gold),
                        "added": sorted(gained),
                        "removed": sorted(lost),
                        "new_final_ids": alternative["included_ids"],
                        "old_final_ids": row["included_ids"],
                        "chars": [original.characters, packed.characters],
                        "seed_provenance": row["seed_provenance"],
                        "all_expansion_paths": row["expansion_links"],
                        "decisions": decisions,
                        "before_exchanges": _exchange_status(fixed, old_ids),
                        "after_exchanges": _exchange_status(fixed, new_ids),
                    }
                groups = [("overall", "all"), ("cohort", row["labels"]["cohort"])]
                if primary:
                    groups.extend([("primary", "all"), ("category", row["labels"]["category"])])
                    if "conversation_number" in history.audit:
                        groups.append(("conversation", str(history.audit["conversation_number"])))
                for kind, label in groups:
                    population = populations[name, kind, label]
                    population.update(
                        released=1,
                        planned=1,
                        primary_eligible=int(primary),
                        turn_eligible=int(row["eligibility"]["turn"]),
                    )
                    for method, observation in (
                        ("bundle", row),
                        (PROVENANCE_ASSEMBLER, alternative),
                    ):
                        index = name, kind, label, method
                        total = scores[index]
                        accumulate(total, observation)
                        included = set(observation["included_ids"])
                        total.update(
                            {
                                f"reply_edges_{tag}": len(pairs)
                                for tag, pairs in _exchange_status(fixed, included).items()
                            }
                        )
                        if row["eligibility"]["turn"]:
                            total.update(
                                prepack_annotated=len(prepack),
                                prepack_retained=len(prepack & included),
                                zero_prepack_queries=int(not prepack),
                            )
                        sizes[index].append(
                            (observation["size"]["characters"], observation["size"]["utf8_bytes"])
                        )
            if changes:
                reports[identity] = changes
                detailed += 1
            example = recorded[CONFIGS[0]]
            if example["eligibility"]["primary"]:
                gold = set(example["labels"]["turn_ids"])
                baseline_marginal.extend(_marginal_record(recorded, gold))
                new_marginal.extend(_marginal_record(transformed, gold))
        if reports:
            write_json(output / "decisions" / f"{history.key}.json", reports)
    paired = {}
    for index, total in sorted(scores.items()):
        name, kind, label, method = index
        paired.setdefault(name, {}).setdefault(kind, {}).setdefault(label, {})[method] = _summary(
            total, populations[name, kind, label], sizes[index]
        )
    write_json(
        output / "paired.json",
        {
            "retrieval_source": str(run),
            "metrics": paired,
            "matched_changes": deltas,
            "queries_with_local_decisions": detailed,
            "marginal": {
                "bundle": _marginal_summary(baseline_marginal),
                PROVENANCE_ASSEMBLER: _marginal_summary(new_marginal),
            },
            "marginal_query_records": {
                "bundle": baseline_marginal,
                PROVENANCE_ASSEMBLER: new_marginal,
            },
        },
        pretty=True,
    )


def _annotated_recovered(row):
    return {
        identity
        for group in row["quality"]["recovered_groups"]
        for identity in group["matched_ids"]
    }


def synthetic(output):
    encoder = MiniLM()
    summaries = {}
    for suite, fixtures in SUITES.items():
        summaries[suite] = {}
        for name in CONFIGS:
            config = BREADTH_CONFIGS[name]
            original, changed = [], []
            query_rows = []
            for fixture in sorted(fixtures.glob("*.json")):
                rows = replay_fixture(
                    fixture,
                    config,
                    paired_assembler=assemble_provenance,
                    encoder=encoder if config.policy in SEMANTIC_POLICIES else None,
                )
                for row in rows:
                    comparison = row.pop("paired_assembly")
                    alternate = {**row, **comparison}
                    old, new = _annotated_recovered(row), _annotated_recovered(alternate)
                    original.append(row)
                    changed.append(alternate)
                    query_rows.append(
                        {
                            "before": row,
                            "after": alternate,
                            "new_annotations": sorted(new - old),
                            "lost_annotations": sorted(old - new),
                        }
                    )
            summaries[suite][name] = {
                "bundle": aggregate(original),
                PROVENANCE_ASSEMBLER: aggregate(changed),
            }
            write_json(output / suite / f"{name}.json", {"queries": query_rows})
    write_json(output / "comparison.json", summaries, pretty=True)


def _resource_inputs(size, run):
    if size is not None:
        messages, question, update = _workload(size, None)
        return messages, question, update, ("bm25-6", "graph-4")
    for history, _, cases, rows in histories(run):
        for identity, configured in rows.items():
            if configured["bm25-6"]["limits"]["budget_omitted_ids"]:
                return history.messages, cases[identity].question, None, ("bm25-6", "graph-4")
    raise ValueError("No captured BM25 6 budget pressure in that run.")


def _read_measurement(store, question, config, assembler):
    wall, cpu = perf_counter_ns(), process_time_ns()
    with store.snapshot() as db:
        retrieval = retrieve_for_policy(db, question, config, store.derived)
    retrieval_ms = elapsed_ms(wall)
    start = perf_counter_ns()
    packed = assembler(question, retrieval.bundles, config.max_context_chars)
    assembly_ms = elapsed_ms(start)
    return {
        "retrieval_ms": retrieval_ms,
        "assembly_ms": assembly_ms,
        "complete_read_ms": elapsed_ms(wall),
        "cpu_ms": (process_time_ns() - cpu) / 1e6,
        "context_chars": packed.characters,
    }


def resources(output, size, run):
    with sampling() as sampler, TemporaryDirectory(dir=output) as directory:
        with sampler.during("benchmark_input"):
            messages, question, update, names = _resource_inputs(size, run)
            source_count = len(messages)
        with sampler.during("serial_preparation"):
            wall, cpu = perf_counter_ns(), process_time_ns()
            store, initial = prepare(
                Path(directory) / "shared.sqlite3",
                messages,
                tuple(BREADTH_CONFIGS[name].policy for name in names),
                None,
            )
            initial.update(serial_wall_ms=elapsed_ms(wall), cpu_ms=(process_time_ns() - cpu) / 1e6)
            del messages
        incremental = None
        if update is not None:
            with sampler.during("incremental_source_and_index"):
                wall, cpu = perf_counter_ns(), process_time_ns()
                store.ingest([update])
                incremental = {
                    "serial_wall_ms": elapsed_ms(wall),
                    "cpu_ms": (process_time_ns() - cpu) / 1e6,
                }
        records = {}
        for name in names:
            config = BREADTH_CONFIGS[name]
            methods = (("bundle", assemble), (PROVENANCE_ASSEMBLER, assemble_provenance))
            runs = defaultdict(list)
            for repetition in range(11):
                for method, assembler in methods[:: 1 if repetition % 2 == 0 else -1]:
                    with sampler.during(f"{name}/{method}"):
                        runs[method].append(_read_measurement(store, question, config, assembler))
            with store.snapshot() as db:
                retrieval = retrieve_for_policy(db, question, config, store.derived)
            fixed = available_sources(retrieval.bundles)
            details = {}
            for method, assembler in methods:
                budget = config.max_context_chars
                tracemalloc.start()
                try:
                    packed = assembler(question, retrieval.bundles, budget)
                    traced_bytes = tracemalloc.get_traced_memory()[1]
                finally:
                    tracemalloc.stop()
                selected = {message.id: fixed[message.id] for message in packed.evidence}
                serialize_ms = []
                for _ in range(10):
                    start = perf_counter_ns()
                    _serialize(question, selected)
                    serialize_ms.append(elapsed_ms(start))
                details[method] = {
                    "python_traced_assembly_peak_bytes": traced_bytes,
                    "median_single_final_serialization_ms": median(serialize_ms),
                    "omitted_sources": len(packed.omitted_ids),
                }
            records[name] = {
                method: {
                    "first": rows[0],
                    "warm_count": len(rows) - 1,
                    "warm_median_ms": {key: median(r[key] for r in rows[1:]) for key in rows[0]},
                    **details[method],
                }
                for method, rows in runs.items()
            }
        write_json(
            output / "resources.json",
            {
                "sources_before_append": source_count,
                "history_run": str(run) if run else None,
                "shared_index": "SQLite FTS and graph",
                "initial": initial,
                "incremental": incremental,
                "reads": records,
                "sampled_working_sets": sampler.peaks,
                "process_memory": sampler.sample(),
            },
            pretty=True,
        )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    commands = parser.add_subparsers(dest="command", required=True)
    diagnosis = commands.add_parser("diagnose")
    diagnosis.add_argument("--run", type=Path, required=True)
    diagnosis.add_argument("--verify-independent", action="store_true")
    comparison = commands.add_parser("compare")
    comparison.add_argument("--run", type=Path, required=True)
    comparison.add_argument("--assembler", choices=(PROVENANCE_ASSEMBLER,), required=True)
    commands.add_parser("synthetic")
    resource = commands.add_parser("resources")
    workload = resource.add_mutually_exclusive_group(required=True)
    workload.add_argument("--size", type=int, choices=(250, 2500, 25000))
    workload.add_argument("--run", type=Path)
    options = parser.parse_args()
    output = safe_output(options.output)
    if options.command == "diagnose":
        diagnose(options.run, output, options.verify_independent)
    elif options.command == "compare":
        compare(options.run, output)
    elif options.command == "synthetic":
        synthetic(output)
    else:
        resources(output, options.size, options.run)


if __name__ == "__main__":
    main()
