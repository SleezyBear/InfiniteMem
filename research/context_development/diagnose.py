"""Locate why same-budget edits fail, using existing regression results only."""

import argparse
from statistics import median

from research.context_evidence_set.audit import ArchivedTokens
from research.context_evidence_set.data import PRIOR
from research.context_interaction.audit import ArchivedVectors, readonly
from research.context_interaction.model import cards
from research.context_selection.data import read, write
from research.context_selection_phase2.train import frame_for
from research.context_selector.audit import archive_cases
from research.context_selector.data import witnesses

from .data import OUT
from .selector import Edits, Model
from .teacher import Teacher
from .train import CONTRAST_MODEL, MODEL


def main(contrast, external):
    training = read(OUT / ("contrast-receipt.json" if contrast else "training-receipt.json"))
    model = Model.load(CONTRAST_MODEL if contrast else MODEL)
    suffix = training["weights"][:12]
    rows = read(OUT / f"archive-{suffix}-results.json")["cases"]
    lookup = {r["id"]: r["arms"]["characters"] for r in rows}
    target = OUT / f"diagnostics-{suffix}{'-external' if external else ''}.json"
    teacher = Teacher() if external else None
    examined = []
    vectors = readonly(PRIOR / "regression-pooled.sqlite3")
    tokens = readonly(PRIOR / "tokens.sqlite3")
    try:
        memory = ArchivedTokens(tokens)
        for c in archive_cases():
            trial = lookup[c["case_id"]]
            if trial["before_complete"] and not trial["losses"]:
                continue
            f = frame_for(c, ArchivedVectors(vectors))
            evidence = cards(memory, f.question, f.history, ("token",))["token"]
            edits = Edits(f, evidence)
            stock = frozenset(f.ids[k] for k in trial["stock"])
            probability = model.probabilities(edits.view(stock))
            absent = sorted(set(range(len(f.history))) - stock)
            rank = sorted(absent, key=lambda i: (-(probability[i, 0] - probability[i, 2]), i))
            expected = set().union(*witnesses(c))
            kept = set(trial["selected"])
            sourced = {}
            if teacher and not trial["before_complete"]:
                # Rank all absent originals using attributed raw text.
                # Reviewed requirements are joined only after scoring.
                pairs = [
                    (f.question.text, f"{f.history[i].role}: {f.history[i].text}") for i in absent
                ]
                scores = []
                for off in range(0, len(pairs), 16):
                    scores.extend(teacher.score(pairs[off : off + 16]))
                order = sorted(zip(absent, scores, strict=True), key=lambda x: (-x[1], x[0]))
                sourced = {i: (j + 1, float(v)) for j, (i, v) in enumerate(order)}
            omitted = []
            for identity in sorted(expected - kept):
                i = f.ids[identity]
                omitted.append(
                    {
                        "id": identity,
                        "original": f.history[i].text,
                        "started_in_stock": i in stock,
                        "gain": float(probability[i, 0]),
                        "retain": float(probability[i, 1]),
                        "competitor": float(probability[i, 2]),
                        "initial_rank": rank.index(i) + 1 if i in rank else None,
                        "teacher_rank_and_score": sourced.get(i),
                    }
                )
            examined.append(
                {
                    "id": c["case_id"],
                    "review": c["review"],
                    "question": f.question.text,
                    "moves": trial["moves"],
                    "gains": trial["gains"],
                    "losses": trial["losses"],
                    "omitted": omitted,
                }
            )
            write(target, examined)
    finally:
        vectors.close()
        tokens.close()
    ranks = [i["initial_rank"] for r in examined for i in r["omitted"] if i["initial_rank"]]
    print(
        "Diagnosed",
        len(examined),
        "archive cases, median initially absent rank",
        median(ranks) if ranks else None,
        flush=True,
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--contrast", action="store_true")
    p.add_argument("--external", action="store_true")
    a = p.parse_args()
    main(a.contrast, a.external)
