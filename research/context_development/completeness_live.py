"""Collect live stock-completeness examples from the exposed natural panels."""

import argparse
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np

from llm_memory_lab.store import Message
from research.context_development.compact import FOCUS_MODEL, Edits, Model, Scope
from research.context_development.data import OUT
from research.context_development.evaluate import CALIBRATION, crowded_replay, load_constructor
from research.context_interaction.model import sigmoid
from research.context_repair.data import OUT as REPAIR
from research.context_repair.runtime import Runtime, sessions
from research.context_repair.tools.compact_tokenizer import CompactCapacity
from research.context_selection.data import digest, read, write
from research.context_selection_phase2.construct import build
from research.context_selector.data import witnesses

from .completeness import DATA, STOCK_DATA, fit

LIVE_DATA = OUT / "stock-live-train.npz"
LIVE_MODEL = OUT / "stock-complete-live-verifier.npz"
COMPLETE_LIVE_DATA = OUT / "complete-live-train.npz"
COMPLETE_LIVE_MODEL = OUT / "complete-context-live-verifier.npz"
META_MODEL = OUT / "complete-meta-verifier.npz"


def _valid(case):
    for message in case["history"]:
        role = message.get("role")
        if role not in {"user", "assistant"}:
            return False
        if role == "assistant" and not message.get("model"):
            return False
        if role == "user" and message.get("model") is not None:
            return False
    return True


def panels():
    from research.context_evidence_set.data import PRIOR

    source = {
        "previous": read(PRIOR / "corpus-test.json"),
        "crowded": crowded_replay(),
        "fresh-omissions": read(REPAIR / "fresh.json"),
        "development": read(OUT / "development.json"),
    }
    return {name: [case for case in cases if _valid(case)] for name, cases in source.items()}


def collect():
    constructor = load_constructor()
    calibration = read(CALIBRATION)["calibration"]["individual"]
    capacity = CompactCapacity()
    main_model = Model.load(FOCUS_MODEL)
    xs, ys, names, sources = [], [], [], []
    cx, cy, cnames = [], [], []
    stats = Counter()
    for panel, cases in panels().items():
        for items in sessions(cases, set()):
            with (
                TemporaryDirectory(dir=OUT) as root,
                Runtime(Path(root) / "memory.sqlite3") as engine,
            ):
                engine.extend([Message(**m) for m in items[0]["history"]])
                for case in items:
                    question = Message(**case["question"])

                    def capture(frame, bank, stock, full, case=case):
                        scope = Scope(Edits(frame, bank), focused=True)
                        stock_indices = frozenset(frame.ids[i] for i in stock if i in frame.ids)
                        feature = scope.view(frozenset(), stock_indices)
                        stock_ids = set(stock)
                        legal = list(witnesses(case))
                        complete = any(group <= stock_ids for group in legal)
                        xs.append(feature)
                        ys.append([1.0 if complete else 0.0])
                        names.append(case["case_id"])
                        sources.append(panel)
                        stats[f"{panel}/cases"] += 1
                        stats[f"{panel}/complete"] += int(complete)
                        if not complete:
                            edits = Edits(frame, bank)
                            units = tuple(build(frame, constructor, stock)[0])
                            options = sorted(
                                {
                                    unit - stock_indices
                                    for unit in [*edits.units, *units]
                                    if unit - stock_indices
                                },
                                key=lambda values: (len(values), sorted(values)),
                            )
                            if options:
                                probe = np.asarray(
                                    [scope.view(stock_indices, option) for option in options],
                                    dtype="f",
                                )
                                legal_ids = [
                                    {frame.history[i].id for i in stock_indices | option}
                                    for option in options
                                ]
                                labels = np.asarray(
                                    [
                                        1.0 if any(group <= ids for group in legal) else 0.0
                                        for ids in legal_ids
                                    ],
                                    dtype="f",
                                )
                                positive = np.flatnonzero(labels > 0.5)
                                negative = np.flatnonzero(labels <= 0.5)
                                if len(negative) > 160:
                                    gain = sigmoid(main_model.network.forward(probe[negative])[0])[
                                        :, 0
                                    ]
                                    order = np.argsort(-gain, kind="stable")
                                    negative = negative[order[:160]]
                                chosen = np.r_[positive, negative]
                                cx.append(probe[chosen])
                                cy.append(labels[chosen][:, None])
                                cnames.extend([case["case_id"]] * len(chosen))
                                stats[f"{panel}/complete_options"] += len(positive)
                                stats[f"{panel}/negative_options"] += len(negative)
                        return {}, {}

                    engine.request(question, constructor, calibration, capacity, capture)
    x = np.asarray(xs, dtype="f")
    y = np.asarray(ys, dtype="f")
    np.savez_compressed(LIVE_DATA, x=x, y=y, case=np.asarray(names), panel=np.asarray(sources))
    if cx:
        c_x = np.concatenate(cx)
        c_y = np.concatenate(cy)
        np.savez_compressed(
            COMPLETE_LIVE_DATA,
            x=c_x,
            y=c_y,
            case=np.asarray(cnames),
        )
    write(
        OUT / "stock-live-data.json",
        {
            "inputs": digest(LIVE_DATA),
            "rows": len(x),
            "complete": int((y[:, 0] > 0.5).sum()),
            "incomplete": int((y[:, 0] <= 0.5).sum()),
            "edit_rows": int(len(np.concatenate(cy))) if cy else 0,
            "edit_complete": int((np.concatenate(cy)[:, 0] > 0.5).sum()) if cy else 0,
            "counts": dict(stats),
            "scope": "exposed previous, crowded and fresh-omission panels only",
            "answering_calls": 0,
        },
    )
    return x, y, names, stats


def train():
    archive = np.load(STOCK_DATA, allow_pickle=False)
    live = np.load(LIVE_DATA, allow_pickle=False)
    x = np.concatenate((archive["x"], live["x"]))
    y = np.concatenate((archive["y"], live["y"]))
    network, prediction, _ = fit(x, y, seed=73, epochs=500, hidden=64)
    np.savez_compressed(LIVE_MODEL, **vars(network))
    positive = y[:, 0] > 0.5
    accuracy = float(((prediction > 0.5) == positive).mean())
    receipt = {
        "weights": digest(LIVE_MODEL),
        "data": digest(LIVE_DATA),
        "archive_data": digest(STOCK_DATA),
        "parameters": sum(
            int(getattr(network, k).size) for k in ("first", "bias", "last", "final")
        ),
        "rows": len(x),
        "complete": int(positive.sum()),
        "incomplete": int((~positive).sum()),
        "accuracy": float(accuracy),
        "answering_calls": 0,
    }
    write(OUT / "stock-complete-live-receipt.json", receipt)
    if COMPLETE_LIVE_DATA.exists():
        archive_complete = np.load(DATA, allow_pickle=False)
        live_complete = np.load(COMPLETE_LIVE_DATA, allow_pickle=False)
        cx = np.concatenate((archive_complete["x"], live_complete["x"]))
        cy = np.concatenate((archive_complete["y"], live_complete["y"]))
        complete_network, complete_prediction, _ = fit(cx, cy, seed=74, epochs=300, hidden=64)
        np.savez_compressed(COMPLETE_LIVE_MODEL, **vars(complete_network))
        complete_positive = cy[:, 0] > 0.5
        complete_accuracy = float(((complete_prediction > 0.5) == complete_positive).mean())
        complete_receipt = {
            "weights": digest(COMPLETE_LIVE_MODEL),
            "data": digest(COMPLETE_LIVE_DATA),
            "archive_data": digest(DATA),
            "parameters": sum(
                int(getattr(complete_network, k).size) for k in ("first", "bias", "last", "final")
            ),
            "rows": len(cx),
            "complete": int(complete_positive.sum()),
            "incomplete": int((~complete_positive).sum()),
            "accuracy": complete_accuracy,
            "answering_calls": 0,
        }
        write(OUT / "complete-context-live-receipt.json", complete_receipt)
        print(complete_receipt, flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--reuse-data", action="store_true")
    args = parser.parse_args()
    if not args.reuse_data:
        collect()
    train()


if __name__ == "__main__":
    main()
