"""Checkpoint a frozen QAConv replay one complete history at a time."""

import argparse
import json
from pathlib import Path

from research.context_repair.tools.count_only_qwen import DEFAULT, CountOnlyCapacity
from research.context_selection.data import digest, read, write

from .audit_live_continuation import live_records
from .evaluate_evidence_state import ARMS, summarize
from .validate_qaconv import HELD_OUT_POLICY, TARGET, verified_release
from .validate_realtalk import feasibility, verify

POLICIES = {"stock", "semantic", "unified", "episode-repairs", HELD_OUT_POLICY}
EXPECTED = {(arm, policy) for arm in ARMS for policy in POLICIES}


def validate_records(records, case_id):
    pairs = {(row["arm"], row["policy"]) for row in records if row["id"] == case_id}
    if len(records) != len(EXPECTED) or pairs != EXPECTED:
        raise ValueError(f"Missing or inconsistent policy decisions for {case_id}")


def score(freeze, release, annotations, output, checkpoint_dir, limit=None):
    if output.exists():
        raise FileExistsError(output)
    lock, downloaded = verified_release(freeze, release)
    inputs = output.with_suffix(".cases.json"), output.with_suffix(".population.json")
    cases_file, population_file = inputs
    population, reviews = read(population_file), read(annotations)
    verify(population)
    verify(reviews)
    freeze_hash, release_hash = digest(freeze), digest(release / "release.json")
    decisions = read(cases_file)
    target_count = len(decisions)
    if (population["freeze_sha256"] != freeze_hash or population["release"] != downloaded
            or reviews["freeze_sha256"] != freeze_hash or reviews["release_sha256"] != release_hash
            or population["pins"] != {str(p): digest(p) for p in (cases_file, annotations)}
            or target_count != population["cases"] or target_count != TARGET
            or len({c["case_id"] for c in decisions}) != TARGET
            or len({c["family"] for c in decisions}) != TARGET):
        raise ValueError("Population artifacts differ from the frozen source review")

    source_hash = digest(population_file)
    gathered = {}
    pending = {}
    for position, case in enumerate(decisions, 1):
        case_id = case["case_id"]
        checkpoint = checkpoint_dir / f"{position:03}.json"
        if checkpoint.exists():
            saved = read(checkpoint)
            if (saved["population_sha256"], saved["freeze_sha256"]) != (source_hash, freeze_hash):
                raise ValueError(f"Checkpoint is from a different frozen evaluation: {checkpoint}")
            validate_records(saved["records"], case_id)
            gathered[case_id] = saved["records"]
        else:
            pending[case_id] = (checkpoint, case)

    print(f"Verified {len(gathered)} of {target_count} completed histories", flush=True)
    capacity = CountOnlyCapacity(DEFAULT.with_name("qwen-count-only-mapped"))
    weights = [Path(lock[k]) for k in ("attributed", "keep", "candidate")]
    selected = [case for _, case in pending.values()][:limit]
    current = []
    for row in live_records(selected, capacity, weights, None):
        current.append(row)
        if len(current) == len(EXPECTED):
            case_id = row["id"]
            validate_records(current, case_id)
            checkpoint, _ = pending[case_id]
            write(checkpoint, {"population_sha256": source_hash, "freeze_sha256": freeze_hash,
                               "records": current})
            gathered[case_id] = current
            current = []
            if len(gathered) % 5 == 0 or len(gathered) == target_count:
                print(f"Checkpointed {len(gathered)} of {target_count} histories", flush=True)
    if current or len(gathered) < target_count and limit is None:
        raise ValueError("The frozen scorer returned an incomplete request")
    if len(gathered) < target_count:
        return
    records = [r for c in decisions for r in gathered[c["case_id"]]]
    summary = summarize(records)
    threshold = lock["threshold"]
    passed = all(summary[f"{arm}:{HELD_OUT_POLICY}"]["gains"] >= threshold["gains"]
                 and summary[f"{arm}:{HELD_OUT_POLICY}"]["losses"] == threshold["losses"]
                 and summary[f"{arm}:{HELD_OUT_POLICY}"]["cases"] == TARGET for arm in ARMS)
    write(output, {"passed": passed, "freeze_sha256": freeze_hash, "population": population,
                   "summary": summary, "records": records,
                   "witness_capacity": feasibility(decisions, capacity), "answering_calls": 0,
                   "checkpoint_runner_sha256": digest(Path(__file__))})
    print(json.dumps({"passed": passed, "summary": summary}), flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for argument in ("freeze", "release", "annotations", "output", "checkpoints"):
        parser.add_argument(f"--{argument}", type=Path, required=True)
    parser.add_argument("--limit", type=int, help="Maximum new histories to score before exiting")
    args = parser.parse_args()
    if args.limit is not None and args.limit < 1:
        parser.error("--limit must be at least one")
    score(args.freeze, args.release, args.annotations, args.output, args.checkpoints, args.limit)


if __name__ == "__main__":
    main()
