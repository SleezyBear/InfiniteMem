"""Check two-way question switches and previously exposed boundary fixtures."""

from pathlib import Path

from research.context_selection.data import digest, read, write
from research.context_selector.audit import load_constructor
from research.context_selector.evaluate import paired, summarize
from research.context_selector.selector import Model as Legacy

from ..audit import OUT, PREVIOUS_SELECTOR
from ..evaluate import load_models, real


def switches():
    report = read(OUT / "controls-results.json")
    data = {r["case_id"]: r for r in read(OUT / "corpus-controls.json")}
    outcomes = {}
    for name in ("pooled", "token-pointwise", "token-contrast", "token-relative", "token-disabled"):
        choices = {r["id"]: r for r in report[name]["cases"]}
        families = sorted({r["family"] for r in data.values()})
        results = []
        for f in families:
            a, b = (data[f + "-" + s] for s in ("reason_a", "reason_b"))
            aw = a["alternatives"][0]
            bw = b["alternatives"][0]
            pa = choices[a["case_id"]]["timing"]["source_scores"][name]
            pb = choices[b["case_id"]]["timing"]["source_scores"][name]
            first = max(pa[k] for k in aw) - max(pa[k] for k in bw)
            second = max(pb[k] for k in bw) - max(pb[k] for k in aw)
            # The short affirmation is independently necessary in condition A.
            support = pa[aw[-1]] - pb[aw[-1]]
            results.append(
                {
                    "family": f,
                    "first_query_preferred_own_source": first > 0,
                    "second_query_preferred_own_source": second > 0,
                    "both_directions": first > 0 and second > 0,
                    "source_score_margins": [first, second],
                    "essential_affirmation_score_increase": support,
                    "both_delivered": choices[a["case_id"]]["new_complete"]
                    and choices[b["case_id"]]["new_complete"],
                }
            )
        outcomes[name] = {
            "family_count": len(results),
            "two_way_source_preference": sum(r["both_directions"] for r in results),
            "two_way_delivery": sum(r["both_delivered"] for r in results),
            "essential_support_increased_when_needed": sum(
                r["essential_affirmation_score_increase"] > 0 for r in results
            ),
            "cases": results,
        }
    write(OUT / "question-switch-audit.json", outcomes)


def boundaries():
    source = Path("outputs/context-selection-selector/corpus-test.json")
    cases = [c for c in read(source) if c["cohort"] == "authored"]
    constructor = load_constructor()
    legacy = Legacy.load(PREVIOUS_SELECTOR)
    models = load_models()
    data = {name: [] for name in [*models, "token-free"]}
    for case, stock, answer, offers, _ in real(cases, constructor, legacy, models, "boundaries"):
        for name, r in answer.items():
            data[name].append(paired(case, stock, r, offers))
    write(
        OUT / "boundary-results.json",
        {
            "source_sha256": digest(source),
            "results": {n: {"metrics": summarize(rows), "cases": rows} for n, rows in data.items()},
        },
    )


if __name__ == "__main__":
    switches()
    boundaries()
