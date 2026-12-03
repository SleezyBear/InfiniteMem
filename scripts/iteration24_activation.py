"""Add a performance-only pilot case that actually activates the frozen direct rule."""

import argparse
from pathlib import Path

from iteration22_perf import BUDGET
from iteration24 import criteria, original_inputs, original_pool, run
from iteration24_cohort import I22, OUT, spec

from llm_memory_lab.assembly import assemble_provenance
from llm_memory_lab.iteration8 import digest, read
from llm_memory_lab.iteration8_runner import open_store
from llm_memory_lab.iteration9 import fixed, read_control
from llm_memory_lab.iteration9_scoring import original_channels
from llm_memory_lab.iteration10 import load_inputs, require
from llm_memory_lab.iteration12 import char_measure
from llm_memory_lab.iteration13 import pins
from llm_memory_lab.memory import assemble


def scan(specs, data, catalogue, protocol, calibration):
    found = []
    for row, messages, question, _, _ in original_inputs(specs, data, catalogue):
        _, trace = read_control(
            row["track"], row["family"], row["variant"], protocol["prior_criteria"]
        )
        channels = original_channels(trace)
        with open_store(OUT, None, len(messages)) as store:
            store.ingest(messages)
            with store.snapshot() as db:
                bundles, sources, _, weights = original_pool(db, channels, calibration)
        require(len(sources) == row["pool"], "Original pilot pool differs")
        decisions = []
        measure = char_measure(question, sources)
        first = assemble(question, bundles, BUDGET, measure=measure)
        base = assemble_provenance(
            question, bundles, BUDGET, baseline=first, measure=measure, decisions=decisions
        )
        groups, _, pairs = criteria(
            question, "D", bundles, sources, decisions, first, base, measure, channels, weights
        )
        if groups:
            found.append(
                row
                | {
                    "category": "direct-active",
                    "scout_exchanges": len(groups),
                    "scout_pairs": len(pairs),
                }
            )
    return found


def scout(frozen):
    _, data, catalogue, protocol, selection = load_inputs()
    calibration = selection["calibration"]["individual"]
    enrolled = read(OUT / "roster.json")
    excluded = {
        r["family"]
        for r in read(I22 / "cohort.json")
        + enrolled["pilot"]
        + enrolled["relevance"]["dev"]
        + enrolled["relevance"]["validation"]
    }
    rows = sorted(
        (
            spec(track, (f, v), frozen)
            for f, v, fold, _, track in read(Path("outputs/iteration21/natural-scope.json"))
            if fold == "dev" and f not in excluded
        ),
        key=lambda r: (-r["pool"], r["family"], r["variant"]),
    )
    searched = 0
    for start in range(0, len(rows), 24):
        batch = rows[start : start + 24]
        found = scan(batch, data, catalogue, protocol, calibration)
        searched += len(batch)
        if found:
            chosen = max(found, key=lambda row: (row["scout_exchanges"], row["pool"]))
            return {"case": chosen, "searched": searched, "frozen_direct_rule": True}
    return {"case": None, "searched": searched, "frozen_direct_rule": True}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("scout", "A", "B", "C", "D"))
    args = parser.parse_args()
    frozen, _ = pins()
    path = OUT / "activation-roster.json"
    if args.action == "scout":
        if not path.exists():
            fixed(path, scout(frozen))
        print(read(path), flush=True)
        return
    row = read(path)["case"]
    require(row is not None, "No active performance case")
    pin = fixed(
        OUT / "activation-protocol.json",
        {
            "main_protocol": digest(OUT / "protocol.json"),
            "case": digest(path),
            "scout_implementation": digest(Path(__file__)),
        },
    )
    folder = OUT / "activation"
    folder.mkdir(exist_ok=True)
    output = folder / f"{args.action}.json"
    if output.exists():
        present = read(output)
        require(present["protocol"] == pin, "Activation protocol differs")
        if present["complete"]:
            return
    run("pilot", args.action, pin, folder, [row], frozen)


if __name__ == "__main__":
    main()
