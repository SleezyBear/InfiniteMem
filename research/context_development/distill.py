"""Distill memory-specific retrieval scores across naturally competing sources."""

import argparse
import sqlite3
from collections import Counter, defaultdict
from contextlib import closing
from pathlib import Path

import numpy as np

from research.context_interaction.model import Network, cards
from research.context_interaction.tokens import TokenMemory
from research.context_selection.data import digest, rows, write
from research.context_selection.train import Cache
from research.context_selection_phase2.train import frame_for
from research.context_selector.data import witnesses

from .data import OUT, key
from .selector import Edits, Model
from .teacher import Teacher
from .train import roster

STUDENT = OUT / "source-student.npz"


def pools(cases):
    # Fixed data quota stratifies source families. It places no limit on how
    # many candidate originals the teacher scores for each question.
    strata = defaultdict(list)
    for item in sorted(cases, key=lambda c: key(c["family"] + c["case_id"])):
        strata[item["cohort"]].append(item)
    return [item for bucket in strata.values() for item in bucket[:24]]


def registered_pool(case, mined):
    if mined is None or len(case["history"]) < 120:
        return case
    existing = {m["id"]: m for m in case["history"]}
    visited = set().union(*witnesses(case), case.get("distractors", ()))
    originals = mined["history"]
    for offer in mined["options"]:
        if offer["origin"] == "constructor":
            visited.update(originals[i]["id"] for i in offer["indices"])
    for wanted in list(visited):
        while (
            existing[wanted]["reply_to"] in existing and existing[wanted]["reply_to"] not in visited
        ):
            wanted = existing[wanted]["reply_to"]
            visited.add(wanted)
    return case | {"history": [m for m in case["history"] if m["id"] in visited]}


def collect(case, std, token, teacher):
    frame = frame_for(case, std)
    q = frame.question.text
    bank = cards(token, frame.question, frame.history, ("token",))["token"]
    view = Edits(frame, bank).view(frozenset())
    values = []
    for base in range(0, len(frame.history), 16):
        batch = frame.history[base : base + 16]
        values.extend(teacher.score([(q, f"{m.role}: {m.text}") for m in batch]))
    values = np.asarray(values, dtype="f")
    center = np.median(values)
    mad = np.median(np.abs(values - center))
    soft = 1 / (1 + np.exp(np.clip(-(values - center) / max(0.1, mad), -25, 25)))
    known = set().union(*witnesses(case))
    rival = set(case.get("distractors", ())) - known
    direct = np.asarray([1 if m.id in known else 0 if m.id in rival else -1 for m in frame.history])
    return view, np.column_stack((soft, direct)), values


def clone_cache(original, target):
    if target.exists():
        return
    with closing(sqlite3.connect(original)) as before, closing(sqlite3.connect(target)) as after:
        before.backup(after)


def prepare():
    corpora = roster()
    previous = Path("outputs/context-selection-representation")
    mined = {
        s: {r["case_id"]: r for r in rows(previous / f"mined-{tag}.jsonl")}
        for s, tag in (("fit", "train"), ("development", "validation"))
    }
    directory = OUT / "student-parts"
    directory.mkdir(exist_ok=True)
    word_data = OUT / "student-tokens.sqlite3"
    vector_data = OUT / "student-pooled.sqlite3"
    clone_cache(OUT / "train-tokens.sqlite3", word_data)
    clone_cache(OUT / "train-pooled.sqlite3", vector_data)
    teacher = Teacher()
    with (
        closing(sqlite3.connect(word_data)) as tb,
        closing(sqlite3.connect(vector_data)) as pb,
    ):
        tokens = TokenMemory(tb)
        pooled = Cache(pb, tokens)
        for s, cases in corpora.items():
            for i, case in enumerate(pools(cases), 1):
                p = directory / f"{s}-{i:04}.npz"
                if not p.exists():
                    scope = registered_pool(case, mined[s].get(case["case_id"]))
                    view, target, rank = collect(scope, pooled, tokens, teacher)
                    stage = p.with_suffix(".next.npz")
                    np.savez_compressed(
                        stage,
                        x=view,
                        targets=target,
                        teacher=rank,
                        case_id=case["case_id"],
                        cohort=case["cohort"],
                    )
                    tb.commit()
                    stage.replace(p)
                if i % 25 == 0:
                    print("Distilled inventories", s, i, flush=True)


def items(split):
    for f in sorted((OUT / "student-parts").glob(f"{split}-[0-9][0-9][0-9][0-9].npz")):
        with np.load(f, allow_pickle=False) as a:
            yield a["x"], a["targets"], a["teacher"]


def train():
    features, target, weights, match = [], [], [], []
    last = 0
    for x, y, t in items("fit"):
        features.append(x)
        target.append(y)
        weights.append(np.full(len(x), 1 / max(1, len(x)), dtype="f"))
        ordered = np.argsort(-t, kind="stable")
        # Compare both ends of each query's full source inventory.
        match.extend(
            (int(a + last), int(b + last))
            for a, b in zip(ordered[: len(x) // 2], ordered[::-1][: len(x) // 2], strict=True)
            if t[a] > t[b]
        )
        last += len(x)
    x, y, w = [np.concatenate(t) for t in (features, target, weights)]
    model = Model(Network.create(x, 2, 977))
    state = OUT / "student-progress.npz"
    pin = digest(OUT / "training-inventory.json")
    completed = 0
    if state.exists():
        model = Model.load(state)
        with np.load(state, allow_pickle=False) as p:
            if str(p["pin"]) != pin:
                raise ValueError("Distillation corpus changed")
            completed = int(p["epochs"])
    for epoch in range(completed, 180, 20):
        model.network.fit(x, y, 20, w, match)
        nxt = OUT / "student-next.npz"
        np.savez_compressed(nxt, **vars(model.network), pin=pin, epochs=epoch + 20)
        nxt.replace(state)
        print("Student epochs", epoch + 20, flush=True)
    stats = Counter()
    for x, y, t in items("development"):
        p = model.probabilities(x)
        known = y[:, 1] == 1
        ranked = np.argsort(-p[:, 0], kind="stable")
        teacher_ranked = np.argsort(-t, kind="stable")
        stats["cases"] += 1
        stats["known_at_first"] += bool(known[ranked[0]])
        stats["teacher_known_at_first"] += bool(known[teacher_ranked[0]])
        stats["known_in_top_three"] += bool(known[ranked[:3]].any())
        stats["teacher_known_in_top_three"] += bool(known[teacher_ranked[:3]].any())
        stats["source_originals"] += len(x)
    model.save(STUDENT)
    write(
        OUT / "student-receipt.json",
        {
            "weights": digest(STUDENT),
            "source_inputs": pin,
            "teacher_comparisons": len(match),
            "fitting_source_rows": last,
            "development": dict(stats),
            "parameters": sum(
                int(getattr(model.network, k).size) for k in ("first", "bias", "last", "final")
            ),
            "answering_calls": 0,
        },
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--reuse-prepared", action="store_true")
    if not parser.parse_args().reuse_prepared:
        prepare()
    train()
