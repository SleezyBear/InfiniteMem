"""Train and cross-validate content-only sufficiency heads on real stock contexts.

Each row is derived from the stock Compression actually delivered, never from a
truncated first-k prefix.  Complete and incomplete stocks are both represented:
the stock head learns preservation, the witness/complete heads learn recovery,
and the removal head learns which delivered originals are load-bearing.
"""

import argparse
import json
import sqlite3
from collections import Counter, defaultdict
from contextlib import closing
from types import SimpleNamespace

import numpy as np

from llm_memory_lab.semantic import MiniLM
from research.context_development.compact import Edits, Model
from research.context_development.data import OUT
from research.context_development.evaluate import score
from research.context_development.fixture_eval import arm_meter, frame_bank
from research.context_development.fixtures import load_fixture
from research.context_development.semantic_features import SemanticFeatures
from research.context_development.unified import (
    STOCK_MODEL,
    Heads,
    apply_case,
    candidate_matrix,
    gate_vector,
    option_units,
    prepare,
    stock_stats,
)
from research.context_interaction.model import Network, sigmoid
from research.context_interaction.tokens import TokenMemory
from research.context_repair.tools.compact_tokenizer import CompactCapacity
from research.context_selection.data import write
from research.context_selection.train import Cache
from research.context_selector.data import witnesses


def rows_for_case(case, frame, bank, stock, semantic, limit=32):
    groups = [set(g) for g in witnesses(case)]
    evidence = set().union(*groups) if groups else set()
    stock_ids = {frame.history[i].id for i in stock}
    complete = any(group <= stock_ids for group in groups)
    options = []
    edits = Edits(frame, bank)
    for unit in option_units(frame):
        option = frozenset(unit - stock)
        if not option:
            continue
        options.append(option)
    option_ids = [{frame.history[i].id for i in option} for option in options]
    contains = np.asarray([float(bool(ids & evidence)) for ids in option_ids], dtype="f")
    if limit and len(options) > limit:
        positive = {int(k) for k in np.flatnonzero(contains > 0.5)}
        cos = semantic.cosines(frame.question.text, frame.history)
        ranked = sorted(
            range(len(options)),
            key=lambda k: (-max(float(cos[i]) for i in options[k]), min(options[k])),
        )[:limit]
        keep = sorted(positive | set(ranked))
        options = [options[k] for k in keep]
        option_ids = [option_ids[k] for k in keep]
        contains = contains[keep]
    if options:
        x_candidate = candidate_matrix(frame_scope(edits, stock), stock, options, semantic)
        completes = np.asarray(
            [float(any(group <= stock_ids | ids for group in groups)) for ids in option_ids],
            dtype="f",
        )
        if complete:
            completes[:] = -1
        positive = np.flatnonzero(contains > 0.5)
        negative = np.flatnonzero(contains <= 0.5)
        pairs = np.asarray(
            [(int(p), int(n)) for p in positive for n in negative[:12]],
            dtype=np.int32,
        ).reshape(-1, 2)
    else:
        x_candidate = np.zeros((0, 0), dtype="f")
        contains = completes = np.zeros(0, dtype="f")
        pairs = np.zeros((0, 2), dtype=np.int32)
    if stock:
        scope = frame_scope(edits, stock)
        x_stock_unit = candidate_matrix(
            scope,
            stock,
            [frozenset([i]) for i in sorted(stock)],
            semantic,
            roles=True,
        )
        x_remove = candidate_matrix(
            scope,
            stock,
            [frozenset([i]) for i in sorted(stock)],
            semantic,
            roles=False,
        )
        protect = []
        for i in sorted(stock):
            identity = frame.history[i].id
            breaks = complete and not any(group <= (stock_ids - {identity}) for group in groups)
            protect.append(float(identity in evidence or breaks))
        y_remove = np.asarray(protect, dtype="f")
        x_stock = stock_stats(scope, stock, semantic)
    else:
        x_stock_unit = np.zeros((0, 0), dtype="f")
        x_remove = np.zeros((0, 0), dtype="f")
        y_remove = np.zeros(0, dtype="f")
        x_stock = None
    return {
        "x_candidate": x_candidate,
        "witness": contains,
        "complete": completes,
        "pairs": pairs,
        "x_remove": x_remove,
        "remove": y_remove,
        "x_stock": x_stock,
        "x_stock_unit": x_stock_unit,
        "stock": np.asarray([float(complete)], dtype="f"),
        "evidence_in_pool": float(bool(evidence) and evidence <= set(frame.ids)),
    }


def frame_units(frame):
    return [frame.closure((i,)) for i in range(len(frame.history))]


def frame_scope(edits, stock):
    from research.context_development.compact import Scope

    return Scope(edits, focused=True)


def collect(cases, fixtures, semantic, packets, cache, arm, dataset):
    rows = []
    for number, case in enumerate(cases, 1):
        record = fixtures.get(case["case_id"])
        if record is None:
            continue
        frame, bank, _ = frame_bank(case, record, cache, packets)
        stock = frozenset(frame.ids[m] for m in record["base" if arm == "characters" else "full"])
        rows.append(
            {
                "case_id": case["case_id"],
                "family": case["family"],
                "arm": arm,
                "dataset": dataset,
                **rows_for_case(case, frame, bank, stock, semantic),
            }
        )
        if number % 10 == 0:
            print("collected", arm, number, flush=True)
    return rows


def fit_head(rows, x_key, y_key, seed, hidden=64, epochs=180, use_pairs=False):
    selected = [r for r in rows if np.size(r[x_key])]
    x = np.concatenate([np.atleast_2d(r[x_key]) for r in selected]).astype("f")
    y = np.concatenate([np.asarray(r[y_key]).reshape(-1) for r in selected])
    y = y.reshape(-1, 1).astype("f")
    positive = y[:, 0] > 0.5
    weights = np.where(positive, 1 / max(1, positive.sum()), 1 / max(1, (~positive).sum()))
    counts = Counter(r["dataset"] for r in selected)
    mass = np.asarray([1 / np.sqrt(max(1, counts[r["dataset"]])) for r in selected], dtype="f")
    mass /= max(1e-8, float(mass.mean()))
    repeats = [len(np.atleast_2d(r[x_key])) for r in selected]
    weights = weights * np.repeat(mass, repeats)
    network = Network.create(x, 1, seed, hidden=hidden)
    match = ()
    if use_pairs:
        if x_key == "x_stock":
            positive = np.flatnonzero(y[:, 0] > 0.5)
            negative = np.flatnonzero(y[:, 0] <= 0.5)
            match = np.asarray(
                [(int(p), int(n)) for p in positive for n in negative[:16]],
                dtype=np.int32,
            ).reshape(-1, 2)
        else:
            placed = 0
            parts = []
            for row in rows:
                count = len(row[x_key])
                if count:
                    parts.append(row["pairs"] + placed)
                    placed += count
            match = np.concatenate(parts) if parts else np.zeros((0, 2), int)
    network.fit(x, y, epochs, weights.astype("f"), match=match)
    return network


def fit_gate(rows, witness, complete, seed, hidden=8, epochs=240, gate_datasets=None):
    holder = SimpleNamespace(witness=Model(witness), complete=Model(complete))
    dimension = witness.first.shape[0]
    features, labels, datasets = [], [], []
    for row in rows:
        if gate_datasets is not None and row["dataset"] not in gate_datasets:
            continue
        if row["x_stock"] is None:
            continue
        units = row["x_stock_unit"]
        candidates = row["x_candidate"]
        if not np.size(units):
            units = np.zeros((0, dimension), "f")
        if not np.size(candidates):
            candidates = np.zeros((0, dimension), "f")
        features.append(gate_vector(row["x_stock"], units, candidates, holder))
        labels.append(float(row["stock"][0]))
        datasets.append(row["dataset"])
    x = np.asarray(features, dtype="f")
    y = np.asarray(labels, dtype="f").reshape(-1, 1)
    positive = y[:, 0] > 0.5
    weights = np.where(positive, 1 / max(1, positive.sum()), 1 / max(1, (~positive).sum()))
    pairs = np.asarray(
        [
            (int(p), int(n))
            for p in np.flatnonzero(positive)
            for n in np.flatnonzero(~positive)[:16]
        ],
        dtype=np.int32,
    ).reshape(-1, 2)
    network = Network.create(x, 1, seed, hidden=hidden)
    network.fit(x, y, epochs, weights.astype("f"), match=pairs)
    return network


def stacks(rows):
    def cat(key):
        values = [r[key] for r in rows if len(r[key])]
        return np.concatenate(values) if values else np.zeros((0, 0), "f")

    return {
        "x_candidate": cat("x_candidate"),
        "witness": cat("witness"),
        "complete": cat("complete"),
        "x_remove": cat("x_remove"),
        "remove": cat("remove"),
        "x_stock": np.asarray(
            [r["x_stock"] for r in rows if r["x_stock"] is not None], dtype="f"
        ).reshape(-1, next((len(r["x_stock"]) for r in rows if r["x_stock"] is not None), 0)),
        "stock": np.asarray([r["stock"] for r in rows if r["x_stock"] is not None], dtype="f"),
    }


def auc(score, label):
    order = np.argsort(score, kind="stable")
    ranks = np.empty(len(score), dtype="f")
    ranks[order] = np.arange(len(score), dtype="f")
    positive = label > 0.5
    npos = int(positive.sum())
    nneg = len(label) - npos
    if not npos or not nneg:
        return None
    return float((ranks[positive].sum() - npos * (npos - 1) / 2) / (npos * nneg))


def head_report(network, x, y):
    if not len(x):
        return {}
    score = sigmoid(network.forward(x)[0])[:, 0]
    positive = y[:, 0] > 0.5
    return {
        "rows": len(y),
        "positive": int(positive.sum()),
        "auc": auc(score, y[:, 0]),
        "accuracy": float(((score > 0.5) == positive).mean()),
        "mean_positive": float(score[positive].mean()) if positive.any() else None,
        "mean_negative": float(score[~positive].mean()) if (~positive).any() else None,
    }


def evaluate_rows(rows, meta, networks, variants):
    capacity = CompactCapacity()
    heads = Heads(
        Model(networks["witness"]),
        Model(networks["complete"]),
        Model(networks["remove"]),
        Model(networks["stock"]),
    )
    totals = defaultdict(
        lambda: {"cases": 0, "before_complete": 0, "complete": 0, "gains": 0, "losses": 0}
    )
    grouped = defaultdict(list)
    for row in rows:
        grouped[row["dataset"]].append(row)
    for label, group in grouped.items():
        if meta[label][0] is None:
            continue
        cases, fixtures, semantic, stem = meta[label]
        diagnostics = OUT / "diagnostics"
        with (
            closing(sqlite3.connect(diagnostics / f"{stem}-tokens.sqlite3")) as tdb,
            closing(sqlite3.connect(diagnostics / f"{stem}-pooled.sqlite3")) as pdb,
        ):
            packets = TokenMemory(tdb)
            cache = Cache(pdb, packets)
            for row in group:
                case = cases[row["case_id"]]
                record = fixtures[case["case_id"]]
                frame, bank, _ = frame_bank(case, record, cache, packets)
                stock_ids = record["base"] if row["arm"] == "characters" else record["full"]
                stock = frozenset(frame.ids[m] for m in stock_ids if m in frame.ids)
                count, limit = arm_meter(frame, capacity, row["arm"])
                prepared = prepare(
                    frame,
                    bank,
                    stock_ids,
                    count,
                    limit,
                    semantic,
                    heads,
                    candidate_limit=128,
                )
                outcome = {
                    "stock": [frame.history[i].id for i in sorted(stock)],
                    "moves": [],
                    "pool": [m.id for m in frame.history],
                    "contextual_assessments": 0,
                }
                for variant in variants:
                    options = {k: v for k, v in variant.items() if k != "name"}
                    selected, _ = apply_case(prepared, heads, semantic, count, limit, **options)
                    outcome["selected"] = [frame.history[i].id for i in sorted(selected)]
                    result = score(case, outcome)
                    key = f"{variant['name']}:{row['dataset']}:{row['arm']}"
                    totals[key]["cases"] += 1
                    for field in ("before_complete", "complete", "gains", "losses"):
                        totals[key][field] += int(result[field])
    return dict(totals)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--personamem", default="personamem-development")
    parser.add_argument("--halumem", default=None)
    parser.add_argument("--locomo", default=None)
    parser.add_argument("--archive", action="store_true")
    parser.add_argument("--previous", default=None)
    parser.add_argument("--fresh", default=None)
    parser.add_argument(
        "--gate-datasets",
        default="personamem,halumem,locomo,archive",
        help="datasets allowed to supervise the sufficiency gate",
    )
    parser.add_argument("--name", default="unified")
    args = parser.parse_args()
    datasets = []
    if args.personamem:
        datasets.append(("personamem", args.personamem, "personamem-semantic.npz"))
    if args.halumem:
        datasets.append(("halumem", args.halumem, "halumem-semantic.npz"))
    if args.locomo:
        datasets.append(("locomo", args.locomo, "locomo-semantic.npz"))
    if args.previous:
        datasets.append(("previous", args.previous, "semantic-test.npz"))
    if args.fresh:
        datasets.append(("fresh", args.fresh, "semantic-test.npz"))
    gate_datasets = {x.strip() for x in args.gate_datasets.split(",") if x.strip()}
    collected = defaultdict(list)
    meta = {}
    shared_encoder = MiniLM()
    for label, cases_name, semantic_name in datasets:
        cases = json.loads((OUT / f"{cases_name}.json").read_text(encoding="utf-8"))
        if label in {"previous", "fresh"}:
            for case in cases:
                case["family"] = label
        fixtures = load_fixture(cases_name)
        if not fixtures:
            raise ValueError(f"no fixture for {cases_name}")
        semantic = SemanticFeatures(OUT / "diagnostics" / semantic_name, model=shared_encoder)
        diagnostics = OUT / "diagnostics"
        stem = "locomo-all" if cases_name.startswith("locomo-all") else cases_name.split("-")[0]
        meta[label] = ({c["case_id"]: c for c in cases}, fixtures, semantic, stem)
        with (
            closing(sqlite3.connect(diagnostics / f"{stem}-tokens.sqlite3")) as tdb,
            closing(sqlite3.connect(diagnostics / f"{stem}-pooled.sqlite3")) as pdb,
        ):
            packets = TokenMemory(tdb)
            cache = Cache(pdb, packets)
            for arm in ("characters", "matched-tokens"):
                collected[label].extend(
                    collect(cases, fixtures, semantic, packets, cache, arm, label)
                )
        semantic.save()
    if args.archive:
        from research.context_development.archive import replay

        semantic = SemanticFeatures(
            OUT / "diagnostics" / "archive-semantic.npz", model=shared_encoder
        )
        for case, frame, bank, base, full in replay(set()):
            for arm, stock_ids in (
                ("characters", base),
                ("matched-tokens", full),
            ):
                stock = frozenset(frame.ids[m] for m in stock_ids if m in frame.ids)
                collected["archive"].append(
                    {
                        "case_id": case["case_id"],
                        "family": "archive",
                        "arm": arm,
                        "dataset": "archive",
                        **rows_for_case(case, frame, bank, stock, semantic),
                    }
                )
        semantic.save()
        meta["archive"] = (None, None, semantic, None)
    families = sorted({r["family"] for rows in collected.values() for r in rows})
    print("families", families, "rows", {k: len(v) for k, v in collected.items()}, flush=True)
    folds = {}
    for held in families:
        training = []
        validation = []
        for rows in collected.values():
            training.extend(r for r in rows if r["family"] != held)
            validation.extend(r for r in rows if r["family"] == held)
        pieces = stacks(training)
        if not len(pieces["x_candidate"]) or not len(pieces["x_stock"]):
            continue
        witness = fit_head(training, "x_candidate", "witness", 901, use_pairs=True)
        complete = fit_head(training, "x_candidate", "complete", 902, use_pairs=True)
        remove = fit_head(training, "x_remove", "remove", 903)
        stock = fit_gate(
            training, witness, complete, 904, gate_datasets=gate_datasets
        )
        valid = stacks(validation)
        visible = {
            "witness": (valid["x_candidate"], valid["witness"]),
            "complete": (valid["x_candidate"], valid["complete"]),
            "remove": (valid["x_remove"], valid["remove"]),
        }
        report = {
            "held_out": held,
            "validation_rows": len(valid["x_candidate"]),
            "heads": {
                name: head_report(
                    {"witness": witness, "complete": complete, "remove": remove, "stock": stock}[
                        name
                    ],
                    x.reshape(len(x), -1) if np.asarray(x).ndim == 1 else x,
                    y.reshape(-1, 1) if np.asarray(y).ndim == 1 else y,
                )
                for name, (x, y) in visible.items()
                if np.size(x)
            },
        }
        folds[held] = report
        report["selector"] = evaluate_rows(
            validation,
            meta,
            {
                "witness": witness,
                "complete": complete,
                "remove": remove,
                "stock": stock,
            },
            [
                {"name": "witness"},
                {"name": "sem-t20", "mode": "semantic", "gate_threshold": 0.20},
                {"name": "sem-t50", "mode": "semantic", "gate_threshold": 0.50},
                {
                    "name": "sem8-t20",
                    "mode": "semantic",
                    "gate_threshold": 0.20,
                    "semantic_top": 8,
                    "max_edits": 8,
                },
                {
                    "name": "sem8-t50",
                    "mode": "semantic",
                    "gate_threshold": 0.50,
                    "semantic_top": 8,
                    "max_edits": 8,
                },
            ],
        )
        print(report, flush=True)
    # Final heads on all development rows.
    rows = [r for group in collected.values() for r in group]
    if not rows:
        raise ValueError("no training rows")
    pieces = stacks(rows)
    witness = fit_head(rows, "x_candidate", "witness", 901, use_pairs=True)
    complete = fit_head(rows, "x_candidate", "complete", 902, use_pairs=True)
    remove = fit_head(rows, "x_remove", "remove", 903)
    stock = fit_gate(rows, witness, complete, 904, gate_datasets=gate_datasets)
    for path, network in (
        (OUT / "unified-witness.npz", witness),
        (OUT / "unified-complete.npz", complete),
        (OUT / "unified-remove.npz", remove),
        (STOCK_MODEL, stock),
    ):
        np.savez_compressed(path, **vars(network))
    write(
        OUT / f"{args.name}-receipt.json",
        {
            "families": families,
            "rows": {k: len(v) for k, v in collected.items()},
            "candidate_rows": int(len(pieces["x_candidate"])),
            "removal_rows": int(len(pieces["x_remove"])),
            "stock_rows": int(len(pieces["x_stock"])),
            "witness_positive": int((pieces["witness"] > 0.5).sum()),
            "complete_positive": int((pieces["complete"] > 0.5).sum()),
            "remove_positive": int((pieces["remove"] > 0.5).sum()),
            "stock_positive": int((pieces["stock"] > 0.5).sum()),
            "folds": folds,
            "answering_calls": 0,
        },
    )
    print("trained", flush=True)


if __name__ == "__main__":
    main()
