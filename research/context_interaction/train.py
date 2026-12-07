"""Source contrast supervision and proposal-level training on shared inventories."""

import sqlite3
from collections import Counter
from contextlib import closing
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from llm_memory_lab.store import Message
from research.context_representation.live import select_sets
from research.context_selection.data import digest, read, rows, write
from research.context_selection.train import Cache
from research.context_selection_phase2.evaluate import coarse_frame, compression_for
from research.context_selection_phase2.train import frame_for
from research.context_selector.audit import load_constructor
from research.context_selector.data import witnesses
from research.context_selector.selector import Model as Baseline

from .audit import OUT, PREVIOUS_SELECTOR, PRIOR
from .data import order
from .model import Model, Network, cards, set_view, sigmoid
from .tokens import TokenMemory

MODES = ("pooled", "token")


@dataclass
class Example:
    case: dict
    history: list
    bank: dict
    options: list
    labels: np.ndarray
    originals: np.ndarray
    positive: list
    negative: list


def old_cases():
    # Sample previous source-verified training and validation only. Archived
    # acceptance replays and the eight failure cases are evaluation only.
    for stage in ("train", "validation"):
        available = list(rows(PRIOR / f"mined-{stage}.jsonl"))
        eligible = [x for x in available if x["cohort"] not in {"synthetic", "authored"}]
        # Stratify by source, selecting before any new model is scored.
        counts = Counter()
        quota = {"train": 46, "validation": 14}[stage]
        chosen = []
        for packet in sorted(eligible, key=lambda r: order(r["case_id"])):
            bucket = packet["cohort"]
            if counts[bucket] >= quota:
                continue
            chosen.append(packet)
            counts[bucket] += 1
        index = {p["case_id"]: p for p in chosen}
        for c in read(PRIOR / f"corpus-{stage}.json"):
            if c["case_id"] in index:
                yield stage, c, index[c["case_id"]]


def actual_options(case, token_cache, base_cache, constructor, legacy, calibration):
    full = frame_for(case, base_cache)
    stock = compression_for(case, full, calibration)
    frame = (
        coarse_frame(case, full, constructor, stock, base_cache)
        if len(full.history) > 150
        else full
    )
    offered, _, _, _, _, _ = select_sets(frame, constructor, legacy, stock)
    return frame.history, list(offered), [True] * len(offered)


def compact(messages, options):
    utilized = set().union(*options)
    if not utilized:
        return [], []
    ids = sorted(utilized)
    remap = {k: i for i, k in enumerate(ids)}
    return [messages[k] for k in ids], [frozenset(remap[j] for j in s) for s in options]


def example(case, old, token_cache, base_cache, constructor, legacy, calibration, training):
    if old is None:
        messages, options, actual = actual_options(
            case, token_cache, base_cache, constructor, legacy, calibration
        )
    else:
        messages = [Message(**m) for m in old["history"]]
        options = [frozenset(o["indices"]) for o in old["options"]]
        actual = [o["origin"] == "constructor" for o in old["options"]]
        actual[0] = True
    all_witnesses = witnesses(case)
    needed = set().union(*all_witnesses)
    bad = set(case["distractors"])
    known_ids = {m.id: i for i, m in enumerate(messages)}
    start = {messages[i].id for i in options[0]}
    if training:
        seen = set(options)
        for source in all_witnesses[:6]:
            if not source <= known_ids.keys():
                continue
            complete = frozenset(known_ids[k] for k in source)
            # These are explicit source-reviewed loss alternatives. Their
            # flags keep them separate from real constructor competing offers.
            variants = [complete, *(complete - {i} for i in complete)]
            rivals = sorted(known_ids[k] for k in bad if k in known_ids)
            if rivals:
                variants.extend(
                    (complete - {j}) | {rivals[i % len(rivals)]}
                    for i, j in enumerate(sorted(complete))
                )
            for v in variants:
                if v not in seen:
                    options.append(v)
                    actual.append(False)
                    seen.add(v)
    # Training instrumentation should include every reviewed original in the
    # routed pool. Label-free deployment only reopens the actual candidates.
    offered_count = len(options)
    annotated = frozenset(known_ids[k] for k in needed | bad if k in known_ids)
    messages, options = compact(messages, [*options, annotated])
    if not messages:
        return None
    options = options[:offered_count]
    before_complete = any(w <= start for w in all_witnesses)
    truth = []
    for option in options:
        have = {messages[i].id for i in option}
        complete = any(w <= have for w in all_witnesses)
        introduced = bool((have - start) & bad)
        missing = bool((start & needed) - have)
        loss = (missing and not (complete and before_complete)) or introduced
        truth.append((complete and not introduced, loss))
    q = Message(**case["question"])
    bank = cards(token_cache, q, messages, MODES)
    return Example(
        case,
        messages,
        bank,
        options,
        np.asarray(truth, dtype=np.float32),
        np.asarray(actual),
        [i for i, m in enumerate(messages) if m.id in needed],
        [i for i, m in enumerate(messages) if m.id in bad and m.id not in needed],
    )


def dataset():
    found = read(OUT / "populations.json")
    constructor = load_constructor()
    legacy = Baseline.load(PREVIOUS_SELECTOR)
    calibration = read(Path("outputs/iteration9/selection.json"))["calibration"]["individual"]
    populations = {s: [] for s in ("train", "validation")}
    with (
        closing(sqlite3.connect(OUT / "tokens.sqlite3")) as tb,
        closing(sqlite3.connect(OUT / "pooled.sqlite3")) as pb,
    ):
        tokens = TokenMemory(tb)
        cache = Cache(pb, tokens)
        candidates = list(old_cases())
        for split in populations:
            path = OUT / f"corpus-{split}.json"
            if digest(path) != found["corpus_sha256"][split]:
                raise ValueError("Development population differs")
            candidates.extend((split, c, None) for c in read(path))
        for step, (split, c, previous) in enumerate(candidates, 1):
            item = example(
                c, previous, tokens, cache, constructor, legacy, calibration, split == "train"
            )
            if item is not None:
                populations[split].append(item)
            if step % 45 == 0:
                print("Prepared token interactions", step, "/", len(candidates), flush=True)
        tb.commit()
    return populations


def evidence_fit(data, mode, crossed):
    cards_x = []
    targets = []
    scores = []
    pairs = []
    for d in data:
        x = d.bank[mode]
        pts = []
        nts = []
        weight = 1 if d.case["cohort"].startswith("controlled") else 1.35
        for i in d.positive:
            # One original can satisfy only part of a multifaceted question.
            # Full-question supervision plus a plausible matching clause is
            # used here, leaving the other clause rows unjudged.
            j = int(np.argmax(x[i, :, 0]))
            for cue in sorted({0, j}):
                pts.append(len(cards_x))
                cards_x.append(x[i, cue])
                targets.append([1])
                scores.append(weight)
        for i in d.negative:
            nts.append(len(cards_x))
            cards_x.append(x[i, 0])
            targets.append([0])
            scores.append(weight)
        if crossed:
            pairs.extend((a, b) for a in pts for b in nts)
    a = np.stack(cards_x)
    e = Network.create(a, 1, 92).fit(a, np.asarray(targets), 160, np.asarray(scores, "f"), pairs)
    return e, {"evidence_rows": len(a), "source_matched_pairs": len(pairs)}


def context_fit(data, e, mode, crossed, *, relative=False):
    x, y, weights, pairs = [], [], [], []
    for case in data:
        mat = case.bank[mode]
        n, m, d = mat.shape
        logit, _ = e.forward(mat.reshape(n * m, d))
        features, _ = set_view(
            sigmoid(logit[:, 0]).reshape(n, m), case.history, case.options, relative=relative
        )
        positive = np.flatnonzero(case.labels[:, 0] > 0)
        negative = np.flatnonzero(case.labels[:, 0] == 0)
        # Retain difficult choices with high predicted evidence and the same
        # question, along with one-change source-reviewed alternatives.
        distance = features[:, 0] + features[:, 1] - 0.4 * features[:, 9]
        confusing = negative[np.argsort(-distance[negative], kind="stable")[:16]]
        drop = negative[np.argsort(features[negative, 9], kind="stable")[-6:]]
        harm = np.flatnonzero(case.labels[:, 1] > 0)
        just_as_plausible = harm[np.argsort(-distance[harm], kind="stable")[:12]]
        picked = np.unique(
            np.r_[0, positive[:12], confusing, drop, just_as_plausible if relative else []]
        ).astype(np.int32)
        offset = len(x)
        x.extend(features[picked])
        y.extend(case.labels[picked])
        cohort = case.case["cohort"]
        value = 0.85 if cohort.startswith("controlled") else 1.4
        weights.extend([value / np.sqrt(len(picked))] * len(picked))
        if crossed:
            pos = [offset + i for i, k in enumerate(picked) if case.labels[k, 0]]
            neg = [offset + i for i, k in enumerate(picked) if not case.labels[k, 0]]
            pairs.extend((i, j) for i in pos[:5] for j in neg[:10])
    x = np.asarray(x, "f")
    h = Network.create(x, 2, 216).fit(
        x, np.asarray(y, "f"), 185, np.asarray(weights, "f"), pairs, learn_preservation=relative
    )
    return h, {"context_examples": len(x), "matched_context_pairs": len(pairs)}


def measure(data, model):
    rolled = Counter()
    for item in data:
        include = np.flatnonzero(item.originals)
        if not len(include):
            continue
        opts = [item.options[i] for i in include]
        g, f, _, e, _ = model.choose(item.bank[model.mode], item.history, opts)
        for selector, j in (("guarded", g), ("free", f)):
            start = bool(item.labels[0, 0])
            after = bool(item.labels[include[j], 0])
            for cohort in ("all", item.case["cohort"]):
                k = f"{selector}/{cohort}/"
                rolled[k + "cases"] += 1
                rolled[k + "stock_complete"] += start
                rolled[k + "complete"] += after
                rolled[k + "gained"] += after and not start
                rolled[k + "lost"] += start and not after
                rolled[k + "changed"] += j != 0
                rolled[k + "complete_available"] += bool(item.labels[include, 0].any())
                rolled[k + "known_harm"] += bool(item.labels[include[j], 1])
        if item.positive and item.negative:
            score = e.max(axis=1)
            for p in item.positive:
                for n in item.negative:
                    rolled["evidence_pairs"] += 1
                    rolled["preferred_required_source"] += int(score[p] > score[n])
    return dict(rolled)


def main():
    data = dataset()
    report = {}
    contrast_evidence = None
    for name, mode, crossed in [
        ("pooled", "pooled", True),
        ("token-pointwise", "token", False),
        ("token-contrast", "token", True),
        ("token-relative", "token", True),
    ]:
        relative = name == "token-relative"
        if relative:
            e, a = contrast_evidence
        else:
            e, a = evidence_fit(data["train"], mode, crossed)
            if name == "token-contrast":
                contrast_evidence = e, a
        h, b = context_fit(data["train"], e, mode, crossed, relative=relative)
        model = Model(e, h, mode, "relative" if relative else "base")
        path = OUT / f"{name}.npz"
        model.save(path)
        valid = measure(data["validation"], model)
        report[name] = a | b | {"validation": valid, "artifact_sha256": digest(path)}
        print(
            name,
            {k: v for k, v in valid.items() if "/all/" in k or "evidence" in k or "preferred" in k},
            flush=True,
        )
    write(
        OUT / "training.json",
        {
            "fits": report,
            "primary": "token-relative",
            "training_cases": len(data["train"]),
            "validation_cases": len(data["validation"]),
            "cohorts": {
                s: dict(Counter(r.case["cohort"] for r in value)) for s, value in data.items()
            },
            "constructor_choices_train": sum(x.originals.sum().item() for x in data["train"]),
            "training_case_ids": [c.case["case_id"] for c in data["train"]],
            "source_corpus_hashes": read(OUT / "populations.json")["corpus_sha256"],
            "answering_model_calls": 0,
        },
    )


if __name__ == "__main__":
    main()
