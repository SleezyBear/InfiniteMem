"""Attribute the Phase 2 regression failures to proposal, score, and guard."""

import shutil
import sqlite3
from contextlib import closing
from pathlib import Path

import numpy as np

from llm_memory_lab.semantic import MiniLM
from research.context_selection.data import digest, read, write
from research.context_selection.train import Cache
from research.context_selection_phase2.construct import build
from research.context_selection_phase2.model import Model, set_features
from research.context_selection_phase2.train import frame_for

OUT = Path("outputs/context-selection-selector")
PHASE2 = Path("outputs/context-selection-phase2")


def load_constructor():
    path = PHASE2 / "full.npz"
    if digest(path) != read(PHASE2 / "holdout-freeze.json")["model"]:
        raise ValueError("Phase 2 model changed")
    return Model.load(path)


def cache_path():
    path = OUT / "embeddings.sqlite3"
    OUT.mkdir(parents=True, exist_ok=True)
    if not path.exists():
        shutil.copyfile(PHASE2 / path.name, path)
    return path


def archive_cases():
    # The Phase 2 receipt bounds this lookup to the already authorized cases.
    from iteration45_run import frozen
    from iteration63_capacity import archive_scope
    from iteration64_replay import find_history

    ledgers = read(PHASE2 / "full-regression.json")
    permitted = {r["case_id"]: r for r in ledgers["cases"]}
    scope = archive_scope(read(Path("outputs/iteration60/trace-ledger.json")))
    for item in frozen()[0]:
        if item["id"] not in permitted:
            continue
        row = permitted[item["id"]]
        if row["stock_complete"] is None:
            continue
        compatible, cause = find_history(scope, item)
        if compatible is None:
            raise ValueError(f"Previously verified history unavailable: {cause}")
        _, _, turns, _ = compatible
        witness_ids = {k for group in row["groups"] for k in group}
        if not (witness_ids | set(row["stock"])) <= {m["id"] for m in turns}:
            raise ValueError("A verified original is missing")
        yield row | {"history": turns}


def score(frame, model, incumbent, witness):
    offers, scores, focus, fixed, old, detail = build(frame, model, incumbent)
    inventory = list(offers)
    cache = {}
    features = np.stack([set_features(frame, s, scores, model, cache) for s in inventory])
    confidence = model.coverage.logits(features)[:, 0]
    strength = np.asarray(
        [
            2 * maxima.min() + maxima.mean() if len(s) else -4.0
            for s in inventory
            for maxima in [focus[:, sorted(s)].max(axis=1) if len(s) else np.zeros(1)]
        ]
    )
    value = confidence + strength
    truth = np.asarray([witness <= s for s in inventory])
    eligible = np.asarray([fixed <= s for s in inventory])
    acceptable = truth & eligible
    best = int(np.argmax(value))
    winning = int(np.argmax(np.where(eligible, value, -np.inf)))
    incumbent_i = inventory.index(old)
    selected = winning if value[winning] > value[incumbent_i] + model.margin else incumbent_i

    def position(values, scored):
        return 1 + int(np.sum(values > max(values[scored]))) if scored.any() else None

    ceiling = max(value[truth]) if truth.any() else None
    eligible_value = max(value[acceptable]) if acceptable.any() else None
    collision = any(
        np.any(np.all(np.isclose(features[~truth], feature), axis=1)) for feature in features[truth]
    )
    return {
        "candidates": detail["detailed_candidates"],
        "offers": len(inventory),
        "complete_offers": int(truth.sum()),
        "complete_offers_after_guard": int(acceptable.sum()),
        "best_complete_learned_rank": position(confidence, truth),
        "best_complete_combined_rank": position(value, truth),
        "raw_top_complete": bool(truth[np.argmax(confidence)]),
        "combined_top_complete": bool(truth[best]),
        "guarded_top_before_margin_complete": bool(truth[winning]),
        "guarded_complete": bool(truth[selected]),
        "stock_margin": float(model.margin),
        "best_complete_score_minus_stock": float(ceiling - value[incumbent_i])
        if ceiling is not None
        else None,
        "best_eligible_complete_minus_stock": float(eligible_value - value[incumbent_i])
        if eligible_value is not None
        else None,
        "selected_stock_due_to_margin": selected == incumbent_i and winning != incumbent_i,
        "identical_complete_incomplete_features": collision,
        "facets": detail.get("facets", frame.ph),
        "protected_ids": [frame.history[i].id for i in sorted(fixed)],
        "complete_offer_examples": [
            [frame.history[i].id for i in sorted(s)]
            for s, yes in zip(inventory, truth, strict=True)
            if yes
        ][:3],
    }


def main():
    constructor = load_constructor()
    results = []
    with closing(sqlite3.connect(cache_path())) as db:
        cache = Cache(db, MiniLM())
        for row in archive_cases():
            if "confirmed" not in row["tags"]:
                continue
            frame = frame_for(row, cache)
            witness = {frame.ids[k] for group in row["groups"] for k in group}
            out = score(frame, constructor, row["stock"], witness)
            out |= {
                "id": row["case_id"],
                "ordinal": row["review"],
                "question": frame.question.text,
                "corpus": row["cohort"],
            }
            results.append(out)
            print(
                out["ordinal"],
                out["complete_offers"],
                out["complete_offers_after_guard"],
                out["best_complete_learned_rank"],
                out["best_complete_combined_rank"],
                out["guarded_complete"],
                flush=True,
            )
    if len(results) != 12 or any(r["guarded_complete"] for r in results):
        raise ValueError("Audit must reproduce all 12 Phase 2 guarded failures")
    write(OUT / "phase2-diagnosis.json", results)


if __name__ == "__main__":
    main()
