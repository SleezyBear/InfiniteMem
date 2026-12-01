"""Preparation-only preflight, Set A replay, and immutable checkpoint manifest."""

import argparse
import sqlite3
import sys
from collections import Counter
from dataclasses import asdict
from importlib.metadata import distribution
from pathlib import Path
from time import perf_counter

from .checkpoint4_eval import BUDGET, GATES, POLICIES, judge_delivery, retrieve_panel
from .checkpoint4_inventory import inventory
from .external import write_json
from .iteration8 import digest, read
from .iteration8_checkpoint3 import histories
from .iteration8_runner import BatchEncoder, CachedModelBatches, compact_policy, open_store
from .iteration9 import fixed
from .iteration10 import HISTORICAL_SEAL, I9, NEW_SEAL, load_inputs, require
from .iteration10_experiment import peak, roster
from .iteration13 import archive, pins
from .memory import RetrievalConfig

OUT = Path("outputs/checkpoint4")
TRACKED = Path("docs/checkpoint4.freeze.json")
PRIOR = Path("outputs/iteration12")
MODEL = Path(".model-cache/minilm")
MANIFEST14 = Path("outputs/iteration14/candidate-manifest.json")
MANIFEST14_SHA = "19105eea4a40ec7eef56e8bb846bd38afb684ce5fcb893cb6e794f74c42094ef"


def runtime_pins():
    locks = {
        name: digest(Path(name)) for name in ("requirements.lock", "requirements-semantic.lock")
    }
    installed = {}
    for lock in locks:
        for line in Path(lock).read_text(encoding="utf-8").splitlines():
            if not line or line.startswith("#"):
                continue
            name, expected = line.split("==")
            package = distribution(name)
            require(package.version == expected, f"Dependency version differs for {name}")
            entry = next(f for f in package.files if f.name == "RECORD")
            installed[name] = {
                "version": expected,
                "installed_record_sha256": digest(package.locate_file(entry)),
            }
    ort = distribution("onnxruntime").locate_file("onnxruntime/capi")
    native = {f.name: digest(f) for f in sorted(ort.glob("*.dll"))}
    require(native, "ONNX native files absent")
    interpreter = Path(sys._base_executable)
    return {
        "lock_sha256": locks,
        "installed": installed,
        "native_onnx_dlls": native,
        "python_version": sys.version.split()[0],
        "python_executable_sha256": digest(interpreter),
        "sqlite_version": sqlite3.sqlite_version,
        "python_native": {
            f.name: digest(f)
            for f in (
                interpreter.parent / "python312.dll",
                interpreter.parent / "DLLs" / "sqlite3.dll",
            )
        },
    }


def implementation():
    require(digest(MANIFEST14) == MANIFEST14_SHA, "Iteration 14 candidate manifest changed")
    previous = read(MANIFEST14)
    package = Path(__file__).parent
    for name, expected in previous["implementation"].items():
        require(digest(package / name) == expected, f"Pinned candidate source differs: {name}")
    model = read(package / "minilm.json")
    for file, expected in model["artifacts"].items():
        require(digest(MODEL / file) == expected, "MiniLM artifact differs")
    dec, archive_pins = pins()
    require(
        archive_pins == previous["archive_pins"] and dec["selected"] == "tiered",
        "Candidate archive differs",
    )
    return {
        "iteration14_manifest_sha256": MANIFEST14_SHA,
        "archive_pins": archive_pins,
        "calibration_sha256": digest(I9 / "selection.json"),
        "dependency_pins": runtime_pins(),
        "model_artifacts_sha256": model["artifacts"],
        "implementation_sha256": {p.name: digest(p) for p in sorted(package.glob("*.py"))},
    }


def check_pack(actual, expected):
    keys = ("hits", "sources", "chars", "bytes", "omitted")
    return all(actual[key] == expected[key] for key in keys) and (
        sorted(actual["broken_dependencies"]) == sorted(expected["broken_dependencies"])
        and actual["irrelevant"] == expected["irrelevant"]
    )


def smoke():
    impl = implementation()
    previous, data, catalogue, _, selection = load_inputs()
    dec, _ = pins()
    archived_totals = {name: Counter() for name in POLICIES[1:]}
    for fold in ("dev", "validation"):
        for (key, variant), unit in roster(previous, fold).items():
            row = archive(unit["track"], key, variant, dec)
            for name, scope, pack in (
                ("control", "control", row["control_packed"]),
                ("compress", "compress", row["packed"]["compress"]),
                ("corrected", "rescue", row["packed"][dec["selected"]]),
            ):
                pre = row["preparing"][scope]
                archived_totals[name].update(
                    cases=1,
                    direct=pre["seeds"],
                    expanded=pre["pre"]["sources"],
                    pre_hits=len(pre["pre"]["hits"]),
                    packed_hits=len(pack["hits"]),
                )
    accepted = read(PRIOR / "summary.json")["totals"]["all"]
    for name, counts in archived_totals.items():
        require(
            dict(counts) == {k: accepted[name][k] for k in counts} and counts["cases"] == 6090,
            "Set A accepted totals differ",
        )
    selected = {(r["family"], r["variant"]) for r in read(PRIOR / "fresh.json")["cases"]}
    samples = []
    for key, variant, messages, question, labels in histories(
        "synthetic", selected, data, catalogue
    ):
        start = perf_counter()
        encoder = BatchEncoder(CachedModelBatches(), capacity=96)
        with open_store(OUT, encoder, len(messages)) as store:
            store.ingest(messages)
            preparation_ms = (perf_counter() - start) * 1000
            outcomes, shared = retrieve_panel(
                store, question, selection["calibration"]["individual"]
            )
            row = archive("synthetic", key, variant, dec)
            for name, scope, expected in (
                ("control", "control", row["control_packed"]),
                ("compress", "compress", row["packed"]["compress"]),
                ("corrected", "rescue", row["packed"][dec["selected"]]),
            ):
                actual = judge_delivery(outcomes[name], messages, labels)
                expected_pre = row["preparing"][scope]
                require(
                    actual["seeds"] == expected_pre["seeds"]
                    and all(
                        actual["pre"][key] == expected_pre["pre"][key]
                        for key in ("sources", "hits")
                    )
                    and sorted(actual["pre"]["broken_dependencies"])
                    == sorted(expected_pre["pre"]["broken_dependencies"])
                    and check_pack(actual["packed"], expected),
                    f"Set A panel parity differs: {name}",
                )
            actual = judge_delivery(outcomes["production"], messages, labels)["packed"]
            baseline = compact_policy(
                store,
                question,
                RetrievalConfig(),
                labels.groups,
                labels.irrelevant,
                dict(labels.dependencies),
                labels.sessions,
            )
            ref = baseline["packing"]["whole-bundle"]
            require(
                list(outcomes["production"].seeds) == baseline["seeds"]
                and sorted(set(range(len(labels.groups))) - set(actual["hits"]))
                == ref["missing_groups"]
                and sorted(p[0] for p in actual["broken_dependencies"])
                == ref["broken_dependencies"]
                and all(actual[k] == ref[k] for k in ("sources", "chars", "bytes", "irrelevant"))
                and actual["omitted"] == ref["omitted_sources"],
                "Production comparator parity differs",
            )
        samples.append(
            {
                "history": len(messages),
                "variant": variant,
                "prepare_ms": preparation_ms,
                "shared_discovery_ms": shared["discovery_ms"],
            }
        )
    require(len(samples) == len(selected) == 15, "Incomplete fresh Set A inventory")
    write_json(
        OUT / "set-a.json",
        {
            "implementation": impl,
            "totals": archived_totals,
            "samples": samples,
            "fresh_policy_comparisons": 4 * len(samples),
            "peak_working_set_bytes": peak(),
        },
        pretty=True,
    )
    print("Confirmed archived totals for 6,090 Set A cases and 60 fresh paired policy outcomes")


def freeze():
    inputs = read(OUT / "inventory.json")
    parity = read(OUT / "set-a.json")
    impl = implementation()
    require(
        parity["implementation"] == impl and parity["fresh_policy_comparisons"] == 60,
        "Set A parity pin disagrees",
    )
    spec = {
        "phase": "preparation-only",
        "policies": list(POLICIES),
        "budget_characters": BUDGET,
        "production": asdict(RetrievalConfig()),
        "unified": {"method": "calibrated-weighted", "cutoff": 0.2},
        "compression": "Iteration 11 whole-tie duplicate-mass rule",
        "rescue": "Iteration 12 appended weak-vote rescue in frozen fused score and sequence order",
        "assembly": {
            "production": "whole-bundle",
            "control": "provenance-v1",
            "compress": "provenance-v1",
            "corrected": "tiered",
        },
        "historical_seal": HISTORICAL_SEAL,
        "reconstructed_seal": NEW_SEAL,
        "inventory_sha256": digest(OUT / "inventory.json"),
        "case_roster_sha256": inputs["sealed_roster_sha256"],
        "population_pins": inputs["plans"],
        "eligible_cases": inputs["cases"]["B"],
        "acceptance": GATES,
        "implementation": impl,
    }
    pin = fixed(TRACKED, spec)
    print("Frozen Checkpoint 4 preparation SHA-256", pin)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("inventory", "set-a", "freeze"))
    args = parser.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    if args.mode == "inventory":
        report = inventory()
        write_json(OUT / "inventory.json", report, pretty=True)
        print("Opaque roster and source separation verified")
    elif args.mode == "set-a":
        smoke()
    else:
        freeze()


if __name__ == "__main__":
    main()
