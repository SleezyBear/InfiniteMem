"""Separate adapter, semantic pooling, and metadata effects on known offers."""

import sqlite3
from contextlib import closing
from pathlib import Path

import numpy as np

from research.context_representation.encoder import key as state_key
from research.context_representation.live import select_sets
from research.context_representation.rank import Projection, Ranker, SetInput, query_views
from research.context_selection.data import digest, read, write
from research.context_selection.engine import vocabulary_key
from research.context_selection_phase2.train import frame_for
from research.context_selector.audit import archive_cases, load_constructor
from research.context_selector.selector import Model

OUT = Path("outputs/context-selection-interaction")
PRIOR = Path("outputs/context-selection-representation")
PREVIOUS_SELECTOR = Path("outputs/context-selection-selector/contribution-rank-active.npz")


class ArchivedVectors:
    def __init__(self, db):
        self.db = db

    def fill(self, texts):
        return None

    def vector(self, text):
        row = self.db.execute(
            "SELECT vector FROM embeddings WHERE key=?", (vocabulary_key(text),)
        ).fetchone()
        if row is None:
            raise ValueError("Previous archive is missing a frozen semantic vector")
        return np.frombuffer(row[0], "<f4")


def stored_states(db, texts):
    return np.stack(
        [
            np.frombuffer(
                db.execute("SELECT state FROM states WHERE id=?", (state_key(text),)).fetchone()[0],
                "<f2",
            ).reshape(2, 416)
            for text in texts
        ]
    ).astype(np.float32)


def readonly(path):
    return sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True)


def main():
    constructor = load_constructor()
    legacy = Model.load(PREVIOUS_SELECTOR)
    projection = Projection.load()
    model = Ranker.load(PRIOR / "adapted.npz")
    disabled = Ranker(model.weights, np.zeros_like(model.adapter), "windows")
    previous = read(PRIOR / "archive-results.json")["results"]
    locked = {x["id"]: x["selection"]["ids"] for x in previous["adapted"]["cases"]}
    results = []
    with (
        closing(readonly(PRIOR / "original-embeddings.sqlite3")) as pooled,
        closing(readonly(PRIOR / "activation-cache.sqlite3")) as states,
    ):
        for row in archive_cases():
            frame = frame_for(row, ArchivedVectors(pooled))
            choices, _, _, _, _, _ = select_sets(frame, constructor, legacy, row["stock"])
            cues = query_views(frame.question.text)
            n = len(frame.history)
            inputs = SetInput.build(frame.question, frame.history, choices)
            h = stored_states(states, [m.text for m in frame.history] + cues)
            vectors = model.readout(projection, h)
            values, (cols, _, _) = model.score(vectors[:n], vectors[n:, 0], inputs)
            v = disabled.readout(projection, h)
            without, _ = disabled.score(v[:n], v[n:, 0], inputs)
            masks = inputs.broken <= inputs.broken[0]
            outcomes = {
                "full": values,
                "adapter_disabled": without,
                "metadata_only": cols[:, 4:] @ model.weights[4:],
                "semantic_only": cols[:, :4] @ model.weights[:4],
            }
            truth = np.asarray(
                [all(any(frame.ids[x] in opt for x in g) for g in row["groups"]) for opt in choices]
            )
            scores = {}
            for key, value in outcomes.items():
                index = int(np.argmax(np.where(masks, value, -np.inf)))
                chosen = [m.id for m in frame.history if frame.ids[m.id] in choices[index]]
                scores[key] = {
                    "ids": chosen,
                    "complete": bool(truth[index]),
                    "complete_best_rank": int(1 + (value > value[truth].max()).sum()),
                }
            if scores["full"]["ids"] != locked[row["case_id"]]:
                raise ValueError("Audit did not reproduce the frozen selection")
            semantic = outcomes["semantic_only"]
            static = outcomes["metadata_only"]
            results.append(
                {
                    "id": row["case_id"],
                    "ordinal": row["review"],
                    "tags": row["tags"],
                    "score_ranges": {
                        "semantic": float(np.ptp(semantic)),
                        "metadata": float(np.ptp(static)),
                        "adapter_delta": float(np.ptp(values - without)),
                    },
                    "variants": scores,
                }
            )
    write(
        OUT / "previous-scoring-audit.json",
        {
            "retained_training_sha256": digest(PRIOR / "adapted.npz"),
            "cases": results,
            "answering_model_calls": 0,
        },
    )
    print("Reproduced", len(results), "frozen choices", flush=True)


if __name__ == "__main__":
    main()
