"""Grouped development search and frozen calibration replay for Iteration 44."""

import argparse
import gzip
import json
import tracemalloc
from collections import Counter, defaultdict
from itertools import product
from math import ceil
from pathlib import Path
from statistics import median
from time import perf_counter_ns

import numpy as np
import psutil
from iteration41_choices import SelectionContext
from iteration41_prepare import stable_id
from iteration42 import DATA, Evidence, load_data, reference_annotations
from iteration42_tree import FEATURES
from iteration44_data import (
    ADDED_FEATURES,
    INVENTORIES,
    OUT,
    measure,
    raw_contexts,
    structural_ok,
)
from iteration44_models import KINDS, POLICIES, fit, predict

from llm_memory_lab.assembly import assemble_provenance, available_sources
from llm_memory_lab.iteration8 import digest, read
from llm_memory_lab.iteration9 import fixed
from llm_memory_lab.iteration10 import require
from llm_memory_lab.iteration12 import char_measure
from llm_memory_lab.memory import Bundle, Expansion, Source

CLASSES = ("beneficial", "harmful", "neutral")
WIDTH = len(FEATURES)
FULL = WIDTH + len(ADDED_FEATURES)
MODEL_FEATURES = {
    "base": list(range(WIDTH)),
    "all": list(range(FULL)),
    "chronology_only": list(range(WIDTH)) + [WIDTH + k for k in (0, 1, 2, 3, 8, 12)],
    "retained_only": list(range(WIDTH)) + [WIDTH + k for k in (4, 5, 6, 7, 9, 10, 11)],
}
SUM_FIELDS = (
    "gain",
    "loss",
    "broken",
    "essential_support_gain",
    "essential_support_loss",
    "useful_background_gain",
    "useful_background_loss",
    "misleading_gain",
    "misleading_loss",
    "irrelevant",
    "chars",
)


def records(name):
    with (OUT / f"{name}.jsonl").open(encoding="utf-8") as stream:
        return [json.loads(line) for line in stream]


class Data:
    def __init__(self):
        self.cases = read(OUT / "cases.json")
        raw = records("features")
        self.x = np.asarray([r["x"] for r in raw])
        require(self.x.shape[1] == FULL and np.isfinite(self.x).all(), "Feature schema differs")
        self.rows = [{k: v for k, v in r.items() if k != "x"} for r in raw]
        self.targets = records("targets")
        self.contexts = {row["pair"]: row["after"] for row in records("contexts")}
        require(
            [r["pair"] for r in self.rows] == [r["pair"] for r in self.targets]
            and len(self.rows) == len(self.contexts),
            "Dataset joins differ",
        )
        reviews = read(OUT / "semantic-reviews.json")
        self.review_ledger = []
        self.by_case = defaultdict(list)
        self.keep = {}
        self.natural = {k for k, row in self.cases.items() if row["corpus"] != "synthetic"}
        for i, (row, target) in enumerate(zip(self.rows, self.targets, strict=True)):
            case = row["case"]
            self.by_case[case].append(i)
            if row["keep"]:
                self.keep[case] = i
            if row["pair"] in reviews:
                review = reviews[row["pair"]]
                meta = self.cases[case]
                require(
                    review["case"] == case and meta["partition"] == review["partition"],
                    "Manual review crosses a frozen partition",
                )
                before = target["label"]
                if before == "uncertain":
                    target["label"] = review["label"]
                self.review_ledger.append(review | {"prior_audit": before, "used": target["label"]})
        require(self.keep.keys() == self.cases.keys(), "Missing keep option")
        self.options = {
            inv: {
                k: np.asarray([i for i in ix if inv in self.rows[i]["inventories"]], dtype=int)
                for k, ix in self.by_case.items()
            }
            for inv in INVENTORIES
        }
        self.case_indices = np.asarray([self.keep[row["case"]] for row in self.rows])
        self.partitions = {
            part: [cid for cid, meta in self.cases.items() if meta["partition"] == part]
            for part in ("training", "calibration")
        }
        train_families = {self.cases[k]["component"] for k in self.partitions["training"]}
        cal_families = {self.cases[k]["component"] for k in self.partitions["calibration"]}
        require(not train_families & cal_families, "Family leakage")
        self.train_folds = self.grouped_folds()

    def grouped_folds(self):
        by_origin = defaultdict(set)
        for case in self.partitions["training"]:
            by_origin[self.cases[case]["corpus"]].add(self.cases[case]["component"])
        split = {}
        for origin, keys in sorted(by_origin.items()):
            ordered = sorted(keys, key=lambda k: stable_id("iteration44-fold", origin, k))
            for i, key in enumerate(ordered):
                split.setdefault(key, i % 3)
        return split

    def weights(self, cases, y, sensitive):
        families = [self.cases[k]["component"] for k in cases]
        fam_counts = Counter(families)
        case_counts = Counter(cases)
        w = np.array(
            [
                1 / (fam_counts[f] ** 0.5 * case_counts[k] ** 0.5)
                for k, f in zip(cases, families, strict=True)
            ]
        )
        natural = np.array([k in self.natural for k in cases])
        for selector, mass in ((natural, 0.70), (~natural, 0.30)):
            if w[selector].sum():
                w[selector] *= mass / w[selector].sum()
        if sensitive:
            w *= np.where(y == 1, 3.5, np.where(y == 0, 1.8, 1.0))
        w /= w.sum()
        return w, families

    def train(self, kind, params, columns, sensitive, cases):
        groups, indices = [], []
        for cid in cases:
            new = [i for i in self.by_case[cid] if self.targets[i]["label"] in CLASSES]
            groups.append(list(range(len(indices), len(indices) + len(new))))
            indices.extend(new)
        selected = [self.rows[i]["case"] for i in indices]
        require(set(selected) <= set(self.partitions["training"]), "Attempted calibration fit")
        yid = np.array([CLASSES.index(self.targets[i]["label"]) for i in indices])
        w, families = self.weights(selected, yid, sensitive)
        model = fit(
            kind,
            params,
            self.x[np.ix_(indices, columns)],
            np.eye(3)[yid],
            w,
            families,
            groups,
            sensitive,
        )
        model.update(
            columns=columns,
            sensitive=sensitive,
            rows=len(indices),
            training_cases=len(cases),
            training_families=len(set(families)),
            class_counts=dict(Counter(self.targets[i]["label"] for i in indices)),
        )
        return model

    def predict(self, model, cases):
        idx = np.asarray([i for k in cases for i in self.by_case[k]], dtype=int)
        cols = model["columns"]
        matrix = predict(
            model, self.x[np.ix_(idx, cols)], self.x[np.ix_(self.case_indices[idx], cols)]
        )
        p = np.zeros((len(self.rows), 3))
        p[idx] = matrix
        return p

    def selections(self, p, cases, inventory, policy):
        penalty, margin, max_risk = policy
        utility = p[:, 0] - penalty * p[:, 1]
        allowed = p[:, 1] <= max_risk
        utility[~allowed] = -np.inf
        selection = {}
        for cid in cases:
            base = self.keep[cid]
            choices = self.options[inventory][cid]
            utility[base] = 0
            i = int(choices[np.argmax(utility[choices])])
            selection[cid] = i if i != base and utility[i] >= margin else base
        return selection

    def metrics(self, selections):
        result = defaultdict(Counter)
        for cid, i in selections.items():
            row = self.targets[i]
            original = self.targets[self.keep[cid]]["metrics"]
            observed = row["metrics"]
            any_change = i != self.keep[cid]
            for bucket in ("all", "natural" if cid in self.natural else "synthetic"):
                acc = result[bucket]
                acc["questions"] += 1
                if any_change:
                    acc["change"] += 1
                    acc[row["label"]] += 1
                for key in SUM_FIELDS:
                    acc[key] += observed[key]
                for key in ("complete", "latest", "both_states"):
                    if observed[key] is not None:
                        acc[key + "_n"] += 1
                        acc[key] += observed[key]
                        acc[key + "_gain"] += original[key] == 0 and observed[key] == 1
                        acc[key + "_loss"] += original[key] == 1 and observed[key] == 0
        return {k: dict(v) for k, v in result.items()}

    def upper(self, cases, inventory):
        reviewed = [i for k in cases for i in self.options[inventory][k] if i != self.keep[k]]
        recoverable = {}
        for cid in cases:
            candidates = [
                i for i in self.options[inventory][cid] if self.targets[i]["label"] == "beneficial"
            ]
            if candidates:
                recoverable[cid] = max(
                    candidates,
                    key=lambda i: (
                        self.targets[i]["metrics"]["gain"],
                        self.targets[i]["metrics"]["essential_support_gain"],
                        self.targets[i]["metrics"]["useful_background_gain"],
                    ),
                )
        return {
            "reviewed_or_unreviewed_options": len(reviewed),
            "unreviewed_options": sum(self.targets[i]["label"] == "uncertain" for i in reviewed),
            "known_beneficial_questions": len(recoverable),
            "natural_recoverable_required_questions": sum(
                cid in self.natural and self.targets[i]["metrics"]["gain"] > 0
                for cid, i in recoverable.items()
            ),
            "oracle": self.metrics({cid: recoverable.get(cid, self.keep[cid]) for cid in cases}),
        }


def ranking(row):
    def grade(bucket, key):
        return row["metrics"].get(bucket, {}).get(key, 0)

    loss = sum(
        grade("all", k)
        for k in ("loss", "broken", "essential_support_loss", "useful_background_loss")
    )
    return (
        -loss,
        grade("natural", "gain"),
        -grade("all", "uncertain"),
        grade("natural", "beneficial"),
        grade("all", "gain"),
        grade("natural", "useful_background_gain"),
        -grade("all", "harmful"),
    )


def search(data):
    train = data.partitions["training"]
    configs = [
        (kind, p, mode, columns)
        for kind, params in KINDS.items()
        for p, mode, columns in product(params, (False, True), ("base", "all"))
    ]
    ledger, winners = [], {}
    start = perf_counter_ns()
    with gzip.open(OUT / "development-models.jsonl.gz", "xt", encoding="utf-8") as stream:
        for no, (kind, settings, sensitive, features) in enumerate(configs, start=1):
            scores = {(inv, p): defaultdict(Counter) for inv, p in product(INVENTORIES, POLICIES)}
            for fold in range(3):
                learning = [
                    cid for cid in train if data.train_folds[data.cases[cid]["component"]] != fold
                ]
                learning_set = set(learning)
                validation = [cid for cid in train if cid not in learning_set]
                fit_start = perf_counter_ns()
                model = data.train(kind, settings, MODEL_FEATURES[features], sensitive, learning)
                fit_time = (perf_counter_ns() - fit_start) / 1e6
                stream.write(
                    json.dumps({"config": no, "fold": fold, "fit_ms": fit_time, "model": model})
                    + "\n"
                )
                predictions = data.predict(model, validation)
                for (inv, policy), tally in scores.items():
                    selection = data.selections(predictions, validation, inv, policy)
                    for bucket, metrics in data.metrics(selection).items():
                        tally[bucket].update(metrics)
            for (inv, policy), metric in scores.items():
                entry = {
                    "config": no,
                    "kind": kind,
                    "settings": settings,
                    "sensitive": sensitive,
                    "feature_set": features,
                    "inventory": inv,
                    "policy": policy,
                    "metrics": {bucket: dict(value) for bucket, value in metric.items()},
                }
                ledger.append(entry)
                if inv != "reviewer" and (
                    kind not in winners or ranking(entry) > ranking(winners[kind])
                ):
                    winners[kind] = entry
            print(f"CV configuration {no}/{len(configs)} {kind}", flush=True)
    return ledger, winners, (perf_counter_ns() - start) / 1e9


def summarize_resources(model, data, cases, inventory, policy):
    elapsed = []
    for cid in cases:
        choices = data.options[inventory][cid]
        cols = model["columns"]
        begin = perf_counter_ns()
        scores = predict(
            model, data.x[np.ix_(choices, cols)], data.x[np.ix_(data.case_indices[choices], cols)]
        )
        scores[:, 0] -= policy[0] * scores[:, 1]
        scores[np.asarray(scores[:, 1] > policy[2]), 0] = -np.inf
        scores[choices == data.keep[cid], 0] = 0
        np.argmax(scores[:, 0])
        elapsed.append((perf_counter_ns() - begin) / 1e6)
    return {
        "median_ms": median(elapsed),
        "p95_ms": sorted(elapsed)[ceil(0.95 * len(elapsed)) - 1],
        "max_ms": max(elapsed),
    }


def fit_frozen(data, spec, cases):
    start = perf_counter_ns()
    model = data.train(
        spec["kind"],
        spec["settings"],
        MODEL_FEATURES[spec["feature_set"]],
        spec["sensitive"],
        cases,
    )
    return model, (perf_counter_ns() - start) / 1e6


def replay_direct(data, rows, reuse_models=False):
    """Train a fixed direct bundle score and replay the existing assembler."""
    suite, original, _, _, _, _, _ = load_data()
    refs = reference_annotations()
    calibration = data.partitions["calibration"]
    training = data.partitions["training"]
    known = [r for r in rows if r["label"] in CLASSES]
    bycase = defaultdict(list)
    for row in rows:
        bycase[row["case"]].append(row)
    raw = dict(raw_contexts(set(data.cases)))

    def fit_bundle(cases):
        replace = set(cases)
        usable = [r for r in known if r["case"] in replace]
        y = np.array([CLASSES.index(r["label"]) for r in usable])
        w, families = data.weights([r["case"] for r in usable], y, True)
        return fit(
            "linear",
            (0.15,),
            np.asarray([r["x"] for r in usable]),
            np.eye(3)[y],
            w,
            families,
            [],
            True,
        )

    def replay(model, cases):
        results = []
        for cid in cases:
            ctx = SelectionContext(raw[cid])
            ev = Evidence(suite[cid], original[cid], ctx.ordered(ctx.baseline), refs)
            offers = bycase[cid]
            chosen = ctx.baseline
            if offers:
                x = np.asarray([r["x"] for r in offers])
                p = predict(model, x)
                priority = {
                    r["seed"]: float(good - 3 * risk)
                    for r, (good, risk, _) in zip(offers, p, strict=True)
                    if risk <= 0.40
                }
                if max(priority.values(), default=0) >= 0.08:
                    bundles = []
                    for head, edges in ctx.case["bundles"]:
                        bundles.append(
                            Bundle(
                                Source(ctx.sequence[head], ctx.messages[head]),
                                tuple(
                                    Expansion(
                                        Source(ctx.sequence[k], ctx.messages[k]),
                                        reason,
                                        {"archived_graph": True}
                                        if reason == "possible_continuation"
                                        else None,
                                    )
                                    for k, reason in edges
                                ),
                                (),
                            )
                        )
                    if bundles:
                        bundles.sort(key=lambda b: -priority.get(b.seed.message.id, -1.0))
                        result = assemble_provenance(
                            ctx.question,
                            bundles,
                            6000,
                            measure=char_measure(ctx.question, available_sources(bundles)),
                        )
                        attempt = frozenset(m.id for m in result.evidence)
                        if structural_ok(ctx, attempt):
                            chosen = attempt
            # Verify real serialization and dependencies even for an unjudged direct context.
            checked = ev.compare(ctx.ordered(chosen))
            results.append(
                {
                    "case": cid,
                    "changed": chosen != ctx.baseline,
                    "after": ctx.ordered(chosen),
                    "metrics": measure(ev, ctx, chosen),
                    "verified_context_sha256": checked["context_sha256"],
                }
            )
        return results

    dev = []
    for fold in range(3):
        left = [k for k in training if data.train_folds[data.cases[k]["component"]] != fold]
        excluded = set(left)
        right = [k for k in training if k not in excluded]
        path = OUT / f"direct-fold-{fold}.json"
        model = read(path) if reuse_models else fit_bundle(left)
        if not reuse_models:
            fixed(path, model)
        dev.extend(replay(model, right))
    path = OUT / "direct-model.json"
    model = read(path) if reuse_models else fit_bundle(training)
    if not reuse_models:
        fixed(path, model)
    calibration_rows = replay(model, calibration)
    return {
        "development": dev,
        "calibration": calibration_rows,
        "note": "Changed direct contexts not matching reviewed replacements remain unreviewed.",
    }


def exact_calibration(data, selected):
    cases, originals, _, _, _, _, _ = load_data()
    refs = reference_annotations()
    result = []
    for cid, i in selected.items():
        baseline = data.contexts[data.rows[data.keep[cid]]["pair"]]
        proposal = data.contexts[data.rows[i]["pair"]]
        checked = Evidence(cases[cid], originals[cid], baseline, refs).compare(proposal)
        published = data.targets[i]["metrics"]
        require(
            checked["hits_gained"] == published["gain"]
            and checked["hits_lost"] == published["loss"]
            and checked["chars"] == published["chars"]
            and checked["new_broken_dependencies"] == published["broken"],
            "Serialized calibration result does not match score-time audit",
        )
        result.append(
            {
                "case": cid,
                "pair": data.rows[i]["pair"],
                "evaluation": checked,
                "label": data.targets[i]["label"],
            }
        )
    return result


def gate(metrics, bound):
    natural = metrics.get("natural", {})
    all_cases = metrics["all"]
    return natural.get("gain", 0) >= bound and not any(
        all_cases.get(k, 0)
        for k in (
            "loss",
            "broken",
            "essential_support_loss",
            "useful_background_loss",
            "uncertain",
            "harmful",
        )
    )


def main():
    data = Data()
    fixed(
        OUT / "program.json",
        {
            "protocol_sha256": digest(Path("docs/ITERATION44_PROTOCOL.md")),
            "sources": {
                p.name: digest(p)
                for p in (
                    Path(__file__),
                    Path(__file__).with_name("iteration44_models.py"),
                    Path(__file__).with_name("iteration44_data.py"),
                )
            },
            "data": read(OUT / "data-pins.json"),
            "review": digest(OUT / "semantic-reviews.json"),
            "families": data.train_folds,
            "features": list(FEATURES) + list(ADDED_FEATURES),
            "models": KINDS,
            "policies": POLICIES,
            "inventories": INVENTORIES,
            "feature_sets": MODEL_FEATURES,
            "split_candidates_per_feature": 18,
            "correlated_pair_sample_per_class_per_question": 3,
        },
    )
    fixed(OUT / "semantic-review-ledger.json", data.review_ledger)
    ledger, winners, cv_seconds = search(data)
    fixed(OUT / "development-ledger.json", ledger)
    fixed(OUT / "frozen-winners.json", winners)
    training = data.partitions["training"]
    calibration = data.partitions["calibration"]
    upper = {key: data.upper(calibration, key) for key in INVENTORIES}
    baseline = data.metrics({cid: data.keep[cid] for cid in calibration})
    results = {}
    receipts = {}
    for kind, winner in winners.items():
        model, elapsed = fit_frozen(data, winner, training)
        path = OUT / f"model-{kind}.json"
        fixed(path, model)
        predictions = data.predict(model, calibration)
        result, detailed = {}, {}
        for inv in INVENTORIES:
            selected = data.selections(predictions, calibration, inv, winner["policy"])
            result[inv] = data.metrics(selected)
            detailed[inv] = exact_calibration(data, selected)
        receipts[kind] = detailed
        results[kind] = {
            "metrics": result,
            "fit_ms": elapsed,
            "bytes": path.stat().st_size,
            "selection": summarize_resources(
                model, data, calibration, winner["inventory"], winner["policy"]
            ),
        }
        print(f"Frozen {kind} model evaluated on all inventories.", flush=True)
    fixed(OUT / "calibration-receipts.json", receipts)
    best = max(winners.values(), key=ranking)
    chosen_kind, inv, policy = best["kind"], best["inventory"], best["policy"]
    extensions = {}
    saved = read(DATA / "learning-curve-components.json")
    for variant, features in product(("feature",), MODEL_FEATURES):
        spec = best | {"feature_set": features}
        model, elapsed = fit_frozen(data, spec, training)
        fixed(OUT / f"ablation-{features}.json", model)
        scores = data.selections(data.predict(model, calibration), calibration, inv, policy)
        extensions[variant + "/" + features] = {
            "fit_ms": elapsed,
            "measures": data.metrics(scores),
            "receipts": exact_calibration(data, scores),
        }
    for fraction, family_ids in saved.items():
        portion = [cid for cid in training if data.cases[cid]["component"] in set(family_ids)]
        model, elapsed = fit_frozen(data, best, portion)
        fixed(OUT / f"curve-{fraction}.json", model)
        selected = data.selections(data.predict(model, calibration), calibration, inv, policy)
        extensions[f"curve/{fraction}"] = {
            "fit_ms": elapsed,
            "measures": data.metrics(selected),
            "receipts": exact_calibration(data, selected),
        }
    fixed(OUT / "fixed-model-analyses.json", extensions)
    tracemalloc.start()
    try:
        chosen = read(OUT / f"model-{chosen_kind}.json")
        summarize_resources(chosen, data, calibration, inv, policy)
        _, selection_peak = tracemalloc.get_traced_memory()
    finally:
        tracemalloc.stop()
    memory = psutil.Process().memory_info()
    direct = replay_direct(data, records("bundle-pairs"))
    fixed(OUT / "direct-replay.json", direct)
    bound = max(2, ceil(0.20 * upper[inv]["natural_recoverable_required_questions"]))
    gates = {
        kind: gate(
            results[kind]["metrics"][entry["inventory"]],
            max(
                2, ceil(0.20 * upper[entry["inventory"]]["natural_recoverable_required_questions"])
            ),
        )
        for kind, entry in winners.items()
    }
    fixed(
        OUT / "summary.json",
        {
            "baseline": baseline,
            "inventory_upper": upper,
            "frozen_models": results,
            "search_cells": len(ledger),
            "cv_seconds": cv_seconds,
            "winner": best,
            "best_calibration_minimum": bound,
            "calibration_gate": gates,
            "reserve_status": "unopened",
            "selection_traced_peak_bytes": selection_peak,
            "pre_direct_runner_rss": memory.rss,
            "peak_runner_rss": getattr(psutil.Process().memory_info(), "peak_wset", memory.rss),
            "reviews": {
                part: dict(
                    Counter(
                        item["used"] for item in data.review_ledger if item["partition"] == part
                    )
                )
                for part in ("training", "calibration")
            },
        },
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", nargs="?", choices=("run", "verify-direct"), default="run")
    if parser.parse_args().stage == "verify-direct":
        models = [OUT / f"direct-fold-{i}.json" for i in range(3)] + [OUT / "direct-model.json"]
        before = {p.name: digest(p) for p in models}
        result = replay_direct(Data(), records("bundle-pairs"), reuse_models=True)
        require(before == {p.name: digest(p) for p in models}, "Frozen direct models changed")
        fixed(
            OUT / "direct-replay-corrected.json",
            result
            | {
                "archived_models": before,
                "implementation": digest(Path(__file__)),
                "supersedes_receipt_sha256": digest(OUT / "direct-replay.json"),
                "correction": "Restore archived possible_continuation edges to the graph phase.",
            },
        )
        print("Replayed direct assembly with the same four frozen models.", flush=True)
    else:
        main()
