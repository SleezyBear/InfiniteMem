"""Summarize resumable Set A Iteration 10 diagnosis receipts."""

import argparse
import json
from bisect import bisect_left, bisect_right
from collections import Counter, defaultdict
from time import perf_counter

import psutil

from .assembly import available_sources
from .external import write_json
from .iteration8 import digest, read
from .iteration8_checkpoint3 import case_path, histories
from .iteration8_checkpoint3 import metrics as packing_metrics
from .iteration8_runner import open_store
from .iteration8_threshold_eval import distribution
from .iteration8_thresholds import expand
from .iteration9 import read_control
from .iteration9_scoring import bucket, original_channels, unified
from .iteration10 import (
    BOUNDARIES,
    CP2,
    I9,
    OUT,
    POLICY,
    diagnosed_case,
    diagnosis_signatures,
    load_inputs,
    require,
)

MARGINS = (0.0, 0.05, 0.10, 0.15, 0.2, 0.25, 0.5, 1.0)


def curve_totals(rows):
    points = defaultdict(Counter)
    for row in rows:
        curve = row["curve"]
        for fraction in (0.0, *BOUNDARIES):
            bound = row["stage"]["ranked"] * fraction
            points[f"volume {fraction:g}"].update(
                curve_point(next(p for p in reversed(curve) if p[0] <= bound), row)
            )
        for score in MARGINS:
            point = next((p for p in reversed(curve[1:]) if p[4] >= score), curve[0])
            points[f"score {score:g}"].update(curve_point(point, row))
    return {k: dict(v) for k, v in points.items()}


def curve_point(point, row):
    return {
        "direct": point[0],
        "expanded": point[1],
        "hits": point[2],
        "groups": row["groups"],
        "complete_dependency_valid": int(point[2] == row["groups"] and not point[3]),
        "broken_dependencies": point[3],
    }


def sampled_packing(rows):
    totals = defaultdict(Counter)
    for row in rows:
        for fraction in BOUNDARIES:
            bound = fraction * row["stage"]["ranked"]
            size = next(point[0] for point in reversed(row["curve"]) if point[0] <= bound)
            packed = row["packing"].get(str(size))
            if packed is not None:
                totals[f"{fraction:g}"].update(
                    cases=1,
                    groups=row["groups"],
                    seeds=size,
                    packed_sources=packed[0],
                    packed_hits=packed[1],
                    broken=packed[2],
                )
    return {k: dict(v) for k, v in totals.items()}


def metrics(rows):
    totals = Counter()
    reasons = defaultdict(Counter)
    scores = defaultdict(list)
    hist = defaultdict(Counter)
    comp = defaultdict(Counter)
    packing = Counter()
    for row in rows:
        stage, disc = row["stage"], row["discrimination"]
        totals.update(stage)
        for name, field in (
            ("paths", "relationships"),
            ("new", "unique_new_by_reason"),
            ("irrelevant_new", "irrelevant_new_by_reason"),
        ):
            reasons[name].update(row[field])
        for name, field in (
            ("admitted_masks", "masks_admitted"),
            ("signal_counts", "signal_counts"),
            ("absent_required", "component_absent_required"),
            ("admitted_only_path", "admitted_only_path"),
            ("admitted_without_path", "admitted_without_path"),
        ):
            reasons[name].update(disc[field])
        for label, bins in disc["hist"].items():
            hist[label].update(bins)
        for label, paths in disc["component_hist"].items():
            for path, bins in paths.items():
                comp[f"{label}/{path}"].update(bins)
        for key in (
            "direct",
            "structural_only",
            "graph_only",
            "expanded",
            "packed",
            "ranked",
            "direct_irrelevant",
            "expansion_only_hits",
            "duplicate_paths",
        ):
            scores[key].append(stage[key])
        for key in ("preparation_ms", "expansion_ms", "wall_ms"):
            scores[key].append(row[key])
        scores["archived_index_preparation_ms"].append(row["archived_preparation"]["wall_ms"])
        for key in ("unique_scores", "largest_tie", "largest_irrelevant_tie"):
            scores[key].append(disc[key])
        if row["curve"][-1][0]:
            scores["top_score"].append(row["curve"][1][4])
        if disc["auc"] is not None:
            scores["annotated_auc"].append(disc["auc"])
            low, high = disc["required_range"]
            lower, upper = disc["irrelevant_range"]
            totals["cases_with_score_overlap"] += int(max(low, lower) <= min(high, upper))
        totals.update(
            groups=row["groups"],
            cases=1,
            required_unscored=disc["required_unscored"],
            irrelevant_unscored=disc["irrelevant_unscored"],
            nonmonotonic_recall_steps=row["nonmonotonic"],
            maximum_hits=row["maximum_hits"],
            best_dependency_valid_hits=row["best_dependency_valid"][2],
        )
        if row["groups"]:
            totals["positive_cases"] += 1
            optimal = row["minimum_complete"]
            totals["ceiling_complete_cases"] += int(optimal is not None)
            if optimal is not None:
                direct, expanded, _ = optimal
                packed_sources, packed_hits, broken = row["packing"][str(direct)]
                packing.update(
                    groups=row["groups"],
                    replayed_cases=1,
                    sources=packed_sources,
                    hits=packed_hits,
                    broken_dependencies=broken,
                    full_packed=int(packed_hits == row["groups"] and not broken),
                )
                scores["minimum_direct"].append(direct)
                scores["minimum_expanded"].append(expanded)
                scores["minimum_fraction_history"].append(direct / stage["history"])
                previous_size = next(p[0] for p in reversed(row["curve"]) if p[0] < direct)
                scores["minimum_boundary_tie"].append(direct - previous_size)
                scores["direct_minus_minimum"].append(stage["direct"] - direct)
                scores["expanded_minus_minimum"].append(stage["expanded"] - expanded)
                totals.update(minimum_direct=direct, minimum_expanded=expanded)
                totals.update(
                    minimum_less_than_actual=int(direct < stage["direct"]),
                    minimum_equal_to_actual=int(direct == stage["direct"]),
                    minimum_more_than_actual=int(direct > stage["direct"]),
                    minimum_at_least_half_history=int(direct * 2 >= stage["history"]),
                    minimum_at_least_nine_tenths_history=int(direct * 10 >= stage["history"] * 9),
                )
        sampled = sorted((int(size), values[1]) for size, values in row["packing"].items())
        totals["sampled_packing_decrease"] += int(
            any(b[1] < a[1] for a, b in zip(sampled, sampled[1:]))
        )
    decisive = [r for r in rows if r["groups"]]
    return {
        "totals": dict(totals),
        "distribution": {k: distribution(v) for k, v in scores.items()},
        "per_path": {k: dict(v) for k, v in reasons.items()},
        "score_hist": {k: dict(v) for k, v in hist.items()},
        "component_hist": {k: dict(v) for k, v in comp.items()},
        "packing_at_minimum": dict(packing),
        "curves_positive": curve_totals(decisive),
        "sampled_packing": sampled_packing(decisive),
    }


def focal(row):
    return {
        "history": row["stage"]["history"],
        "direct": row["stage"]["direct"],
        "structural_only": row["stage"]["structural_only"],
        "graph_only": row["stage"]["graph_only"],
        "expanded": row["stage"]["expanded"],
        "packed": row["stage"]["packed"],
        "groups": row["groups"],
        "expanded_hits": row["stage"]["expanded_hits"],
        "packed_hits": row["stage"]["packed_hits"],
        "minimum_complete": row["minimum_complete"],
        "auc": row["discrimination"]["auc"],
        "largest_irrelevant_tie": row["discrimination"]["largest_irrelevant_tie"],
    }


def labelled_vote_conflicts(rows, calibration):
    counts = Counter()
    for row in rows:
        for fused, lexical, anchor, semantic in row["discrimination"]["required_scores"].values():
            if fused is None:
                counts["no_available_vote"] += 1
                continue
            if fused >= 0.2:
                continue
            counts["fused_below_cutoff"] += 1
            votes = {
                path: calibration[path][bucket(path, score)]
                for path, score in zip(
                    ("bm25", "anchors", "semantic"), (lexical, anchor, semantic), strict=True
                )
                if score is not None
            }
            if max(votes.values()) < 0.2:
                counts["every_available_vote_below_cutoff"] += 1
            else:
                counts["at_least_one_vote_clears_cutoff"] += 1
            if votes.get("semantic", 0) >= 0.2 and votes.get("bm25", 1) < 0.2:
                counts["strong_semantic_and_weak_bm25"] += 1
    return dict(counts)


def common_cutoff_bound(rows):
    required = [row for row in rows if row["groups"]]
    if not required or any(row["minimum_complete"] is None for row in required):
        return {"cases": len(required), "unattainable": True}
    cutoff = min(row["minimum_complete"][2] for row in required)
    result = Counter()
    for row in required:
        point = next((p for p in reversed(row["curve"][1:]) if p[4] >= cutoff), row["curve"][0])
        result.update(curve_point(point, row))
    return {
        "cases": len(required),
        "necessary_maximum_cutoff": cutoff,
        "volume_lower_bound": dict(result),
    }


def matched(families, start, finish):
    paired = Counter()
    delta = defaultdict(list)
    for rows in families.values():
        if start not in rows or finish not in rows:
            continue
        left, right = rows[start], rows[finish]
        paired["families"] += 1
        for key in ("direct", "expanded", "expanded_hits", "packed_hits", "ranked"):
            delta[key].append(right["stage"][key] - left["stage"][key])
        a, b = left["discrimination"], right["discrimination"]
        if a["auc"] is not None and b["auc"] is not None:
            delta["auc"].append(b["auc"] - a["auc"])
        if left["best_bm25"] is not None and right["best_bm25"] is not None:
            delta["bm25_best_ratio"].append(right["best_bm25"] / left["best_bm25"])
        a = {mid: a["required_scores"][i] for i, mid in left["required_ids"].items()}
        b = {mid: b["required_scores"][i] for i, mid in right["required_ids"].items()}
        for mid in a.keys() & b.keys():
            for i, key in enumerate(("fused", "bm25", "anchors", "semantic")):
                x, y = a[mid][i], b[mid][i]
                if x is None or y is None:
                    paired[f"{key}_status_changed"] += int((x is None) != (y is None))
                else:
                    d = y - x
                    paired[f"{key}_pairs"] += 1
                    paired[f"{key}_changed"] += int(abs(d) > 1e-9)
                    paired[f"{key}_decreased"] += int(d < -1e-9)
                    delta[f"{key}_delta"].append(d)
    return {"counts": dict(paired), "deltas": {k: distribution(v) for k, v in delta.items()}}


def strict_comparison(rows, strict, calibration):
    lengths = {r["stage"]["history"] for r in strict}
    positive = [
        r
        for r in rows
        if r["corpus"] == "synthetic" and r["groups"] and r["stage"]["history"] in lengths
    ]

    def tops(cohort):
        return [r["curve"][1][4] for r in cohort if len(r["curve"]) > 1]

    labeled, controls = tops(positive), sorted(tops(strict))
    auc = sum((bisect_left(controls, x) + bisect_right(controls, x)) / 2 for x in labeled)
    signals = Counter()
    for row in strict:
        disc = row["discrimination"]
        for path in ("bm25", "anchors", "semantic"):
            bins = disc["component_hist"]["irrelevant"][path]
            signals[f"{path}_has_vote_at_cutoff"] += int(
                any(calibration[path][int(i)] >= 0.2 for i in bins)
            )
            signals[f"any_admitted_with_{path}"] += int(
                row["stage"]["direct"] > disc["admitted_without_path"][path]
            )
            signals[f"any_admitted_without_{path}"] += int(disc["admitted_without_path"][path] > 0)
    return {
        "histories_matched_by_length": sorted(lengths),
        "positive_n": len(positive),
        "strict_n": len(strict),
        "positive_top": distribution(labeled),
        "strict_top": distribution(controls),
        "rank_auc": auc / (len(labeled) * len(controls)) if labeled and controls else None,
        "signal_presence": dict(signals),
        "positive": metrics(positive),
    }


def summarize():
    started = perf_counter()
    units = read(CP2 / "protocol.json")["units"]
    expected = {
        case_path(OUT / "cases", unit["track"], key, variant)
        for key, unit in units.items()
        for variant in unit["cases"]
    }
    paths = set((OUT / "cases").glob("*/*.json"))
    require(len(expected) == 6090 and paths == expected, "Diagnosis inventory incomplete")
    rows = [read(path) for path in sorted(paths)]
    current, predecessor = diagnosis_signatures(
        digest(I9 / "protocol.json"), digest(I9 / "selection.json")
    )
    for row in rows:
        accepted = (current, predecessor) if row["corpus"] == "synthetic" else (current,)
        require(row["signature"] in accepted, "Mixed diagnosis runs")
    cohorts = defaultdict(list)
    families = defaultdict(dict)
    large = {}
    exceptions = []
    for row in rows:
        variant = row["variant"]
        cohorts[row["corpus"]].append(row)
        if row["strict"]:
            cohorts["strict"].append(row)
        if variant.startswith("growth-"):
            cohorts[variant].append(row)
            cohorts["nested"].append(row)
        if variant.startswith(("similar-", "unrelated-")):
            cohorts[f"crowding/{variant}"].append(row)
            cohorts["crowding"].append(row)
        if row["corpus"] == "synthetic":
            families[row["family"]][variant] = row
            if row["groups"]:
                cohorts[f"synthetic-positive/{row['stratum']}"].append(row)
        if row["exceptions"]:
            exceptions.append(
                {
                    "family": row["family"],
                    "variant": variant,
                    "corpus": row["corpus"],
                    "stage": row["stage"],
                    "minimum_complete": row["minimum_complete"],
                    "packing": row["packing"],
                    "details": row["exceptions"],
                }
            )
    for family, variants in sorted(families.items()):
        if "growth-25000" in variants:
            large[family] = {
                variant: focal(variants[variant])
                for variant in ("growth-250", "growth-2500", "growth-25000")
            }
            for variant in large[family]:
                cohorts[f"large/{variant}"].append(variants[variant])
    require(len(large) == 51 and len(cohorts["strict"]) == 333, "Focal case inventory differs")
    profiles = read(I9 / "live-profile.json")
    calibration = read(I9 / "selection.json")["calibration"]["individual"]
    comparisons = [
        ("growth-250", "growth-2500"),
        ("growth-250", "growth-25000"),
        ("base", "similar-10"),
        ("base", "similar-500"),
        ("base", "unrelated-500"),
    ]
    report = {
        "coverage": Counter(row["corpus"] for row in rows),
        "cohorts": {k: metrics(v) for k, v in sorted(cohorts.items())},
        "paired": {f"{a} to {b}": matched(families, a, b) for a, b in comparisons},
        "labelled_vote_conflicts": {
            k: labelled_vote_conflicts(cohorts[k], calibration)
            for k in ("synthetic", "rumba", "lufy", "convomem", "growth-25000")
        },
        "common_cutoff_bound": {
            "all": common_cutoff_bound(rows),
            "corpora": {
                k: common_cutoff_bound(cohorts[k])
                for k in ("synthetic", "rumba", "lufy", "convomem", "growth-25000")
            },
        },
        "strict_comparison": strict_comparison(rows, cohorts["strict"], calibration),
        "diagnostic_resources": read(OUT / "resources.json"),
        "synthetic_profile": read(OUT / "synthetic-diagnostic-profile.json"),
        "case_elapsed_seconds": {
            key: sum(row["wall_ms"] for row in group) / 1000
            for key, group in cohorts.items()
            if key in ("synthetic", "rumba", "lufy", "convomem")
        },
        "archived_fresh_engine_peak_bytes": profiles["final"]["peak_working_set"],
        "diagnostic_case_bytes": sum(path.stat().st_size for path in paths),
    }
    memory = psutil.Process().memory_info()
    report["summary_resources"] = {
        "seconds_before_write": perf_counter() - started,
        "peak_working_set_bytes": getattr(memory, "peak_wset", memory.rss),
    }
    write_json(OUT / "summary.json", report, pretty=True)
    write_json(OUT / "large-history-families.json", large, pretty=True)
    write_json(OUT / "exceptions.json", {"cases": exceptions}, pretty=True)
    print(report["coverage"], report["diagnostic_case_bytes"], flush=True)


def profile_synthetic():
    """Measure one replay-heavy 25,000-source case in a fresh diagnostic process."""
    previous, data, catalogue, protocol, selection = load_inputs()
    units = previous["units"]
    candidates = [
        read(case_path(OUT / "cases", "synthetic", key, "growth-25000"))
        for key, unit in units.items()
        if unit["track"] == "synthetic" and "growth-25000" in unit["cases"]
    ]
    largest = max(
        candidates,
        key=lambda r: (r["stage"]["ranked"], r["stage"]["expanded"], len(r["curve"]), r["wall_ms"]),
    )
    identity = (largest["family"], largest["variant"])
    for key, variant, messages, question, labels in histories(
        "synthetic", {identity}, data, catalogue
    ):
        row = diagnosed_case(
            "synthetic",
            key,
            variant,
            messages,
            question,
            labels,
            protocol,
            selection,
            units[key],
            digest(I9 / "protocol.json"),
            digest(I9 / "selection.json"),
        )
        require(row["stage"] == largest["stage"], "Profile replay differs")
        memory = psutil.Process().memory_info()
        result = {
            "family": key,
            "variant": variant,
            "wall_ms": row["wall_ms"],
            "preparation_ms": row["preparation_ms"],
            "expansion_ms": row["expansion_ms"],
            "peak_working_set_bytes": getattr(memory, "peak_wset", memory.rss),
        }
        write_json(OUT / "synthetic-diagnostic-profile.json", result)
        print(result, flush=True)
        return
    raise ValueError("Profile case unavailable")


def confirm_external_packing():
    """Resolve packed group identity for the two ConvoMem pre-packing losses."""
    previous, data, catalogue, protocol, selection = load_inputs()
    pending = {}
    with (I9 / "evidence-changes.jsonl").open(encoding="utf-8") as source:
        for line in source:
            entry = json.loads(line)
            change = entry["changes"].get(POLICY, {})
            if entry["corpus"] == "convomem" and change.get("lost_before_packing"):
                pending[entry["family"], entry["variant"]] = change["lost_before_packing"]
    require(len(pending) == 2, "Unexpected ConvoMem loss inventory")
    results = []
    for key, variant, messages, question, labels in histories("convomem", pending, data, catalogue):
        saved = read(case_path(OUT / "cases", "convomem", key, variant))
        size, expanded, cutoff = saved["minimum_complete"]
        _, trace = read_control("convomem", key, variant, protocol["prior_criteria"])
        chosen = unified(
            original_channels(trace),
            selection["calibration"]["individual"],
            "calibrated-weighted",
            cutoff,
        )
        with open_store(OUT, None, len(messages)) as store:
            store.ingest(messages)
            with store.snapshot() as db:
                bundles, _ = expand(db, chosen, True, {})
                available = {src.sequence: src for src in available_sources(bundles).values()}
                assessment, _ = packing_metrics(question, bundles, available, labels)[0]()
        archived = saved["packing"][str(size)]
        require(
            len(chosen) == size
            and len(available) == expanded
            and len(assessment["packed"]["hits"]) == archived[1],
            "Exception replay differs from saved cutoff result",
        )
        results.append(
            {
                "family": key,
                "variant": variant,
                "previously_missing": pending[key, variant],
                "packed_hits_at_minimum": assessment["packed"]["hits"],
            }
        )
    require(len(results) == len(pending), "Incomplete exception replay")
    write_json(OUT / "exception-packing.json", {"cases": results}, pretty=True)
    print(results, flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--profile-synthetic", action="store_true")
    modes.add_argument("--confirm-external-packing", action="store_true")
    args = parser.parse_args()
    if args.profile_synthetic:
        profile_synthetic()
    elif args.confirm_external_packing:
        confirm_external_packing()
    else:
        summarize()


if __name__ == "__main__":
    main()
