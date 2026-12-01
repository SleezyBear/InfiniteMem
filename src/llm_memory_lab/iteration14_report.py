"""Summarize paired delivery changes and pin the recommended reference."""

from collections import Counter, defaultdict
from importlib.metadata import version
from pathlib import Path
from statistics import median

from .external import write_json
from .iteration8 import digest, read
from .iteration10 import HISTORICAL_SEAL, NEW_SEAL, TRACKS, require
from .iteration10_experiment import peak
from .iteration10_experiment_report import quantiles
from .iteration12_trace import OUT as ITERATION12
from .iteration13 import archive, pins
from .iteration13_losses import OUT as ITERATION13
from .iteration14 import specification
from .iteration14_audit import OUT


def update(totals, row, name, reference):
    packed, diffs = row["packs"][name], row["diffs"][name]
    before = reference["preparing"]["rescue"]
    totals.update(
        cases=1,
        groups=row["groups"],
        direct=before["seeds"],
        expanded=before["pre"]["sources"],
        pre_hits=len(before["pre"]["hits"]),
        packed=len(packed["hits"]),
        complete=int(bool(row["groups"]) and len(packed["hits"]) == row["groups"]),
        sources=packed["sources"],
        chars=packed["chars"],
        irrelevant=packed["irrelevant"],
        new_broken=len(diffs["new_broken"]),
        gained=len(diffs["gained"]),
        lost=len(diffs["lost"]),
        empty=int(not packed["sources"]),
        rebuilt=int(row["rebuilt"]),
    )


def manifest(passed, freeze, source_pins):
    paths = [
        "semantic.py",
        "minilm.json",
        "iteration8_thresholds.py",
        "iteration9_scoring.py",
        "iteration10_admission.py",
        "iteration11_rules.py",
        "iteration12_profile.py",
        "iteration12_packing.py",
        "assembly.py",
        "experimental.py",
        "memory.py",
        "store.py",
        "derived.py",
        "external_data.py",
        "iteration8_runner.py",
        "iteration8_checkpoint3.py",
    ]
    if passed:
        paths.append("iteration14_priority.py")
    source = Path(__file__).parent
    return {
        "candidate": freeze["selected"] if passed else "Iteration 12 corrected rescue",
        "admission_and_expansion": (
            "Iteration 12 Compression plus priority-preserving weak-vote rescue"
        ),
        "assembly": freeze["selected"] if passed else "Tiered fallback",
        "budget": 6000,
        "archive_pins": source_pins,
        "implementation": {name: digest(source / name) for name in paths},
        "runtime_packages": {
            name: version(name) for name in ("onnxruntime", "tokenizers", "numpy")
        },
        "historical_seal": HISTORICAL_SEAL,
        "reconstructed_seal": NEW_SEAL,
        "independent_evaluation_executed": False,
    }


def main():
    decision, previous_pins = pins()
    freeze = read(OUT / "freeze.json")
    spec = specification()
    require(
        freeze["protocol"] == digest(OUT / "protocol.json") and read(OUT / "protocol.json") == spec,
        "Frozen protocol differs",
    )
    fresh = read(OUT / "fresh.json")
    require(fresh["freeze"] == digest(OUT / "freeze.json"), "Fresh profile pin differs")
    selected = freeze["selected"]
    seen, exceptions, targets = set(), [], []
    historical = {(r["family"], r["variant"]) for r in read(ITERATION13 / "losses.json")["cases"]}
    totals = defaultdict(Counter)
    for track in TRACKS:
        for p in sorted((OUT / "cases" / track).glob("*.json")):
            row = read(p)
            identity = (row["family"], row["variant"])
            require(
                row["protocol"] == freeze["protocol"] and identity not in seen,
                "Duplicate or unfrozen receipt",
            )
            seen.add(identity)
            reference = archive(track, *identity, decision)
            require(row["fold"] == reference["fold"], "Fold identity differs")
            for facet in ("all", row["fold"], row["corpus"]):
                update(totals[facet], row, selected, reference)
            if row["strict"]:
                update(totals["strict"], row, selected, reference)
            if row["variant"] == "growth-25000" and row["fold"] == "validation":
                update(totals["large-validation"], row, selected, reference)
            name = {k: row[k] for k in ("family", "variant", "fold", "corpus")}
            if any(row["diffs"][selected].values()):
                exceptions.append(name | row["diffs"][selected])
            if identity in historical:
                targets.append(
                    name
                    | {
                        "before": reference["packed"][decision["selected"]]["hits"],
                        "after": row["packs"][selected]["hits"],
                    }
                )
    require(len(seen) == 6090 and len(targets) == 5, "Incomplete result inventory")
    runs = {f: read(OUT / f"run-{f}.json") for f in ("dev", "validation")}
    require(
        all(
            r["protocol"] == freeze["protocol"] and r["cases"] == totals[f]["cases"]
            for f, r in runs.items()
        ),
        "Fold receipts differ",
    )
    prior = read(ITERATION12 / "summary.json")
    growth = prior["totals"]["validation/25000"]["control"]
    large = totals["large-validation"]
    reduction = {k: 1 - large[k] / growth[k] for k in ("direct", "expanded")}
    samples = fresh["cases"]
    ratio = median(r["full_path_ms"][selected] / r["full_path_ms"]["tiered"] for r in samples)
    limits, result = spec["criterion"], totals["all"]
    passed = (
        result["lost"] == limits["packed_lost"]
        and result["new_broken"] == limits["broken_dependencies"]
        and result["gained"] >= limits["minimum_packed_gain"]
        and min(reduction.values()) >= limits["minimum_growth_reduction_each"]
        and ratio <= limits["maximum_median_fresh_ratio"]
        and fresh["peak_working_set_bytes"] <= limits["ram_target_bytes"]
    )
    write_json(OUT / "evidence-changes.json", exceptions, pretty=True)
    write_json(
        OUT / "candidate-manifest.json", manifest(passed, freeze, previous_pins), pretty=True
    )
    summary = {
        "selected": selected,
        "protocol": freeze["protocol"],
        "complete_cases": len(seen),
        "prior": {n: prior["totals"]["all"][n] for n in ("control", "compress", "corrected")},
        "results": totals,
        "targeted": targets,
        "passed": passed,
        "reduction_25000": reduction,
        "median_full_path_ratio": ratio,
        "fresh_cases": len(samples),
        "fresh_peak_bytes": fresh["peak_working_set_bytes"],
        "full_path_median_p95_max": {
            n: quantiles([r["full_path_ms"][n] for r in samples]) for n in ("tiered", selected)
        },
        "fallback_median_p95_max": {
            n: quantiles([r["fallback_ms"][n] for r in samples]) for n in ("tiered", selected)
        },
        "report_peak_bytes": peak(),
        "runs": runs,
    }
    write_json(OUT / "summary.json", summary, pretty=True)
    print("Complete Set A", len(seen), selected, "accepted", passed, dict(result), flush=True)


if __name__ == "__main__":
    main()
