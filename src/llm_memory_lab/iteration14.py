"""Grouped evaluation of evidence ordering with frozen admission and expansion."""

import argparse
from collections import Counter
from pathlib import Path
from time import perf_counter

from .assembly import available_sources
from .external import write_json
from .iteration8 import digest, read
from .iteration8_checkpoint3 import case_path, histories
from .iteration8_runner import open_store
from .iteration8_thresholds import expand
from .iteration9 import fixed
from .iteration10 import TRACKS, load_inputs, require
from .iteration10_experiment import peak, roster
from .iteration11 import score_archive
from .iteration11_rules import original_admission
from .iteration12 import char_measure, judge_pack, paired
from .iteration12_packing import pack_rescue
from .iteration12_profile import selected_orders
from .iteration13 import archive, pins
from .iteration13_losses import BUDGET
from .iteration14_audit import OUT
from .iteration14_priority import RULES, pack_ranked
from .memory import assemble


def specification():
    _, prior = pins()
    require(read(OUT / "audit.json")["reference"] == prior["freeze.json"], "Audit ancestry differs")
    source = Path(__file__).parent
    return {
        "reference": prior,
        "implementation": {
            name: digest(source / name)
            for name in (
                "iteration14.py",
                "iteration14_priority.py",
                "assembly.py",
                "iteration12_packing.py",
            )
        },
        "rules": list(RULES),
        "budget": BUDGET,
        "criterion": {
            "prepacking_lost": 0,
            "packed_lost": 0,
            "broken_dependencies": 0,
            "minimum_packed_gain": 1,
            "minimum_growth_reduction_each": 0.8,
            "maximum_median_fresh_ratio": 1.2,
            "ram_target_bytes": 250_000_000,
            "ram_ceiling_bytes": 500_000_000,
        },
        "selection": "Fewest packed losses, then new broken dependencies, most gains, ties first.",
    }


def run_packing(db, question, labels, channels, calibration, rules, expected):
    orders, _ = selected_orders(channels, calibration)
    fused, _ = original_admission(channels, calibration)
    require(len(orders["corrected"]) == expected["seeds"], "Frozen admissions differ")
    bundles, _ = expand(db, orders["corrected"], True, {})
    sources = available_sources(bundles)
    hits = labels.hits(labels.support(s.message for s in sources.values()))
    broken = [[c, p] for c, p in labels.dependencies if c in sources and p not in sources]
    pre = expected["pre"]
    require(
        (len(sources), sorted(hits), broken)
        == (pre["sources"], pre["hits"], pre["broken_dependencies"]),
        "Unrestricted evidence differs",
    )
    measure = char_measure(question, sources)
    first = assemble(question, bundles, BUDGET, measure=measure)
    timings = {}
    start = perf_counter()
    packed = pack_rescue(
        question,
        bundles,
        BUDGET,
        len(orders["compress"]),
        "tiered",
        baseline=first,
        measure=measure,
    )
    timings["tiered"] = (perf_counter() - start) * 1000
    results = {"tiered": judge_pack(packed, labels)}
    for rule in rules:
        start = perf_counter()
        packed = pack_ranked(
            question,
            bundles,
            BUDGET,
            len(orders["compress"]),
            channels,
            fused,
            calibration,
            rule,
            baseline=first,
            measure=measure,
        )
        timings[rule] = (perf_counter() - start) * 1000
        results[rule] = judge_pack(packed, labels)
    return results, timings


def evaluate(track, key, variant, hist, decision, protocol, calibration, rules):
    messages, question, labels = hist
    row = archive(track, key, variant, decision)
    reference = row["packed"][decision["selected"]]
    state = row["preparing"]["rescue"]
    changed = reference["sources"] != state["pre"]["sources"]
    if changed:
        channels = score_archive(track, key, variant, protocol)
        with open_store(OUT, None, len(messages)) as store:
            store.ingest(messages)
            with store.snapshot() as db:
                packs, times = run_packing(
                    db, question, labels, channels, calibration, rules, state
                )
        require(packs.pop("tiered") == reference, "Frozen packing parity differs")
    else:
        packs, times = dict.fromkeys(rules, reference), {}
    return {
        k: row[k] for k in ("family", "variant", "fold", "corpus", "strict", "groups", "history")
    } | {
        "packs": packs,
        "rebuilt": changed,
        "fallback_ms": times,
        "diffs": {n: paired(reference, item) for n, item in packs.items()},
    }


def choose(subjects):
    scores = {n: Counter() for n in RULES}
    for row in subjects:
        for name, d in row["diffs"].items():
            scores[name].update({k: len(v) for k, v in d.items()})
    pick = min(
        RULES,
        key=lambda n: (
            scores[n]["lost"],
            scores[n]["new_broken"],
            -scores[n]["gained"],
            RULES.index(n),
        ),
    )
    return pick, scores


def replay(previous, data, catalogue, protocol, calibration, fold):
    fixed(OUT / "protocol.json", specification())
    signature = digest(OUT / "protocol.json")
    decision, _ = pins()
    rules = RULES
    if fold == "validation":
        freeze = read(OUT / "freeze.json")
        require(
            freeze["protocol"] == signature and read(OUT / "run-dev.json")["cases"] == 4253,
            "Grouped development must be frozen first",
        )
        rules = (freeze["selected"],)
    start = perf_counter()
    added = 0
    for track in TRACKS:
        pending = set()
        for key, variant in roster(previous, fold, track):
            path = case_path(OUT / "cases", track, key, variant)
            if path.exists():
                row = read(path)
                require(
                    (row["protocol"], row["family"], row["variant"], row["fold"])
                    == (signature, key, variant, fold),
                    "Resume receipt differs",
                )
            else:
                pending.add((key, variant))
        if pending:
            for key, variant, *hist in histories(track, pending, data, catalogue):
                row = evaluate(track, key, variant, hist, decision, protocol, calibration, rules)
                write_json(
                    case_path(OUT / "cases", track, key, variant), row | {"protocol": signature}
                )
                pending.remove((key, variant))
                added += 1
                if added % 300 == 0:
                    print(fold, added, "new", flush=True)
        require(not pending, "Case inventory incomplete")
    count = len(roster(previous, fold))
    run = {
        "protocol": signature,
        "cases": count,
        "added": added,
        "wall_seconds": perf_counter() - start,
        "peak_working_set_bytes": peak(),
    }
    write_json(OUT / f"run-{fold}.json", run, pretty=True)
    if fold == "dev":
        rows = (
            read(case_path(OUT / "cases", unit["track"], *key))
            for key, unit in roster(previous, fold).items()
        )
        pick, totals = choose(rows)
        fixed(OUT / "freeze.json", {"protocol": signature, "selected": pick, "development": totals})
        print("Frozen", pick, totals, flush=True)
    print(fold, run, flush=True)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("fold", choices=("dev", "validation"))
    previous, data, cat, protocol, selection = load_inputs()
    replay(
        previous, data, cat, protocol, selection["calibration"]["individual"], cli.parse_args().fold
    )


if __name__ == "__main__":
    main()
