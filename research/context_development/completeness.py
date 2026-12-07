"""Train a balanced set-completeness head over actual archive candidate edits."""

import argparse
from collections import Counter

import numpy as np

from research.context_development.archive import replay
from research.context_development.compact import Edits, Scope
from research.context_development.data import OUT
from research.context_development.evaluate import load_constructor
from research.context_interaction.model import Network, sigmoid
from research.context_selection.data import digest, write
from research.context_selection_phase2.construct import build
from research.context_selector.data import witnesses

MODEL = OUT / "complete-context-verifier.npz"
DATA = OUT / "complete-context-train.npz"
STOCK_MODEL = OUT / "stock-complete-verifier.npz"
STOCK_DATA = OUT / "stock-complete-train.npz"


def options_for(case, frame, bank, base, constructor):
    stock = frozenset(frame.ids[i] for i in base)
    units = tuple(build(frame, constructor, base)[0])
    edits = Edits(frame, bank)
    options = sorted(
        {unit - stock for unit in [*edits.units, *units] if unit - stock},
        key=lambda values: (len(values), sorted(values)),
    )
    scope = Scope(edits, focused=True)
    features = np.asarray([scope.view(stock, option) for option in options], dtype="f")
    legal = list(witnesses(case))
    complete = np.asarray(
        [
            1.0
            if any(group <= {frame.history[i].id for i in stock | option} for group in legal)
            else 0.0
            for option in options
        ],
        dtype="f",
    )
    stock_ids = {frame.history[i].id for i in stock}
    stock_complete = any(group <= stock_ids for group in legal)
    stock_feature = scope.view(frozenset(), frozenset(stock))
    return features, complete, stock, stock_complete, options, stock_feature


def materialize(negatives, seed=41):
    from research.context_development.compact import FOCUS_MODEL, Model

    constructor = load_constructor()
    model = Model.load(FOCUS_MODEL)
    xs, ys, names = [], [], []
    stock_x, stock_y, stock_names = [], [], []
    stats = Counter()
    for case, frame, bank, base, _ in replay(set()):
        features, complete, _stock, stock_complete, _, stock_feature = options_for(
            case, frame, bank, base, constructor
        )
        stats["cases"] += 1
        stats["options"] += len(features)
        stats["complete_stock"] += int(stock_complete)
        stock_x.append(stock_feature)
        stock_y.append([1.0 if stock_complete else 0.0])
        stock_names.append(case["case_id"])
        if stock_complete:
            continue
        positive = np.flatnonzero(complete > 0.5)
        negative = np.flatnonzero(complete <= 0.5)
        stats["positive_options"] += len(positive)
        stats["negative_options"] += len(negative)
        chosen_negative = negative
        if len(negative) > negatives:
            # Prefer hard negatives with high source-level gain. The main
            # selector is only used to rank candidates for this offline set.
            gain = sigmoid(model.network.forward(features[negative])[0])[:, 0]
            order = np.argsort(-gain, kind="stable")
            chosen_negative = negative[order[:negatives]]
        chosen = np.r_[positive, chosen_negative]
        if not len(chosen):
            continue
        xs.append(features[chosen])
        ys.append(complete[chosen][:, None])
        names.extend([case["case_id"]] * len(chosen))
        stats["used_positive"] += len(positive)
        stats["used_negative"] += len(chosen_negative)
    x = np.concatenate(xs)
    y = np.concatenate(ys)
    case_names = np.asarray(names)
    sx = np.asarray(stock_x, dtype="f")
    sy = np.asarray(stock_y, dtype="f")
    np.savez_compressed(DATA, x=x, y=y, case=case_names)
    np.savez_compressed(STOCK_DATA, x=sx, y=sy, case=np.asarray(stock_names))
    write(
        OUT / "complete-context-data.json",
        {
            "inputs": digest(DATA),
            "rows": len(x),
            "positive": int((y[:, 0] > 0.5).sum()),
            "negative": int((y[:, 0] <= 0.5).sum()),
            "stock_rows": len(sx),
            "stock_complete": int((sy[:, 0] > 0.5).sum()),
            "stock_incomplete": int((sy[:, 0] <= 0.5).sum()),
            "counts": dict(stats),
            "seed": seed,
            "negatives_per_incomplete_case": negatives,
            "source": "exposed 46-case archive; regression training only",
            "answering_calls": 0,
        },
    )
    return x, y, case_names, stats, sx, sy, stock_names


def fit(x, y, seed=41, epochs=240, hidden=64):
    positive = y[:, 0] > 0.5
    weights = np.where(positive, 1 / max(1, positive.sum()), 1 / max(1, (~positive).sum()))
    network = Network.create(x, 1, seed, hidden=hidden)
    network.fit(x, y, epochs, weights.astype("f"))
    prediction = sigmoid(network.forward(x)[0])[:, 0]
    order = np.argsort(-prediction, kind="stable")
    return network, prediction, order


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--negatives", type=int, default=400)
    parser.add_argument("--epochs", type=int, default=240)
    parser.add_argument("--seed", type=int, default=41)
    args = parser.parse_args()
    x, y, case_names, stats, sx, sy, stock_names = materialize(args.negatives, args.seed)
    network, prediction, order = fit(x, y, args.seed, args.epochs)
    np.savez_compressed(MODEL, **vars(network))
    stock_network, stock_prediction, _ = fit(sx, sy, args.seed + 1, args.epochs, hidden=16)
    np.savez_compressed(STOCK_MODEL, **vars(stock_network))
    positive = y[:, 0] > 0.5
    stock_positive = sy[:, 0] > 0.5
    accuracy = float(((prediction > 0.5) == positive).mean())
    stock_accuracy = float(((stock_prediction > 0.5) == stock_positive).mean())
    top = positive[order[: max(1, int(positive.sum()))]]
    receipt = {
        "weights": digest(MODEL),
        "stock_weights": digest(STOCK_MODEL),
        "data": digest(DATA),
        "stock_data": digest(STOCK_DATA),
        "parameters": sum(
            int(getattr(network, k).size) for k in ("first", "bias", "last", "final")
        ),
        "stock_parameters": sum(
            int(getattr(stock_network, k).size) for k in ("first", "bias", "last", "final")
        ),
        "rows": len(x),
        "positive": int(positive.sum()),
        "negative": int((~positive).sum()),
        "accuracy": accuracy,
        "positive_in_top": int(top.sum()),
        "top": int(len(top)),
        "stock_rows": len(sx),
        "stock_complete": int(stock_positive.sum()),
        "stock_incomplete": int((~stock_positive).sum()),
        "stock_accuracy": stock_accuracy,
        "stock_correct": int(((stock_prediction > 0.5) == stock_positive).sum()),
        "counts": dict(stats),
        "answering_calls": 0,
    }
    write(OUT / "complete-context-receipt.json", receipt)
    print(receipt, flush=True)


if __name__ == "__main__":
    main()
