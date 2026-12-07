"""Train conservative set-transition heads from real offers and matched contrasts."""

import argparse
import sqlite3
from collections import Counter
from contextlib import closing
from hashlib import sha256
from pathlib import Path

import numpy as np

from llm_memory_lab.semantic import MiniLM
from research.context_selection.data import digest, read, write
from research.context_selection.train import Cache, learn
from research.context_selection_phase2.evaluate import coarse_frame, compression_for
from research.context_selection_phase2.train import frame_for

from .audit import OUT, cache_path, load_constructor
from .data import witnesses
from .selector import Model, features, index_for, inventory, sources


def signature(ids):
    return sha256("\0".join(sorted(ids)).encode()).hexdigest()


def per_case(case, cache, constructor, calibration, *, training):
    frame = frame_for(case, cache)
    possible = case.get("incumbent")
    if isinstance(possible, list) and set(possible) <= frame.ids.keys():
        old = possible
    else:
        old = compression_for(case, frame, calibration)
    if len(frame.history) > 140:
        frame = coarse_frame(case, frame, constructor, old, cache)
    offers, scores, fixed, incumbent, _ = inventory(frame, constructor, old)
    return describe(case, frame, old, offers, scores, fixed, incumbent, training)


def describe(case, frame, old, offers, scores, fixed, incumbent, training):
    legal = witnesses(case)
    known = set().union(*legal)
    harmful = set(case["distractors"])
    support = set(case.get("known_support", ()))
    support |= {k for links in case.get("dependencies", {}).values() for k in links}
    baseline_complete = any(group <= set(old) for group in legal)
    baseline_marks = set(old) & known
    previously_backed = set(old) & support
    variants = list(offers)
    origin = ["constructor"] * len(variants)
    if training:
        # Construct clean, minimal differences around the actual original stock
        # context. These oracle probes are training rows only.
        seen = set(offers)
        gold = [
            frame.closure([frame.ids[k] for k in group])
            for group in legal
            if group <= frame.ids.keys()
        ]
        shadows = [frame.ids[k] for k in sorted(harmful) if k in frame.ids]
        for exact in gold[:8]:
            edit = set(exact)
            for j in sorted(incumbent):
                candidate = edit | frame.closure([j])
                if frame.price(candidate) <= 6000:
                    edit = candidate
            for positive in (exact, frozenset(edit)):
                pairs = [(positive, "reviewed_alternative")]
                for j in sorted(exact):
                    removed = {j}
                    pairs.append(
                        (
                            positive - removed,
                            "missing_grounding"
                            if frame.history[j].id in support
                            else "missing_requirement",
                        )
                    )
                    if shadows:
                        pairs.append(
                            (
                                (positive - removed) | {shadows[j % len(shadows)]},
                                "known_confusable_substitute",
                            )
                        )
                for p, reason in pairs:
                    if p not in seen and frame.price(p) <= 6000:
                        variants.append(p)
                        origin.append(reason)
                        seen.add(p)
    labels = []
    for group in variants:
        ids = {frame.history[k].id for k in group}
        complete = any(g <= ids for g in legal)
        loses_known = bool((baseline_marks | previously_backed) - ids)
        if baseline_complete and complete:
            # Complete reviewed alternatives are permitted. A separate reviewed
            # support loss can still count when the alternative omits its role.
            loses_known = False
        introduced = bool((harmful & ids) - set(old))
        labels.append(
            [
                complete and not introduced,
                complete and not baseline_complete and not introduced,
                loses_known or introduced,
            ]
        )
    source_labels = {}
    for k in sorted((known | harmful | set(case.get("background", ()))) & frame.ids.keys()):
        source_labels[frame.ids[k]] = (
            [0, 0, 1]
            if k in harmful
            else [0, 1, 0]
            if k in support
            else [1, 0, 0]
            if k in known
            else [-1, -1, 0]
        )
    return (
        frame,
        scores,
        fixed,
        incumbent,
        variants,
        np.asarray(labels, dtype="f"),
        source_labels,
        origin,
    )


def output_for_item(case, x, breaks, constructor_rows, labels):
    return {
        "case_id": case["case_id"],
        "family": case["family"],
        "cohort": case["cohort"],
        "tags": case["tags"],
        "rows": x[:constructor_rows],
        "breaks": breaks[:constructor_rows],
        "labels": labels[:constructor_rows],
    }


def prepare():
    constructor = load_constructor()
    calibration = read(Path("outputs/iteration9/selection.json"))["calibration"]["individual"]
    train = read(OUT / "corpus-train.json")
    val = read(OUT / "corpus-validation.json")
    corpus_pins = read(OUT / "corpus-inventory.json")["corpus_hashes"]
    for split in ("train", "validation"):
        if digest(OUT / f"corpus-{split}.json") != corpus_pins[split]:
            raise ValueError("Corpus changed after source verification")
    # Stage 1 fits per-source roles separately from the collective comparison.
    # Unknown pieces never become per-source negative examples.
    with closing(sqlite3.connect(cache_path())) as db:
        cache = Cache(db, MiniLM())
        role_x, role_y = [], []
        for case in train:
            needed = set().union(*witnesses(case)) | set(case["distractors"])
            needed |= set(case.get("background", ()))
            source_sample = [m for m in case["history"] if m["id"] in needed]
            if not source_sample:
                continue
            small = frame_for(case | {"history": source_sample}, cache)
            score = np.stack(
                [constructor.evidence.predict(small.unary(j))[:, 0] for j in range(len(small.ph))]
            )
            _, _, _, _, _, _, known, _ = describe(
                case, small, (), {frozenset(): "empty"}, score, frozenset(), frozenset(), False
            )
            sx = sources(small, score)
            role_x.extend(sx[j] for j in known)
            role_y.extend(known.values())
        role = learn(role_x, np.asarray(role_y), epochs=130)
        global_stats = Counter()
        prepared = {"train": [], "validation": []}
        # All model variants use identical offers and signed targets.
        for split, cases in [("train", train), ("validation", val)]:
            for i, case in enumerate(cases, 1):
                frame, scores, fixed, incumbent, inv, labels, _, origin = per_case(
                    case, cache, constructor, calibration, training=split == "train"
                )
                structured, breaks = features(
                    frame, constructor, scores, fixed, incumbent, inv, role, "structured"
                )
                pooled, _ = features(
                    frame, constructor, scores, fixed, incumbent, inv, role, "pooled"
                )
                n = origin.count("constructor")
                prepared[split].append((case, pooled, structured, breaks, labels, n))
                for why in set(origin):
                    match = np.asarray([a == why for a in origin])
                    global_stats[f"{split}/{case['cohort']}/{why}/offers"] += int(match.sum())
                    global_stats[f"{split}/{case['cohort']}/{why}/complete_appropriate"] += int(
                        labels[match, 0].sum()
                    )
                global_stats[f"{split}/{case['cohort']}/cases_with_complete_constructor_offer"] += (
                    int(labels[:n, 0].any())
                )
                if split == "train":
                    turns = [m.id for m in frame.history]
                    record = {
                        "case_id": case["case_id"],
                        "family": case["family"],
                        "cohort": case["cohort"],
                        "incumbent": sorted(turns[k] for k in incumbent),
                        "choices": [
                            [sorted(turns[k] for k in choice), reason, list(map(int, target))]
                            for choice, reason, target in zip(inv, origin, labels, strict=True)
                        ],
                    }
                    yield {"record": record}
                if i % 40 == 0:
                    print(split, i, "/", len(cases), flush=True)
        yield {"prepared": prepared, "role": role, "stats": global_stats, "role_turns": len(role_y)}


def fit(prepared, role, mode, pairwise):
    train = prepared["train"]
    xs, ys, weights, pairs = [], [], [], []
    for case, pooled, structured, _, labels, n in train:
        x = pooled if mode == "pooled" else structured
        safe = (labels[:, 0] > 0) & (labels[:, 2] == 0)
        unsafe = np.flatnonzero(~safe)
        good = np.flatnonzero(safe)
        # Equalize contribution by conversation size. Keep the hardest
        # inherited recommendations and their nearest labeled alternatives.
        picks = np.unique(np.r_[0, good, unsafe[:120], unsafe[-64:]])
        xs.extend(x[picks])
        ys.extend(labels[picks])
        source_weight = {"tm1-spoken": 0.7, "synthetic": 0.55, "authored": 0.85}.get(
            case["cohort"], 1.5
        )
        weights.extend(np.repeat(source_weight / np.sqrt(len(picks)), len(picks)))
        if pairwise and len(good):
            for pos in good[:8]:
                if not safe[0]:
                    pairs.append(x[pos] - x[0])
                lengths = np.sum(np.abs(x[unsafe] - x[pos]), axis=1)
                for neg in unsafe[np.argsort(lengths)[:4]]:
                    pairs.append(x[pos] - x[neg])
    return Model(
        role,
        learn(xs, np.asarray(ys), weight=weights, pair_delta=pairs, epochs=170),
        0.0,
        1.0,
        mode,
    )


def calibrate(model, prepared):
    runs = []
    validation = prepared["validation"]
    for margin in (0.0, 0.25, 0.5, 1.0, 2.0, 4.0):
        for risk in (0.05, 0.15, 0.3, 0.5, 0.75, 1.0):
            model.threshold, model.harm_limit = margin, risk
            outcomes = Counter()
            for case, pooled, structured, broken, labels, n in validation:
                x = pooled[:n] if model.mode == "pooled" else structured[:n]
                selected, _, _ = index_for(x, broken[:n], model)
                actual = labels[selected]
                outcomes["stock_complete"] += int(labels[0, 0])
                outcomes["selected_complete"] += int(actual[0])
                outcomes["gains"] += int(actual[0] and not labels[0, 0])
                outcomes["losses"] += int(labels[0, 0] and not actual[0])
                outcomes["harmful_moves"] += int(actual[2])
                outcomes["changed"] += int(selected != 0)
                if case["cohort"].startswith("ExplainMeetSum"):
                    outcomes["fresh_corpus_gains"] += int(actual[0] and not labels[0, 0])
            runs.append(dict(outcomes) | {"margin": margin, "harm_limit": risk})
    return runs


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--skip-pooled", action="store_true")
    args = parser.parse_args()
    import json

    selection = []
    path = OUT / "training-choices.jsonl"
    with path.open("w", encoding="utf-8") as rows:
        for update in prepare():
            if "record" in update:
                rows.write(
                    json.dumps(update["record"], ensure_ascii=False, separators=(",", ":")) + "\n"
                )
                continue
            selection = update
    models = []
    names = [
        ("pooled-pointwise", "pooled", False),
        ("structured-pointwise", "structured", False),
        ("structured-pairwise", "structured", True),
    ]
    for name, kind, pairwise in names[1:] if args.skip_pooled else names:
        model = fit(selection["prepared"], selection["role"], kind, pairwise)
        curves = calibrate(model, selection["prepared"])
        row = min(
            curves,
            key=lambda c: (
                c["losses"],
                c["harmful_moves"],
                -c["fresh_corpus_gains"],
                -c["gains"],
                c["changed"],
            ),
        )
        active = min(
            curves,
            key=lambda c: (-c["fresh_corpus_gains"], -c["gains"], c["losses"], c["harmful_moves"]),
        )
        model.threshold, model.harm_limit = row["margin"], row["harm_limit"]
        model.save(OUT / (name + ".npz"))
        model.threshold, model.harm_limit = active["margin"], active["harm_limit"]
        model.save(OUT / (name + "-active.npz"))
        models.append({"name": name, "conservative": row, "active": active, "grid": curves})
        print(name, row, "active comparator", active, flush=True)
    write(
        OUT / "training.json",
        {
            "models": models,
            "counts": dict(selection["stats"]),
            "source_role_training_turns": selection["role_turns"],
            "training_choices_sha256": digest(path),
            "targets": [
                "complete without new known distractor",
                "complete recovery",
                "reviewed loss or distraction",
            ],
            "weights": {p.name: digest(p) for p in OUT.glob("*.npz")},
        },
    )


if __name__ == "__main__":
    main()
