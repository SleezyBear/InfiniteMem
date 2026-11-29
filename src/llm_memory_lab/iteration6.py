"""Offline breadth sweep analysis, synthetic replay, and shared-index measurements."""

import argparse
import json
from collections import Counter, defaultdict
from dataclasses import replace
from math import ceil
from pathlib import Path
from statistics import median
from tempfile import TemporaryDirectory
from time import perf_counter_ns, process_time_ns

from .breadth import BREADTH_CONFIGS
from .experimental import retrieve_for_policy
from .external import prepare, safe_output, sampling, write_json
from .iteration3 import SUITES
from .memory import COMBINED_POLICY, SEMANTIC_POLICIES, VERSION, assemble
from .replay import _distractors, elapsed_ms, run_suite
from .resource_bench import _ingest, _medians
from .semantic import MiniLM
from .store import Message


def _read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def _paths(row):
    paths = defaultdict(set)
    for path in row["candidate_paths"]:
        kind = "anchor" if path["name"].startswith("anchor_") else path["name"]
        paths[kind].update(candidate["id"] for candidate in path["candidates"])
    return paths


def _stages(row, gold):
    paths = _paths(row)
    candidates = set().union(*paths.values())
    seeds = set(row["selected_ids"])
    structural = {link["to"] for link in row["expansion_links"] if not link.get("association")}
    graph = {link["to"] for link in row["expansion_links"] if link.get("association")}
    final = set(row["included_ids"])
    probe = row.get("candidate_reach", {})
    reachable = {item for value in probe.values() for level in value.values() for item in level}
    selected_edges = {
        link["evidence"]
        for link in row["development_diagnostics"].get("potential_one_hop_from_seed", ())
    }
    budget = set(row["limits"]["budget_omitted_ids"])
    after = {
        "history": gold,
        "broad": paths["broad"],
        "anchor": paths["anchor"],
        "semantic": paths["semantic"],
        "union": candidates,
        "seeds": seeds,
        "structural": structural,
        "graph": graph,
        "before_packing": seeds | structural | graph,
        "final": final,
        "absent_from_candidates": gold - candidates - final,
        "candidate_unselected": candidates - seeds - final,
        "reachable_from_unselected": reachable - final,
        "direct_edge_from_selected": selected_edges - final,
        "missed_without_candidate_or_probed_path": gold
        - candidates
        - seeds
        - structural
        - graph
        - reachable
        - selected_edges
        - final,
        "omitted_during_packing": budget - final,
    }
    return {stage: len(gold & sources) for stage, sources in after.items()}


def _compare_pairs(rows, gold, comparisons, totals):
    details = {}
    for first, second in comparisons:
        previous, current = rows[first], rows[second]
        old, new = set(previous["included_ids"]), set(current["included_ids"])
        seed_ids = set(previous["selected_ids"])
        added_seeds = set(current["selected_ids"]) - seed_ids
        added, lost = new - old, old - new
        graph_gold = (
            gold
            & new
            & {link["to"] for link in current["expansion_links"] if link.get("association")} - old
        )
        budget = set(current["limits"]["budget_omitted_ids"])
        key = f"{first} -> {second}"
        graph_vs_wide = set(rows.get("bm25-6", {}).get("included_ids", ()))
        contributing_seeds = (added_seeds & added) | {
            link["from"]
            for link in current["expansion_links"]
            if link["from"] in added_seeds and link["to"] in added
        }
        totals[key].update(
            questions=1,
            added_sources=len(added),
            displaced_sources=len(lost),
            annotated_added=len(gold & added),
            annotated_lost=len(gold & lost),
            annotated_lost_in_budget=len(gold & lost & budget),
            sources_lost_in_budget=len(lost & budget),
            char_delta=current["size"]["characters"] - previous["size"]["characters"],
            utf8_delta=current["size"]["utf8_bytes"] - previous["size"]["utf8_bytes"],
            newly_admitted_seeds=len(added_seeds),
            added_seeds_without_distinct_final_sources=len(added_seeds - contributing_seeds),
            graph_annotated_added=len(graph_gold),
            complete_gains=int(bool(gold) and gold <= new and not gold <= old),
            complete_losses=int(bool(gold) and gold <= old and not gold <= new),
        )
        if "bm25-6" in rows:
            totals[key].update(
                graph_annotated_also_in_bm25_6=len(graph_gold & graph_vs_wide),
                graph_annotated_beyond_bm25_6=len(graph_gold - graph_vs_wide),
            )
        if len(previous["selected_ids"]) == len(current["selected_ids"]):
            totals[key].update(
                same_actual_seed_count_cases=1,
                same_actual_seed_count_gold=len(gold),
                same_actual_seed_count_old_hits=len(old & gold),
                same_actual_seed_count_new_hits=len(new & gold),
            )
        if added_seeds or added or lost:
            details[key] = {
                "seeds": {
                    seed: {
                        "reason": current["selection_reasons"][seed],
                        "paths": current["seed_provenance"][seed],
                        "included": seed in new,
                        "new_sources_via_expansion": sorted(
                            link["to"]
                            for link in current["expansion_links"]
                            if link["from"] == seed and link["to"] in added
                        ),
                    }
                    for seed in sorted(added_seeds)
                },
                "added_sources": sorted(added),
                "displaced_sources": sorted(lost),
                "newly_recovered": sorted(gold & added),
                "annotated_lost": sorted(gold & lost),
                "packing_losses": sorted(lost & budget),
                "unique_graph_gold": sorted(graph_gold),
            }
    return details


def _comparison_names(names, reference):
    pairs = [(VERSION, name) for name in names if name != VERSION]
    for sequence in (
        ("bm25-1", VERSION, "bm25-3", "bm25-4", "bm25-6"),
        ("graph-2", "graph-3", "graph-4", "graph-6"),
        ("graph-2", "additive-1", "additive-2"),
    ):
        pairs.extend(zip(sequence, sequence[1:]))
    pairs.extend((f"bm25-{n}", f"graph-{n}") for n in (3, 4, 6))
    pairs.extend((f"graph-{n + 2}", f"additive-{n}") for n in (1, 2))
    return tuple(
        dict.fromkeys(
            pair for pair in pairs if pair[0] in names | reference and pair[1] in names | reference
        )
    )


def _verify_baseline(row, ref):
    for key in (
        "configuration",
        "candidate_paths",
        "selected_ids",
        "expansion_links",
        "included_ids",
        "context_json",
        "eligibility",
        "limits",
    ):
        if row[key] != ref[key]:
            raise ValueError(f"Frozen reference differs in {key}.")


def _record_cost(row, costs, selections):
    name = row["policy"]
    costs[name].append((row["size"]["characters"], row["size"]["utf8_bytes"]))
    selections[name].update(
        seeds=len(row["selected_ids"]), expanded=row["expansion_count"], final=row["source_count"]
    )


def _verify_breadth(rows):
    if VERSION not in rows:
        return
    broad = rows[VERSION]["candidate_paths"][0]
    for name, config in BREADTH_CONFIGS.items():
        if name not in rows or name in (VERSION, COMBINED_POLICY):
            continue
        row = rows[name]
        if row["candidate_paths"][0] != broad:
            raise ValueError("Broad candidate path changed during the sweep.")
        lexical = list(dict.fromkeys(item["id"] for item in broad["candidates"]))
        if name.startswith("additive-"):
            if COMBINED_POLICY not in rows:
                continue
            combined = rows[COMBINED_POLICY]
            if row["candidate_paths"] != combined["candidate_paths"]:
                raise ValueError("Additive retrieval changed a Combined candidate path.")
            first = lexical[:2]
            proposals = [item for item in combined["selected_ids"] if item not in first]
            expected = first + proposals[: config.top_k - 2] if first else proposals
        else:
            expected = lexical[: config.top_k]
        if expected != row["selected_ids"]:
            raise ValueError("Seed selection differs from the declared breadth rule.")


def analyze(output, run, reference):
    summary = _read(run / "summary.json")
    split = summary["run"]["partition"]
    configs = set(summary["run"]["policies"])
    reference_file = "run.json"
    manifest = _read(run / reference_file)
    old_run = _read(reference / reference_file) if reference else None
    if old_run and (
        any(manifest[key] != old_run[key] for key in ("source", "split_version", "report_version"))
        or _read(run / "partitions.json") != _read(reference / "partitions.json")
    ):
        raise ValueError("Reference dataset pin or split differs.")
    references = {VERSION, COMBINED_POLICY} if reference else set()
    paired, stages = defaultdict(Counter), defaultdict(Counter)
    costs, selections = defaultdict(list), defaultdict(Counter)
    detail_count = 0
    for path in sorted((run / split / "histories").glob("*.json")):
        cases = defaultdict(dict)
        if reference:
            original = reference / split / "histories" / path.name
            if original.is_file():
                for row in _read(original)["rows"]:
                    if row["policy"] in references:
                        cases[row["question"]][row["policy"]] = row
        tested = set()
        for row in _read(path)["rows"]:
            name, identity = row["policy"], row["question"]
            if name in cases[identity]:
                _verify_baseline(row, cases[identity][name])
            cases[identity][name] = row
            tested.add(identity)
            _record_cost(row, costs, selections)
        local = {}
        for identity in sorted(tested):
            rows = cases[identity]
            if not configs.issubset(rows):
                raise ValueError("Incomplete policy set in a completed history.")
            _verify_breadth(rows)
            for name in set(rows) - configs:
                _record_cost(rows[name], costs, selections)
            example = rows[next(iter(sorted(configs)))]
            if not example["eligibility"]["primary"]:
                continue
            gold = set(example["labels"]["turn_ids"])
            for name, row in rows.items():
                if not row["eligibility"]["primary"] or set(row["labels"]["turn_ids"]) != gold:
                    raise ValueError("Paired annotations differ.")
                stages[name].update(_stages(row, gold))
                stages[name].update(
                    eligible=1,
                    selected=len(row["selected_ids"]),
                    expanded=row["expansion_count"],
                    annotated_cannot_fit=int(row["score"]["gold_exceeds_budget"]),
                    actual_budget_exclusion=int(bool(row["limits"]["budget_omitted_ids"])),
                    graph_limit_saturation=int(row["limits"]["extra_expansion_saturated"]),
                    near_budget=int(row["size"]["characters"] >= 5900),
                )
            pairs = _comparison_names(configs, set(rows) - configs)
            diagnostics = _compare_pairs(rows, gold, pairs, paired)
            # Reserved detailed reports remain in the original checkpoint directory.
            if diagnostics and split == "development":
                local[identity] = diagnostics
        if local:
            write_json(output / "development-marginals" / path.name, local)
            detail_count += len(local)
    size_percentiles = {}
    for name, sizes in costs.items():
        chars, utf8 = zip(*sizes, strict=True)
        ordered = sorted(chars)
        bytes_ordered = sorted(utf8)
        size_percentiles[name] = {
            "evaluated": len(chars),
            "median_chars": median(chars),
            "p95_chars": ordered[ceil(len(chars) * 0.95) - 1],
            "max_chars": ordered[-1],
            "median_utf8_bytes": median(utf8),
            "p95_utf8_bytes": bytes_ordered[ceil(len(utf8) * 0.95) - 1],
            "mean_selected_seeds": selections[name]["seeds"] / len(chars),
            "mean_expanded_sources": selections[name]["expanded"] / len(chars),
            "mean_final_sources": selections[name]["final"] / len(chars),
        }
    write_json(
        output / "breadth-analysis.json",
        {
            "partition": split,
            "results": summary["results"].get(split, {}),
            "primary_stage_counts": stages,
            "primary_paired_counts": paired,
            "all_query_size_percentiles": size_percentiles,
            "detailed_development_questions": detail_count,
        },
        pretty=True,
    )


def synthetic(output):
    encoder = MiniLM()
    totals = {}
    for suite, fixtures in SUITES.items():
        totals[suite] = {}
        for name, config in BREADTH_CONFIGS.items():
            report = run_suite(
                fixtures,
                output / suite / name,
                config,
                timing=False,
                encoder=encoder if config.policy in SEMANTIC_POLICIES else None,
            )
            totals[suite][name] = report["aggregate"]
    write_json(output / "comparison.json", totals, pretty=True)


def _workload(size, fixture):
    if fixture:
        saved = _read(fixture)
        sources = [Message(**row) for row in saved["messages"]]
        return sources, Message(**saved["question"]), None
    sources = _distractors(size - 1)
    if size == 25000:
        for i in range(9, len(sources), 10):
            sources[i] = replace(sources[i], text="It was delayed. " + sources[i].text)
    source = Message(
        "sample-evidence",
        "timing",
        "2030-01-02T00:00:00Z",
        "user",
        "The North station schedule conflicts with evening classes.",
    )
    sources.append(source)
    update = Message(
        "sample-update",
        "timing",
        "2030-01-03T00:00:00Z",
        "user",
        "The North station schedule now includes a later train.",
        reply_to=source.id,
    )
    question = Message(
        "sample-question",
        "timing",
        "2030-01-04T00:00:00Z",
        "user",
        "What is the North station schedule?",
    )
    return sources, question, update


def _timed_read(store, question, config):
    phases = {}
    wall, cpu = perf_counter_ns(), process_time_ns()
    with store.snapshot() as db:
        result = retrieve_for_policy(db, question, config, store.derived, profile=phases)
    retrieving = elapsed_ms(wall)
    started = perf_counter_ns()
    assembled = assemble(question, result.bundles, config.max_context_chars)
    return {
        **phases,
        "wall_ms": elapsed_ms(wall),
        "cpu_ms": (process_time_ns() - cpu) / 1e6,
        "retrieval_ms": retrieving,
        "assembly_ms": elapsed_ms(started),
        "broad_ms": result.broad_work_ms,
        "anchor_ms": result.anchor_work_ms,
        "semantic_ms": result.semantic_work_ms,
        "graph_ms": result.graph_work_ms,
        "chars": assembled.characters,
        "sources": len(assembled.evidence),
        "seeds": len(result.bundles),
    }


def resources(output, size, fixture, *, without_embeddings=False):
    settings = {
        name: config
        for name, config in BREADTH_CONFIGS.items()
        if not without_embeddings or config.policy not in SEMANTIC_POLICIES
    }
    incremental_name = "graph-4" if without_embeddings else "additive-2"
    with sampling() as sampler, TemporaryDirectory(dir=output) as directory:
        with sampler.during("input"):
            sources, question, update = _workload(size, fixture)
            source_count = len(sources)
        with sampler.during("initial_preparation"):
            wall, cpu = perf_counter_ns(), process_time_ns()
            encoder = None if without_embeddings else MiniLM()
            algorithms = tuple(config.policy for config in settings.values())
            store, initial = prepare(
                Path(directory) / "shared.sqlite3", sources, algorithms, encoder
            )
            initial["total_serial_ms"] = elapsed_ms(wall)
            initial["cpu_ms"] = (process_time_ns() - cpu) / 1e6
            del sources
        incremental = None
        if update:
            with sampler.during(f"incremental:{incremental_name}"):
                wall, cpu = perf_counter_ns(), process_time_ns()
                ingestion = _ingest(store, [update])
                measurement = _timed_read(store, question, settings[incremental_name])
                incremental = {
                    "total_serial_ms": elapsed_ms(wall),
                    "total_cpu_ms": (process_time_ns() - cpu) / 1e6,
                    "ingest": ingestion,
                    "read": measurement,
                    "index_bytes": store.path.stat().st_size,
                }
        reads = defaultdict(list)
        configurations = list(settings.items())
        for repetition in range(8):
            for name, config in configurations[:: 1 if repetition % 2 == 0 else -1]:
                with sampler.during(f"read:{name}"):
                    reads[name].append(_timed_read(store, question, config))
        write_json(
            output / "resources.json",
            {
                "sources_initial": source_count,
                "fixture": str(fixture) if fixture else None,
                "index_shared_by_all_configurations": True,
                "initial": initial,
                f"incremental_serial_{incremental_name.replace('-', '_')}": incremental,
                "first_reads_on_shared_index": {name: rows[0] for name, rows in reads.items()},
                "warm_read_medians": {name: _medians(rows[1:]) for name, rows in reads.items()},
                "sampled_working_set_by_phase": sampler.peaks,
                "process_memory": sampler.sample(),
            },
            pretty=True,
        )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    commands = parser.add_subparsers(dest="command", required=True)
    report = commands.add_parser("analyze")
    report.add_argument("--run", type=Path, required=True)
    report.add_argument("--reference", type=Path)
    commands.add_parser("synthetic")
    resource = commands.add_parser("resources")
    workload = resource.add_mutually_exclusive_group(required=True)
    workload.add_argument("--size", type=int, choices=(250, 2500, 25000))
    workload.add_argument("--fixture", type=Path)
    resource.add_argument("--without-embeddings", action="store_true")
    options = parser.parse_args()
    output = safe_output(options.output)
    if options.command == "analyze":
        analyze(output, options.run, options.reference)
    elif options.command == "synthetic":
        synthetic(output)
    else:
        resources(
            output, options.size, options.fixture, without_embeddings=options.without_embeddings
        )


if __name__ == "__main__":
    main()
