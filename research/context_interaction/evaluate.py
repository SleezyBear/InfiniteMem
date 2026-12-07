"""Freeze and run context-only evaluations of the learned interaction modes."""

import argparse
import shutil
import sqlite3
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter

from llm_memory_lab.store import Message
from research.context_selection.data import digest, read, write
from research.context_selection.train import Cache
from research.context_selection_phase2.train import frame_for
from research.context_selector.audit import archive_cases, load_constructor
from research.context_selector.evaluate import paired, summarize
from research.context_selector.selector import Model as Legacy

from .audit import OUT, PREVIOUS_SELECTOR, PRIOR
from .live import Runtime, choose
from .model import Model, cards
from .tokens import TokenMemory


def load_models(ablations=True):
    receipt = read(OUT / "training.json")
    out = {}
    for name, r in receipt["fits"].items():
        model = OUT / f"{name}.npz"
        if digest(model) != r["artifact_sha256"]:
            raise ValueError("Trained weights changed")
        out[name] = Model.load(model)
    if ablations:
        main = out[receipt["primary"]]
        out["token-disabled"] = Model(main.evidence, main.context, "pooled", main.policy)
    return out


def crowded_replay():
    audit = read(PRIOR / "crowded-failure-audit.json")
    eligible = {r["case"] for r in audit if r["complete_loss"]}
    if len(eligible) != 8:
        raise ValueError("Crowded regression roster differs")
    return [c for c in read(PRIOR / "corpus-test.json") if c["case_id"] in eligible]


def freeze(models):
    population = read(OUT / "populations.json")
    pins = {
        "models": {n: digest(OUT / f"{n}.npz") for n in models if (OUT / f"{n}.npz").is_file()},
        "primary": read(OUT / "training.json")["primary"],
        "control": population["corpus_sha256"]["controls"],
        "natural": population["corpus_sha256"]["test"],
        "previous_crowded": digest(PRIOR / "crowded-failure-audit.json"),
        "prior_constructor": digest(Path("outputs/context-selection-phase2/full.npz")),
        "against": "Compression over same histories with unchanged constructor",
        "success_fresh": "Four distinct natural article families gained with zero reviewed losses",
        "known_archives": "46 scoped Set A cases and eight exposed previous crowded failures",
        "code": {
            p.name: digest(p) for p in Path(__file__).parent.glob("*.py") if p.name != "profile.py"
        },
    }
    target = OUT / "frozen-evaluation.json"
    if target.exists() and read(target) != pins:
        raise ValueError("Evaluation already frozen")
    write(target, pins)
    return pins


def archive(constructor, legacy, models):
    pooled = OUT / "regression-pooled.sqlite3"
    if not pooled.exists():
        shutil.copyfile(PRIOR / "original-embeddings.sqlite3", pooled)
    with (
        closing(sqlite3.connect(pooled)) as connection,
        closing(sqlite3.connect(OUT / "tokens.sqlite3")) as db,
    ):
        token = TokenMemory(db)
        cached = Cache(connection, token)
        for case in archive_cases():
            f = frame_for(case, cached)
            answer, offers, trace = choose(f, token, constructor, legacy, case["stock"], models)
            db.commit()
            yield case, case["stock"], answer, offers, trace


def real(cases, constructor, legacy, models, panel):
    calibration = read(Path("outputs/iteration9/selection.json"))["calibration"]["individual"]
    for family in dict.fromkeys(x["family"] for x in cases):
        scope = [x for x in cases if x["family"] == family]
        with TemporaryDirectory(dir=OUT) as path, Runtime(Path(path) / "memory.sqlite3") as engine:
            original = [Message(**m) for m in scope[0]["history"]]
            engine.extend(original)
            contrasts = {}
            for case in scope:
                q = Message(**case["question"])
                beg = perf_counter()
                original_stock = engine.compression(q, calibration)
                stock_ms = (perf_counter() - beg) * 1000
                replies, offers, trace = engine.select_interactions(
                    q, constructor, legacy, original_stock, models
                )
                if panel == "controls":
                    bank = cards(engine.encoder, q, original, ("token", "pooled"))
                    contrast = {}
                    for mode, model in models.items():
                        projected = model.project(bank[model.mode]).max(axis=1)
                        contrast[mode] = {
                            m.id: float(v) for m, v in zip(original, projected, strict=True)
                        }
                    contrasts[case["case_id"]] = contrast
                    trace["source_scores"] = contrast
                yield case, original_stock, replies, offers, trace | {"compression_ms": stock_ms}


def main(panel):
    models = load_models()
    pins = freeze(models)
    constructor = load_constructor()
    legacy = Legacy.load(PREVIOUS_SELECTOR)
    if panel == "archive":
        iterator = archive(constructor, legacy, models)
    elif panel == "crowded-regression":
        iterator = real(crowded_replay(), constructor, legacy, models, panel)
    else:
        data = OUT / f"corpus-{panel}.json"
        if digest(data) != pins["control" if panel == "controls" else "natural"]:
            raise ValueError("Independent corpus differs")
        iterator = real(read(data), constructor, legacy, models, panel)
    outcome = {name: [] for name in [*models, "token-free"]}
    for case, old, output, offers, runtime in iterator:
        for name, item in output.items():
            result = paired(case, old, item, offers)
            result["timing"] = runtime
            outcome[name].append(result)
        if len(outcome[pins["primary"]]) % 8 == 0:
            print(panel, len(outcome[pins["primary"]]), flush=True)
    report = {
        name: {"metrics": summarize(records), "cases": records} for name, records in outcome.items()
    }
    write(OUT / f"{panel}-results.json", report)
    for n, r in report.items():
        print(panel, n, r["metrics"]["all"], flush=True)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("panel", choices=("archive", "crowded-regression", "test", "controls"))
    main(ap.parse_args().panel)
