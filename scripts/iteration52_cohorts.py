"""Freeze the attribution-specific, family-separated validation cohort."""

from collections import Counter

from iteration29_run import save
from iteration52 import O45, OUT

from llm_memory_lab.iteration8 import digest, read
from llm_memory_lab.iteration10 import require


def main():
    path = OUT / "protocol.json"
    rows = read(path)["case_roster"]
    ledgers = read(O45 / "case-results.json")["cases"]
    disagreements = {
        row["id"]
        for row in ledgers
        if row["dataset"] == "lufy"
        and row["paired"]["compression_to_necessary"]["complete"] == "loss"
    }
    require(len(disagreements) == 15, "Historical disagreement count changed")
    design_families = {r["cluster"] for r in rows if r["iteration45_id"] in disagreements}
    types = {}
    for row in rows:
        if row["corpus"] != "lufy":
            continue
        if row["cluster"] in design_families:
            label = "attribution_design_families"
        elif row["iteration45_id"] is not None:
            label = "separate_archived_answers"
        else:
            require(row["fold"] == "validation", "Expected frozen validation fold")
            label = "separate_replay_only"
        types[row["id"]] = label
    spec = {
        "protocol": digest(path),
        "design_families": sorted(design_families),
        "disagreements": sorted(disagreements),
        "strata": types,
        "counts": dict(Counter(types.values())),
    }
    file = OUT / "attribution-strata.json"
    if file.exists():
        require(read(file) == spec, "Attribution-specific family split changed")
    else:
        save(file, spec)


if __name__ == "__main__":
    main()
