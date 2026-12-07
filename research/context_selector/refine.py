"""Fit a progress-sensitive selector and compare joint pool construction."""

import sqlite3
from collections import Counter
from contextlib import closing
from hashlib import sha256
from pathlib import Path

import numpy as np

from llm_memory_lab.semantic import MiniLM
from research.context_selection.data import digest, read, rows, write
from research.context_selection.train import Cache, learn
from research.context_selection_phase2.train import frame_for

from .audit import OUT, cache_path, load_constructor
from .data import witnesses
from .selector import Model, features, recombine
from .train import calibrate, per_case


def supervision(case, frame, incumbent, options):
    old = {frame.history[i].id for i in incumbent}
    alternatives = witnesses(case)
    prohibited = set(case["distractors"])
    important = set().union(*alternatives)

    def coverage(selected):
        return max(len(selected & w) / max(1, len(w)) if w else 1 for w in alternatives)

    baseline_coverage = coverage(old)
    result = []
    for option in options:
        now = {frame.history[i].id for i in option}
        completeness = coverage(now)
        distractor = bool((now - old) & prohibited)
        lost = bool((old & important) - now) and not (completeness == baseline_coverage == 1.0)
        result.append(
            [
                completeness == 1 and not distractor,
                max(0, completeness - baseline_coverage) if not distractor else 0,
                lost or distractor,
            ]
        )
    return np.asarray(result, dtype="f")


def main():
    calibration = read(Path("outputs/iteration9/selection.json"))["calibration"]["individual"]
    constructor = load_constructor()
    original = read(OUT / "training.json")
    role = Model.load(OUT / "structured-pairwise.npz").role
    sources = {r["case_id"]: r for r in read(OUT / "corpus-train.json")}
    val = read(OUT / "corpus-validation.json")
    seen = []
    xs, ys, weights, pairs = [], [], [], []
    changes = Counter()
    with closing(sqlite3.connect(cache_path())) as db:
        cache = Cache(db, MiniLM())
        for receipt in rows(OUT / "training-choices.jsonl"):
            cid = receipt["case_id"]
            case = sources[cid]
            cohort = case["cohort"]
            # Subsample the large, exposed task and authored case classes
            # by opaque key. Keep every available genuine meeting example.
            bucket = sha256(cid.encode()).digest()[0]
            if (cohort == "tm1-spoken" and bucket >= 75) or (
                cohort == "synthetic" and bucket >= 80
            ):
                continue
            originals = {key for context, _, _ in receipt["choices"] for key in context}
            history = [m for m in case["history"] if m["id"] in originals]
            if not history:
                continue
            frame = frame_for(case | {"history": history}, cache)
            incumbent = frozenset(frame.ids[k] for k in receipt["incumbent"])
            options = {incumbent: "stock"}
            for selected, reason, _ in receipt["choices"]:
                options.setdefault(frozenset(frame.ids[k] for k in selected), reason)
            score = np.stack(
                [constructor.evidence.predict(frame.unary(i))[:, 0] for i in range(len(frame.ph))]
            )
            initial_count = len(options)
            recombine(frame, score, incumbent, role, options)
            resulting = list(options)
            goal = supervision(case, frame, incumbent, resulting)
            x, _ = features(
                frame, constructor, score, frozenset(), incumbent, resulting, role, "contribution"
            )
            margin = goal[:, 0] + 0.75 * goal[:, 1] - 0.7 * goal[:, 2]
            promising = np.flatnonzero((goal[:, 0] > 0) | ((goal[:, 1] > 0) & (goal[:, 2] == 0)))
            picks = np.unique(
                np.r_[
                    0,
                    promising[:96],
                    np.arange(min(initial_count, 72)),
                    np.arange(initial_count, len(x)),
                    np.arange(max(0, len(x) - 38), len(x)),
                ]
            )
            xs.extend(x[picks])
            ys.extend(goal[picks])
            weight = 1.8 if cohort.startswith("ExplainMeetSum") else 1.0
            weights.extend(np.repeat(weight / np.sqrt(len(picks)), len(picks)))
            for i in promising[:12]:
                if margin[i] > margin[0]:
                    pairs.append(x[i] - x[0])
                worse = np.flatnonzero(margin < margin[i] - 0.1)
                if len(worse):
                    match = np.sum(np.abs(x[worse] - x[i]), axis=1)
                    for n in worse[np.argsort(match)[:5]]:
                        pairs.append(x[i] - x[n])
            seen.append(cid)
            changes["train/added_recombinations"] += len(options) - initial_count
        print("Refinement training cases", len(seen), "contrasts", len(pairs), flush=True)
        validation = []
        for idx, case in enumerate(val, 1):
            frame, score, fixed, incumbent, inv, prior, _, _ = per_case(
                case, cache, constructor, calibration, training=False
            )
            original_inventory = len(inv)
            options = dict.fromkeys(inv, "phase2")
            recombine(frame, score, incumbent, role, options)
            resulting = list(options)
            x, breaks = features(
                frame, constructor, score, frozenset(), incumbent, resulting, role, "contribution"
            )
            actual = supervision(case, frame, incumbent, resulting)
            gains = (actual[:, 0] > 0) & (actual[0, 0] == 0)
            actual[:, 1] = gains
            prefix = f"validation/{case['cohort']}"
            changes[prefix + "/cases"] += 1
            changes[prefix + "/old_pool_complete"] += int(prior[:, 0].any())
            changes[prefix + "/recombined_pool_complete"] += int(actual[:, 0].any())
            changes[prefix + "/added_recombinations"] += len(options) - original_inventory
            validation.append((case, x, x, breaks, actual, len(x)))
            if idx % 40 == 0:
                print("Refinement validation", idx, "/", len(val), flush=True)
    model = Model(
        role,
        learn(xs, np.asarray(ys), weight=weights, pair_delta=pairs, epochs=175),
        0,
        1,
        "contribution",
    )
    curves = calibrate(model, {"validation": validation})
    conservative = min(
        curves,
        key=lambda r: (
            r["losses"],
            r["harmful_moves"],
            -r["fresh_corpus_gains"],
            -r["gains"],
            r["changed"],
        ),
    )
    active = min(
        curves,
        key=lambda r: (
            -r["fresh_corpus_gains"],
            -r["gains"],
            r["losses"],
            r["harmful_moves"],
            -r["changed"],
        ),
    )
    name = "contribution-rank"
    for row, suffix in [(conservative, ""), (active, "-active")]:
        model.threshold, model.harm_limit = row["margin"], row["harm_limit"]
        model.save(OUT / f"{name}{suffix}.npz")
    receipt = {
        "name": name,
        "conservative": conservative,
        "active": active,
        "grid": curves,
        "train_case_ids": seen,
        "matched_contrasts": len(pairs),
        "derived_counts": dict(changes),
        "source_training_receipt_sha256": digest(OUT / "training.json"),
        "holdout_used": False,
    }
    write(OUT / "refinement.json", receipt)
    write(
        OUT / "selector-models.json",
        {
            "first_stage": digest(OUT / "training.json"),
            "refinement": digest(OUT / "refinement.json"),
            "models": [*original["models"], receipt],
            "weights": {p.name: digest(p) for p in OUT.glob("*.npz")},
        },
    )
    print(name, conservative, "active", active, flush=True)


if __name__ == "__main__":
    main()
