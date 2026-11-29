"""Aggregate exact principal outcomes and profile fresh offline engine work."""

import json
from collections import Counter, defaultdict
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter, process_time

import psutil

from .derived import DerivedIndexes
from .external import write_json
from .external_data import ExternalStore
from .iteration8 import digest, read
from .iteration8_checkpoint3 import case_path, histories
from .iteration8_runner import BatchEncoder, CachedModelBatches
from .iteration8_threshold_eval import telemetry
from .iteration8_threshold_report import Aggregate, interval
from .iteration8_thresholds import PATHS, enumerate_candidates, expand, merge, path_admissions
from .iteration9 import CONFIGS
from .iteration9_context import contextual_channels
from .iteration9_eval import choose, summarize_result
from .iteration9_scoring import add_context, original_channels


def paired_values(row, name):
    reference = row["results"]["individual-independent"]
    policy = row["results"][name]
    pre = set(policy["unrestricted"]["hits"])
    packed = set(policy["packed"]["hits"])
    before = set(reference["packed"]["hits"])
    misses = set(reference["unrestricted"]["hits"]) - pre
    restored = packed - before
    newly_lost = before - packed
    witnesses = set(row["previous_witnesses"])
    same_crowd = set(policy["witness"])
    need = row["groups"]
    values = {
        "cases": 1,
        "groups": need,
        "positive_cases": int(bool(need)),
        "history": row["history"],
        "examined": policy["examined"],
        "seed_hits": len(policy["seed_hits"]),
        "unrestricted_hits": len(pre),
        "packed_hits": len(packed),
        "unrestricted_complete": int(bool(need) and len(pre) == need),
        "packed_complete": int(bool(need) and len(packed) == need),
        "seeds": policy["seeds"],
        "seed_irrelevant": policy["seed_irrelevant"],
        "seed_share": policy["seeds"] / row["history"],
        "added_by_expansion": policy["unrestricted"]["sources"] - policy["seeds"],
        "expanded_share": policy["unrestricted"]["sources"] / row["history"],
        "strict_cases": int(row["strict"]),
        "strict_active": int(row["strict"] and bool(policy["packed"]["sources"])),
        "lost_before_packing": len(misses),
        "new_packed_lost": len(newly_lost),
        "recovered_at_packing": len(restored),
        "original_crowding_groups": len(witnesses),
        "remaining_crowding_groups": len(same_crowd),
        "new_crowding_groups": len(same_crowd - witnesses),
        "recovered_original_crowding": len(witnesses & packed),
        "recovered_original_crowding_case": int(bool(witnesses) and witnesses <= packed),
        "previous_filter_target": len(row["previous_omissions"]),
        "previous_filter_target_lost": len(set(row["previous_omissions"]) - pre),
        "previous_filter_target_packed": len(set(row["previous_omissions"]) & packed),
        "delta_hits": len(packed) - len(before),
        "delta_seeds": policy["seeds"] - reference["seeds"],
    }
    for stage in ("unrestricted", "packed"):
        result = policy[stage]
        values.update({f"{stage}_{k}": result[k] for k in ("chars", "bytes", "sources")})
        irrelevant = result["classes"].get("irrelevant", (0, 0))
        values[f"{stage}_irrelevant"], values[f"{stage}_irrelevant_chars"] = irrelevant
        values[f"{stage}_broken_dependencies"] = len(result["broken_dependencies"])
    for phase in ("admission", "expansion", "packing", "evaluation"):
        for kind, duration in policy.get(phase, {}).items():
            values[f"{phase}_{kind}"] = duration
    detail = {
        "lost_before_packing": sorted(misses),
        "lost_at_packing": sorted(newly_lost),
        "recovered_at_packing": sorted(restored),
        "original_crowding_still_lost": sorted(witnesses - packed),
    }
    return values, detail


def matched_frontiers(curves, baselines):
    rows = {}
    for cohort, control in baselines.items():
        n = control["hits"]
        if not n:
            continue
        for name in CONFIGS:
            points = curves[cohort, name]
            rows[cohort, name] = {
                "control": dict(control),
                "min_seeds_at_recall": {},
                "max_hits_at_volume": {},
            }
            out = rows[cohort, name]
            for fraction in (0.99, 0.995, 1.0):
                eligible = [
                    (v["seeds"], -v["hits"], point)
                    for point, v in points.items()
                    if v["hits"] >= n * fraction
                ]
                if eligible:
                    seeds, negative_hits, point = min(eligible)
                    out["min_seeds_at_recall"][str(fraction)] = [point, seeds, -negative_hits]
            for fraction in (0.25, 0.5, 0.75, 1.0):
                eligible = [
                    (-v["hits"], v["seeds"], point)
                    for point, v in points.items()
                    if v["seeds"] <= control["seeds"] * fraction
                ]
                if eligible:
                    negative_hits, seeds, point = min(eligible)
                    out["max_hits_at_volume"][str(fraction)] = [point, seeds, -negative_hits]
    return {" / ".join(key): value for key, value in rows.items()}


def report(root, previous, protocol, signature):
    choices = read(root / "selection.json")
    pin = digest(root / "selection.json")
    if choices["plan"] != signature:
        raise ValueError("Selection differs from the frozen protocol.")
    aggregate = defaultdict(Aggregate)
    contextual = defaultdict(Aggregate)
    seeded = defaultdict(Counter)
    curves = defaultdict(lambda: defaultdict(Counter))
    clusters = defaultdict(lambda: defaultdict(lambda: [0, 0]))
    coverage = Counter()
    incomplete = Counter()
    family_pairs = defaultdict(dict)
    with (root / "evidence-changes.jsonl").open("w", encoding="utf-8") as file:
        for key, unit in previous["units"].items():
            track = unit["track"]
            corpus = unit["stratum"] if track == "conversational" else track
            cluster = (
                unit["stratum"]
                if unit["stratum"].startswith("fixed-node-weighted-route")
                else unit["cluster"]
            )
            for variant in unit["cases"]:
                path = case_path(root / "principal", track, key, variant)
                if not path.exists():
                    incomplete[corpus] += 1
                    continue
                row = read(path)
                if (row["plan"], row["family"], row["variant"]) != (pin, key, variant) or row[
                    "results"
                ].keys() != set(CONFIGS):
                    raise ValueError(f"Incompatible principal receipt: {path}")
                coverage[corpus] += 1
                context = row["context"]
                contextual[corpus].add(
                    {
                        "documents": context["documents"],
                        "spans": context["spans"],
                        "index_bytes": context["index_bytes"],
                        "context_preparation_ms": context["preparation"]["wall_ms"],
                        "context_retrieval_ms": context["retrieval"]["wall_ms"],
                        "graph_only_preparation_ms": row["graph_only_preparation"]["wall_ms"],
                    }
                )
                curve_facets = ("all", unit["fold"], corpus, f"{corpus}/{unit['fold']}")
                for cohort in curve_facets:
                    seeded[cohort].update(
                        hits=row["old_control_structural"],
                        seeds=row["results"]["individual-independent"]["seeds"],
                        groups=row["groups"],
                        cases=1,
                    )
                    for name, options in row["curves_structural"].items():
                        for point, (seeds, hits) in options.items():
                            curves[cohort, name][point].update(
                                seeds=seeds, hits=hits, cases=1, groups=row["groups"]
                            )
                facets = [corpus, f"{corpus}/{unit['fold']}", f"{corpus}/{unit['stratum']}"]
                track_kind = "with-exchanges" if context["documents"] else "without-exchanges"
                facets.append(f"{corpus}/{track_kind}")
                if corpus == "synthetic":
                    facets.extend([variant, f"synthetic/required={row['groups']}"])
                    facets.extend(f"synthetic/tag={tag}" for tag in unit["tags"])
                    if row["strict"]:
                        facets.append("strict")
                    if variant == "similar-500" and row["previous_witnesses"]:
                        facets.append("original-56")
                details = {}
                for name in CONFIGS:
                    values, change = paired_values(row, name)
                    for facet in set(facets):
                        aggregate[facet, name].add(values)
                    for face in (corpus, f"{corpus}/{unit['fold']}"):
                        for metric in ("delta_hits", "delta_seeds"):
                            total = clusters[face, name, metric][cluster]
                            total[0] += values[metric]
                            total[1] += 1
                    if corpus == "synthetic":
                        family_pairs[key, name][variant] = values
                    if name != "individual-independent" and any(change.values()):
                        details[name] = change
                if details:
                    file.write(
                        json.dumps(
                            {
                                "corpus": corpus,
                                "family": key,
                                "variant": variant,
                                "changes": details,
                            }
                        )
                        + "\n"
                    )

    pairs = defaultdict(Aggregate)
    for (_, name), family in family_pairs.items():
        for variant, row in family.items():
            if not variant.startswith(("similar-", "unrelated-", "growth-")):
                continue
            control = "growth-250" if variant.startswith("growth-") else "base"
            if variant != control and control in family:
                measures = {
                    k: row[k] - family[control][k]
                    for k in (
                        "seeds",
                        "unrestricted_sources",
                        "unrestricted_chars",
                        "packed_sources",
                        "packed_chars",
                        "packed_hits",
                        "packed_irrelevant_chars",
                    )
                }
                measures["affected"] = int(measures["packed_hits"] < 0)
                pairs[variant, name].add(measures)
    result = {
        "complete": not incomplete,
        "coverage": dict(coverage),
        "missing": dict(incomplete),
        "choices": choices["choices"],
        "metrics": {" / ".join(k): value.describe() for k, value in aggregate.items()},
        "context_costs": {k: value.describe() for k, value in contextual.items()},
        "paired_cluster_intervals": {
            " / ".join(k): interval(value) for k, value in clusters.items()
        },
        "stress_pairs": {" / ".join(k): value.describe() for k, value in pairs.items()},
        "curves_structural": {" / ".join(k): value for k, value in curves.items()},
        "matched_structural_frontiers": matched_frontiers(curves, seeded),
    }
    write_json(root / "report.json", result)
    print({k: result[k] for k in ("complete", "coverage", "missing", "choices")}, flush=True)


def snapshot():
    row = psutil.Process().memory_info()
    return {
        "working_set": row.rss,
        "peak_working_set": getattr(row, "peak_wset", row.rss),
        "private": getattr(row, "private", None),
    }


def profile(root, previous, data, catalogue, protocol):
    selected = read(root / "selection.json")
    beginning, cpu = perf_counter(), process_time()
    encoder = BatchEncoder(CachedModelBatches(), capacity=96)
    load = telemetry(beginning, cpu)
    cases = {
        "synthetic": {("pump-calibration", f"growth-{size}") for size in (250, 2500, 25000)}
        | {("pump-calibration", "similar-500")}
    }
    nested = [key for key, unit in previous["units"].items() if "growth-25000" in unit["cases"]]
    dense = max(
        nested,
        key=lambda key: read(case_path(root / "context", "synthetic", key, "growth-25000"))[
            "documents"
        ],
    )
    cases["synthetic"].update((dense, f"growth-{size}") for size in (250, 2500, 25000))
    for key, unit in previous["units"].items():
        track = unit["track"]
        if track != "synthetic":
            cases.setdefault(track, set())
            if (
                track == "convomem"
                and not cases[track]
                or track == "conversational"
                and not any(
                    previous["units"][name]["stratum"] == unit["stratum"]
                    for name, _ in cases[track]
                )
            ):
                cases[track].add((key, unit["cases"][0]))
    summaries = []
    criteria = read(root.parent / "iteration8/checkpoint2/criteria.json")["criteria"]
    for track, keys in cases.items():
        for key, variant, messages, question, labels in histories(track, keys, data, catalogue):
            before = snapshot()
            expected = read(case_path(root / "principal", track, key, variant))["results"]
            with TemporaryDirectory(dir=root) as directory:
                tmp = Path(directory)
                start, cpu = perf_counter(), process_time()
                original = ExternalStore(
                    tmp / "original.sqlite3",
                    DerivedIndexes(graph=True, encoder=encoder),
                    measure_writes=True,
                )
                original.rebuild_derived()
                original.ingest(messages)
                original_preparation = telemetry(start, cpu)
                memory_after_original = snapshot()
                with original.snapshot() as db:
                    start, cpu = perf_counter(), process_time()
                    candidates = enumerate_candidates(original, db, question)
                    original_search = telemetry(start, cpu)
                    individual_bytes = (
                        db.execute("PRAGMA page_count").fetchone()[0]
                        * db.execute("PRAGMA page_size").fetchone()[0]
                    )
                    basic = original_channels(
                        {
                            "bm25": candidates.bm25,
                            "anchors": candidates.anchors,
                            "semantic": candidates.semantic,
                        }
                    )
                    contextual = contextual_channels(
                        messages, question, encoder, database=tmp / "exchanges.sqlite3"
                    )
                    after_context = snapshot()
                    both = add_context(basic, contextual)
                    states = {}
                    for name in CONFIGS:
                        start, cpu = perf_counter(), process_time()
                        seeds = (
                            merge({p: path_admissions(p, criteria[p], candidates) for p in PATHS})
                            if name == "individual-independent"
                            else choose(name, basic, both, selected)
                        )
                        admission = telemetry(start, cpu)
                        start, cpu = perf_counter(), process_time()
                        bundles, _ = expand(db, seeds, True, {})
                        expanded = telemetry(start, cpu)
                        result = summarize_result(question, bundles, labels, 6001, expanded)
                        states[name] = {
                            "seeds": len(seeds),
                            "admission": admission,
                            "expansion": expanded,
                            "packing": result["packing"],
                            "memory": snapshot(),
                            "receipt_parity": (
                                len(seeds) == expected[name]["seeds"]
                                and all(
                                    result[stage][field] == expected[name][stage][field]
                                    for stage in ("unrestricted", "packed")
                                    for field in ("hits", "sources", "chars")
                                )
                            ),
                        }
                with closing(original._connect()) as db:
                    db.execute("PRAGMA wal_checkpoint(TRUNCATE)")
                physical = (tmp / "original.sqlite3").stat().st_size
                context_size = (tmp / "exchanges.sqlite3").stat().st_size
                summaries.append(
                    {
                        "track": track,
                        "family": key,
                        "variant": variant,
                        "history": len(messages),
                        "idle_before": before,
                        "memory_after_original": memory_after_original,
                        "memory_after_context": after_context,
                        "original_preparation": original_preparation,
                        "original_search": original_search,
                        "individual_bytes": individual_bytes,
                        "individual_file_bytes": physical,
                        "context_file_bytes": context_size,
                        "context": {
                            k: contextual[k]
                            for k in (
                                "documents",
                                "spans",
                                "index_bytes",
                                "preparation",
                                "retrieval",
                            )
                        },
                        "policies": states,
                    }
                )
            print(f"Profiled {track} {variant}, {len(messages)} messages", flush=True)
    write_json(
        root / "live-profile.json", {"model_load": load, "cases": summaries, "final": snapshot()}
    )
