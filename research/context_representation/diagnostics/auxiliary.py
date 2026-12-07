"""Test direct semantic supervision before the metadata-aware score."""

from collections import Counter

import numpy as np

from research.context_selection.data import digest, write

from ..encoder import OUT
from ..rank import Projection, Ranker
from ..train import Adam, measure, prepare


def hard_pairs(case, scores):
    def known(j):
        return case.record["options"][j]["kind"] == "source_reviewed_distractor"

    targets = sorted(case.positives, key=lambda j: not case.actual[j])[:4]
    negatives = sorted(case.negatives, key=lambda j: (not known(j), -scores[j]))[:9]
    return [(i, j) for i in targets for j in negatives]


def main():
    # Predeclared developmental check after low contribution from the trained
    # adapter. The independent comparisons keep the original trained weights.
    data = prepare()
    projection = Projection.load()
    primary = Ranker.load(OUT / "adapted.npz")
    model = Ranker(np.zeros_like(primary.weights), primary.adapter.copy(), "adapted")
    model.weights[:4] = [0.35, 0.35, 0.15, 0.15]
    comparisons = []
    adam = Adam(model.adapter.shape, 0.003)
    rng = np.random.default_rng(827)
    train = [c for c in data["train"] if len(c.positives) and len(c.negatives)]
    baseline = measure(primary, projection, data["validation"])
    for epoch in range(6):
        epoch_metrics = Counter()
        losses = []
        for i in rng.permutation(len(train)):
            case = train[i]
            s, q = (x.astype(np.float32) for x in case.internal)
            score, _ = model.score(
                model.readout(projection, s), model.readout(projection, q)[:, 0], case.offers
            )
            pairs = hard_pairs(case, score)
            _, grad, loss = model.fit_grad(s, q, case.offers, pairs, projection)
            adam.apply(model.adapter, grad + 0.004 * model.adapter)
            epoch_metrics["pairs"] += len(pairs)
            losses.append(loss)
        candidate = Ranker(primary.weights, model.adapter.copy(), "adapted")
        v = measure(candidate, projection, data["validation"])
        comparisons.append(
            {
                "epoch": epoch + 1,
                "auxiliary_training_pair_loss": float(np.mean(losses)),
                "number_of_pairs": epoch_metrics["pairs"],
                "validation": {k: n for k, n in v["totals"].items() if k.startswith("all/")},
                "adapter_norm": float(np.linalg.norm(candidate.adapter)),
                "changes_relative_to_primary": float(
                    np.linalg.norm(candidate.adapter - primary.adapter)
                ),
            }
        )
        print("auxiliary", comparisons[-1], flush=True)
    artifact = OUT / "auxiliary-development.npz"
    candidate.save(artifact)
    write(
        OUT / "auxiliary-development.json",
        {
            "training_comparisons": comparisons,
            "starting_validation": baseline["totals"],
            "artifact_sha256": digest(artifact),
            "primary_sha256": digest(OUT / "adapted.npz"),
            "frozen_head": True,
            "selection_threshold_changes": 0,
            "independent_test_used": False,
            "answering_model_calls": 0,
        },
    )


if __name__ == "__main__":
    main()
