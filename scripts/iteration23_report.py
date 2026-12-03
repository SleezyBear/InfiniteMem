"""Aggregate the Iteration 23 saved-score replay and projected assessment costs."""

from collections import Counter
from statistics import mean

from iteration23 import OUT, POLICIES, PRIOR

from llm_memory_lab.external import write_json
from llm_memory_lab.iteration8 import digest, read
from llm_memory_lab.iteration10 import require
from llm_memory_lab.iteration10_experiment_report import quantiles


def misses(row):
    return bool(row["diagnostic"]["pool_groups_omitted"])


def full_useful(row):
    return bool(row["results"]["full_pool"]["paired"]["gained"])


def incidence(rows, feature):
    hits = [r for r in rows if feature(r)]
    misses_pool = sum(misses(r) for r in rows)
    full_recoveries = sum(full_useful(r) for r in rows)
    return {
        "queries": len(rows),
        "flagged": len(hits),
        "miss_queries": misses_pool,
        "misses_flagged": sum(misses(r) for r in hits),
        "model_gain_queries": full_recoveries,
        "model_gains_flagged": sum(full_useful(r) for r in hits),
        "model_losses_flagged": sum(
            bool(r["results"]["full_pool"]["paired"]["lost"]) for r in hits
        ),
        "flags_without_pool_miss": sum(not misses(r) for r in hits),
    }


def conditions(rows):
    for name in rows[0]["signals"]:
        yield name, lambda row, name=name: row["signals"][name]
    for name in (
        "top_exact_fused_tie",
        "unique_top_explicitly_irrelevant",
        "unique_top_wrong_experience",
        "unique_top_has_no_annotated_evidence",
    ):
        yield name, lambda row, name=name: row["diagnostic"][name]


def summarize_method(rows, method, load_ms):
    c = Counter()
    costs = []
    for row in rows:
        entry = row["results"][method]
        paired, cost = entry["paired"], entry["cost"]
        baseline = row["results"]["compression"]
        full = row["results"]["full_pool"]
        called = cost["consulted"]
        gained = set(paired["gained"])
        missed_full = set(full["paired"]["gained"]) - gained
        c.update(
            consulted=called,
            cases=1,
            delivered_groups=len(entry["hits"]),
            group_gains=len(gained),
            group_losses=len(paired["lost"]),
            necessary_sources_gained=entry["necessary_gained"],
            necessary_sources_lost=entry["necessary_lost"],
            supporting_sources_gained=entry["support_gained"],
            supporting_sources_lost=entry["support_lost"],
            newly_broken=len(paired["new_broken"]),
            gain_queries=bool(gained),
            loss_queries=bool(paired["lost"]),
            changed_deliveries=entry["changed"],
            explicit_irrelevant=entry["known_irrelevant"],
            explicit_irrelevant_chars=entry["known_irrelevant_chars"],
            strict_activated=row["strict"] and entry["nonempty"],
            missed_pool_issue_unconsulted=not called and misses(row),
            full_gain_groups_missed_unconsulted=len(missed_full) if not called else 0,
            full_gain_queries_missed_unconsulted=not called and bool(missed_full),
            full_gain_groups_missed_after_consult=len(missed_full) if called else 0,
            full_gain_groups_retained=len(set(full["paired"]["gained"]) & gained),
            novel_groups_gained=len(gained - set(full["paired"]["gained"])),
            consulted_no_group_gain=called and not gained,
            consulted_no_tracked_benefit=called
            and not (
                gained
                or entry["necessary_gained"]
                or entry["support_gained"]
                or entry["known_irrelevant_chars"] < baseline["known_irrelevant_chars"]
            ),
            consulted_with_only_group_losses=called and bool(paired["lost"]) and not gained,
            exchanges=cost["exchanges"],
            original_memories=cost["original_memories"],
            full_exchanges=cost["full_exchanges"],
            unchanged_largest_tensor=called and cost["shape_proxy_ratio"] >= 1,
            largest_shape_proxy_reduced=called and 0 < cost["shape_proxy_ratio"] < 1,
        )
        costs.append(cost)
    names = ("count", "padded_power_1", "padded_power_2")
    called = [x for x in costs if x["consulted"]]
    latency = {key: quantiles([x["added_ms_estimates"][key] for x in costs]) for key in names}
    return {
        "counts": c,
        "per_consult_exchanges_median_p95_max": quantiles([x["exchanges"] for x in called])
        if called
        else None,
        "per_consult_memories_median_p95_max": quantiles([x["original_memories"] for x in called])
        if called
        else None,
        "per_consult_largest_batch_shape_ratio_median_p95_max": quantiles(
            [x["shape_proxy_ratio"] for x in called]
        )
        if called
        else None,
        "warm_model_only_ms_median_p95_max": latency,
        "warm_model_only_mean_ms": {
            key: mean(x["added_ms_estimates"][key] for x in costs) for key in names
        },
        "consult_only_warm_ms_median_p95_max": quantiles(
            [x["added_ms_estimates"]["padded_power_2"] for x in called]
        )
        if called
        else None,
        "lazy_load_model_only_ms_median_p95_max": {
            key: quantiles(
                [
                    x["added_ms_estimates"]["padded_power_2"] + (ms if x["consulted"] else 0)
                    for x in costs
                ]
            )
            for key, ms in load_ms.items()
        },
        "worst_saved_full_pass_when_consulted_ms": max(
            (x["saved_full_pass_ms"] for x in called), default=0
        ),
    }


def summarize(rows, loads):
    overflow = [r for r in rows if r["signals"]["overflow"]]
    evidence = [r for r in rows if r["results"]["compression"]["hits"] or misses(r)]
    exploratory = {}
    for name, feature in conditions(rows):
        if name.startswith("unique_top_"):
            continue
        projected = [
            row
            | {
                "results": row["results"]
                | {"signal_only": row["results"]["full_pool" if feature(row) else "compression"]}
            }
            for row in rows
        ]
        exploratory[name] = summarize_method(projected, "signal_only", loads)
    return {
        "scope": {
            "questions": len(rows),
            "strict": sum(r["strict"] for r in rows),
            "questions_with_available_evidence": len(evidence),
            "questions_missing_available_evidence": sum(misses(r) for r in rows),
        },
        "signals": {name: incidence(rows, feature) for name, feature in conditions(rows)},
        "signals_within_overflow": {
            name: incidence(overflow, feature) for name, feature in conditions(rows)
        },
        "signals_within_evidence_cases": {
            name: incidence(evidence, feature) for name, feature in conditions(rows)
        },
        "policies": {name: summarize_method(rows, name, loads) for name in POLICIES},
        "exploratory_single_signal_full_pool": exploratory,
        "observed_feature_computation_ms_median_p95_max": quantiles(
            [r["frontier_feature_ms"] for r in rows]
        ),
    }


def score_gaps(rows):
    strata = {
        "baseline_omitted_available": [],
        "baseline_delivered_available": [],
        "unique_top_labelled_irrelevant_on_evidence_question": [],
    }
    for row in rows:
        if not (row["results"]["compression"]["hits"] or misses(row)):
            continue
        case = read(PRIOR / row["fold"] / f"{row['family']}-{row['variant']}.json")
        scores = sorted(case["scores"]["fused"].values(), reverse=True)
        if len(scores) < 2:
            continue
        gap = scores[0] - scores[1]
        where = "baseline_omitted_available" if misses(row) else "baseline_delivered_available"
        strata[where].append(gap)
        if row["diagnostic"]["unique_top_explicitly_irrelevant"]:
            strata["unique_top_labelled_irrelevant_on_evidence_question"].append(gap)
    return {
        key: {
            "count": len(values),
            "score_gap_median_p95_max": quantiles(values) if values else None,
        }
        for key, values in strata.items()
    }


def main():
    reports = {}
    pin = digest(OUT / "protocol.json")
    for fold in ("dev", "validation"):
        data = read(OUT / f"{fold}.json")
        require(data["protocol"] == pin, "Saved fold protocol differs")
        reports[fold] = data
    dev, val = (reports[x]["rows"] for x in ("dev", "validation"))
    require({x["family"] for x in dev}.isdisjoint(x["family"] for x in val), "Families overlap")
    pilot = read(PRIOR / "pilot.json")
    old = read(PRIOR / "summary.json")
    loads = {
        "fast_observed_load": pilot["cross_load"]["ms"],
        "live_observed_load": old["indexed_retrieval"]["models"]["cross"]["ms"],
        "slow_observed_load": max(
            read(PRIOR / f"{f}.json")["model_load"]["ms"] for f in ("dev", "validation")
        ),
    }
    audit = [
        {
            "family": row["family"],
            "variant": row["variant"],
            "corpus": row["corpus"],
            "signals": row["signals"],
            "outcomes": {name: r["paired"] for name, r in row["results"].items()},
            "audit": row["audit"],
        }
        for row in val
        if row["audit"]
    ]
    require(
        sum(d["delta"] == "gained" for a in audit for d in a["audit"]) == 7,
        "Validation gain audit is incomplete",
    )
    require(
        sum(d["delta"] == "lost" for a in audit for d in a["audit"]) == 2,
        "Validation loss audit is incomplete",
    )
    write_json(OUT / "validation-changes.json", {"protocol": pin, "cases": audit}, pretty=True)
    write_json(
        OUT / "summary.json",
        {
            "protocol": pin,
            "fold_sha256": {f: digest(OUT / f"{f}.json") for f in reports},
            "development": summarize(dev, loads),
            "validation": summarize(val, loads),
            "combined": summarize(dev + val, loads),
            "fused_best_vs_runner_up_gap": {
                "development": score_gaps(dev),
                "validation": score_gaps(val),
            },
            "model_cost_reference": {
                "load_ms": loads,
                "first_actual_score_ms": pilot["rows"][0]["first_single"]["ms"],
                "resident_model_extra_bytes": (
                    pilot["cross_load"]["rss_bytes"] - pilot["embedding_load"]["rss_bytes"]
                ),
                "two_models_idle_sample_bytes": pilot["two_models_rss_bytes"],
                "full_pool_observed_peak_bytes": pilot["peak_bytes"],
                "indexed_small_pool_observed_peak_bytes": old["indexed_retrieval"]["peak_bytes"],
            },
        },
        pretty=True,
    )


if __name__ == "__main__":
    main()
