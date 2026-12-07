"""Collective set-completeness verifier trained on genuine stock perturbations."""

import argparse
import json
import sqlite3
from contextlib import closing
from types import SimpleNamespace

import numpy as np

from research.context_development.archive import replay
from research.context_development.compact import Edits, Model, Scope
from research.context_development.data import OUT
from research.context_development.fixture_eval import arm_meter, frame_bank
from research.context_development.fixtures import load_fixture
from research.context_development.semantic_features import SemanticFeatures
from research.context_development.unified import (
    Heads,
    apply_case,
    candidate_matrix,
    facet_features,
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


def set_vector(scope, ids, semantic, witness, complete):
    ids = frozenset(ids)
    stats = stock_stats(scope, ids, semantic)
    units = candidate_matrix(
        scope, ids, [frozenset([i]) for i in sorted(ids)], semantic, roles=True
    )
    holder = SimpleNamespace(witness=Model(witness), complete=Model(complete))
    return np.concatenate(
        (
            gate_vector(stats, units, np.zeros((0, units.shape[1]), "f"), holder),
            facet_features(scope, ids, semantic),
        )
    )


def rows_for_set(case, frame, bank, stock, semantic, witness, complete):
    groups = [set(g) for g in witnesses(case)]
    stock = frozenset(stock)
    scope = Scope(Edits(frame, bank), focused=True)
    stock_vector = set_vector(scope, stock, semantic, witness, complete)

    def complete_set(ids):
        identities = {frame.history[i].id for i in ids}
        return any(group <= identities for group in groups)

    stock_complete = complete_set(stock)
    rows = []

    def add(ids):
        if not ids:
            return
        label = complete_set(ids)
        if label == stock_complete:
            return
        alternate = set_vector(scope, ids, semantic, witness, complete)
        rows.append(
            {
                "x": np.concatenate(
                    (stock_vector, alternate, alternate - stock_vector)
                ).astype("f"),
                "y": np.asarray([float(label)]),
            }
        )

    evidence = set().union(*groups) if groups else set()
    for i in sorted(stock):
        identity = frame.history[i].id
        if identity in evidence:
            add(stock - {i})
    options = [option for option in option_units(frame) if option - stock]
    cos = semantic.cosines(frame.question.text, frame.history)
    options = sorted(
        options, key=lambda option: (-max(float(cos[i]) for i in option), min(option))
    )[:16]
    for option in options:
        add(stock | option)
    for group in groups[:4]:
        indices = {frame.ids[m] for m in group if m in frame.ids}
        if not indices:
            continue
        add(indices)
        add(stock | indices)
        for i in sorted(indices):
            add(indices - {i})
    return rows


def proposal_row(case, frame, bank, stock, semantic, heads, count, limit):
    prepared = prepare(
        frame, bank, stock, count, limit, semantic, heads, candidate_limit=128
    )
    if not prepared.options:
        return None
    priority = 0.4 * prepared.witness + 0.2 * prepared.complete + 0.4 * prepared.sem
    accept = np.maximum(prepared.witness, prepared.sem)
    selected, _ = apply_case(
        prepared,
        heads,
        semantic,
        count,
        limit,
        mode="witness",
        max_edits=8,
        gate_threshold=0.75 if limit <= 6000 else 1.10,
        protect_threshold=0.50,
        verify=False,
        safe_gate=0.0,
        priority_scores=priority,
        accept_scores=accept,
        old_protect=limit > 6000,
    )
    groups = [set(g) for g in witnesses(case)]
    stock_complete = any(
        group <= {frame.history[i].id for i in stock} for group in groups
    )
    selected_complete = any(
        group <= {frame.history[i].id for i in selected} for group in groups
    )
    if selected_complete == stock_complete:
        return None
    scope = Scope(Edits(frame, bank), focused=True)
    stock_vector = set_vector(
        scope, stock, semantic, heads.witness.network, heads.complete.network
    )
    selected_vector = set_vector(
        scope,
        selected,
        semantic,
        heads.witness.network,
        heads.complete.network,
    )
    rows = [
        {
            "x": np.concatenate(
                (stock_vector, selected_vector, selected_vector - stock_vector)
            ).astype("f"),
            "y": np.asarray([float(selected_complete)]),
        }
    ]
    if selected_complete:
        chosen = {frame.history[i].id for i in selected}
        for group in groups:
            for identity in group & chosen:
                index = frame.ids[identity]
                without = frozenset(selected) - {index}
                if any(g <= {frame.history[i].id for i in without} for g in groups):
                    continue
                vector = set_vector(
                    scope,
                    without,
                    semantic,
                    heads.witness.network,
                    heads.complete.network,
                )
                rows.append(
                    {
                        "x": np.concatenate(
                            (stock_vector, vector, vector - stock_vector)
                        ).astype("f"),
                        "y": np.asarray([0.0]),
                    }
                )
                break
    return rows


def collect_from_dataset(name, semantic_name):
    cases = json.loads((OUT / f"{name}.json").read_text(encoding="utf-8"))
    fixtures = load_fixture(name)
    semantic = SemanticFeatures(OUT / "diagnostics" / semantic_name)
    heads = Heads.load()
    capacity = CompactCapacity()
    witness, complete = heads.witness.network, heads.complete.network
    diagnostics = OUT / "diagnostics"
    stem = "locomo-all" if name.startswith("locomo-all") else name.split("-")[0]
    rows = []
    with (
        closing(sqlite3.connect(diagnostics / f"{stem}-tokens.sqlite3")) as tdb,
        closing(sqlite3.connect(diagnostics / f"{stem}-pooled.sqlite3")) as pdb,
    ):
        packets = TokenMemory(tdb)
        cache = Cache(pdb, packets)
        for case in cases:
            record = fixtures.get(case["case_id"])
            if not record:
                continue
            frame, bank, _ = frame_bank(case, record, cache, packets)
            for arm, key in (("characters", "base"), ("matched-tokens", "full")):
                stock = frozenset(frame.ids[m] for m in record[key] if m in frame.ids)
                rows.extend(
                    rows_for_set(case, frame, bank, stock, semantic, witness, complete)
                )
                count, limit = arm_meter(frame, capacity, arm)
                proposal = proposal_row(
                    case,
                    frame,
                    bank,
                    stock,
                    semantic,
                    Heads(Model(witness), Model(complete), heads.remove, heads.stock, None),
                    count,
                    limit,
                )
                if proposal:
                    rows.extend(proposal)
    semantic.save()
    return rows


def collect_archive(semantic):
    heads = Heads.load()
    capacity = CompactCapacity()
    witness, complete = heads.witness.network, heads.complete.network
    rows = []
    for case, frame, bank, base, full in replay(set()):
        for stock_ids in (base, full):
            stock = frozenset(frame.ids[m] for m in stock_ids if m in frame.ids)
            rows.extend(
                rows_for_set(case, frame, bank, stock, semantic, witness, complete)
            )
            count, limit = arm_meter(
                frame, capacity, "characters" if stock_ids is base else "matched-tokens"
            )
            proposal = proposal_row(
                case,
                frame,
                bank,
                stock,
                semantic,
                Heads(Model(witness), Model(complete), heads.remove, heads.stock, None),
                count,
                limit,
            )
            if proposal:
                rows.extend(proposal)
    return rows


def fit(rows, seed=950, hidden=24, epochs=260):
    x = np.stack([r["x"] for r in rows]).astype("f")
    y = np.concatenate([r["y"] for r in rows]).reshape(-1, 1)
    positive = y[:, 0] > 0.5
    weights = np.where(positive, 1 / max(1, positive.sum()), 1 / max(1, (~positive).sum()))
    pairs = np.asarray(
        [
            (int(p), int(n))
            for p in np.flatnonzero(positive)
            for n in np.flatnonzero(~positive)[:12]
        ],
        dtype=np.int32,
    ).reshape(-1, 2)
    network = Network.create(x, 1, seed, hidden=hidden)
    network.fit(x, y, epochs, weights.astype("f"), match=pairs)
    scores = sigmoid(network.forward(x)[0])[:, 0]
    hard = np.flatnonzero((y[:, 0] < 0.5) & (scores > 0.5))
    if len(hard):
        extra_x = np.concatenate([x, x[hard]])
        extra_y = np.concatenate([y, y[hard]])
        extra_w = np.concatenate(
            [
                weights,
                np.full(len(hard), 1.5 / max(1, len(hard)), dtype="f"),
            ]
        )
        network.fit(extra_x, extra_y, 120, extra_w.astype("f"))
    return network, x, y


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--name", default="unified-collective")
    args = parser.parse_args()
    rows = []
    rows += collect_from_dataset("personamem-development", "personamem-semantic.npz")
    rows += collect_from_dataset(
        "halumem-development-early-unique", "halumem-semantic.npz"
    )
    rows += collect_from_dataset("previous", "semantic-test.npz")
    rows += collect_from_dataset("fresh", "semantic-test.npz")
    semantic = SemanticFeatures(OUT / "diagnostics" / "archive-semantic.npz")
    rows += collect_archive(semantic)
    semantic.save()
    network, x, y = fit(rows)
    np.savez_compressed(OUT / f"{args.name}.npz", **vars(network))
    score = sigmoid(network.forward(x)[0])[:, 0]
    write(
        OUT / f"{args.name}-receipt.json",
        {
            "rows": len(y),
            "positive": int((y[:, 0] > 0.5).sum()),
            "accuracy": float(((score > 0.5) == (y[:, 0] > 0.5)).mean()),
            "weights": __import__("hashlib").sha256(
                (OUT / f"{args.name}.npz").read_bytes()
            ).hexdigest(),
            "answering_calls": 0,
        },
    )
    print("collective rows", len(y), "positive", int((y[:, 0] > 0.5).sum()), flush=True)


if __name__ == "__main__":
    main()
