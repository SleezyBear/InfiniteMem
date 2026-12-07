"""Run each preregistered regression, synthetic and independent natural panel once."""

import argparse
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter

from llm_memory_lab.store import Message
from research.context_interaction.audit import ArchivedVectors, readonly
from research.context_interaction.evaluate import crowded_replay
from research.context_interaction.model import cards
from research.context_selection.data import digest, read, write
from research.context_selection_phase2.train import frame_for
from research.context_selector.audit import archive_cases, load_constructor
from research.context_selector.data import witnesses
from research.context_selector.evaluate import paired, summarize

from .audit import ArchivedTokens
from .data import OUT, PRIOR
from .live import Runtime, select
from .model import Model

CALIBRATION = Path("outputs/iteration9/selection.json")
PANELS = (
    "archive",
    "prior-natural",
    "crowded",
    "structured",
    "test",
)


def load_models(variants=True):
    meta = read(OUT / "training.json")
    if meta["populations"] != digest(OUT / "populations.json"):
        raise ValueError("Population registration changed after training")
    models = {}
    for name, receipt in meta["models"].items():
        if not variants and name != meta["primary"]:
            continue
        path = OUT / f"{name}.npz"
        if digest(path) != receipt["sha256"]:
            raise ValueError("Learned model changed")
        models[name] = Model.load(path)
    if variants:
        models["nodes"] = models[meta["primary"]]
    return models


def freeze():
    inputs = (
        OUT / "populations.json",
        OUT / "training.json",
        OUT / "structured.json",
        OUT / "test.json",
        PRIOR / "corpus-test.json",
        PRIOR / "test-results.json",
        PRIOR / "training.json",
        Path("outputs/context-selection-phase2/full-regression.json"),
        Path("outputs/context-selection-phase2/full.npz"),
        Path("outputs/context-selection-representation/corpus-test.json"),
        Path("outputs/context-selection-representation/crowded-failure-audit.json"),
        CALIBRATION,
    )
    pins = {
        "files": {p.as_posix(): digest(p) for p in inputs},
        "code": {
            p.as_posix(): digest(p)
            for p in Path(__file__).parent.glob("*.py")
            if p.name != "profile.py"
        },
        "frozen_primary": "joint",
        "independent_natural_gate": "At least four improved distinct article families, no "
        "previously sufficient contexts lost, no known support losses.",
        "known_gates": {
            "repair": 12,
            "preserve": 34,
            "prior_natural_repair": 4,
            "crowded_preserve": 8,
        },
        "limits": {"original_characters": 6000, "target_ram_mb": 250, "ceiling_ram_mb": 500},
    }
    prior = OUT / "frozen-evaluation.json"
    if prior.exists() and read(prior) != pins:
        raise ValueError("Evaluation is already frozen with different inputs")
    write(prior, pins)
    return pins


def archived(models):
    with (
        closing(readonly(PRIOR / "regression-pooled.sqlite3")) as pooled,
        closing(readonly(PRIOR / "tokens.sqlite3")) as token,
    ):
        cache = ArchivedTokens(token)
        for case in archive_cases():
            f = frame_for(case, ArchivedVectors(pooled))
            started = perf_counter()
            bank = cards(cache, f.question, f.history, ("token",))["token"]
            stages = {"token_ms": (perf_counter() - started) * 1000}
            results = select(f, bank, models, case["stock"])
            yield case, case["stock"], results, [m.id for m in f.history], stages


def real(cases, models, completed):
    constructor = load_constructor()
    calibration = read(CALIBRATION)["calibration"]["individual"]
    grouped = {}
    for c in cases:
        if c["case_id"] not in completed:
            sessions = tuple(m["id"] for m in c["history"])
            grouped.setdefault((c["family"], sessions), []).append(c)
    for items in grouped.values():
        with TemporaryDirectory(dir=OUT) as path, Runtime(Path(path) / "memory.sqlite3") as engine:
            engine.extend([Message(**m) for m in items[0]["history"]])
            for case in items:
                q = Message(**case["question"])
                wall = perf_counter()
                incumbent = engine.compression(q, calibration)
                base = (perf_counter() - wall) * 1000
                outcomes, route, stages = engine.select_direct(q, constructor, incumbent, models)
                yield case, incumbent, outcomes, route, stages | {"compression_ms": base}


def measure(case, incumbent, output, route, stages):
    before, after = set(incumbent), set(output["ids"])
    known_witness = witnesses(case)
    known = set().union(*known_witness)
    source = {m["id"]: m for m in case["history"]}
    support = set(case.get("known_support", ()))
    for a, b, t in case.get("typed_edges", ()):
        if t == "support" and a in known:
            support.add(b)
    older_available = [i for i in sorted(known - before) if i in route]
    result = paired(case, incumbent, output, [frozenset(route)])
    target_session = case.get("target_session")
    attribution = {}
    if target_session:
        from_target = {m["id"] for m in case["history"] if m["conversation_id"] == target_session}
        attribution = {
            "baseline_target_originals": len(before & from_target),
            "selected_target_originals": len(after & from_target),
            "new_other_session_originals": sorted((after - before) - from_target),
            "wrong_session_substitution": bool(result["lost"] and (after - before) - from_target),
        }
    return (
        result
        | {
            "source_candidates": len(route),
            "core_complete": any(w <= set(output["core"]) for w in known_witness),
            "baseline_native_breaks": sum(
                source[i]["reply_to"] in source and source[i]["reply_to"] not in before
                for i in before
            ),
            "necessary_originals_removed": sorted((before & known) - after),
            "known_support_gained": sorted((after - before) & support),
            "known_support_removed": sorted((before - after) & support),
            "explicit_distractors_delivered": sorted(after & set(case.get("distractors", ()))),
            "missing_originals_in_inventory": older_available,
            "missing_originals": sorted(known - after),
            "witnesses": [sorted(w) for w in known_witness],
            "added_originals": [source[i] for i in output["ids"] if i not in before],
            "removed_originals": [source[i] for i in incumbent if i not in after],
            "timing": stages,
        }
        | attribution
    )


def run(name):
    models = load_models()
    freeze()
    target = OUT / f"{name}-progress.json"
    reports = read(target) if target.exists() else {k: [] for k in models}
    done = {row["id"] for row in reports["joint"]}
    if any({r["id"] for r in rs} != done for rs in reports.values()):
        raise ValueError("Mismatched checkpoint membership")
    if name == "archive":
        iterator = archived(models)
    else:
        if name == "crowded":
            cases = crowded_replay()
        elif name == "prior-natural":
            cases = read(PRIOR / "corpus-test.json")
        else:
            p = OUT / f"{name}.json"
            if digest(p) != read(OUT / "populations.json")["hashes"][name]:
                raise ValueError("Evaluation corpus differs")
            cases = read(p)
        iterator = real(cases, models, done)
    for case, old, output, route, stages in iterator:
        if case["case_id"] in done:
            continue
        for k, v in output.items():
            reports[k].append(measure(case, old, v, route, stages))
        write(target, reports)
        if len(reports["joint"]) % 10 == 0:
            print(name, len(reports["joint"]), flush=True)
    result = {k: {"metrics": summarize(v), "cases": v} for k, v in reports.items()}
    write(OUT / f"{name}-results.json", result)
    print(name, {k: v["metrics"]["all"] for k, v in result.items()}, flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("panels", nargs="+", choices=PANELS)
    for panel in parser.parse_args().panels:
        run(panel)
