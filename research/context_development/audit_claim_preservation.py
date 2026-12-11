"""Verify the final claim veto against previously captured exact live contexts."""

import argparse
import json
from itertools import product
from pathlib import Path

import numpy as np

from llm_memory_lab.store import Message
from research.context_selection.data import digest, read, write
from research.context_selection_phase2.model import DIM, Frame
from research.context_selector.audit import archive_cases

from .claim_preservation import retains_claims
from .data import OUT
from .evaluate_evidence_state import ARMS, input_paths, summarize


def original_inputs(pins, snapshots):
    inputs = {}
    for name, expected in pins.items():
        path = Path(name)
        if not path.is_file() or digest(path) != expected:
            copies = (folder / path.name for folder in snapshots)
            path = next((copy for copy in copies if copy.is_file() and digest(copy) == expected),
                        None)
            if path is None:
                raise ValueError(f"The original live audit used a different input at {name}")
        inputs[str(path)] = expected
    return inputs


def guard_records(records, earlier, cases):
    incumbents = {(r["id"], r["arm"]): r for r in earlier if r["policy"] == "episode-repairs"}
    cases = {case["case_id"]: case for case in cases}
    result = []
    vetoed = []
    for row in records:
        if row["policy"] != "continuation":
            result.append(row)
            continue
        identity = row["id"], row["arm"]
        incumbent = incumbents[identity]
        case = cases[row["id"]]
        available = set(row["pool"])
        history = [Message(**m) for m in case["history"] if m["id"] in available]
        question = Message(**case["question"])
        frame = Frame(question, history, np.zeros((len(history), DIM), "f"),
                      np.zeros((2, DIM), "f"), [question.text])
        before = frozenset(frame.ids[i] for i in incumbent["selected"])
        after = frozenset(frame.ids[i] for i in row["selected"])
        if retains_claims(frame, before, after):
            result.append(row)
            continue
        vetoed.append({"id": row["id"], "arm": row["arm"], "trial_cost": row["cost"],
                      "retained_cost": incumbent["cost"]})
        result.append(incumbent | {
            "policy": "continuation", "pool": row["pool"],
            "candidate_has_witness": row["candidate_has_witness"],
            "incumbent_complete": incumbent["complete"], "claim_veto": True,
            "outside_routed_originals": [], "continuation_removals": [], "semantic_removals": [],
        })
    return {"records": result, "summary": summarize(result), "vetoed": vetoed}


def audit(reference, snapshot, run_pins=None):
    observed = read(run_pins or reference)
    inputs = original_inputs(observed["pins"], snapshot)
    cases_path = input_paths(OUT, observed["board"])[0]
    cases = read(cases_path)
    if run_pins is None:
        records = observed["records"]
    else:
        if digest(Path(observed["shared_run"])) != observed["shared_run_sha256"]:
            raise ValueError("The shared execution's earlier receipt changed")
        records = [json.loads(line) for line in reference.read_text(encoding="utf-8").splitlines()]
        policies = ("stock", "unified", "semantic", "episode-repairs", "continuation")
        expected = set(product([case["case_id"] for case in cases], ARMS, policies))
        actual = {(r["id"], r["arm"], r["policy"]) for r in records}
        if (len(cases) != observed["expected_cases"] or len(expected) != len(records)
                or actual != expected):
            raise ValueError("The live decision ledger is incomplete or has duplicate records")
        inputs[str(run_pins)] = digest(run_pins)
    guarded = guard_records(records, records, cases)
    source = Path(__file__).with_name("claim_preservation.py")
    return {
        "board": observed["board"], **guarded,
        "reference_sha256": digest(reference), "answering_calls": 0,
        "pins": inputs | {str(path): digest(path) for path in (
            reference, cases_path, Path(__file__), source,
        )},
    }


def audit_fixtures(reference, episode_files, snapshot):
    observed = read(reference)
    inputs = original_inputs(observed["inputs"], snapshot)
    earlier = {}
    for path in episode_files:
        earlier.update(read(path)["boards"])
        inputs[str(path)] = digest(path)
    boards = {}
    for name, board in observed["boards"].items():
        cases = archive_cases() if name == "archive" else read(input_paths(OUT, name)[0])
        boards[name] = guard_records(board["records"], earlier[name]["records"], cases)
    return {
        "boards": boards, "model_sha256": observed["model_sha256"], "answering_calls": 0,
        "inputs": inputs | {str(path): digest(path) for path in (
            reference, Path(__file__), Path(__file__).with_name("claim_preservation.py"),
        )},
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--reference", type=Path, required=True)
    parser.add_argument("--snapshot", nargs="+", type=Path, required=True)
    parser.add_argument("--episodes", nargs="+", type=Path)
    parser.add_argument("--run-pins", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error("Choose a fresh output path")
    if args.episodes:
        result = audit_fixtures(args.reference, args.episodes, args.snapshot)
        vetoes = {name: board["vetoed"] for name, board in result["boards"].items()}
    else:
        result = audit(args.reference, args.snapshot, args.run_pins)
        vetoes = {result["board"]: result["vetoed"]}
    write(args.output, result)
    print(vetoes, flush=True)


if __name__ == "__main__":
    main()
