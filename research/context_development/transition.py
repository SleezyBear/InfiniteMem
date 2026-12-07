"""Learn actual constructor transitions from retained and displaced source proofs."""

import argparse
import sqlite3
from contextlib import closing
from pathlib import Path

import numpy as np

from research.context_evidence_set.evaluate import CALIBRATION
from research.context_interaction.model import Network, cards, sigmoid
from research.context_interaction.tokens import TokenMemory
from research.context_selection.data import digest, read, rows, write
from research.context_selection.engine import CAP
from research.context_selection.train import Cache
from research.context_selection_phase2.construct import build
from research.context_selection_phase2.evaluate import compression_for
from research.context_selection_phase2.train import frame_for
from research.context_selector.audit import load_constructor
from research.context_selector.data import witnesses

from .data import OUT
from .distill import STUDENT, clone_cache
from .selector import Edits, Model, exchange
from .train import CONTRAST_MODEL, MODEL, roster

PROPOSAL_MODEL = OUT / "transition-verifier.npz"
STUDENT_TRANSITION = OUT / "student-transition-verifier.npz"


def summary(values, width):
    if not len(values):
        return np.zeros(3 * width, dtype="f")
    return np.concatenate((values.max(axis=0), values.mean(axis=0), values.min(axis=0)))


def feature(edits, nodes, old, new, before=None, student_scores=None):
    removed, added = old - new, new - old
    if before is None:
        before = nodes.probabilities(edits.view(old))
    # Track each displaced and offered source explicitly when probing the
    # rival context. A strong retained source cannot mask a removed source.
    cuts = np.asarray(sorted(removed), dtype=int)
    inserts = np.asarray(sorted(added), dtype=int)
    restore = nodes.probabilities(edits.view(new, cuts)) if len(cuts) else before[:0]
    added_without = (
        nodes.probabilities(edits.view(new - added, inserts)) if len(inserts) else before[:0]
    )
    keep_after = nodes.probabilities(edits.view(new, inserts)) if len(inserts) else before[:0]
    direct = ()
    if student_scores is not None:
        # Preserve the same source prior on both sides of an edit. This
        # catches proposals that score well only by dropping the strongest
        # evidence already selected under the same question.
        direct = (
            summary(student_scores[cuts], 2),
            summary(student_scores[inserts], 2),
            summary(student_scores[np.asarray(sorted(new & old), dtype=int)], 2),
        )
    return np.concatenate(
        (
            summary(before[cuts], 4),
            summary(restore, 4),
            summary(before[inserts], 4),
            summary(added_without, 4),
            summary(keep_after, 4),
            *direct,
            np.asarray(
                [
                    len(cuts),
                    len(inserts),
                    edits.occupancy(new),
                    edits.occupancy(new) - edits.occupancy(old),
                ],
                dtype="f",
            ),
        )
    )


def sources(case, old_proposals):
    found = set().union(*witnesses(case), case.get("distractors", ()))
    by_id = {m["id"]: m for m in case["history"]}
    if old_proposals:
        old_rows = old_proposals["history"]
        actual = [
            frozenset(old_rows[i]["id"] for i in x["indices"])
            for x in old_proposals["options"]
            if x["origin"] == "constructor"
        ]
        before = frozenset(old_rows[i]["id"] for i in old_proposals["options"][0]["indices"])
        found.update(before)
    else:
        actual, before = [], None
    if len(by_id) > 135:
        found.update(k for option in actual[:10] for k in option)
        for k in list(found):
            while by_id[k]["reply_to"] in by_id and by_id[k]["reply_to"] not in found:
                k = by_id[k]["reply_to"]
                found.add(k)
        scoped = case | {"history": [m for m in case["history"] if m["id"] in found]}
    else:
        scoped = case
    return scoped, before, actual


def training_case(case, prior, base_cache, tokens, nodes, original, constructor, cal, student=None):
    if not witnesses(case):
        return None
    scoped, before, actual = sources(case, prior)
    frame = frame_for(scoped, base_cache)
    if before is None:
        if all(
            m.role in {"user", "assistant"} and (m.role != "assistant" or m.model)
            for m in frame.history
        ):
            before = frozenset(compression_for(scoped, frame, cal))
        else:
            return None
    starts = frozenset(frame.ids[i] for i in before)
    if frame.price(starts) > CAP:
        return None
    bank = cards(tokens, frame.question, frame.history, ("token",))["token"]
    edits = Edits(frame, bank)
    witnessed = [frozenset(frame.ids[k] for k in required) for required in witnesses(case)]
    needed = set().union(*witnessed)
    negative = {frame.ids[k] for k in case.get("distractors", ())} - needed
    prior_options = {frame.closure(frame.ids[k] for k in st if k in frame.ids) for st in actual}
    runtime_options = build(frame, constructor, before)[0]
    real = {*prior_options, *runtime_options}
    for model in (nodes, original):
        option, _ = exchange(edits, model, before, constructor_units=())
        real.add(option)

    weights = []
    x = []
    y = []
    probs = nodes.probabilities(edits.view(starts))
    student_scores = student.probabilities(edits.view(frozenset())) if student else None

    def coverage(s):
        return max(1 if not w else len(w & s) / len(w) for w in witnessed)

    old_value = coverage(starts)
    discovered = set().union(*real)
    # Add explicit positive repairs and hard source-substitution negatives.
    # These are controlled supervision and are accounted for separately.
    positive = {frame.closure((starts - negative) | w) for w in witnessed if w <= discovered}
    controls = positive | {
        frame.closure((w - {i}) | {r}) for w in witnessed for i in w for r in sorted(negative)[:2]
    }
    accepted = sorted(real | controls, key=lambda s: (len(s), sorted(s)))
    for new in accepted:
        if new == starts or not new or frame.price(new) > CAP:
            continue
        new_value = coverage(new)
        harmed = bool((starts & needed) - new) and (new_value < 1 or old_value < 1)
        if student:
            harmed = bool((starts & needed) - new) and new_value < 1
        wrong = bool((new - starts) & negative)
        gained = (new_value == 1 and old_value < 1) if student else new_value > old_value
        loss = harmed or wrong
        gain = gained and not (loss if student else wrong)
        x.append(feature(edits, nodes, starts, new, probs, student_scores))
        y.append((int(gain), int(loss)))
        weights.append(1 if new in real else 0.65)
    if not x:
        return None
    return np.stack(x), np.asarray(y), np.asarray(weights, "f") / len(x)


def part_dir(student):
    return OUT / ("student-transition-parts" if student else "transition-parts")


def prepare(with_student):
    parts = part_dir(with_student)
    parts.mkdir(exist_ok=True)
    nodes = Model.load(CONTRAST_MODEL)
    original = Model.load(MODEL)
    student = Model.load(STUDENT) if with_student else None
    constructor = load_constructor()
    cal = read(CALIBRATION)["calibration"]["individual"]
    corpus = roster()
    past = Path("outputs/context-selection-representation")
    old = {
        s: {r["case_id"]: r for r in rows(past / f"mined-{key}.jsonl")}
        for s, key in (("fit", "train"), ("development", "validation"))
    }
    token_path = OUT / "transition-tokens.sqlite3"
    vector_path = OUT / "transition-pooled.sqlite3"
    clone_cache(OUT / "train-tokens.sqlite3", token_path)
    clone_cache(OUT / "train-pooled.sqlite3", vector_path)
    with (
        closing(sqlite3.connect(token_path, timeout=45)) as db,
        closing(sqlite3.connect(vector_path, timeout=45)) as vector_db,
    ):
        token = TokenMemory(db)
        cache = Cache(vector_db, token)
        for s, cases in corpus.items():
            for index, c in enumerate(cases, 1):
                artifact = parts / f"{s}-{index:04}.npz"
                if not artifact.exists():
                    result = training_case(
                        c,
                        old[s].get(c["case_id"]),
                        cache,
                        token,
                        nodes,
                        original,
                        constructor,
                        cal,
                        student,
                    )
                    if result is not None:
                        temp = artifact.with_suffix(".next.npz")
                        np.savez_compressed(temp, x=result[0], y=result[1], weights=result[2])
                        db.commit()
                        temp.replace(artifact)
                if index % 50 == 0:
                    print(s, "transitions", index, flush=True)


def load(split, with_student):
    x, y, w = [], [], []
    for p in sorted(part_dir(with_student).glob(f"{split}-[0-9][0-9][0-9][0-9].npz")):
        with np.load(p, allow_pickle=False) as a:
            x.append(a["x"])
            y.append(a["y"])
            w.append(a["weights"])
    return tuple(np.concatenate(s) for s in (x, y, w))


def train(with_student):
    x, y, w = load("fit", with_student)
    held, truth, _ = load("development", with_student)
    prefix = "student-transition" if with_student else "transition"
    checkpoint = OUT / f"{prefix}-progress.npz"
    pin = digest(CONTRAST_MODEL)
    upstream = digest(STUDENT) if with_student else ""
    steps = 0
    if checkpoint.exists():
        model = Model.load(checkpoint)
        with np.load(checkpoint, allow_pickle=False) as a:
            if str(a["nodes"]) != pin or (with_student and str(a["student"]) != upstream):
                raise ValueError("Evidence heads changed during fitting")
            steps = int(a["steps"])
    else:
        model = Model(Network.create(x, 2, 183))
    for step in range(steps, 140, 20):
        if with_student:
            fit_balanced(model.network, x, y, w, step)
        else:
            model.network.fit(x, y, 20, w)
        temp = OUT / f"{prefix}-next.npz"
        np.savez_compressed(
            temp, **vars(model.network), nodes=pin, steps=step + 20, student=upstream
        )
        temp.replace(checkpoint)
        print("Transition epochs", step + 20, flush=True)
    logits = model.network.forward(held)[0]
    is_gain = (logits[:, 0] > 0) & (logits[:, 1] < 0)
    target = STUDENT_TRANSITION if with_student else PROPOSAL_MODEL
    model.save(target)
    write(
        OUT / f"{prefix}-receipt.json",
        {
            "weights": digest(target),
            "upstream": pin,
            "student_upstream": upstream,
            "fitting_rows": len(x),
            "development_transition_rows": len(held),
            "fitting_gain_rows": int(y[:, 0].sum()),
            "accepted": int(is_gain.sum()),
            "accepted_gains": int((is_gain & (truth[:, 0] == 1)).sum()),
            "accepted_losses": int((is_gain & (truth[:, 1] == 1)).sum()),
            "answering_calls": 0,
            "parameters": sum(
                int(getattr(model.network, k).size) for k in ("first", "bias", "last", "final")
            ),
        },
    )


def fit_balanced(network, x, y, weights, start):
    # There are many legal but useless options for each complete repair.
    # Give each outcome equal contribution to the gain objective and keep
    # preservation calibrated on the original outcome mix.
    shape = weights[:, None].astype("f").repeat(2, axis=1)
    for value in (0, 1):
        mask = y[:, 0] == value
        shape[mask, 0] *= 0.5 / max(1e-8, float(shape[mask, 0].sum()))
    shape[:, 1] /= max(1e-8, float(shape[:, 1].sum()))
    target = y.astype("f")
    for epoch in range(start, start + 20):
        logits, (x0, h) = network.forward(x)
        d = (sigmoid(logits) - target) * shape
        upstream = (d @ network.last.T) * (1 - h * h)
        rate = 0.21 / (1 + epoch / 60)
        network.last -= rate * (h.T @ d + 0.003 * network.last)
        network.final -= rate * d.sum(axis=0)
        network.first -= rate * (x0.T @ upstream + 0.003 * network.first)
        network.bias -= rate * upstream.sum(axis=0)


def choose_transition(
    edits, nodes, verifier, old_ids, options, count, limit, original, student=None
):
    frame = edits.frame
    stock = frozenset(frame.ids[k] for k in old_ids)
    opts = set(options)
    opts |= {stock | offer for offer in opts}
    for predictor in (nodes, original):
        planned, _ = exchange(edits, predictor, old_ids, count=count, limit=limit)
        opts.add(planned)
    before = nodes.probabilities(edits.view(stock))
    student_scores = student.probabilities(edits.view(frozenset())) if student else None
    candidates = [
        p
        for p in sorted(opts, key=lambda s: (len(s), sorted(s)))
        if p - stock and count(p) <= limit
    ]
    if not candidates:
        return stock, []
    x = np.stack([feature(edits, nodes, stock, p, before, student_scores) for p in candidates])
    logits = verifier.network.forward(x)[0]
    allowed = np.flatnonzero((logits[:, 0] > 0) & (logits[:, 1] < 0))
    if not len(allowed):
        return stock, []
    i = max(allowed, key=lambda j: (logits[j, 0] - logits[j, 1], -count(candidates[j]), -j))
    chosen = candidates[i]
    gain, drop = chosen - stock, stock - chosen
    main = max(gain, key=lambda index: (before[index, 0], -index))
    return chosen, [(main, sorted(gain), sorted(drop))]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--reuse-prepared", action="store_true")
    parser.add_argument("--student", action="store_true")
    args = parser.parse_args()
    if not args.reuse_prepared:
        prepare(args.student)
    train(args.student)
