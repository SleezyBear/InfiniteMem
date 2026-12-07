"""Fit a frozen pooled baseline, a frozen window baseline, and an internal adapter."""

import sqlite3
from collections import Counter
from contextlib import closing
from dataclasses import dataclass
from itertools import chain

import numpy as np

from llm_memory_lab.semantic import MiniLM
from llm_memory_lab.store import Message
from research.context_selection.data import digest, read, rows, write
from research.context_selection.train import Cache

from .encoder import DIM, GRAPH, OUT, RANK, States, TappedMiniLM
from .mine import opaque_cache
from .rank import Projection, Ranker, SetInput, query_views


@dataclass
class Example:
    record: dict
    offers: SetInput
    frozen: tuple
    internal: tuple
    actual: np.ndarray
    positives: np.ndarray
    negatives: np.ndarray

    def states(self, mode):
        return self.frozen if mode == "pooled" else self.internal


def example(item, activations, pooled):
    q = Message(**item["question"])
    messages = [Message(**x) for x in item["history"]]
    history = [m.text for m in messages]
    cues = query_views(q.text)
    texts = [*history, *cues]
    activations.fill(texts)
    pooled.fill(dict.fromkeys(texts))
    piv = len(history)
    states = activations.stack(texts).astype(np.float16)
    base = np.asarray([pooled.vector(t) for t in texts], dtype=np.float16)
    base = np.repeat(base[:, None, :], 2, axis=1)
    truth = np.asarray([o["complete"] for o in item["options"]])
    actual = np.asarray([o["origin"] == "constructor" for o in item["options"]])
    opts = SetInput.build(q, messages, [set(o["indices"]) for o in item["options"]])
    return Example(
        item,
        opts,
        (base[:piv], base[piv:]),
        (states[:piv], states[piv:]),
        actual,
        np.flatnonzero(truth),
        np.flatnonzero(~truth),
    )


def measure(model, projection, examples):
    totals = Counter()
    options = []
    for c in examples:
        history, cues = c.states(model.mode)
        s = model.readout(projection, history.astype(np.float32))
        q = model.readout(projection, cues.astype(np.float32))[:, 0]
        values, _ = model.score(s, q, c.offers)
        truth = np.asarray([o["complete"] for o in c.record["options"]])
        actual = c.actual.copy()
        actual[0] = True
        possible = truth & actual
        risk = (c.offers.broken <= c.offers.broken[0]) & actual
        best = int(np.argmax(np.where(risk, values, -np.inf)))
        complete_before = bool(truth[0])
        complete_after = bool(truth[best])
        item = {
            "case": c.record["case_id"],
            "cohort": c.record["cohort"],
            "stock": complete_before,
            "complete": complete_after,
            "changed": bool(best),
            "available": bool(possible.any()),
            "best_complete_rank": int(1 + (values[actual] > values[possible].max()).sum())
            if possible.any()
            else None,
        }
        options.append(item)
        for label in ("all", c.record["cohort"]):
            totals[f"{label}/cases"] += 1
            totals[f"{label}/available"] += item["available"]
            totals[f"{label}/compression_complete"] += complete_before
            totals[f"{label}/selected_complete"] += complete_after
            totals[f"{label}/repaired"] += complete_after and not complete_before
            totals[f"{label}/lost"] += complete_before and not complete_after
            totals[f"{label}/changed"] += best != 0
    return {"totals": dict(totals), "cases": options}


class Adam:
    def __init__(self, shape, rate):
        self.mean = np.zeros(shape, dtype=np.float32)
        self.var = np.zeros(shape, dtype=np.float32)
        self.step = 0
        self.rate = rate

    def apply(self, value, gradient):
        self.step += 1
        gradient = np.clip(gradient, -3, 3)
        self.mean = 0.9 * self.mean + 0.1 * gradient
        self.var = 0.999 * self.var + 0.001 * gradient * gradient
        value -= (
            self.rate
            * (self.mean / (1 - 0.9**self.step))
            / (np.sqrt(self.var / (1 - 0.999**self.step)) + 1e-7)
        )


def train(mode, train, dev, projection, epochs):
    width = 4 + train[0].offers.static.shape[1]
    model = Ranker(np.zeros(width, dtype=np.float32), np.zeros((RANK, DIM), dtype=np.float32), mode)
    model.weights[:4] = [0.35, 0.35, 0.15, 0.15]
    adam_w = Adam(model.weights.shape, 0.004)
    adam_a = Adam(model.adapter.shape, 0.0015)
    rng = np.random.default_rng(7242)
    report = []
    eligible = [c for c in train if len(c.positives) and len(c.negatives)]
    for epoch in range(epochs):
        losses = []
        for i in rng.permutation(len(eligible)):
            sample = eligible[i]
            s, q = (a.astype(np.float32) for a in sample.states(mode))
            # Refresh the misleading alternatives using the current ranker
            # among verified negatives originally mined from real offers.
            if epoch >= 2:
                a = model.readout(projection, s)
                b = model.readout(projection, q)[:, 0]
                scores, _ = model.score(a, b, sample.offers)
                hard = sorted(sample.negatives, key=lambda j: -scores[j])[:8]
            else:
                hard = sorted(
                    sample.negatives,
                    key=lambda j: -sample.record["options"][j]["original_ranker_score"],
                )[:8]
            direct = [j for j in hard if sample.actual[j]]
            probes = sorted(
                sample.negatives, key=lambda j: -sample.record["options"][j]["fraction"]
            )[:3]
            negatives = list(dict.fromkeys([*direct, *hard, *probes]))
            pairs = [(j, k) for k in negatives for j in sample.positives[:4]]
            dw, da, loss = model.fit_grad(s, q, sample.offers, pairs, projection)
            adam_w.apply(model.weights, dw + 0.012 * model.weights)
            if mode == "adapted":
                adam_a.apply(model.adapter, da + 0.008 * model.adapter)
            losses.append(loss)
        if epoch in {0, 2, 5, epochs - 1}:
            value = measure(model, projection, dev)
            row = {
                "epoch": epoch + 1,
                "training_pair_loss": float(np.mean(losses)),
                "adapter_projection_norm": float(np.linalg.norm(model.adapter)),
                "validation": {k: v for k, v in value["totals"].items() if k.startswith("all/")},
            }
            report.append(row)
            print(mode, row, flush=True)
    return model, report, len(eligible)


def prepare():
    provenance = read(OUT / "encoder-provenance.json")
    planning = read(OUT / "mining.json")
    if provenance["tapped_graph_sha256"] != digest(GRAPH):
        raise ValueError("Tapped graph differs")
    for split in ("train", "validation"):
        if digest(OUT / f"mined-{split}.jsonl") != planning["mined"][split]:
            raise ValueError("Training or validation choices changed")
    with (
        closing(sqlite3.connect(OUT / "activation-cache.sqlite3")) as tap_db,
        closing(sqlite3.connect(opaque_cache())) as pooled_db,
    ):
        tapped = TappedMiniLM()
        activations = States(tap_db, tapped, provenance["tapped_graph_sha256"])
        base = Cache(pooled_db, MiniLM())
        populations = {}
        for split in ("train", "validation"):
            a = []
            fixtures = OUT / "mined-controlled.jsonl"
            if split == "train":
                if (
                    digest(fixtures)
                    != read(OUT / "controlled-inventory.json")["training_mined_sha256"]
                ):
                    raise ValueError("Controlled hard negatives changed")
                additional = rows(fixtures)
            else:
                additional = ()
            for count, item in enumerate(chain(rows(OUT / f"mined-{split}.jsonl"), additional), 1):
                a.append(example(item, activations, base))
                if count % 40 == 0:
                    print("Cached states", split, count, flush=True)
            populations[split] = a
    return populations


def main():
    all_cases = prepare()
    projection = Projection.load()
    variants = {}
    for variant in ("pooled", "windows", "adapted"):
        learned, curve, eligible = train(
            variant, all_cases["train"], all_cases["validation"], projection, 10
        )
        path = OUT / f"{variant}.npz"
        learned.save(path)
        variants[variant] = {
            "artifact": path.name,
            "sha256": digest(path),
            "curves": curve,
            "pair_eligible": eligible,
            "validation": measure(learned, projection, all_cases["validation"]),
        }
        if variant == "adapted":
            learned.adapter[:] = 0
            variants[variant]["validation_without_adapter"] = measure(
                learned, projection, all_cases["validation"]
            )
    write(
        OUT / "training.json",
        {
            "variants": variants,
            "training_inputs": read(OUT / "mining.json")["mined"],
            "controlled_training_input": digest(OUT / "mined-controlled.jsonl"),
            "target": "compare source-verified complete contexts with high-scoring incomplete ones",
            "training_epochs_per_variant": 10,
            "primary": "adapted",
            "inference_calls_to_answering_model": 0,
        },
    )


if __name__ == "__main__":
    main()
