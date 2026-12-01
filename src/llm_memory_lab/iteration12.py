"""Freeze inherited admission and compare rescue packing across grouped Set A."""

import argparse
from collections import Counter
from pathlib import Path
from time import perf_counter

from .assembly import assemble_provenance, available_sources
from .external import write_json
from .iteration8 import digest, read
from .iteration8_checkpoint3 import case_path, histories
from .iteration8_runner import open_store
from .iteration8_threshold_eval import source_cost
from .iteration8_thresholds import expand
from .iteration9 import fixed
from .iteration10 import I9, TRACKS, load_inputs, require
from .iteration10_experiment import frozen_protocol, peak, roster
from .iteration11 import OUT as PRIOR
from .iteration11 import frozen, score_archive
from .iteration11_rules import policy_orders
from .iteration12_packing import RULES, pack_rescue
from .iteration12_trace import BUDGET, OUT, archived_case
from .memory import _serialize, assemble


def specification():
    frozen11, pin = frozen()
    require(frozen11["selected"] == "compression", "Wrong inherited compression")
    require(read(OUT / "regressions.json")["iteration11"] == pin, "Trace ancestry differs")
    base = Path(__file__).parent
    return {
        "pins": {
            "iteration11_freeze": pin,
            "iteration11_summary": digest(PRIOR / "summary.json"),
            "calibration": digest(I9 / "selection.json"),
            "historical_regressions": digest(OUT / "regressions.json"),
            **{
                name: digest(base / name)
                for name in (
                    "assembly.py",
                    "iteration11_rules.py",
                    "iteration12.py",
                    "iteration12_packing.py",
                )
            },
        },
        "compression": {
            "rule": "compression",
            "method": "calibrated-weighted",
            "base_cutoff": 0.2,
            "boundary": "First whole semantic-only fused tie with H>0 and W-D>=H+D",
            "fallback": "Retain the full 0.2-qualified list",
            "priority": "Frozen fused score, sequence",
        },
        "rules": RULES,
        "acceptance": {
            "prepacking_losses": 0,
            "packed_losses": 0,
            "broken_dependencies": 0,
            "minimum_reduction_each_at_25000": 0.8,
            "engine_target_bytes": 250_000_000,
            "engine_ceiling_bytes": 500_000_000,
            "maximum_median_fresh_path_ratio": 1.2,
            "previously_rescuable_groups": 5,
        },
        "selection": (
            "Minimize development pre-packing group and dependency losses, then packed losses "
            "and dependency losses. Maximize packed gains. Prefer tiered on equality."
        ),
    }


def judge_pack(assembly, labels):
    ids = {m.id for m in assembly.evidence}
    return {
        "hits": sorted(labels.hits(labels.support(assembly.evidence))),
        "broken_dependencies": [
            [child, parent]
            for child, parent in labels.dependencies
            if child in ids and parent not in ids
        ],
        "sources": len(ids),
        "chars": assembly.characters,
        "bytes": assembly.utf8_bytes,
        "irrelevant": len(labels.irrelevant & ids),
        "omitted": len(assembly.omitted_ids),
    }


def char_measure(question, sources):
    costs = {identity: source_cost(s.message)[0] for identity, s in sources.items()}
    shell = len(_serialize(question, {})[1])
    return lambda selected: shell + sum(costs[key] for key in selected) + max(0, len(selected) - 1)


def old_pack(row):
    return {
        k: row[k] for k in ("hits", "broken_dependencies", "sources", "chars", "bytes", "omitted")
    } | {"irrelevant": row["classes"].get("irrelevant", [0, 0])[0]}


def paired(reference, result):
    hits = set(reference["hits"])
    now = set(result["hits"])
    old_deps = set(map(tuple, reference["broken_dependencies"]))
    new_deps = set(map(tuple, result["broken_dependencies"]))
    return {
        "lost": sorted(hits - now),
        "gained": sorted(now - hits),
        "new_broken": sorted(new_deps - old_deps),
    }


def evaluate(track, case, hist, protocol, calibration, prior10, pin, rules):
    key, variant = case
    previous = archived_case(track, key, variant, pin)
    messages, question, labels = hist
    references = previous["results"]
    base = references["compress"]
    rescue = references["combined-original"]
    outcomes = {"compress": old_pack(base["packed"]), "rescue": old_pack(rescue["packed"])}
    timings = {}
    changed = rescue["seeds"] != base["seeds"]
    if changed:
        channels = score_archive(track, key, variant, protocol)
        orders = policy_orders(channels, calibration, prior10, "compression")
        require(
            len(orders["compress"]) == base["seeds"]
            and len(orders["combined-original"]) == rescue["seeds"],
            "Admission parity differs",
        )
        start = perf_counter()
        with open_store(OUT, None, len(messages)) as store:
            store.ingest(messages)
            timings["preparation_ms"] = (perf_counter() - start) * 1000
            with store.snapshot() as db:
                cache = {}
                primary, _ = expand(db, orders["compress"], True, cache)
                combined, _ = expand(db, orders["combined-original"], True, cache)
                sources = available_sources(combined)
                hits = labels.hits(labels.support(s.message for s in sources.values()))
                broken = [
                    [c, p] for c, p in labels.dependencies if c in sources and p not in sources
                ]
                require(
                    (len(sources), sorted(hits), broken)
                    == (
                        rescue["unrestricted"]["sources"],
                        rescue["unrestricted"]["hits"],
                        rescue["unrestricted"]["broken_dependencies"],
                    ),
                    "Rescue expansion parity differs",
                )
                base_measure = char_measure(question, available_sources(primary))
                incumbent = assemble_provenance(question, primary, BUDGET, measure=base_measure)
                measure = char_measure(question, sources)
                whole = assemble(question, combined, BUDGET, measure=measure)
                stock = assemble_provenance(
                    question, combined, BUDGET, baseline=whole, measure=measure
                )
                require(
                    judge_pack(incumbent, labels) == outcomes["compress"]
                    and judge_pack(stock, labels) == outcomes["rescue"],
                    "Packing parity differs",
                )
                for rule in rules:
                    start = perf_counter()
                    candidate = pack_rescue(
                        question,
                        combined,
                        BUDGET,
                        len(primary),
                        rule,
                        incumbent=incumbent,
                        baseline=whole,
                        measure=measure,
                    )
                    outcomes[rule] = judge_pack(candidate, labels)
                    timings[f"{rule}_fallback_ms"] = (perf_counter() - start) * 1000
    else:
        require(outcomes["compress"] == outcomes["rescue"], "Unchanged rescue differs")
        outcomes.update(dict.fromkeys(rules, outcomes["compress"]))
    outcomes["corrected-no-rescue"] = outcomes["compress"]
    return {
        k: previous[k]
        for k in ("family", "variant", "fold", "corpus", "cluster", "strict", "history", "groups")
    } | {
        "packed": outcomes,
        "rescue_changed": changed,
        "timings": timings,
        "control_packed": old_pack(references["control"]["packed"]),
        "preparing": {
            name: {"seeds": p["seeds"], "graph": p["graph"], "pre": p["unrestricted"]}
            for name, p in (
                ("control", references["control"]),
                ("compress", base),
                ("rescue", rescue),
            )
        },
    }


def selection_key(results, rule):
    r = results[rule]
    return (
        r["pre_lost"],
        r["pre_broken"],
        r["packed_lost"],
        r["packed_broken"],
        -r["packed_gained"],
        RULES.index(rule),
    )


def development_counts(rows):
    totals = {rule: Counter() for rule in RULES}
    for row in rows:
        pre = paired(row["preparing"]["compress"]["pre"], row["preparing"]["rescue"]["pre"])
        for rule, total in totals.items():
            pack = paired(row["packed"]["compress"], row["packed"][rule])
            total.update(
                pre_lost=len(pre["lost"]),
                pre_broken=len(pre["new_broken"]),
                packed_lost=len(pack["lost"]),
                packed_broken=len(pack["new_broken"]),
                packed_gained=len(pack["gained"]),
            )
    return totals


def replay(previous, data, catalogue, protocol, calibration, fold):
    OUT.mkdir(parents=True, exist_ok=True)
    fixed(OUT / "protocol.json", specification() | {"rules": list(RULES)})
    spec = digest(OUT / "protocol.json")
    rules = RULES
    if fold == "validation":
        decision = read(OUT / "freeze.json")
        require(
            decision["protocol"] == spec and read(OUT / "run-dev.json")["cases"] == 4253,
            "Development must be frozen first",
        )
        rules = (decision["selected"],)
    prior10, _ = frozen_protocol()
    pin = specification()["pins"]["iteration11_freeze"]
    start = perf_counter()
    new = 0
    for track in TRACKS:
        pending = {}
        for (key, variant), unit in roster(previous, fold, track).items():
            path = case_path(OUT / "cases", track, key, variant)
            if path.exists():
                row = read(path)
                require(
                    (row["protocol"], row["family"], row["variant"], row["fold"])
                    == (spec, key, variant, fold),
                    "Receipt ancestry differs",
                )
            else:
                pending[key, variant] = unit
        if pending:
            for key, variant, *hist in histories(track, pending, data, catalogue):
                del pending[key, variant]
                row = evaluate(
                    track, (key, variant), hist, protocol, calibration, prior10, pin, rules
                )
                write_json(case_path(OUT / "cases", track, key, variant), row | {"protocol": spec})
                new += 1
                if new % 100 == 0:
                    print(f"{fold}: {new} new cases", flush=True)
        require(not pending, f"Incomplete {track} replay")
    run = {
        "protocol": spec,
        "cases": len(roster(previous, fold)),
        "new": new,
        "wall_seconds": perf_counter() - start,
        "peak_working_set_bytes": peak(),
    }
    write_json(OUT / f"run-{fold}.json", run, pretty=True)
    if fold == "dev":
        rows = (
            read(case_path(OUT / "cases", unit["track"], *case))
            for case, unit in roster(previous, fold).items()
        )
        totals = development_counts(rows)
        chosen = min(RULES, key=lambda rule: selection_key(totals, rule))
        fixed(OUT / "freeze.json", {"protocol": spec, "selected": chosen, "development": totals})
        print("Frozen", chosen, dict(totals), flush=True)
    print(fold, run, flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("fold", choices=("dev", "validation"))
    args = parser.parse_args()
    previous, data, catalogue, protocol, selection = load_inputs()
    replay(previous, data, catalogue, protocol, selection["calibration"]["individual"], args.fold)


if __name__ == "__main__":
    main()
