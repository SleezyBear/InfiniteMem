"""Summarize measured gate outcomes without opening final held-out cases."""

from collections import defaultdict

from research.context_selection.data import read, write

from .data import OUT

REFERENCE = {
    "training-receipt.json": "edit",
    "contrast-receipt.json": "contrast",
    "transition-receipt.json": "transition",
    "student-transition-receipt.json": "student transition",
    "contextual-receipt.json": "joint context",
    "native-contextual-receipt.json": "joint context with packages",
    "compact-receipt.json": "compact contextual transfer",
    "focused-receipt.json": "request and subject contextual discrimination",
}


def current():
    models = {}
    for path, description in REFERENCE.items():
        receipt = OUT / path
        if not receipt.exists():
            continue
        report = read(receipt)
        models[report["weights"]] = {
            "architecture": description,
            "head_parameters": report["parameters"],
            "panels": {},
        }
    for path in sorted(OUT.glob("*-results.json")):
        if path.name.startswith("held-out"):
            continue
        report = read(path)
        if "weights" not in report or report["weights"] not in models:
            continue
        release = report["weights"][:12]
        panel = path.name.split(f"-{release}")[0]
        outcome = {}
        for budget in ("characters", "matched-tokens"):
            records = [r["arms"][budget] for r in report["cases"]]
            counts = report["totals"][budget]
            info = counts | {
                "critical_original_losses": sum(len(r["essential_source_losses"]) for r in records),
                "support_losses": sum(len(r["support_lost"]) for r in records),
                "dependency_breaks": sum(len(r["new_reply_omissions"]) for r in records),
                "judged_distractors_added": sum(len(r["known_competitor_added"]) for r in records),
            }
            if panel == "archive":
                group = {r["ordinal"]: r["arms"][budget] for r in report["cases"]}
                info["recovered_ordinals"] = [q for q, v in group.items() if v["gains"]]
                info["lost_ordinals"] = [q for q, v in group.items() if v["losses"]]
            outcome[budget] = info
        models[report["weights"]]["panels"][panel] = outcome
    return models


def main():
    versions = current()
    write(
        OUT / "development-progress.json",
        {
            "models": versions,
            "final_independent_evaluation": "reserved",
            "answering_calls": 0,
        },
    )
    for v in versions.values():
        outcomes = defaultdict(dict)
        for panel, arms in v["panels"].items():
            for key, report in arms.items():
                outcomes[panel][key] = (report["gains"], report["losses"])
        print(v["architecture"], dict(outcomes))


if __name__ == "__main__":
    main()
