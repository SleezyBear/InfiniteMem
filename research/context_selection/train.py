"""Fit lightweight supervised CPU heads. No tests are loaded during fitting."""

import argparse
import sqlite3
from collections import Counter, defaultdict
from contextlib import closing

import numpy as np

from llm_memory_lab.semantic import MiniLM
from llm_memory_lab.store import Message

from .data import OUT, archive, authored, digest, read, write
from .engine import (
    DIM,
    RELATIONS,
    Frame,
    Head,
    Model,
    set_row,
    sigmoid,
    tokens,
    unit,
    vocabulary_key,
)
from .supervision import targeted_relationships


class Cache:
    def __init__(self, db, encoder):
        self.db = db
        self.encoder = encoder
        db.execute("CREATE TABLE IF NOT EXISTS metadata(signature TEXT PRIMARY KEY)")
        saved = db.execute("SELECT signature FROM metadata").fetchone()
        if saved and saved[0] != encoder.signature:
            raise ValueError("Training cache encoder differs")
        db.execute("INSERT OR IGNORE INTO metadata VALUES (?)", (encoder.signature,))
        db.execute("CREATE TABLE IF NOT EXISTS embeddings(key BLOB PRIMARY KEY, vector BLOB)")

    def fill(self, texts, *, announce=False):
        needed = [
            t
            for t in texts
            if not self.db.execute(
                "SELECT 1 FROM embeddings WHERE key=?",
                (vocabulary_key(t),),
            ).fetchone()
        ]
        needed.sort(key=len)
        for start in range(0, len(needed), 64):
            batch = needed[start : start + 64]
            encoded = self.encoder.encode(batch)
            self.db.executemany(
                "INSERT OR IGNORE INTO embeddings VALUES (?, ?)",
                [
                    (vocabulary_key(t), unit([v.vector for v in spans]).astype("<f4").tobytes())
                    for t, spans in zip(batch, encoded, strict=True)
                ],
            )
            if start % 2048 == 0:
                self.db.commit()
                if announce:
                    print(f"Cached {start + len(batch)}/{len(needed)} remaining texts", flush=True)
        self.db.commit()

    def vector(self, text):
        row = self.db.execute(
            "SELECT vector FROM embeddings WHERE key=?", (vocabulary_key(text),)
        ).fetchone()
        if row is None:
            self.fill([text])
            return self.vector(text)
        return np.frombuffer(row[0], dtype="<f4")


def frame_for(item, cache):
    question = Message(**item["question"])
    history = [Message(**m) for m in item["history"]]
    cache.fill(dict.fromkeys([question.text, *(m.text for m in history)]))
    vectors = np.asarray([cache.vector(m.text) for m in history], dtype="f").reshape(-1, DIM)
    query = tokens(question.text)
    # Match the bounded lexical-overlap feature used for archive replays.
    lexical = np.asarray(
        [len(query & tokens(m.text)) / max(1, len(query)) for m in history], dtype="f"
    )
    return Frame(question, history, vectors, cache.vector(question.text), lexical)


def learn(x, y, weight=None, epochs=32, penalty=0.006, pair_delta=()):
    """Regularized supervised heads with masked unknowns and optional set comparisons."""
    x, y = np.asarray(x, "f"), np.asarray(y, "f")
    mean, scale = x.mean(axis=0), np.maximum(0.025, x.std(axis=0))
    x = np.clip((x - mean) / scale, -30, 30)
    # Inference sees the same ordinary normalized features. The floor limits extrapolation.
    mask = (y >= 0).astype("f")
    y = np.maximum(y, 0)
    weight = np.ones(len(x), "f") if weight is None else np.asarray(weight, "f")
    pos = np.sum(mask * weight[:, None] * y, axis=0)
    neg = np.sum(mask * weight[:, None] * (1 - y), axis=0)
    balancing = (pos + neg) / np.maximum(1, 2 * pos)
    weights = weight[:, None] * mask * np.where(y > 0, np.sqrt(balancing), 1)
    coeff = np.zeros((x.shape[1], y.shape[1]), dtype="f")
    bias = np.zeros(y.shape[1], dtype="f")
    denom = np.maximum(weights.sum(axis=0), 1)
    contrast = np.asarray(pair_delta, "f").reshape(-1, x.shape[1]) / scale
    for epoch in range(epochs):
        error = (sigmoid(x @ coeff + bias) - y) * weights / denom
        gradient = x.T @ error + penalty * coeff
        if len(contrast):
            gradient[:, :1] += (
                0.35 * contrast.T @ (sigmoid(contrast @ coeff[:, :1]) - 1) / len(contrast)
            )
        rate = 0.18 / (1 + epoch / 24)
        coeff -= rate * gradient
        bias -= rate * error.sum(axis=0)
    return Head(mean, scale, coeff, bias)


def evidence_examples(item, frame):
    feats, labels = [], []
    rows = frame.evidence_rows()
    mapping = {
        "essential": [1, 0, 0],
        "essential_support": [0, 1, 0],
        "useful_background": [-1, -1, 0],
        "irrelevant": [0, 0, 0],
        "misleading": [0, 0, 1],
        "redundant": [-1, -1, -1],
    }
    for key, note in item["source_labels"].items():
        if note["label"] in mapping:
            feats.append(rows[frame.ids[key]])
            labels.append(mapping[note["label"]])
    return feats, labels


def typed_edges(item, frame, state_pairs):
    known = defaultdict(lambda: [-1] * len(RELATIONS))
    for a, b in item.get("reviewed_dependencies", []):
        # Archived necessity is known. It provides no update/reason/type negative.
        known[(a, b)][0] = 1
    for source, m in zip(item["history"], frame.history, strict=True):
        if source.get("reply_to") in frame.ids:
            known[(m.id, source["reply_to"])][0] = 1
    for a, b, relation in item.get("edges", ()):
        if relation == "distinct":
            known[(a, b)] = [0] * len(RELATIONS)
        else:
            known[(a, b)][RELATIONS.index(relation)] = 1
    states = state_pairs.get((item.get("family"), item.get("variant")))
    if states and set(states) <= frame.ids.keys():
        known[tuple(states)][RELATIONS.index("update")] = 1
    negatives = [
        i
        for i, v in item["source_labels"].items()
        if v["label"] in ("irrelevant", "misleading") and v.get("provenance") == "authored_fixture"
    ]
    if item["corpus"] in ("synthetic", "authored"):
        for a, b in tuple(known):
            for c in negatives:
                if c != a and c != b:
                    known.setdefault((a, c), [0] * len(RELATIONS))
                    break
    pairs, targets = [], []
    for (a, b), y in known.items():
        if a in frame.ids and b in frame.ids and a != b:
            # Order the two originals exactly as the runtime pair scorer does.
            pairs.append(tuple(sorted((frame.ids[a], frame.ids[b]))))
            targets.append(y)
    return frame.pair_rows(pairs), targets


def supervised_originals(item, states):
    ids = set(item["source_labels"])
    ids.update(k for group in item["sets"] for k in group)
    ids.update(k for pair in item.get("reviewed_dependencies", ()) for k in pair)
    ids.update(k for a, b, _ in item.get("edges", ()) for k in (a, b))
    ids.update(states.get((item.get("family"), item.get("variant")), ()))
    for decision in item["decisions"]:
        if decision["verdict"] in ("beneficial", "harmful"):
            ids.update(decision["before_ids"] + decision["after_ids"])
    all_rows = {m["id"]: m for m in item["history"]}
    ids &= all_rows.keys()
    pending = list(ids)
    while pending:
        parent = all_rows[pending.pop()].get("reply_to")
        if parent in all_rows and parent not in ids:
            ids.add(parent)
            pending.append(parent)
    return item | {"history": [m for m in item["history"] if m["id"] in ids]}


def set_examples(item, frame, evidence, relation, coverage=False):
    cache = {}
    scores = evidence.predict(frame.evidence_rows())
    examples, labels, choices = [], [], []
    sufficient = [set(frame.ids[i] for i in group) for group in item["sets"]]
    # Use the known work if it fits. Never teach that annotated portions of
    # an unreviewed natural conversation are a complete context.
    for good in sufficient:
        if not frame.fits(good):
            continue
        positive = set_row(frame, good, scores, relation, cache)
        examples.append(positive)
        labels.append([1])
        for i in sorted(good):
            reduced = good - {i}
            if not any(other <= reduced for other in sufficient):
                examples.append(set_row(frame, reduced, scores, relation, cache))
                labels.append([0])
        for i, note in item["source_labels"].items():
            with_distractor = good | {frame.ids[i]}
            if note["label"] == "misleading" and frame.fits(with_distractor):
                choices.append(
                    positive
                    - set_row(
                        frame,
                        with_distractor,
                        scores,
                        relation,
                        cache,
                    )
                )
    for decision in item["decisions"]:
        if decision["verdict"] not in ("beneficial", "harmful"):
            continue
        a = {frame.ids[i] for i in decision["before_ids"]}
        b = {frame.ids[i] for i in decision["after_ids"]}
        if frame.fits(a) and frame.fits(b):
            delta = set_row(frame, b, scores, relation, cache) - set_row(
                frame, a, scores, relation, cache
            )
            choices.append(delta if decision["verdict"] == "beneficial" else -delta)
    if coverage and sufficient:
        # Derive matched witness-presence supervision in full working contexts.
        # This certifies only the reviewed witness, not all surrounding text.
        examined = set()
        for decision in item["decisions"]:
            if not set(decision["before_ids"]) <= frame.ids.keys():
                continue
            stock = frozenset(frame.ids[i] for i in decision["before_ids"])
            if stock in examined or not frame.fits(stock):
                continue
            covered = [group for group in sufficient if group <= stock]
            if not covered:
                continue
            examined.add(stock)
            positive = set_row(frame, stock, scores, relation, cache)
            examples.append(positive)
            labels.append([1])
            for missing in sorted(set.union(*covered)):
                partial = stock - {missing}
                if not any(group <= partial for group in sufficient):
                    negative = set_row(frame, partial, scores, relation, cache)
                    examples.append(negative)
                    labels.append([0])
                    choices.append(positive - negative)
    return examples, labels, choices


def fit(args):
    items, pins = archive()
    items.extend(i for i in authored() if i["partition"] in ("training", "calibration"))
    if args.targeted:
        items.extend(targeted_relationships())
    # Reuse only exact reviewed change endpoints aligned to training families.
    reviews = read(OUT.parent / "iteration61/packing-results.json")["all"]
    states = {
        (r["family"], r["variant"]): r["reference_unit"][:2]
        for r in reviews
        if r["reference_unit"] and not r["negative_control"]
    }
    training = [supervised_originals(i, states) for i in items if i["partition"] == "training"]
    validation = [supervised_originals(i, states) for i in items if i["partition"] == "calibration"]
    needed = sorted(
        {
            row["text"]
            for item in training + validation
            for row in [item["question"], *item["history"]]
        }
    )
    encoder = MiniLM()
    with closing(sqlite3.connect(OUT / "embeddings.sqlite3")) as db:
        cache = Cache(db, encoder)
        cache.fill(needed, announce=True)
        features, targets, weight, relations, relation_targets = [], [], [], [], []
        for item in training:
            frame = frame_for(item, cache)
            x, y = evidence_examples(item, frame)
            features.extend(x)
            targets.extend(y)
            example_weight = 1 if item["corpus"] == "synthetic" else args.natural_weight
            weight.extend([example_weight] * len(y))
            rx, ry = typed_edges(item, frame, states)
            relations.extend(rx)
            relation_targets.extend(ry)
        evidence = learn(features, targets, weight, epochs=args.epochs)
        relation = learn(relations, relation_targets, epochs=args.epochs)
        examples, labels, choices = [], [], []
        for item in training:
            x, y, pairs = set_examples(
                item, frame_for(item, cache), evidence, relation, coverage=args.coverage
            )
            examples.extend(x)
            labels.extend(y)
            choices.extend(pairs)
        sufficient = learn(
            examples, labels, epochs=args.epochs, pair_delta=choices if args.contrasts else ()
        )
        model = Model(evidence, relation, sufficient, args.margin, args.relation_gate)
        path = OUT / f"{args.name}.npz"
        model.save(path)
        val_data = Counter()
        for item in validation:
            frame = frame_for(item, cache)
            x, y, _ = set_examples(item, frame, evidence, relation)
            if x:
                predictions = sufficient.predict(np.asarray(x))[:, 0] >= 0.5
                for pred, (target,) in zip(predictions, y, strict=True):
                    val_data[f"set_{target}_{int(pred)}"] += 1
            rx, ry = typed_edges(item, frame, states)
            for pred, target in zip(relation.predict(rx), ry, strict=True):
                for name, p, y_r in zip(RELATIONS, pred, target, strict=True):
                    if y_r >= 0:
                        val_data[f"{name}_{y_r}_{int(p >= args.relation_gate)}"] += 1
        proof = {
            "archive_sha256": pins,
            "encoder": encoder.signature,
            "model_sha256": digest(path),
            "settings": vars(args),
            "training_cases": len(training),
            "calibration_cases": len(validation),
            "training_families": len({i["component"] for i in training}),
            "calibration_families": len({i["component"] for i in validation}),
            "evidence_examples": len(targets),
            "relation_examples": len(relation_targets),
            "positive_relations_by_type": dict(
                zip(
                    RELATIONS,
                    np.sum(np.asarray(relation_targets) == 1, axis=0).tolist(),
                    strict=True,
                )
            ),
            "set_targets": dict(Counter(str(row[0]) for row in labels)),
            "preference_pairs": len(choices),
            "calibration": dict(val_data),
            "model_parameters": sum(
                h.weights.size + h.bias.size for h in (evidence, relation, sufficient)
            ),
        }
        write(OUT / f"{args.name}-training.json", proof)
        print(proof, flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("name")
    parser.add_argument("--natural-weight", type=float, default=1.0)
    parser.add_argument("--epochs", type=int, default=32)
    parser.add_argument("--margin", type=float, default=0.1)
    parser.add_argument("--relation-gate", type=float, default=0.70)
    parser.add_argument("--contrasts", action="store_true")
    parser.add_argument("--targeted", action="store_true")
    parser.add_argument("--coverage", action="store_true")
    fit(parser.parse_args())
