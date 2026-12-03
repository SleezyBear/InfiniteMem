"""Summarize Iteration 22 outcomes and the development-only abstention diagnostics."""

from collections import Counter, defaultdict
from statistics import mean, median

from iteration22 import COHORT, METHODS, read_manual, separation
from iteration22_perf import OUT

from llm_memory_lab.external import write_json
from llm_memory_lab.iteration8 import digest, read
from llm_memory_lab.iteration9 import fixed
from llm_memory_lab.iteration10 import require
from llm_memory_lab.iteration10_experiment_report import quantiles


def fold_rows(fold, signature):
    report = read(OUT / f"{fold}.json")
    require(report["protocol"] == signature, "Fold protocol differs")
    rows = []
    for spec in read(COHORT):
        if spec["fold"] == fold:
            path = OUT / fold / f"{spec['family']}-{spec['variant']}.json"
            row = read(path)
            require(row["protocol"] == signature, "Case protocol differs")
            rows.append(row)
    require(len(rows) == report["cases"] == 100, "Incomplete fold results")
    return rows


def calibrate(development):
    return {
        name: {
            "keep_necessary_and_support_floor": min(
                row["scores"][name][key]
                for row in development
                for key in set(row["necessary"]) | set(row["support"])
            ),
            "affirmative_query_floor": min(
                row["scores_evaluation"][name]["max_score"]
                for row in development
                if row["scope_has_required"]
            ),
        }
        for name in ("individual", "exchange")
    }


def floor_stats(row, name, cut):
    values = row["scores"][name]
    below = {
        key for key, score in values.items() if score < cut["keep_necessary_and_support_floor"]
    }
    new_groups = set().union(
        *(set(groups) for key, groups in row["registry"].items() if key not in below)
    )
    missing = set(row["registry_pool"]) - new_groups
    max_score = row["scores_evaluation"][name]["max_score"]
    gate = max_score < cut["affirmative_query_floor"]
    return {
        "candidates": len(values),
        "below_floor": len(below),
        "irrelevant": len(row["irrelevant"]),
        "irrelevant_below_floor": len(below & set(row["irrelevant"])),
        "strict_questions": int(row["strict"]),
        "strict_would_abstain": int(gate and row["strict"]),
        "positive_questions": int(row["scope_has_required"]),
        "positive_would_abstain": int(gate and row["scope_has_required"]),
        "necessary_below_floor": len(below & set(row["necessary"])),
        "support_below_floor": len(below & set(row["support"])),
        "dependency_parents_below_floor": len(below & {p for _, p in row["known_dependencies"]}),
        "groups_lost": len(missing),
        "cases_losing_group": int(bool(missing)),
    }


def cohort(rows, thresholds):
    overall, baseline, truncation = Counter(), Counter(), Counter()
    ranking = defaultdict(Counter)
    pairs, measures = defaultdict(Counter), defaultdict(list)
    packing, floors = defaultdict(Counter), defaultdict(Counter)
    pass_times, cpus, cpu_ms = defaultdict(list), defaultdict(list), Counter()
    supports, necessary_scores, irrelevant_scores = [], [], []
    for r in rows:
        known = set(r["necessary"])
        support = set(r["support"])
        clips = {key for key, p in r["window"].items() if p["tokens"] > p["kept"]}
        exchanges = r["resources"]["exchanges"]
        overall.update(
            cases=1,
            strict=r["strict"],
            pairs=len(r["window"]),
            exchanges=len(exchanges),
            registry_pool=len(r["registry_pool"]),
            exact_positive_sources=len(known),
            support_sources=len(support),
            explicitly_irrelevant_sources=len(r["irrelevant"]),
            separate_experience_sources=len(r["separate"]),
            hard_dependency_pairs=len(r["known_dependencies"]),
            cases_with_hard_dependencies=bool(r["known_dependencies"]),
            baseline_missing=len(set(r["registry_pool"]) - set(r["compression_packed"]["hits"])),
        )
        truncation.update(
            individual_clipped=len(clips),
            case_with_clipped_messages=bool(clips),
            necessary_clipped=len(clips & known),
            support_clipped=len(clips & support),
            exchanges_clipped=sum(x["tokens"] > x["kept"] for x in exchanges),
            extra_windows=sum(r["window"][key]["extra_windows"] for key in clips),
            clipped_tokens=sum(
                r["window"][key]["tokens"] - r["window"][key]["kept"] for key in clips
            ),
            questions_clipped=bool(r["resources"]["question_tokens_omitted"]),
        )
        before = set(r["assemblies"]["individual"]["metrics"]["hits"])
        after = set(r["assemblies"]["all_windows"]["metrics"]["hits"])
        truncation.update(
            alternate_window_groups_gained=len(after - before),
            alternate_window_groups_lost=len(before - after),
            alternate_window_top_changed=set(r["scores_evaluation"]["individual"]["top"])
            != set(r["scores_evaluation"]["all_windows"]["top"]),
        )
        for group in exchanges:
            if group["tokens"] <= group["kept"]:
                continue
            counts = [r["window"][key]["tokens"] for key in group["members"]]
            if sum(counts) != group["tokens"]:
                truncation["exchange_token_boundary_unverified"] += 1
                continue
            hidden, position = set(), 0
            for key, count in zip(group["members"], counts, strict=True):
                if position >= group["kept"]:
                    hidden.add(key)
                position += count
            truncation.update(
                exchange_members_completely_outside_window=len(hidden),
                exchange_necessary_completely_outside_window=len(hidden & known),
                exchange_support_completely_outside_window=len(hidden & support),
            )
        for key in clips:
            w = r["window"][key]
            improves = w["best_window"] > max(w["score"], w["audit_head"])
            truncation.update(
                window_beats_both_heads=improves,
                necessary_window_beats_both_heads=improves and key in known,
            )
        b = r["compression_packed"]
        baseline.update(
            hits=len(b["hits"]),
            chars=b["chars"],
            irrelevant=b["known_irrelevant"],
            irrelevant_chars=b["irrelevant_text_chars"],
            broken=len(b["broken_dependencies"]),
            strict_active=r["strict"] and bool(b["sources"]),
            strict_irrelevant=b["known_irrelevant"] if r["strict"] else 0,
            strict_chars=b["chars"] if r["strict"] else 0,
        )
        for name, value in r["scores_evaluation"].items():
            measured = r["scores"][name]
            negative = [measured[key] for key in r["irrelevant"] if key in measured]
            if negative:
                midpoint = median(negative)
                hard_parents = {parent for _, parent in r["known_dependencies"]}
                for label, candidates in (
                    ("support", support),
                    ("necessary", known),
                    ("hard_parent", hard_parents),
                ):
                    comparison = [measured[key] for key in candidates if key in measured]
                    ranking[name][f"{label}_compared_to_negative_median"] += len(comparison)
                    ranking[name][f"{label}_below_negative_median"] += sum(
                        score < midpoint for score in comparison
                    )
            ranking[name].update(
                top_necessary=value["top_necessary"],
                top_support=value["top_support"],
                top_irrelevant=value["top_irrelevant"],
                top_unknown=value["top_unknown"],
                top_separate=value["top_separate"],
                registry_groups=len(value["top_registry_groups"]),
                queries_with_top_necessary=bool(value["top_necessary"]),
                queries_with_top_irrelevant=bool(value["top_irrelevant"]),
                strict_ranked=r["strict"] and bool(value["top"]),
            )
            for label, stats in value.items():
                if label.endswith("_common"):
                    pairs[name, label].update(stats)
                    if stats["pairs"]:
                        measures[name, label].append(
                            (stats["correct"] + stats["ties"] / 2) / stats["pairs"]
                        )
        for name, a in r["assemblies"].items():
            metrics, paired = a["metrics"], a["paired"]
            packing[name].update(
                groups=len(metrics["hits"]),
                gained=len(paired["gained"]),
                lost=len(paired["lost"]),
                newly_broken=len(paired["new_broken"]),
                total_broken=len(metrics["broken_dependencies"]),
                necessary_gained=a["necessary_gained"],
                necessary_lost=a["necessary_lost"],
                support_gained=a["support_gained"],
                support_lost=a["support_lost"],
                irrelevant=a["known_irrelevant"],
                irrelevant_chars=a["irrelevant_text_chars"],
                chars=metrics["chars"],
                strict_active=r["strict"] and bool(metrics["sources"]),
                strict_irrelevant=a["known_irrelevant"] if r["strict"] else 0,
                strict_chars=metrics["chars"] if r["strict"] else 0,
            )
        for name, cut in thresholds.items():
            floors[name].update(floor_stats(r, name, cut))
        for name in ("individual", "exchange", "window_audit"):
            ts = r["resources"][name]
            if ts is not None:
                pass_times[name].append(ts["ms"])
                cpus[name].append(ts["cpu_percent_one_core"])
                cpu_ms[name] += ts["cpu_ms"]
        singles = r["scores"]["individual"]
        supports.extend(singles[k] for k in support)
        necessary_scores.extend(singles[k] for k in known)
        irrelevant_scores.extend(singles[k] for k in r["irrelevant"])
    return {
        "scope": overall,
        "baseline": baseline,
        "truncation": truncation,
        "top_ranked": dict(ranking),
        "packing": dict(packing),
        "development_floors": dict(floors),
        "comparison": {
            f"{name}/{measure}": stat
            | {
                "cases": len(measures[name, measure]),
                "macro_auc": mean(measures[name, measure]) if measures[name, measure] else None,
                "pair_auc": (stat["correct"] + stat["ties"] / 2) / stat["pairs"]
                if stat["pairs"]
                else None,
            }
            for (name, measure), stat in pairs.items()
        },
        "latency_ms_median_p95_max": {k: quantiles(v) for k, v in pass_times.items()},
        "percent_one_core_median_p95_max": {k: quantiles(v) for k, v in cpus.items()},
        "pooled_percent_one_core": {k: 100 * cpu_ms[k] / sum(v) for k, v in pass_times.items()},
        "logit_median_p95_max": {
            k: quantiles(v)
            for k, v in (
                ("support", supports),
                ("necessary", necessary_scores),
                ("irrelevant", irrelevant_scores),
            )
            if v
        },
    }


def indexed():
    report = read(OUT / "indexed-growth.json")
    require(report["complete"], "Incomplete indexed growth profile")
    groups = defaultdict(list)
    for row in report["rows"]:
        groups[row["size"]].append(row)
    return {
        "models": report["models"],
        "peak_bytes": report["peak_bytes"],
        "wall_seconds": report["wall_seconds"],
        "profiles": {
            str(size): {
                "candidate_counts": [row["candidates"] for row in rows],
                "indexing_ms": [row["indexing"]["ms"] for row in rows],
                "cold_baseline_ms": [row["cold_baseline"]["ms"] for row in rows],
                "first_assessment_ms": [row["first_augmented"]["assessment"]["ms"] for row in rows],
                "request_ms_median_p95_max": {
                    k: quantiles([rep[k]["ms"] for row in rows for rep in row["warm"]])
                    for k in (
                        "baseline",
                        "assessment",
                        "augmented",
                        "serial_assessment",
                        "serial_augmented",
                    )
                },
                "paired_added_ms_median_p95_max": quantiles(
                    [
                        rep["augmented"]["ms"] - rep["baseline"]["ms"]
                        for row in rows
                        for rep in row["warm"]
                    ]
                ),
                "peak_bytes": max(
                    rep["augmented"]["process_peak_bytes"] for row in rows for rep in row["warm"]
                ),
            }
            for size, rows in groups.items()
        },
    }


def reviewed(rows):
    manual = read_manual()
    counts = defaultdict(Counter)
    for row in rows:
        spec = manual.get((row["family"], row["variant"]))
        if spec is None:
            continue
        direct = {spec["identity"][str(n)] for n in spec["direct"]}
        topical = {spec["identity"][str(n)] for n in spec["other"] + spec["separate"]}
        support = {spec["identity"][str(n)] for n in spec["anchors"]}
        common = row["scores"]["fused"].keys() & row["scores"]["raw_cosine"].keys()
        for name, scores in row["scores"].items():
            top = set(row["scores_evaluation"][name]["top"])
            counter = counts[name]
            counter.update(
                questions=1,
                direct_top=bool(top & direct),
                useful_top=bool(top & (direct | support)),
                topical_top=bool(top & topical),
                direct_available=bool(common & direct),
            )
            for key, value in separation(scores, direct & common, topical & common).items():
                counter["direct_vs_known_distractor_" + key] += value
    return dict(counts)


def main():
    sig = digest(OUT / "protocol.json")
    dev = fold_rows("dev", sig)
    cut = calibrate(dev)
    cut_pin = fixed(
        OUT / "development-score-floors.json",
        {
            "protocol": sig,
            "development": digest(OUT / "dev.json"),
            "thresholds": cut,
        },
    )
    validation = fold_rows("validation", sig)
    require(
        {r["family"] for r in dev}.isdisjoint(r["family"] for r in validation), "Families overlap"
    )
    pilot = read(OUT / "pilot.json")
    for row in pilot["rows"]:
        row["warm_single_ms_median_p95_max"] = quantiles([v["ms"] for v in row.pop("warm_singles")])
    result = {
        "protocol": sig,
        "thresholds": cut_pin,
        "methods": METHODS,
        "pilot": pilot,
        "development": cohort(dev, cut),
        "validation": cohort(validation, cut),
        "combined": cohort(dev + validation, cut),
        "source_reviewed": {
            "development": reviewed(dev),
            "validation": reviewed(validation),
            "both": reviewed(dev + validation),
        },
        "within_corpus": {
            corpus: cohort([r for r in dev + validation if r["corpus"] == corpus], cut)
            for corpus in sorted({r["corpus"] for r in dev + validation})
        },
    }
    if (OUT / "indexed-growth.json").exists() and read(OUT / "indexed-growth.json").get("complete"):
        result["indexed_retrieval"] = indexed()
    write_json(OUT / "summary.json", result, pretty=True)


if __name__ == "__main__":
    main()
