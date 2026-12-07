"""Run the frozen selector on authorized known regressions and untouched meetings."""

import argparse
import sqlite3
from collections import Counter
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter

from llm_memory_lab.semantic import MiniLM
from llm_memory_lab.store import Message
from research.context_selection.data import digest, read, write
from research.context_selection.profile import ReusedEmbeddings
from research.context_selection.train import Cache
from research.context_selection_phase2.train import frame_for

from .audit import OUT, archive_cases, cache_path, load_constructor
from .data import witnesses
from .live import SelectorEngine
from .selector import Model, choose


def paired(case, old, result, proposals):
    alternatives = witnesses(case)
    before, after = set(old), set(result["ids"])
    source = {s["id"]: s for s in case["history"]}
    distractors = set(case.get("distractors", ()))
    old_complete = any(w <= before for w in alternatives)
    new_complete = any(w <= after for w in alternatives)
    known = set().union(*alternatives)
    lost = (known & before) - after if not new_complete or not old_complete else set()
    background = set(case.get("background", ()))
    before_missing = {
        k for k in before if source[k]["reply_to"] in source and source[k]["reply_to"] not in before
    }
    after_missing = {
        k for k in after if source[k]["reply_to"] in source and source[k]["reply_to"] not in after
    }
    return {
        "id": case["case_id"],
        "family": case.get("series", case["family"]),
        "cohort": case["cohort"],
        "categories": case["tags"],
        "ordinal": case.get("review"),
        "question": case["question"]["text"],
        "baseline_ids": old,
        "selection": result,
        "complete_available": any(w <= s for s in proposals for w in alternatives),
        "baseline_complete": old_complete,
        "new_complete": new_complete,
        "gained": not old_complete and new_complete,
        "lost": old_complete and not new_complete,
        "protected_originals_lost": sorted(lost),
        "new_known_distractors": sorted(((after - before) & distractors)),
        "background_gains": sorted((after - before) & background),
        "background_losses": sorted((before - after) & background),
        "new_native_breaks": sorted(after_missing - before_missing),
        "verified_evidence_gains": sorted((after - before) & known),
    }


def summarize(rows):
    out = {}
    for row in rows:
        for scope in ("all", row["cohort"], *row["categories"]):
            o = out.setdefault(scope, Counter())
            for field in (
                "complete_available",
                "baseline_complete",
                "new_complete",
                "gained",
                "lost",
            ):
                o[field] += int(row[field])
            for field in (
                "protected_originals_lost",
                "new_known_distractors",
                "background_gains",
                "background_losses",
                "new_native_breaks",
                "verified_evidence_gains",
            ):
                o[field] += len(row[field])
            o["cases"] += 1
            o["changed"] += row["baseline_ids"] != row["selection"]["ids"]
    return out


def select_model():
    report = read(OUT / "selector-models.json")
    for path, field in (("training.json", "first_stage"), ("refinement.json", "refinement")):
        if digest(OUT / path) != report[field]:
            raise ValueError("Model selection evidence differs")
    policies = {
        r["name"] + suffix + ".npz": r[arm]
        for r in report["models"]
        for arm, suffix in (("conservative", ""), ("active", "-active"))
    }
    chosen = min(
        policies,
        key=lambda filename: (
            policies[filename]["losses"],
            policies[filename]["harmful_moves"],
            -policies[filename]["fresh_corpus_gains"],
            -policies[filename]["gains"],
            -policies[filename]["changed"],
        ),
    )
    comparators = list(
        dict.fromkeys([chosen, *(r["name"] + "-active.npz" for r in report["models"])])
    )
    result = {}
    for filename in comparators:
        path = OUT / filename
        if digest(path) != report["weights"][filename]:
            raise ValueError("Training artifact changed")
        result[filename] = Model.load(path)
    return chosen, result


def panel(name, models, constructor, calibration):
    results = {key: [] for key in models}
    checkpoint = OUT / f"{name}-progress.json"
    identity = {key: digest(OUT / key) for key in models}
    if name == "test":
        identity["scope"] = digest(OUT / "test-freeze.json")
    else:
        identity["scope"] = digest(Path("outputs/context-selection-phase2/full-regression.json"))
    if checkpoint.exists():
        state = read(checkpoint)
        if identity != state["identity"]:
            raise ValueError("Saved evaluation belongs to a different frozen scope")
        results = state["results"]
    completed = {row["id"] for row in next(iter(results.values()))}
    if any({r["id"] for r in rows} != completed for rows in results.values()):
        raise ValueError("Partial evaluation checkpoint")

    def save():
        write(checkpoint, {"identity": identity, "results": results})

    if name == "archive":
        with closing(sqlite3.connect(cache_path())) as db:
            cache = Cache(db, MiniLM())
            for case in archive_cases():
                if case["case_id"] in completed:
                    continue
                frame = frame_for(case, cache)
                for key, model in models.items():
                    res, inv, trace = choose(frame, constructor, model, case["stock"])
                    offers = [frozenset(frame.history[i].id for i in p) for p in inv]
                    results[key].append(
                        paired(case, case["stock"], res, offers) | {"runtime": trace}
                    )
                save()
        return results
    # Each conversation is indexed once, and each model receives the exact same
    # original stock outputs. No restricted corpus is mounted in this procedure.
    encoder = ReusedEmbeddings(MiniLM())
    cases = read(OUT / "corpus-test.json")
    for family in sorted({c["family"] for c in cases}):
        group = [c for c in cases if c["family"] == family and c["case_id"] not in completed]
        if not group:
            continue
        with TemporaryDirectory(dir=OUT) as work:
            engine = SelectorEngine(Path(work) / "originals.sqlite3", encoder)
            engine.extend([Message(**m) for m in group[0]["history"]])
            for case in group:
                start = perf_counter()
                question = Message(**case["question"])
                old = engine.compression(question, calibration)
                baseline_ms = (perf_counter() - start) * 1000
                for key, model in models.items():
                    start = perf_counter()
                    res, inv, trace = engine.select(question, constructor, model, old)
                    results[key].append(
                        paired(case, old, res, inv)
                        | {
                            "runtime": trace,
                            "compression_ms": baseline_ms,
                            "second_pass_ms": (perf_counter() - start) * 1000,
                        }
                    )
            save()
        print(f"{name} {family}: {len(next(iter(results.values())))}/{len(cases)}", flush=True)
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("panel", choices=("archive", "test"))
    args = parser.parse_args()
    constructor = load_constructor()
    calibration_path = Path("outputs/iteration9/selection.json")
    calibration = read(calibration_path)["calibration"]["individual"]
    primary, models = select_model()
    if args.panel == "test":
        freeze = {
            "independent_population": digest(OUT / "corpus-test.json"),
            "phase2_constructor": digest(Path("outputs/context-selection-phase2/full.npz")),
            "compression_calibration": digest(calibration_path),
            "primary": primary,
            "predeclared_secondary_diagnostics": list(models)[1:],
            "models": {name: digest(OUT / name) for name in models},
            "implementations": {
                p.name: digest(p)
                for p in Path(__file__).parent.glob("*.py")
                if p.name != "profile.py"
            },
            "substantial_improvement": (
                "five complete known recoveries in five independent natural families"
            ),
            "required_independent_losses": 0,
            "natural_gate_cohorts": [
                "Topical-Chat-human",
            ],
        }
        if (OUT / "test-freeze.json").exists() and read(OUT / "test-freeze.json") != freeze:
            raise ValueError("Independent evaluation has already been frozen")
        write(OUT / "test-freeze.json", freeze)
    rows = panel(args.panel, models, constructor, calibration)
    info = {"primary": primary, "results": {}}
    for model, values in rows.items():
        info["results"][model] = {"metrics": summarize(values), "cases": values}
        print(model, info["results"][model]["metrics"]["all"], flush=True)
    write(OUT / (args.panel + "-evaluation.json"), info)


if __name__ == "__main__":
    main()
