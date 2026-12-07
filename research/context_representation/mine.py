"""Mine actual high-scoring, source-judged incomplete constructor offers."""

import json
import shutil
import sqlite3
from collections import Counter
from contextlib import closing
from pathlib import Path

import numpy as np

from llm_memory_lab.semantic import MiniLM
from research.context_selection.data import digest, read, rows, write
from research.context_selection.train import Cache
from research.context_selection_phase2.train import frame_for
from research.context_selector.audit import load_constructor
from research.context_selector.data import witnesses
from research.context_selector.selector import Model, features, index_for
from research.context_selector.train import per_case

from .data import OLD, key
from .encoder import OUT


def opaque_cache():
    path = OUT / "original-embeddings.sqlite3"
    if not path.exists():
        shutil.copyfile(OLD / "embeddings.sqlite3", path)
    return path


def offered(case, prior, cache, constructor, calibration):
    if prior:
        seen = {k for ids, _, _ in prior["choices"] for k in ids}
        frame = frame_for(
            case | {"history": [m for m in case["history"] if m["id"] in seen]}, cache
        )
        if not frame.history:
            return None
        options = [frozenset(frame.ids[k] for k in xs) for xs, kind, _ in prior["choices"]]
        scores = np.stack(
            [constructor.evidence.predict(frame.unary(j))[:, 0] for j in range(len(frame.ph))]
        )
        return frame, scores, options, [kind for _, kind, _ in prior["choices"]]
    frame, score, _, _, opts, _, _, origin = per_case(
        case, cache, constructor, calibration, training=True
    )
    return frame, score, opts, origin


def packet(case, raw, constructor, legacy, phase):
    if raw is None:
        return None
    frame, score, options, origins = raw
    evidence = witnesses(case)
    reviewed = set().union(*evidence)
    harmful = set(case["distractors"])
    stock = options[0]
    prior = {frame.history[i].id for i in stock}
    features_old, broken = features(
        frame, constructor, score, frozenset(), stock, options, legacy.role, legacy.mode
    )
    _, values, _ = index_for(features_old, broken, legacy)
    row_ids = [{frame.history[i].id for i in group} for group in options]
    received = [max(len(s & w) / max(1, len(w)) if w else 1 for w in evidence) for s in row_ids]
    judged = [
        fraction == 1 and not (new - prior) & harmful
        for new, fraction in zip(row_ids, received, strict=True)
    ]
    raw_yes = [i for i, ok in enumerate(judged) if ok and origins[i] == "constructor"]
    raw_no = [i for i, ok in enumerate(judged) if not ok and origins[i] == "constructor"]
    if phase == "validation":
        # Oracle-only rows do not contribute to deployment guidance.
        valid = [i for i, o in enumerate(origins) if o == "constructor"]
        positives = [i for i in valid if judged[i]]
    else:
        valid = list(range(len(options)))
        positives = raw_yes or [i for i, ok in enumerate(judged) if ok]
    chosen_positive = sorted(positives, key=lambda i: -values[i])[:4]
    wrong = sorted((i for i in valid if not judged[i]), key=lambda i: -values[i])
    # Preserve the old model's actual most attractive negatives and matched
    # near misses. A helpful unknown original is never labelled individually.
    hard = sorted(raw_no, key=lambda i: -values[i])[:10]
    near = sorted(wrong, key=lambda i: (-received[i], -values[i]))[:8]
    booked = sorted(wrong, key=lambda i: -values[i])[:7]
    candidates = list(dict.fromkeys([0, *chosen_positive, *hard, *near, *booked]))
    ids = set().union(*(options[i] for i in candidates))
    small = sorted(ids)
    order = {old: new for new, old in enumerate(small)}
    records = []
    for i in candidates:
        actual = row_ids[i]
        reason = origins[i]
        if (actual - prior) & harmful:
            reason = "source_reviewed_distractor"
        elif not judged[i] and reason == "constructor":
            reason = "hard_actual_missing_requirement"
        records.append(
            {
                "indices": sorted(order[j] for j in options[i]),
                "complete": bool(judged[i]),
                "source_complete": received[i] == 1,
                "fraction": received[i],
                "kind": reason,
                "origin": origins[i],
                "original_ranker_score": float(values[i]),
                "lost_previously_delivered": len((prior & reviewed) - actual)
                if received[i] < 1
                else 0,
            }
        )
    return {
        "case_id": case["case_id"],
        "family": case["family"],
        "cohort": case["cohort"],
        "question": case["question"],
        "tags": case["tags"],
        "history": [vars(frame.history[i]) for i in small],
        "options": records,
        "actual_complete_available": bool(raw_yes),
        "actual_top_incomplete": bool(
            raw_no and (not raw_yes or max(values[raw_no]) > max(values[raw_yes]))
        ),
        "origins_verified": len(options),
    }


def main():
    corpus = read(OUT / "data-inventory.json")
    for split in ("train", "validation"):
        if digest(OUT / f"corpus-{split}.json") != corpus["hashes"][split]:
            raise ValueError("Mined corpus differs")
    prior_ids = {r["case_id"]: r for r in rows(OLD / "training-choices.jsonl")}
    constructor = load_constructor()
    legacy = Model.load(OLD / "contribution-rank-active.npz")
    cal = read(Path("outputs/iteration9/selection.json"))["calibration"]["individual"]
    totals = Counter()
    with closing(sqlite3.connect(opaque_cache())) as db:
        cache = Cache(db, MiniLM())
        for phase in ("train", "validation"):
            prepared = read(OUT / f"corpus-{phase}.json")
            path = OUT / f"mined-{phase}.jsonl"
            with path.open("w", encoding="utf-8") as output:
                for pos, case in enumerate(prepared):
                    source = case["cohort"]
                    sample = key(case["case_id"])[0]
                    # Frozen workload allocation. New source families always
                    # enter development, while large prior strata are sampled.
                    if phase == "train" and (
                        (source == "tm1-spoken" and sample >= 99)
                        or (source == "synthetic" and sample >= 75)
                    ):
                        continue
                    if phase == "validation" and source == "synthetic" and sample >= 115:
                        continue
                    item = packet(
                        case,
                        offered(case, prior_ids.get(case["case_id"]), cache, constructor, cal),
                        constructor,
                        legacy,
                        phase,
                    )
                    if item is None or not item["history"]:
                        continue
                    output.write(json.dumps(item, ensure_ascii=False, separators=(",", ":")) + "\n")
                    totals[f"{phase}/{source}/cases"] += 1
                    totals[f"{phase}/{source}/actual_complete_available"] += item[
                        "actual_complete_available"
                    ]
                    totals[f"{phase}/{source}/actual_top_incomplete"] += item[
                        "actual_top_incomplete"
                    ]
                    for choice in item["options"]:
                        totals[f"{phase}/choice/{choice['kind']}"] += 1
                    if pos % 40 == 0:
                        print(phase, pos, "/", len(prepared), flush=True)
    write(
        OUT / "mining.json",
        {
            "counts": dict(totals),
            "inputs": corpus["hashes"],
            "mined": {s: digest(OUT / f"mined-{s}.jsonl") for s in ("train", "validation")},
            "frozen_prior_ranker_sha256": digest(OLD / "contribution-rank-active.npz"),
        },
    )


if __name__ == "__main__":
    main()
