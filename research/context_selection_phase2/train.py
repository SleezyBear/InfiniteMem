"""Train missing-slot and dependency-aware set models, retaining learning curves."""

import argparse
import sqlite3
from collections import Counter, defaultdict
from contextlib import closing
from itertools import product
from pathlib import Path

import numpy as np

from llm_memory_lab.semantic import MiniLM
from llm_memory_lab.store import Message
from research.context_selection.data import digest, read, write
from research.context_selection.train import Cache, learn

from .data import OUT, normalized, order
from .model import DIM, Frame, Model, facets, residual_input, set_features


def frame_for(case, cache):
    question = Message(**case["question"])
    history = [Message(**m) for m in case["history"]]
    ph = facets(question.text)
    cache.fill(dict.fromkeys([question.text, *ph, *(m.text for m in history)]))
    vectors = np.stack([cache.vector(m.text) for m in history]).reshape(-1, DIM)
    return Frame(
        question, history, vectors, np.stack([cache.vector(t) for t in [question.text, *ph]]), ph
    )


def combined(case, donor):
    return case | {"history": case["history"] + donor["history"]}


def anchors(case, f):
    return [sorted(f.ids[k] for k in group) for group in case["groups"]]


def examples(case, donor, cache):
    f = frame_for(combined(case, donor), cache)
    groups = anchors(case, f)
    if len(groups) != len(f.ph):
        raise ValueError("Taskmaster training facets do not match question")
    dgroups = anchors(donor, f)
    own = {i for g in groups for i in g}
    foreign = {i for g in dgroups for i in g}
    rows, ys, rel, rlabels = [], [], [], []
    regression_x, regression_y = [], []
    for j, group in enumerate(groups):
        unary = f.unary(j)
        other = own - set(group)
        value = normalized(case["witness_quotes"][j])
        # Same-dialogue competing role is a negative for this slot only if
        # the literal desired value is absent and it is not an allowed witness.
        negative = {i for i in other | foreign if value not in normalized(f.history[i].text)}
        negative.update(f.ids[i] for i in case["distractors"] if i in f.ids)
        rows.extend(unary[group])
        ys.extend([1] * len(group))
        rows.extend(unary[sorted(negative - set(group))])
        ys.extend([0] * len(negative - set(group)))
        # Each other-slot grounding provides a conditioning prefix for a
        # supervised residual retrieval direction toward the missing slot.
        for i in sorted(other):
            regression_x.append(residual_input(f, j, [i]))
            regression_y.append(f.proj[group].mean(axis=0))
    for a, b in product(*[g[:2] for g in groups]):
        if a != b:
            rel.append(f.relation(a, b))
            rlabels.append(1)
            if foreign:
                rel.append(f.relation(a, min(foreign)))
                rlabels.append(0)
    return f, groups, dgroups, rows, ys, rel, rlabels, regression_x, regression_y


def subsets(groups, foreign, frame):
    # At most two alternatives per facet are needed to teach interchangeable
    # witnesses. Each deletion or substitution is checked against ALL witnesses.
    for witness in product(*(g[:2] for g in groups)):
        complete = set(witness)
        if frame.price(complete) > 6000:
            continue
        yield complete, 1, "complete"
        for missing in sorted(complete):
            remaining = complete - {missing}
            if not any(not (remaining & set(group)) for group in groups):
                continue
            yield remaining, 0, "missing_dependency"
            if foreign:
                rival = sorted(foreign)[missing % len(foreign)]
                substituted = remaining | {rival}
                if frame.price(substituted) <= 6000:
                    yield substituted, 0, "foreign_experience"


def grounded_subsets(case, groups, foreign, frame):
    requirements = {
        frame.ids[src]: {frame.ids[k] for k in parents}
        for src, parents in case.get("dependencies", {}).items()
    }
    for ids, y, kind in subsets(groups, foreign, frame):
        expanded = set(ids)
        for i in ids:
            expanded.update(requirements.get(i, ()))
        if frame.price(expanded) <= 6000:
            yield expanded, y, kind
        if y == 1 and expanded != ids:
            # The same answer-bearing bits without their question/referent.
            yield ids, 0, "missing_grounding"


def fit(cases, cache, name, count, contrast):
    by_family = defaultdict(list)
    for c in cases:
        by_family[c["family"]].append(c)
    for rows in by_family.values():
        rows.sort(key=lambda i: order(i["case_id"]))
    # Nested, balanced prefixes let the learning curve increase families
    # together. Test and validation data are never used in this fit.
    balanced = [
        rows[i]
        for i in range(max(map(len, by_family.values())))
        for _, rows in sorted(by_family.items())
        if i < len(rows)
    ][:count]
    donor_by_id = {}
    for rows in by_family.values():
        for i, r in enumerate(rows):
            donor_by_id[r["case_id"]] = rows[(i + 1) % len(rows)]
    rows, ys, rel, yrel, rx, ry = [], [], [], [], [], []
    for c in balanced:
        ex = examples(c, donor_by_id[c["case_id"]], cache)
        for dest, part in zip((rows, ys, rel, yrel, rx, ry), ex[3:], strict=True):
            dest.extend(part)
    unary = learn(rows, np.asarray(ys)[:, None], epochs=65)
    pair = learn(rel, np.asarray(yrel)[:, None], epochs=65)
    x, y = np.asarray(rx, "f"), np.asarray(ry, "f")
    residual = np.linalg.solve(x.T @ x + np.eye(x.shape[1]) * 0.4, x.T @ y).astype("f")
    model = Model(unary, pair, None, residual)
    vectors, labels, category = [], [], Counter()
    for c in balanced:
        donor = donor_by_id[c["case_id"]]
        f = frame_for(combined(c, donor), cache)
        groups = anchors(c, f)
        foreign = {i for g in anchors(donor, f) for i in g} if contrast else set()
        scores = np.stack([model.evidence.predict(f.unary(j))[:, 0] for j in range(len(f.ph))])
        for ids, label, kind in grounded_subsets(c, groups, foreign, f):
            vectors.append(set_features(f, ids, scores, model))
            labels.append([label])
            category[kind] += 1
    model.coverage = learn(vectors, labels, epochs=80)
    path = OUT / f"{name}.npz"
    model.save(path)
    return {
        "artifact_sha256": digest(path),
        "groups": len(by_family),
        "conversation_count": len(balanced),
        "instruction_counts": dict(Counter(i["family"] for i in balanced)),
        "sets": dict(category),
        "facet_labels": dict(Counter(ys)),
        "pair_labels": dict(Counter(yrel)),
        "residual_targets": len(rx),
        "contrast": contrast,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cache-only", action="store_true")
    args = parser.parse_args()
    rows = read(OUT / "supervision.json")
    train = [r for r in rows if r["split"] == "train"]
    encoder = MiniLM()
    with closing(sqlite3.connect(OUT / "embeddings.sqlite3")) as db:
        cache = Cache(db, encoder)
        texts = {t for r in train for t in [r["question"]["text"], *facets(r["question"]["text"])]}
        texts.update(m["text"] for r in train for m in r["history"])
        cache.fill(sorted(texts), announce=True)
        if args.cache_only:
            return
        scores = {}
        for name, count, contrast in (
            ("curve-60", 60, True),
            ("curve-180", 180, True),
            ("full-no-foreign", len(train), False),
            ("full", len(train), True),
        ):
            scores[name] = fit(train, cache, name, count, contrast)
            print(name, scores[name], flush=True)
        write(
            OUT / "training.json",
            {
                "encoder": encoder.signature,
                "data_sha256": digest(OUT / "supervision.json"),
                "code_sha256": {p.name: digest(p) for p in Path(__file__).parent.glob("*.py")},
                "models": scores,
            },
        )


if __name__ == "__main__":
    main()
