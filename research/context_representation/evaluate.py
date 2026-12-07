"""Compare frozen and adapted representations against the same original offers."""

import argparse
import sqlite3
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter

import numpy as np

from llm_memory_lab.semantic import MiniLM
from llm_memory_lab.store import Message
from research.context_selection.data import digest, read, write
from research.context_selection.train import Cache
from research.context_selection_phase2.train import frame_for
from research.context_selector.audit import archive_cases, load_constructor
from research.context_selector.evaluate import paired, summarize
from research.context_selector.selector import Model, features, index_for

from .data import OLD
from .encoder import GRAPH, OUT, States, TappedMiniLM
from .live import Runtime, render, select_sets
from .mine import opaque_cache
from .rank import Projection, Ranker, SetInput, query_views


def read_models(ablations=True):
    metadata = read(OUT / "training.json")
    models = {}
    for name, value in metadata["variants"].items():
        path = OUT / value["artifact"]
        if digest(path) != value["sha256"]:
            raise ValueError("Trained model changed")
        models[name] = Ranker.load(path)
    if ablations:
        model = models["adapted"]
        models["adapter_disabled"] = Ranker(model.weights, np.zeros_like(model.adapter), "windows")
    return models


def archive(models, constructor, legacy):
    projection = Projection.load()
    provenance = read(OUT / "encoder-provenance.json")
    with (
        closing(sqlite3.connect(opaque_cache())) as old,
        closing(sqlite3.connect(OUT / "activation-cache.sqlite3")) as state,
    ):
        frozen = Cache(old, MiniLM())
        taps = States(state, TappedMiniLM(), provenance["tapped_graph_sha256"])
        for case in archive_cases():
            frame = frame_for(case, frozen)
            choices, offers, score, fixed, inc, _ = select_sets(
                frame, constructor, legacy, case["stock"]
            )
            cues = query_views(frame.question.text)
            text = [m.text for m in frame.history] + cues
            cut = len(frame.history)
            tapped = taps.stack(text)
            frozen.fill(text)
            pooled = np.asarray([frozen.vector(t) for t in text], dtype=np.float32)
            pooled = np.repeat(pooled[:, None, :], 2, axis=1)
            data = SetInput.build(frame.question, frame.history, choices)
            all_ids = [frozenset(frame.history[j].id for j in s) for s in choices]
            outputs = {}
            scores = {}
            for name, model in models.items():
                vectors = pooled if name == "pooled" else tapped
                adapted = model.readout(projection, vectors)
                values, _ = model.score(adapted[:cut], adapted[cut:, 0], data)
                index = int(np.argmax(np.where(data.broken <= data.broken[0], values, -np.inf)))
                outputs[name] = render(frame, offers, choices, index, values, data.broken[index])
                scores[name] = values
            x, b = features(
                frame, constructor, score, fixed, inc, choices, legacy.role, legacy.mode
            )
            best, values, _ = index_for(x, b, legacy)
            outputs["previous"] = render(frame, offers, choices, best, values, data.broken[best])
            scores["previous"] = values
            yield case, case["stock"], outputs, all_ids, scores


def runtime(cases, models, constructor, legacy):
    calib = read(Path("outputs/iteration9/selection.json"))["calibration"]["individual"]
    projection = Projection.load()
    for family in dict.fromkeys(r["family"] for r in cases):
        these = [c for c in cases if c["family"] == family]
        with TemporaryDirectory(dir=OUT) as work:
            engine = Runtime(Path(work) / "memory.sqlite3", models, projection)
            engine.extend([Message(**m) for m in these[0]["history"]])
            for case in these:
                q = Message(**case["question"])
                start = perf_counter()
                old = engine.compression(q, calib)
                retrieval = (perf_counter() - start) * 1000
                outputs, options, trace = engine.compare(
                    q, constructor, legacy, old, include_legacy=True
                )
                yield case, old, outputs, options, trace | {"compression_ms": retrieval}


def independent_freeze(models):
    source = read(OUT / "data-inventory.json")
    provenance = read(OUT / "encoder-provenance.json")
    if provenance["tapped_graph_sha256"] != digest(GRAPH):
        raise ValueError("Graph does not match training")
    for set_name in ("test", "transfer"):
        if source["hashes"][set_name] != digest(OUT / f"corpus-{set_name}.json"):
            raise ValueError("Evaluation population does not match protocol")
    pins = {
        "primary": "adapted",
        "evaluations": {s: source["hashes"][s] for s in ("test", "transfer")},
        "artifacts": {
            p.name: digest(p)
            for p in (
                OUT / "pooled.npz",
                OUT / "windows.npz",
                OUT / "adapted.npz",
                GRAPH,
                OUT / "projection.npz",
            )
        },
        "implementation": {
            p.name: digest(p) for p in Path(__file__).parent.glob("*.py") if p.name != "profile.py"
        },
        "models": list(models),
        "authored_test": digest(OUT / "corpus-controlled-test.json"),
        "independent_gate": "Five complete gains on distinct articles, zero losses",
        "answering_model_inference_calls": 0,
    }
    path = OUT / "evaluation-freeze.json"
    if path.exists() and read(path) != pins:
        raise ValueError("The independent runtime evaluation is already frozen")
    write(path, pins)


def evaluate(panel):
    models = read_models()
    constructor = load_constructor()
    legacy = Model.load(OLD / "contribution-rank-active.npz")
    if panel == "archive":
        generator = archive(models, constructor, legacy)
    else:
        independent_freeze(models)
        file = OUT / (
            "corpus-controlled-test.json" if panel == "controls" else f"corpus-{panel}.json"
        )
        generator = runtime(read(file), models, constructor, legacy)
    outcomes = {m: [] for m in [*models, "previous"]}
    for case, stock, outputs, offers, extra in generator:
        logs = {m: paired(case, stock, selected, offers) for m, selected in outputs.items()}
        for name, result in logs.items():
            if panel == "archive":
                groups = [set(g) for g in case["groups"]]
                complete = np.asarray([all(g & o for g in groups) for o in offers])
                scores = extra[name]
                if complete.any():
                    result["best_complete_raw_rank"] = int(
                        1 + (scores > scores[complete].max()).sum()
                    )
                    result["top_without_native_guard_is_complete"] = bool(
                        complete[np.argmax(scores)]
                    )
            else:
                result["runtime"] = extra
            outcomes[name].append(result)
        if len(outcomes["adapted"]) % 8 == 0:
            print(panel, len(outcomes["adapted"]), flush=True)
    summary = {k: {"metrics": summarize(o), "cases": o} for k, o in outcomes.items()}
    write(OUT / f"{panel}-results.json", {"primary": "adapted", "results": summary})
    for name, value in summary.items():
        print(panel, name, value["metrics"]["all"], flush=True)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("panel", choices=("archive", "test", "transfer", "controls"))
    evaluate(ap.parse_args().panel)
