"""Find why the compact selector misses reviewed situated evidence."""

import argparse

import numpy as np

from research.context_selection.data import read, write
from research.context_selection_phase2.construct import build
from research.context_selector.audit import load_constructor
from research.context_selector.data import witnesses

from .archive import replay
from .compact import COMPACT_MODEL, FOCUS_MODEL, Scope
from .data import OUT
from .selector import Edits, Model


def evaluate(focused):
    variant = "focused" if focused else "compact"
    pin = read(OUT / f"{variant}-receipt.json")["weights"]
    source = read(OUT / f"archive-{pin[:12]}-results.json")["cases"]
    shown = {
        r["id"]: r
        for r in source
        if r["arms"]["characters"]["losses"] or not r["arms"]["characters"]["before_complete"]
    }
    model = Model.load(FOCUS_MODEL if focused else COMPACT_MODEL)
    constructor = load_constructor()
    target = OUT / f"{variant}-failure-probe.json"
    results = read(target) if target.exists() else []
    finished = {x["id"] for x in results}
    for case, frame, bank, original, _ in replay(
        (set(r["id"] for r in source) - set(shown)) | finished
    ):
        lookup = shown[case["case_id"]]
        row = lookup["arms"]["characters"]
        stock = frozenset(frame.ids[i] for i in row["stock"])
        selected = frozenset(frame.ids[i] for i in row["selected"])
        needed = {frozenset(frame.ids[i] for i in alternative) for alternative in witnesses(case)}
        edits = Edits(frame, bank)
        scope = Scope(edits, focused=focused)
        offers = build(frame, constructor, original)[0]
        options = sorted(
            {current - stock for current in [*edits.units, *offers] if current - stock},
            key=lambda r: (len(r), sorted(r)),
        )
        choices = {r for r in needed if r <= set(range(len(frame.history)))}

        def assess(context, units):
            features = np.asarray([scope.view(context, unit) for unit in units], dtype="f")
            return model.probabilities(features)[:, :3]

        score = assess(stock, options)
        ranked = np.argsort(-(score[:, 0] * (1 - score[:, 2])), kind="stable")

        def print_source(indices):
            return [
                {"id": frame.history[i].id, "text": frame.history[i].text} for i in sorted(indices)
            ]

        sufficient = (
            [
                {
                    "rank": order + 1,
                    "score": score[i].tolist(),
                    "offers": print_source(options[i]),
                }
                for order, i in enumerate(ranked)
                if any(g <= stock | options[i] for g in choices)
            ]
            if not row["before_complete"]
            else []
        )
        necessary = sorted({i for g in choices for i in g} - selected)
        item = {
            "id": case["case_id"],
            "ordinal": lookup["ordinal"],
            "question": lookup["question"],
            "gain": row["gains"],
            "loss": row["losses"],
            "complete_proposal_count_before_capacity_checks": len(sufficient),
            "highest_scoring_sufficient_proposal": sufficient[0] if sufficient else None,
            "winning_offer": print_source(selected - stock),
            "missing_originals": [],
        }
        if necessary:
            units = [frozenset([i]) for i in necessary]
            initial = assess(stock, units)
            now = assess(selected, units)
            for i, before, after in zip(necessary, initial, now, strict=True):
                item["missing_originals"].append(
                    print_source([i])[0]
                    | {
                        "started_in_original_context": i in stock,
                        "conditional_before": before.tolist(),
                        "conditional_restore": after.tolist(),
                    }
                )
        results.append(item)
        write(target, results)
    print(f"Recorded {len(results)} compact decision probes", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--focused", action="store_true")
    evaluate(parser.parse_args().focused)
