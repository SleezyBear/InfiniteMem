"""Summarize admission, fixed-membership priority, and assembly interference."""

from collections import Counter, defaultdict
from itertools import groupby
from statistics import median

from .assembly import assemble_provenance
from .external import write_json
from .iteration8 import read
from .iteration8_checkpoint3 import histories
from .iteration8_runner import open_store
from .iteration8_thresholds import expand
from .iteration10 import TRACKS, load_inputs, require
from .iteration10_experiment import diag_receipt
from .iteration10_experiment import frozen_protocol as prior_protocol
from .iteration10_experiment_report import GROWTH, evidence, quantiles
from .iteration11 import NEW, OUT, REFERENCES, diagnostic_pins, frozen, score_archive
from .iteration11_rules import original_admission, policy_orders
from .memory import assemble

POLICIES = (*REFERENCES, *NEW)
EXAMPLE = ("0a4ca7da8775c8472794469387f9bed1", "similar-500")


def growth(rows):
    table = {}
    for variant in GROWTH:
        sample = [r for r in rows if r["variant"] == variant]
        table[variant] = {"cases": len(sample), "groups": sum(r["groups"] for r in sample)}
        for name in (*POLICIES, "oracle"):
            if name == "oracle":
                direct, expanded = zip(*(r["oracle"][:2] for r in sample), strict=True)
            else:
                direct, expanded = zip(
                    *(
                        (r["results"][name]["seeds"], r["results"][name]["unrestricted"]["sources"])
                        for r in sample
                    ),
                    strict=True,
                )
            table[variant][name] = {
                "direct": sum(direct),
                "expanded": sum(expanded),
                "direct_median_p95_max": quantiles(direct),
                "expanded_median_p95_max": quantiles(expanded),
            }
    return table


def growth_details(rows, protocol, calibration):
    pins = diagnostic_pins()
    details = defaultdict(dict)
    for row in rows:
        key, variant = row["family"], row["variant"]
        channels = score_archive("synthetic", key, variant, protocol)
        scores, order = original_admission(channels, calibration)
        boundaries = {
            size: score
            for size, _, _, _, score in diag_receipt("synthetic", key, variant, pins)["curve"]
        }
        cursor = 0
        blocks = []
        for score, tied in groupby(order, scores.__getitem__):
            block = list(tied)
            lexical = sum(seq in channels["bm25"] or seq in channels["anchors"] for seq in block)
            if not lexical:
                raw = Counter(channels["semantic"][seq] for seq in block)
                blocks.append(
                    {
                        "score": score,
                        "head": cursor,
                        "width": len(block),
                        "raw_distinct": len(raw),
                        "raw_singletons": sum(v == 1 for v in raw.values()),
                        "largest_raw_count": max(raw.values()),
                    }
                )
            cursor += len(block)
        volumes = {
            name: [r["seeds"], r["unrestricted"]["sources"], len(r["packed"]["hits"])]
            for name, r in row["results"].items()
        }
        details[key][variant] = {
            "fold": row["fold"],
            "groups": row["groups"],
            "volumes": volumes,
            "oracle": row["oracle"],
            "A_boundary": boundaries[volumes["A"][0]],
            "compression_boundary": boundaries[volumes["compress"][0]],
            "blocks": blocks,
        }
    return dict(details)


def gate(report, large, fresh, criteria):
    by_policy = {}
    baseline = large["control"]
    for name in POLICIES:
        recall = report["policies"][name]
        direct_drop = 1 - large[name]["direct"] / baseline["direct"]
        expanded_drop = 1 - large[name]["expanded"] / baseline["expanded"]
        ratios = []
        for case in fresh["cases"]:
            common = case["preparation_ms"] + case["discovery_ms"]
            baseline_time = sum(
                case["policies"]["control"][k] for k in ("expand_ms", "assemble_ms")
            )
            candidate_time = sum(case["policies"][name][k] for k in ("expand_ms", "assemble_ms"))
            ratios.append(
                (common + case["all_policy_scoring_ms"] + candidate_time)
                / (common + case["control_scoring_ms"] + baseline_time)
            )
        loss_counts = {
            k: recall[k]
            for k in (
                "unrestricted_lost",
                "unrestricted_newly_broken",
                "packed_lost",
                "packed_newly_broken",
            )
        }
        ratio = median(ratios)
        memory = fresh["peak_working_set_bytes"]
        by_policy[name] = loss_counts | {
            "direct_reduction": direct_drop,
            "expanded_reduction": expanded_drop,
            "median_full_path_ratio_including_all_policy_scoring": ratio,
            "peak_working_set_bytes": memory,
            "within_memory_target": memory <= criteria["target_engine_peak_bytes"],
            "passes": not any(loss_counts.values())
            and direct_drop >= criteria["relative_large_direct_reduction"]
            and expanded_drop >= criteria["relative_large_expanded_reduction"]
            and ratio <= criteria["maximum_fresh_median_latency_ratio"]
            and memory <= criteria["maximum_engine_peak_bytes"],
        }
    return by_policy


def diagnostics(rows, data, catalogue, protocol, calibration, freeze):
    chosen = {EXAMPLE}
    for row in sorted(rows, key=lambda r: (r["family"], r["variant"])):
        cases = row["results"]
        if row["corpus"] == "synthetic" and (
            set(cases["control"]["packed"]["hits"])
            - set(cases["rescue-original"]["packed"]["hits"])
        ):
            chosen.add((row["family"], row["variant"]))
    prior, _ = prior_protocol()
    examples = []
    for key, variant, messages, question, labels in histories("synthetic", chosen, data, catalogue):
        channels = score_archive("synthetic", key, variant, protocol)
        orders = policy_orders(channels, calibration, prior, freeze["selected"])
        with open_store(OUT, None, len(messages)) as store:
            store.ingest(messages)
            with store.snapshot() as db:
                cache = {}
                observed = {}
                for name in ("control", "B", "rescue-original", "rescue-tail", "combined-original"):
                    bundles, _ = expand(db, orders[name], True, cache)
                    decisions = []
                    whole = assemble(question, bundles, 6000)
                    packed = assemble_provenance(
                        question, bundles, 6000, baseline=whole, decisions=decisions
                    )
                    sources = {m.id for m in packed.evidence}
                    observed[name] = {
                        "priority": orders[name],
                        "fallback": bool(decisions),
                        "packed": sorted(sources),
                        "packed_groups": sorted(labels.hits(labels.support(packed.evidence))),
                        "whole_bundle_groups": sorted(labels.hits(labels.support(whole.evidence))),
                        "whole_bundle_omissions": len(whole.omitted_ids),
                        "graph_links": [
                            [bundle.seed.sequence, link.source.sequence]
                            for bundle in bundles
                            for link in bundle.expansions
                            if link.reason == "possible_continuation"
                        ],
                        "decisions": decisions,
                    }
        examples.append({"family": key, "variant": variant, "policies": observed})
    return examples


def main():
    _, data, catalogue, protocol, selection = load_inputs()
    calibration = selection["calibration"]["individual"]
    freeze, pin = frozen()
    fresh = read(OUT / "fresh.json")
    runs = {fold: read(OUT / f"run-{fold}.json") for fold in ("dev", "validation")}
    require(all(r["freeze"] == pin for r in (*runs.values(), fresh)), "Run pins differ")
    paths = sorted(p for track in TRACKS for p in (OUT / "cases" / track).glob("*.json"))
    rows = [read(p) for p in paths]
    require(
        len(rows) == 6090
        and all(r["freeze"] == pin for r in rows)
        and len({(r["family"], r["variant"]) for r in rows}) == len(rows)
        and Counter(r["fold"] for r in rows) == {f: r["cases"] for f, r in runs.items()},
        "Set A inventory differs",
    )
    facets = defaultdict(list)
    for row in rows:
        for group in ("all", row["fold"], row["corpus"]):
            facets[group].append(row)
        if row["strict"]:
            facets["strict"].append(row)
        if row["variant"].startswith("similar-"):
            facets[row["variant"]].append(row)
    results = {}
    interference = {}
    for facet, sample in facets.items():
        results[facet], details = evidence(sample, facet == "all")
        for counts in results[facet]["policies"].values():
            counts.pop("similar500_crowding_witnesses", None)
        if facet == "all":
            write_json(OUT / "evidence-changes.json", details, pretty=True)
        pair = defaultdict(Counter)
        for row in sample:
            control_hits = set(row["results"]["control"]["packed"]["hits"])
            for name, counts in row["interference"].items():
                pair[name].update(counts)
                changed = bool(counts["packed_source_difference_at_fixed_membership"])
                pair[name]["cases_with_packed_source_change_at_fixed_membership"] += changed
                pair[name]["cases_with_packed_source_change_and_fixed_graph"] += (
                    changed and not counts["graph_owner_changed_at_fixed_membership"]
                )
                if not counts["graph_owner_changed_vs_control"]:
                    packed = row["results"][name]["packed"]["hits"]
                    pair[name]["packed_group_losses_with_control_graph_fixed"] += len(
                        control_hits.difference(packed)
                    )
        interference[facet] = dict(pair)
    matched = {r["family"] for r in rows if r["variant"] == GROWTH[-1]}
    cohort = [r for r in rows if r["family"] in matched]
    volumes = {
        f: growth([r for r in cohort if f == "all" or r["fold"] == f])
        for f in ("all", "dev", "validation")
    }
    write_json(
        OUT / "growth-diagnosis.json", growth_details(cohort, protocol, calibration), pretty=True
    )
    write_json(
        OUT / "packing-traces.json",
        diagnostics(rows, data, catalogue, protocol, calibration, freeze),
        pretty=True,
    )
    broad = [r for r in rows if r["oracle"] and r["oracle"][0] >= 0.9 * r["history"]]
    res = {
        "freeze": pin,
        "results": results,
        "interference": interference,
        "growth": volumes,
        "broad_oracle_cases": dict(Counter(r["corpus"] for r in broad)),
        "broad_oracle_changed_by_compression": sum(
            r["results"]["compress"]["seeds"] != r["results"]["control"]["seeds"] for r in broad
        ),
        "gates": gate(results["all"], volumes["validation"][GROWTH[-1]], fresh, freeze["criteria"]),
        "runs": runs,
        "case_receipt_bytes": sum(p.stat().st_size for p in paths),
        "rebuilt_stores": sum(r["evaluations"] > 0 for r in rows),
        "graph_preparation_ms_median_p95_max": quantiles(
            [r["preparation_ms"] for r in rows if r["preparation_ms"] is not None]
        ),
        "large_graph_preparation_ms_median_p95_max": quantiles(
            [
                r["preparation_ms"]
                for r in rows
                if r["preparation_ms"] is not None and r["variant"] == GROWTH[-1]
            ]
        ),
    }
    write_json(OUT / "summary.json", res, pretty=True)
    print("Summarized all", len(rows), "cases and", len(matched), "matched growth families")


if __name__ == "__main__":
    main()
