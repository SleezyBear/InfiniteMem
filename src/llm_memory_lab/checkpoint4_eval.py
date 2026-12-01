"""Checkpoint 4 comparison engine and evaluator-side paired metrics.

The retrieval entry point receives only a prepared history, a question and frozen calibration.
Label joining is separate. This module has no archive reader or decryption entry point.
"""

from collections import Counter, defaultdict
from dataclasses import dataclass
from statistics import median
from time import perf_counter

from .assembly import assemble_provenance, available_sources
from .experimental import retrieve_for_policy
from .iteration8_threshold_eval import source_cost
from .iteration8_thresholds import enumerate_candidates, expand
from .iteration9_scoring import original_channels
from .iteration10_experiment_report import quantiles
from .iteration12 import char_measure
from .iteration12_packing import pack_rescue
from .iteration12_profile import selected_orders
from .memory import RetrievalConfig, assemble

POLICIES = ("production", "control", "compress", "corrected")
BUDGET = 6000
GATES = {
    "minimum_packed_gain_over_compression": 1,
    "maximum_paired_group_loss": 0,
    "maximum_new_broken_dependencies": 0,
    "minimum_25000_direct_and_expanded_reduction": 0.8,
    "maximum_median_paired_latency_ratio": 1.2,
    "ram_target_bytes": 250_000_000,
    "ram_hard_ceiling_bytes": 500_000_000,
}


@dataclass(frozen=True)
class Evidence:
    seeds: tuple
    expanded: tuple
    packed: tuple
    chars: int
    bytes: int
    omitted: int
    pipeline_ms: float


def capture(bundles, assembly, started_ns):
    return Evidence(
        tuple(b.seed.message.id for b in bundles),
        tuple(available_sources(bundles)),
        tuple(m.id for m in assembly.evidence),
        assembly.characters,
        assembly.utf8_bytes,
        len(assembly.omitted_ids),
        (perf_counter() - started_ns) * 1000,
    )


def retrieve_panel(store, question, calibration):
    """Run the four fixed policies against one historical snapshot and one semantic scan."""
    with store.snapshot() as db:
        start = perf_counter()
        config = RetrievalConfig()
        production = retrieve_for_policy(db, question, config, store.derived)
        whole = assemble(question, production.bundles, config.max_context_chars)
        estimates = {"production": capture(production.bundles, whole, start)}
        del production, whole
        start = perf_counter()
        candidate = enumerate_candidates(store, db, question)
        channels = original_channels(
            {n: getattr(candidate, n) for n in ("bm25", "anchors", "semantic")}
        )
        discovery_ms = (perf_counter() - start) * 1000
        orders, timings = selected_orders(channels, calibration)
        del candidate, channels
        # Cache structural expansion for shared seeds only. Graph quota and order
        # are recomputed for each policy by the frozen engine.
        structural = {}
        for name in POLICIES[1:]:
            start = perf_counter()
            bundles, _ = expand(db, orders[name], True, structural)
            measure = char_measure(question, available_sources(bundles))
            if name == "corrected":
                packed = pack_rescue(
                    question, bundles, BUDGET, len(orders["compress"]), "tiered", measure=measure
                )
            else:
                packed = assemble_provenance(question, bundles, BUDGET, measure=measure)
            estimates[name] = capture(bundles, packed, start)
        return estimates, {"discovery_ms": discovery_ms, **timings}


def judge_delivery(result, messages, labels):
    """Evaluator-only join. This output is private until a complete roster is verified."""
    records = {m.id: m for m in messages}

    def stage(ids):
        ids = set(ids)
        if not ids <= records.keys():
            raise ValueError("Evidence includes an out-of-scope source")
        hits = labels.hits(labels.support(records[key] for key in ids))
        irrelevance = labels.irrelevant & ids
        return {
            "hits": sorted(hits),
            "sources": len(ids),
            "broken_dependencies": sorted(
                [child, parent]
                for child, parent in labels.dependencies
                if child in ids and parent not in ids
            ),
            "irrelevant": len(irrelevance),
            "irrelevant_chars": sum(source_cost(records[key])[0] for key in irrelevance),
        }

    if not (set(result.seeds) | set(result.packed)) <= set(result.expanded):
        raise ValueError("Evidence stages are inconsistent")
    return {
        "seeds": len(result.seeds),
        "pre": stage(result.expanded),
        "packed": stage(result.packed)
        | {"chars": result.chars, "bytes": result.bytes, "omitted": result.omitted},
    }


def paired_counts(reference, candidate):
    result = {}
    for stage in ("pre", "packed"):
        left, right = reference[stage], candidate[stage]
        before, after = set(left["hits"]), set(right["hits"])
        old_deps = set(map(tuple, left["broken_dependencies"]))
        new_deps = set(map(tuple, right["broken_dependencies"]))
        result[stage] = {
            "lost": sorted(before - after),
            "gained": sorted(after - before),
            "new_broken": sorted(new_deps - old_deps),
        }
    return result


def accumulate(total, result, groups, strict):
    total.update(
        cases=1,
        groups=groups,
        direct=result["seeds"],
        expanded=result["pre"]["sources"],
        packed_sources=result["packed"]["sources"],
        packed_chars=result["packed"]["chars"],
        irrelevant_packed=result["packed"]["irrelevant"],
        irrelevant_chars=result["packed"]["irrelevant_chars"],
        strict_cases=int(strict),
        strict_activation=int(strict and bool(result["packed"]["sources"])),
    )
    for stage in ("pre", "packed"):
        hits = len(result[stage]["hits"])
        total.update(
            {
                f"{stage}_hits": hits,
                f"{stage}_complete": int(groups > 0 and hits == groups),
                f"{stage}_broken": len(result[stage]["broken_dependencies"]),
            }
        )


def aggregate_panel(roster, cases, profile_roster, profiles):
    """Finalize only the complete pinned roster. Keep individual deltas in custody."""
    totals = defaultdict(lambda: defaultdict(Counter))
    compared = {name: Counter() for name in POLICIES[:-1]}
    seen = set()
    deltas = []
    for key, policies in cases:
        if key in seen or key not in roster or policies.keys() != set(POLICIES):
            raise ValueError("Unexpected case or policy in comparison")
        seen.add(key)
        meta = roster[key]
        facets = ["all", f"source/{meta['source']}"]
        if meta["strict"]:
            facets.append("strict")
        if meta["growth25000"]:
            facets.append("growth25000")
        for name, result in policies.items():
            for stage in ("pre", "packed"):
                hits = result[stage]["hits"]
                if len(hits) != len(set(hits)) or not set(hits) <= set(range(meta["groups"])):
                    raise ValueError("Result disagrees with frozen group inventory")
            for facet in facets:
                accumulate(totals[facet][name], result, meta["groups"], meta["strict"])
        for name, delta in compared.items():
            change = paired_counts(policies[name], policies["corrected"])
            for stage, counts in change.items():
                delta.update({f"{stage}_{k}": len(v) for k, v in counts.items()})
            if any(v for fields in change.values() for v in fields.values()):
                deltas.append((key, name, change))
    if seen != roster.keys() or not seen:
        raise ValueError("Incomplete case roster")
    if profiles.keys() != set(profile_roster) or not profiles:
        raise ValueError("Incomplete frozen resource profile")
    latency = {name: [] for name in POLICIES}
    peaks = []
    for result in profiles.values():
        values = result["milliseconds"]
        if values.keys() != set(POLICIES) or min(values.values()) <= 0 or result["peak_bytes"] <= 0:
            raise ValueError("Invalid resource profile")
        for name, ms in values.items():
            latency[name].append(ms)
        peaks.append(result["peak_bytes"])
    ratio = median(b / a for a, b in zip(latency["control"], latency["corrected"], strict=True))
    growth = totals.get("growth25000")
    reductions = None
    if growth and all(growth["control"][k] > 0 for k in ("direct", "expanded")):
        reductions = {
            k: 1 - growth["corrected"][k] / growth["control"][k] for k in ("direct", "expanded")
        }
    retained = all(
        not compared[n][f"{s}_{metric}"]
        for n in ("control", "compress")
        for s in ("pre", "packed")
        for metric in ("lost", "new_broken")
    )
    peak = max(peaks)
    gates = {
        "retention": retained,
        "packed_gain_over_compression": compared["compress"]["packed_gained"] >= 1,
        "growth25000": None if reductions is None else min(reductions.values()) >= 0.8,
        "latency": ratio <= GATES["maximum_median_paired_latency_ratio"],
        "ram_target": peak <= GATES["ram_target_bytes"],
        "ram_hard_ceiling": peak <= GATES["ram_hard_ceiling_bytes"],
    }
    decision = (
        "failed"
        if False in gates.values()
        else "unevaluable"
        if None in gates.values()
        else "passed"
    )
    return {
        "conditions": gates,
        "decision": decision,
        "totals": {n: dict(v) for n, v in totals.items()},
        "paired": compared,
        "growth_reductions": reductions,
        "latency_median_p95_max": {n: quantiles(v) for n, v in latency.items()},
        "median_paired_latency_ratio": ratio,
        "engine_peak_bytes": peak,
    }, deltas
