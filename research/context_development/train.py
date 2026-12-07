"""Checkpoint a learner trained on paired additions and paired removals."""

import argparse
import sqlite3
from collections import Counter
from contextlib import closing
from pathlib import Path

import numpy as np

from research.context_interaction.model import Network, cards
from research.context_interaction.tokens import TokenMemory
from research.context_selection.data import digest, read, rows, write
from research.context_selection.train import Cache
from research.context_selection_phase2.train import frame_for
from research.context_selector.data import witnesses

from .data import OUT, key
from .selector import Edits, Model

MODEL = OUT / "edit-verifier.npz"
CONTRAST_MODEL = OUT / "contrast-verifier.npz"


def supervision(case, cache, token, mined, teacher=None):
    full = witnesses(case)
    judged = set().union(*full)
    negatives = set(case.get("distractors", ())) - judged
    source = {m["id"]: m for m in case["history"]}
    if not full:
        return None
    relevant = judged | negatives
    # Reuse actual previous constructor proposals with complete originals.
    # Long traces hydrate reviewed originals and their reply ancestors.
    if mined:
        original = mined["history"]
        proposal = [
            frozenset(original[i]["id"] for i in opt["indices"])
            for opt in mined["options"]
            if opt["origin"] == "constructor"
        ]
        old_stock = {original[i]["id"] for i in mined["options"][0]["indices"]}
    else:
        proposal, old_stock = [], set()
    if len(source) > 100:
        visible = set(relevant | old_stock)
        # Add high-confusion originals shared by actual constructor choices.
        frequency = Counter(k for item in proposal for k in item if k in source)
        visible.update(k for k, _ in frequency.most_common(32))
        for j in list(visible):
            k = source[j]["reply_to"]
            touched = {j}
            while k in source and k not in touched:
                touched.add(k)
                k = source[k]["reply_to"]
            visible.update(touched)
        case = case | {"history": [m for m in case["history"] if m["id"] in visible]}
    frame = frame_for(case, cache)
    memo = cards(token, frame.question, frame.history, ("token",))["token"]
    edit = Edits(frame, memo)
    labels = [frozenset(frame.ids[k] for k in sequence) for sequence in full]
    good = {frame.ids[k] for k in judged}
    bad = {frame.ids[k] for k in negatives}
    if not (good or bad):
        return None
    stock = frozenset(frame.ids[k] for k in old_stock)
    portions = {frozenset(), stock, stock - good}
    for w in labels:
        portions.update([w, stock | w])
        for original in w:
            partial = w - {original}
            portions.add(partial)
            portions.add(stock | partial)
            # Keep the same distractor across a missing-versus-present contrast.
            for rival in sorted(bad)[:2]:
                portions.add(partial | {rival})
                portions.add(w | {rival})
    if proposal:
        paired = [frozenset(frame.ids[k] for k in p if k in frame.ids) for p in proposal]
        for p in sorted(set(paired), key=lambda x: key(repr(sorted(x))))[:8]:
            portions.add(p)

    def coverage(items):
        return max(1.0 if not w else len(w & items) / len(w) for w in labels)

    values, outputs, contrasts, train_weight = [], [], [], []
    add_when_missing = {}
    add_when_present = {}
    taught = teacher or {}
    center = float(np.median(list(taught.values()))) if taught else 0
    relevant_ix = np.asarray(sorted(good | bad))
    for present in sorted(portions, key=lambda s: (len(s), sorted(s))):
        view = edit.view(present, relevant_ix)
        level = coverage(present)
        positives, negatives = [], []
        for local, i in enumerate(relevant_ix):
            if i in present:
                until = {j for j in present if i not in edit.units[j]}
                target = [-1, int(coverage(until) < level), -1]
            else:
                gained = coverage(present | edit.units[i]) > level
                target = [int(gained), -1, int(i in bad)]
                (positives if gained else negatives).append(len(outputs))
                if i in good:
                    # Keep the original and question fixed, changing only
                    # whether the current context still needs that evidence.
                    (add_when_missing if gained else add_when_present).setdefault(i, []).append(
                        len(outputs)
                    )
            if teacher is not None:
                identity = frame.history[i].id
                score = taught.get(identity)
                # The fourth output trains a source-evidence representation
                # alongside the contextual gain, loss and competitor heads.
                relative = (
                    -1.0
                    if score is None
                    else float(1 / (1 + np.exp(-np.clip((score - center) / 3, -20, 20))))
                )
                target.append(relative)
            outputs.append(target)
            values.append(view[local])
            train_weight.append(1 / max(1, len(portions)) / np.sqrt(len(relevant_ix)))
        contrasts.extend((i, j) for i in positives for j in negatives)
    if teacher is not None:
        for source_id in sorted(add_when_missing.keys() & add_when_present.keys()):
            before, after = add_when_missing[source_id], add_when_present[source_id]
            contrasts.extend((i, j) for i in before for j in after)
    return (
        np.stack(values),
        np.asarray(outputs),
        np.asarray(train_weight, dtype="f"),
        np.asarray(contrasts, dtype=np.int32).reshape(-1, 2),
    )


def roster():
    inputs = read(OUT / "training-inventory.json")
    files = {s: OUT / f"{s}.json" for s in ("fit", "development")}
    if any(digest(p) != inputs[s]["sha256"] for s, p in files.items()):
        raise ValueError("Training population changed")
    return {s: read(p) for s, p in files.items()}


def prefix(contrast):
    return OUT / ("contrast-parts" if contrast else "supervision-parts")


def materialize(contrast):
    populations = roster()
    path = Path("outputs/context-selection-representation")
    inventory = {
        s: {r["case_id"]: r for r in rows(path / f"mined-{archive}.jsonl")}
        for s, archive in (("fit", "train"), ("development", "validation"))
    }
    pack_dir = prefix(contrast)
    pack_dir.mkdir(parents=True, exist_ok=True)
    counts = {}
    with (
        closing(sqlite3.connect(OUT / "train-tokens.sqlite3")) as db,
        closing(sqlite3.connect(OUT / "train-pooled.sqlite3")) as pool,
    ):
        token = TokenMemory(db)
        std = Cache(pool, token)
        for s, cases in populations.items():
            if contrast:
                teach = read(OUT / f"teacher-{s}.json")
                if teach["input"] != digest(OUT / f"{s}.json"):
                    raise ValueError("Teacher supervision roster differs")
                source_scores = {x["case"]: x["scores"] for x in teach["sources"]}
            else:
                source_scores = {}
            n = 0
            for i, c in enumerate(cases):
                artifact = pack_dir / f"{s}-{i:04}.npz"
                if not artifact.exists():
                    teacher = source_scores.get(c["case_id"], {}) if contrast else None
                    result = supervision(c, std, token, inventory[s].get(c["case_id"]), teacher)
                    if result is not None:
                        temporary = artifact.with_suffix(".next.npz")
                        np.savez_compressed(
                            temporary,
                            x=result[0],
                            y=result[1],
                            weights=result[2],
                            contrasts=result[3],
                            case_id=c["case_id"],
                        )
                        db.commit()
                        temporary.replace(artifact)
                if artifact.exists():
                    n += 1
                if (i + 1) % 70 == 0:
                    print(s, "materialized", i + 1, "of", len(cases), flush=True)
            counts[s] = n
    return counts


def load_rows(split, contrast):
    directory = prefix(contrast)
    data, targets, weights, comparisons = [], [], [], []
    size = 0
    for p in sorted(directory.glob(f"{split}-[0-9][0-9][0-9][0-9].npz")):
        with np.load(p, allow_pickle=False) as row:
            data.append(row["x"])
            targets.append(row["y"])
            weights.append(row["weights"])
            comparisons.append(row["contrasts"] + size)
            size += len(data[-1])
    return tuple(np.concatenate(a) for a in (data, targets, weights, comparisons))


def evaluate(network, path, contrast):
    x, y, _, pairs = load_rows(path, contrast)
    scores = network.forward(x)[0]
    out = {}
    for i, name in enumerate(("gains", "retention", "competing")):
        valid = y[:, i] >= 0
        false_positive = (y[:, i] == 0) & (scores[:, i] >= 0)
        false_negative = (y[:, i] == 1) & (scores[:, i] < 0)
        out[name] = {
            "rows": int(valid.sum()),
            "positive": int((y[:, i] == 1).sum()),
            "false_positives": int(false_positive.sum()),
            "false_negatives": int(false_negative.sum()),
        }
    out["paired_gains"] = {
        "correct": int((scores[pairs[:, 0], 0] > scores[pairs[:, 1], 0]).sum()),
        "comparisons": len(pairs),
    }
    return out


def main(prepare, contrast):
    counts = materialize(contrast) if prepare else None
    x, y, w, pairs = load_rows("fit", contrast)
    network = Network.create(x, y.shape[1], 732)
    variant = "contrast" if contrast else "fit"
    checkpoint = OUT / f"{variant}-progress.npz"
    completed = 0
    pin = digest(OUT / "training-inventory.json")
    if checkpoint.exists():
        with np.load(checkpoint, allow_pickle=False) as data:
            if str(data["source"]) != pin:
                raise ValueError("Training checkpoint has different source data")
            completed = int(data["epochs"])
        network = Model.load(checkpoint).network
    for rounds in range(completed, 160, 20):
        network.fit(x, y, 20, w, pairs)
        tmp = OUT / f"{variant}-progress-next.npz"
        np.savez_compressed(tmp, **vars(network), epochs=rounds + 20, source=pin)
        tmp.replace(checkpoint)
        print("epochs", rounds + 20, flush=True)
    model_path = CONTRAST_MODEL if contrast else MODEL
    Model(network).save(model_path)
    out = {
        "weights": digest(model_path),
        "parameters": int(
            network.first.size + network.bias.size + network.last.size + network.final.size
        ),
        "supervised_rows": len(x),
        "paired_comparisons": len(pairs),
        "registered_cases": counts,
        "steps": 160,
        "development": evaluate(network, "development", contrast),
        "inventory": pin,
        "answering_calls": 0,
    }
    write(OUT / ("contrast-receipt.json" if contrast else "training-receipt.json"), out)
    print(out, flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--reuse-prepared", action="store_true")
    parser.add_argument("--contrast", action="store_true")
    args = parser.parse_args()
    main(not args.reuse_prepared, args.contrast)
