"""Locate missed repairs in the trained source model or the set comparison."""

import sqlite3
from contextlib import closing

import numpy as np

from research.context_representation.live import select_sets
from research.context_selection.data import write
from research.context_selection_phase2.train import frame_for
from research.context_selector.audit import archive_cases, load_constructor
from research.context_selector.selector import Model as Legacy

from ..audit import OUT, PREVIOUS_SELECTOR, ArchivedVectors, readonly
from ..evaluate import load_models
from ..model import cards
from ..tokens import TokenMemory


def main():
    model = load_models()["token-relative"]
    reference = load_constructor()
    legacy = Legacy.load(PREVIOUS_SELECTOR)
    outcomes = []
    with (
        closing(readonly(OUT / "regression-pooled.sqlite3")) as pooled,
        closing(sqlite3.connect(OUT / "tokens.sqlite3")) as db,
    ):
        token = TokenMemory(db)
        for case in archive_cases():
            if "confirmed" not in case["tags"]:
                continue
            frame = frame_for(case, ArchivedVectors(pooled))
            opts, _, _, _, _, _ = select_sets(frame, reference, legacy, case["stock"])
            x = cards(token, frame.question, frame.history, ("token",))["token"]
            guarded, free, logits, evidence, broken = model.choose(x, frame.history, opts)
            needed = {frame.ids[k] for g in case["groups"] for k in g}
            complete = np.asarray([needed <= p for p in opts])
            chosen = opts[guarded]
            free_choice = opts[free]
            safe = (broken <= broken[0]) & (logits[:, 1] <= 0)
            raw = logits[:, 0]
            strongest = float(raw[complete].max()) if complete.any() else None
            p = evidence.max(axis=1)
            order = np.argsort(-p, kind="stable")
            before = {frame.ids[k] for k in case["stock"]}
            measured = [
                {
                    "id": frame.history[i].id,
                    "score": float(p[i]),
                    "rank": int(np.flatnonzero(order == i)[0]) + 1,
                }
                for i in sorted(needed - before)
            ]
            outcomes.append(
                {
                    "case": case["review"],
                    "question": frame.question.text,
                    "candidate_source_count": len(frame.history),
                    "complete_option_count": int(complete.sum()),
                    "complete_options_accepted_by_risk": int((complete & safe).sum()),
                    "best_complete_raw_minus_incumbent": None
                    if strongest is None
                    else strongest - float(raw[0]),
                    "best_complete_raw_rank": None
                    if strongest is None
                    else 1 + int((raw > strongest).sum()),
                    "selected_stock": guarded == 0,
                    "unrestricted_selected_stock": free == 0,
                    "extras_from_gold": len((needed - before) & chosen),
                    "unrestricted_extras_from_gold": len((needed - before) & free_choice),
                    "missing_original_source_scores": measured,
                }
            )
    write(OUT / "decision-audit.json", outcomes)


if __name__ == "__main__":
    main()
