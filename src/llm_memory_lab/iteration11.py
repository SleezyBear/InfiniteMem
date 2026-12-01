"""Develop, freeze and replay Iteration 11 on the grouped Set A roster."""

import argparse
import hashlib
from collections import Counter, defaultdict
from pathlib import Path
from time import perf_counter

from .assembly import available_sources
from .external import write_json
from .iteration8 import digest, read
from .iteration8_checkpoint3 import case_path, histories, metrics
from .iteration8_runner import BatchEncoder, CachedModelBatches, open_store
from .iteration8_thresholds import enumerate_candidates, expand
from .iteration9 import fixed, read_control
from .iteration9_eval import positions
from .iteration9_scoring import original_channels
from .iteration10 import I9, TRACKS, diagnosis_signatures, load_inputs, require
from .iteration10_experiment import CRITERIA, LARGE, diag_receipt, peak, roster
from .iteration10_experiment import ROOT as PRIOR
from .iteration10_experiment import frozen_protocol as prior_protocol
from .iteration11_rules import (
    COMPRESSION_RULES,
    compression_boundaries,
    original_admission,
    policy_orders,
)

OUT = Path("outputs/iteration11")
REFERENCES = ("control", "A", "B", "C", "scalar-matched")
NEW = (
    "compress",
    "rescue-original",
    "rescue-tail",
    "combined-original",
    "combined-tail",
    "combined-promote",
)
STAGES = ("unrestricted", "packed")


def source_pins():
    return {
        "code": digest(Path(__file__)),
        "rules": digest(Path(__file__).with_name("iteration11_rules.py")),
        "prior_freeze": prior_protocol()[1],
        "prior_summary": digest(PRIOR / "summary.json"),
        "roster": digest(I9 / "protocol.json"),
    }


def frozen():
    freeze = read(OUT / "freeze.json")
    require(freeze["pins"] == source_pins(), "Iteration 11 frozen inputs differ")
    return freeze, digest(OUT / "freeze.json")


def diagnostic_pins():
    return diagnosis_signatures(digest(I9 / "protocol.json"), digest(I9 / "selection.json"))


def score_archive(track, key, variant, protocol):
    _, trace = read_control(track, key, variant, protocol["prior_criteria"])
    return original_channels(trace)


def prior_case(track, key, variant, fold, pin):
    row = read(case_path(PRIOR / "cases", track, key, variant))
    require(
        (row["freeze"], row["family"], row["variant"], row["fold"]) == (pin, key, variant, fold),
        "Iteration 10 case ancestry differs",
    )
    return row


def rank_rule(counts, name):
    return (
        counts["unsafe"],
        counts["large_expanded"],
        counts["expanded"],
        -COMPRESSION_RULES.index(name),
    )


def develop(previous, protocol, calibration):
    start = perf_counter()
    require(not (OUT / "run-validation.json").exists(), "Validation already completed")
    diag_pins = diagnostic_pins()
    data = {i: defaultdict(Counter) for i in range(5)}
    expected = roster(previous, "dev")
    for index, ((key, variant), unit) in enumerate(expected.items(), 1):
        track = unit["track"]
        channels = score_archive(track, key, variant, protocol)
        scores, seeds = original_admission(channels, calibration)
        diag = diag_receipt(track, key, variant, diag_pins)
        require(len(seeds) == diag["stage"]["direct"], "Development admission differs")
        curves = {r[0]: r[1:4] for r in diag["curve"]}
        bucket = int(hashlib.sha256(unit["cluster"].encode()).hexdigest(), 16) % len(data)
        for name, size in compression_boundaries(channels, scores, seeds).items():
            expanded, hits, broken = curves[size]
            changed = size != len(seeds)
            data[bucket][name].update(
                cases=1,
                changed=int(changed),
                unsafe=int(changed and (hits != diag["groups"] or bool(broken))),
                direct=size,
                expanded=expanded,
                large_direct=size if variant == LARGE else 0,
                large_expanded=expanded if variant == LARGE else 0,
                minimum_large_cases=int(variant == LARGE),
            )
        if index % 500 == 0:
            print(f"Grouped development {index}/{len(expected)}", flush=True)
    totals = {name: sum((v[name] for v in data.values()), Counter()) for name in COMPRESSION_RULES}
    selected = min(COMPRESSION_RULES, key=lambda n: rank_rule(totals[n], n))
    require(not totals[selected]["unsafe"], "No compression rule cleared the development gate")
    heldout = {}
    for bucket, masks in data.items():
        train = {
            name: sum((v[name] for i, v in data.items() if i != bucket), Counter())
            for name in COMPRESSION_RULES
        }
        chosen = min(COMPRESSION_RULES, key=lambda n: rank_rule(train[n], n))
        heldout[bucket] = {
            "selected": chosen,
            "heldout": dict(masks[chosen]),
            "all_rules": {n: dict(row) for n, row in masks.items()},
        }
    spec = {
        "pins": source_pins(),
        "selected": selected,
        "criteria": CRITERIA | {"maximum_fresh_median_latency_ratio": 1.2},
        "definitions": {
            "volume": "Require both 80% reductions on grouped internal validation at 25,000.",
            "latency": "Median paired full-path latency ratio across fresh profiles at most 1.2.",
            "packing": "Every group packed by the frozen control is considered feasible.",
            "priority": "Evaluate every ordered ablation. Keep all admitted ties intact.",
        },
        "development": {k: dict(v) for k, v in totals.items()},
        "grouped_checks": heldout,
    }
    fixed(OUT / "freeze.json", spec)
    print(
        "Frozen", selected, spec["development"], f"after {perf_counter() - start:.1f}s", flush=True
    )


def observe(db, question, labels, ids, cache, irrelevant):
    start = perf_counter()
    bundles, capped = expand(db, ids, True, cache)
    expand_ms = (perf_counter() - start) * 1000
    direct = set(ids)
    structural = {edge.source.sequence for seq in ids for edge in cache[seq].expansions} - direct
    adjacent = {
        edge.source.sequence
        for seq in ids
        for edge in cache[seq].expansions
        if edge.reason.startswith("adjacency_")
    } - direct
    graph = [
        (bundle.seed.sequence, edge.source.sequence)
        for bundle in bundles
        for edge in bundle.expansions
        if edge.reason == "possible_continuation"
    ]
    sources = {src.sequence: src for src in available_sources(bundles).values()}
    start = perf_counter()
    outcome, packed = metrics(question, bundles, sources, labels)[0]()
    assemble_ms = (perf_counter() - start) * 1000
    return (
        outcome
        | {
            "seeds": len(ids),
            "structural": len(structural),
            "adjacency": len(adjacent),
            "graph": len(sources) - len(ids) - len(structural),
            "direct_irrelevant": len(direct & irrelevant),
            "graph_capped": capped,
            "expand_ms": expand_ms,
            "assemble_ms": assemble_ms,
        },
        graph,
        {source.sequence for source in sources.values() if source.message.id in packed},
    )


def equivalent(result, historical):
    return result["seeds"] == historical["seeds"] and all(
        result[stage] == historical[stage] for stage in STAGES
    )


def analyze(db, question, labels, orders, archived, irrelevant):
    cache, computed = {}, {}
    results = {n: archived[n] for n in REFERENCES if n in archived}
    observations = {}
    for name, ids in orders.items():
        if name in ("A", "C"):
            continue
        order = tuple(ids)
        if order not in computed:
            computed[order] = observe(db, question, labels, ids, cache, irrelevant)
        observed, graph, packed = computed[order]
        if name in results:
            require(equivalent(observed, results[name]), f"Historical {name} parity differs")
        results[name] = observed
        observations[name] = (graph, packed)
    base = observations["control"]
    b_members = set(orders["B"])
    differences = {}
    for name, (graph, packed) in observations.items():
        same_members = b_members == set(orders[name])
        paired = "combined-promote" if name.startswith("combined-") else "B"
        prior_graph, prior_packed = observations[paired]
        fixed_members = paired == "combined-promote" or same_members
        differences[name] = {
            "graph_owner_changed_vs_control": graph != base[0],
            "graph_target_changed_vs_control": {b for _, b in graph} != {b for _, b in base[0]},
            "original_packed_sources_missing": len(base[1] - packed),
            "new_packed_sources": len(packed - base[1]),
            "admitted_B_membership_identical": same_members,
            "graph_owner_changed_at_fixed_membership": fixed_members and graph != prior_graph,
            "graph_target_changed_at_fixed_membership": (
                fixed_members and {b for _, b in graph} != {b for _, b in prior_graph}
            ),
            "packed_source_difference_at_fixed_membership": (
                len(packed ^ prior_packed) if fixed_members else 0
            ),
        }
    return results, differences, len(computed)


def reuse_unchanged(orders, archived):
    active = [name for name in orders if name not in ("A", "C")]
    if any(orders[name] != orders["control"] for name in active):
        return None
    base = archived["control"]
    require(
        all(equivalent(base, archived[name]) for name in active if name in archived),
        "Historical unchanged order differs",
    )
    zero = dict.fromkeys(
        (
            "graph_owner_changed_vs_control",
            "graph_target_changed_vs_control",
            "original_packed_sources_missing",
            "new_packed_sources",
            "graph_owner_changed_at_fixed_membership",
            "graph_target_changed_at_fixed_membership",
            "packed_source_difference_at_fixed_membership",
        ),
        0,
    )
    return (
        {n: archived[n] if n in ("A", "C") else base for n in orders},
        {n: zero | {"admitted_B_membership_identical": True} for n in active},
        0,
    )


def evaluate(track, case, members, hist, protocol, calibration, prior, freeze):
    key, variant = case
    messages, question, labels = hist
    channels = score_archive(track, key, variant, protocol)
    orders = policy_orders(channels, calibration, prior[0], freeze["selected"])
    archived = prior_case(track, key, variant, members["fold"], prior[1])
    require(len(messages) == archived["history"], "History size differs")
    reused = reuse_unchanged(orders, archived["results"])
    preparation = None
    if reused is None:
        _, irrelevant = positions(messages, labels)
        start = perf_counter()
        with open_store(OUT, None, len(messages)) as store:
            store.ingest(messages)
            preparation = (perf_counter() - start) * 1000
            with store.snapshot() as db:
                reused = analyze(db, question, labels, orders, archived["results"], irrelevant)
    results, differences, runs = reused
    return {
        k: archived[k]
        for k in (
            "family",
            "variant",
            "fold",
            "corpus",
            "cluster",
            "groups",
            "history",
            "strict",
            "oracle",
            "oracle_packed",
            "previous_witnesses",
        )
    } | {
        "results": results,
        "interference": differences,
        "evaluations": runs,
        "preparation_ms": preparation,
    }


def replay(previous, data, catalogue, protocol, calibration, fold):
    freeze, pin = frozen()
    prior = prior_protocol()
    if fold == "validation":
        require(read(OUT / "run-dev.json")["freeze"] == pin, "Development replay required")
    started = perf_counter()
    new = 0
    counts = {}
    for track in TRACKS:
        expected = roster(previous, fold, track)
        pending = {}
        for case, unit in expected.items():
            path = case_path(OUT / "cases", track, *case)
            if path.exists():
                row = read(path)
                require(
                    (row["freeze"], row["family"], row["variant"], row["fold"])
                    == (pin, *case, fold),
                    "Invalid resume receipt",
                )
            else:
                pending[case] = unit
        if pending:
            for key, variant, *hist in histories(track, pending, data, catalogue):
                case = key, variant
                row = evaluate(
                    track, case, pending.pop(case), hist, protocol, calibration, prior, freeze
                )
                write_json(case_path(OUT / "cases", track, *case), row | {"freeze": pin})
                new += 1
                if new % 100 == 0:
                    print(f"{fold}: {new} new verified cases", flush=True)
        require(not pending, f"Incomplete {track}")
        counts[track] = len(expected)
    result = {
        "freeze": pin,
        "cases": sum(counts.values()),
        "counts": counts,
        "new": new,
        "wall_seconds": perf_counter() - started,
        "peak_working_set_bytes": peak(),
    }
    write_json(OUT / f"run-{fold}.json", result, pretty=True)
    print(fold, result, flush=True)


def profile(data, catalogue, calibration):
    freeze, pin = frozen()
    prior, _ = prior_protocol()
    profiles = read(PRIOR / "fresh-profile.json")["cases"]
    triggered = read(PRIOR / "fresh-triggered.json")["cases"]
    wanted = {(r["family"], r["variant"]) for r in profiles + triggered}
    wanted.add(("0a4ca7da8775c8472794469387f9bed1", "similar-500"))
    rows = []
    for key, variant, messages, question, labels in histories("synthetic", wanted, data, catalogue):
        archive = read(case_path(OUT / "cases", "synthetic", key, variant))
        require(archive["freeze"] == pin, "Profile case pin differs")
        start = perf_counter()
        encoder = BatchEncoder(CachedModelBatches(), capacity=96)
        with open_store(OUT, encoder, len(messages)) as store:
            store.ingest(messages)
            preparation = (perf_counter() - start) * 1000
            with store.snapshot() as db:
                start = perf_counter()
                candidates = enumerate_candidates(store, db, question)
                channels = original_channels(
                    {n: getattr(candidates, n) for n in ("bm25", "anchors", "semantic")}
                )
                discovery = (perf_counter() - start) * 1000
                start = perf_counter()
                orders = policy_orders(channels, calibration, prior, freeze["selected"])
                score_all = (perf_counter() - start) * 1000
                start = perf_counter()
                original_admission(channels, calibration)
                score_control = (perf_counter() - start) * 1000
                _, irrelevant = positions(messages, labels)
                policies = {}
                for name, ids in orders.items():
                    observed, _, _ = observe(db, question, labels, ids, {}, irrelevant)
                    require(
                        equivalent(observed, archive["results"][name]),
                        f"Fresh parity differs: {key} {variant} {name}",
                    )
                    policies[name] = {k: observed[k] for k in ("seeds", "expand_ms", "assemble_ms")}
                    policies[name]["expanded"] = observed["unrestricted"]["sources"]
                size = (
                    db.execute("PRAGMA page_count").fetchone()[0]
                    * db.execute("PRAGMA page_size").fetchone()[0]
                )
        del encoder
        rows.append(
            {
                "family": key,
                "variant": variant,
                "fold": archive["fold"],
                "history": len(messages),
                "preparation_ms": preparation,
                "discovery_ms": discovery,
                "all_policy_scoring_ms": score_all,
                "control_scoring_ms": score_control,
                "sqlite_bytes": size,
                "policies": policies,
                "peak_working_set_bytes": peak(),
            }
        )
        print(f"Fresh parity: {archive['fold']} {variant}, {len(policies)} policies", flush=True)
    require(len(rows) == len(wanted), "Incomplete fresh replay")
    write_json(
        OUT / "fresh.json",
        {"cases": rows, "freeze": pin, "peak_working_set_bytes": peak()},
        pretty=True,
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("phase", choices=("develop", "dev", "validation", "profile"))
    args = parser.parse_args()
    previous, data, catalogue, protocol, selection = load_inputs()
    calibration = selection["calibration"]["individual"]
    OUT.mkdir(parents=True, exist_ok=True)
    if args.phase == "develop":
        develop(previous, protocol, calibration)
    elif args.phase == "profile":
        profile(data, catalogue, calibration)
    else:
        replay(previous, data, catalogue, protocol, calibration, args.phase)


if __name__ == "__main__":
    main()
