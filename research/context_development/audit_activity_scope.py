"""Verify a scoped activity replay against a complete benchmark receipt."""

import argparse
from pathlib import Path

from research.context_selection.data import digest, read, write

from .data import OUT
from .evaluate_evidence_state import input_paths, summarize
from .experienced_activity import requested_activities
from .validate_realtalk import verify


def merge(base, scoped, relevant):
    baseline = {(r["id"], r["arm"], r["policy"]): r for r in base}
    measured = {(r["id"], r["arm"], r["policy"]): r for r in scoped}
    touched = {i for i, _, _ in measured}
    if not relevant <= touched or any(k not in measured for k in baseline if k[0] in touched):
        raise ValueError("The scoped replay is missing required cases, policies, or capacities")
    if (len(baseline) != len(base) or len(measured) != len(scoped)
            or not measured.keys() <= baseline.keys()):
        raise ValueError("The scoped replay has a duplicate or unexpected case arm")
    for identity, row in measured.items():
        before = baseline[identity]
        if row["stock"] != before["stock"]:
            raise ValueError(f"The genuine Compression context changed for {identity}")
        if row["policy"] == "stock" and row["cost"] != before["cost"]:
            raise ValueError(f"The exact Compression cost changed for {identity}")
        if row["policy"] == "continuation" and before["complete"] and not row["complete"]:
            raise ValueError(f"The activity replay lost a complete earlier output for {identity}")
    baseline.update(measured)
    rows = list(baseline.values())
    return {"records": rows, "summary": summarize(rows), "replayed_cases": len(touched)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base", type=Path, required=True)
    parser.add_argument("--scoped", type=Path, required=True)
    parser.add_argument("--board", required=True)
    parser.add_argument("--roster", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error("Choose a fresh output path")
    base, scoped = read(args.base), read(args.scoped)
    source = input_paths(OUT, args.board)[0]
    provenance = {str(p): digest(p) for p in (args.base, args.scoped, source, Path(__file__))}
    if args.roster is not None:
        roster = read(args.roster)
        verify(roster)
        mode = "fixtures" if "boards" in base else "live"
        relevant = set(roster[mode])
        provenance[str(args.roster)] = digest(args.roster)
    else:
        relevant = {c["case_id"] for c in read(source)
                    if requested_activities(c["question"]["text"])}
    if "boards" in base:
        previous = base["boards"][args.board]["records"]
        measured = scoped["boards"][args.board]["records"]
        board = merge(previous, measured, relevant)
        result = base | {"boards": base["boards"] | {args.board: board},
                         "inputs": base["inputs"] | scoped["inputs"] | provenance}
    else:
        board = merge(base["records"], scoped["records"], relevant)
        result = base | board | {"pins": base["pins"] | scoped["pins"] | provenance}
    write(args.output, result)
    print({arm: data for arm, data in board["summary"].items()
           if arm.endswith(":continuation")}, flush=True)


if __name__ == "__main__":
    main()
