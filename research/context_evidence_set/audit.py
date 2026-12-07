"""Replay the preceding frozen scorer on verified missing-original counterfactuals."""

from contextlib import closing

import numpy as np

from research.context_interaction.audit import PREVIOUS_SELECTOR, ArchivedVectors, readonly
from research.context_interaction.model import Model, cards, set_view
from research.context_interaction.tokens import TokenEncoder, key, unpack
from research.context_representation.live import select_sets
from research.context_selection.data import digest, write
from research.context_selection_phase2.train import frame_for
from research.context_selector.audit import archive_cases, load_constructor
from research.context_selector.selector import Model as Legacy

from .data import OUT, PRIOR


class ArchivedTokens:
    def __init__(self, db):
        self.db = db
        self.encoder = TokenEncoder()

    def packets(self, texts):
        packets = []
        for text in texts:
            match = self.db.execute(
                "SELECT packet FROM token_packets WHERE id=?", (key(text),)
            ).fetchone()
            if match is None:
                raise ValueError("Archived token packet missing")
            packets.append(unpack(match[0]))
        return packets


def main():
    constructor = load_constructor()
    legacy = Legacy.load(PREVIOUS_SELECTOR)
    previous = PRIOR / "token-relative.npz"
    old = Model.load(previous)
    results = []
    with (
        closing(readonly(PRIOR / "regression-pooled.sqlite3")) as pooled,
        closing(readonly(PRIOR / "tokens.sqlite3")) as token,
    ):
        memory = ArchivedTokens(token)
        for row in archive_cases():
            if row["stock_complete"]:
                continue
            frame = frame_for(row, ArchivedVectors(pooled))
            offered, _, _, _, _, _ = select_sets(frame, constructor, legacy, row["stock"])
            bank = cards(memory, frame.question, frame.history, ("token",))["token"]
            signals = old.project(bank)

            def visible(s):
                return {frame.history[i].id for i in s}

            complete = np.asarray(
                [all(visible(s).intersection(g) for g in row["groups"]) for s in offered]
            )
            packed, _, logits, _, _ = old.choose(bank, frame.history, offered)
            best = int(np.argmax(np.where(complete, logits[:, 0], -np.inf)))
            if not complete.any():
                raise ValueError("Archived complete offer not reproduced")
            take = offered[best]
            absent = [g for g in row["groups"] if not visible(offered[0]).intersection(g)]
            interventions = []
            for g in absent:
                m = {frame.ids[i] for i in g} & take
                partial = take - m
                views, _ = set_view(
                    signals,
                    frame.history,
                    [offered[0], take, partial],
                    relative=old.policy == "relative",
                )
                scores, _ = old.context.forward(views)

                def maxima(s):
                    return signals[sorted(s)].max(axis=0) if s else np.zeros(signals.shape[1])

                interventions.append(
                    {
                        "removed": [
                            {
                                "id": frame.history[i].id,
                                "text": frame.history[i].text,
                                "individual_rank": int(
                                    1 + (signals.max(axis=1) > signals[i].max()).sum()
                                ),
                            }
                            for i in sorted(m)
                        ],
                        "raw_complete_minus_incomplete": float(scores[1, 0] - scores[2, 0]),
                        "facet_maxima_changed": int(
                            np.count_nonzero(maxima(take) - maxima(partial))
                        ),
                        "feature_max_abs_difference": float(np.abs(views[1] - views[2]).max()),
                    }
                )
            results.append(
                {
                    "case": row["case_id"],
                    "ordinal": row["review"],
                    "question": frame.question.text,
                    "complete_rank": int((logits[:, 0] > logits[best, 0]).sum() + 1),
                    "old_selected_stock": packed == 0,
                    "stock_raw": float(logits[0, 0]),
                    "best_complete_raw": float(logits[best, 0]),
                    "interventions": interventions,
                }
            )
    write(
        OUT / "predecessor-audit.json",
        {
            "model_sha256": digest(previous),
            "cases": results,
            "encoder_inference_calls": 0,
            "previous_receipt": digest(PRIOR / "decision-audit.json"),
        },
    )
    print("Replayed", len(results), "known omissions", flush=True)


if __name__ == "__main__":
    main()
