"""Run the committed independent roster inside evaluator custody."""

import argparse
from collections import defaultdict
from pathlib import Path
from tempfile import TemporaryDirectory

from llm_memory_lab.memory import Source
from llm_memory_lab.store import Message
from research.context_repair.tools.count_only_qwen import DEFAULT, CountOnlyCapacity
from research.context_selection.data import digest, read, write
from research.context_selector.data import witnesses

from .audit_live_inputs import load_settings
from .bounded_runtime import FastStockRuntime
from .evaluate import CALIBRATION
from .evaluate_evidence_state import ARMS
from .validate_realtalk import char_measure, verify
from .verify_semantic_completion import measure

ROSTER_SIZE = 120
MINIMUM_GAINS = 10
SEED = "InfiniteMem-independent-suitability-v1"


def verified_roster(registration, path):
    if registration["seed"] != SEED or registration["roster_sha256"] != digest(path):
        raise ValueError("The roster does not match the preregistration")
    cases = read(path)
    if len(cases) != ROSTER_SIZE:
        raise ValueError("Expected exactly 120 registered questions")
    locators = [case["case_id"] for case in cases]
    questions = {" ".join(case["question"]["text"].casefold().split()) for case in cases}
    if locators != registration["author_roster"] or len(set(locators)) != ROSTER_SIZE:
        raise ValueError("The registered author locators differ")
    if len(questions) != ROSTER_SIZE or "" in questions:
        raise ValueError("The roster contains an empty or duplicate question")
    return cases


def reply_closed_groups(case, history):
    groups = []
    for evidence in witnesses(case):
        closure = set(evidence)
        pending = list(evidence)
        while pending:
            parent = history[pending.pop()].message.reply_to
            if parent is not None and parent not in closure:
                closure.add(parent)
                pending.append(parent)
        groups.append(sorted(closure))
    if not groups or any(not group for group in groups):
        raise ValueError("Every registered question requires verified original evidence")
    return groups


def baseline_row(runtime, case, question, history, calibration, capacity):
    pair = {}
    groups = reply_closed_groups(case, history)
    characters = char_measure(question, history)
    budgets = (characters, lambda ids: capacity.exact(question, history, ids))
    limits = (6000, capacity.limit)
    for arm, count, limit in zip(ARMS, budgets, limits, strict=True):
        token_arm = arm == "matched-tokens"
        char_ids, token_ids = runtime.stock_request(
            question, calibration, capacity, matched="token" if token_arm else False,
        )
        selected = token_ids if token_arm else char_ids
        if count(selected) > limit:
            raise ValueError("Compression exceeded the exact allowance")
        delivered = set(selected)
        complete = any(set(group) <= delivered for group in groups)
        pair[arm] = {
            "stock": selected, "complete": complete,
            "feasible_incomplete": not complete and any(count(group) <= limit for group in groups),
        }
    return pair


def summarize_baseline(rows):
    summary = {}
    for arm in ARMS:
        complete = sum(pair[arm]["complete"] for pair in rows.values())
        feasible = sum(pair[arm]["feasible_incomplete"] for pair in rows.values())
        summary[arm] = {
            "compression_complete": complete,
            "feasible_incomplete": feasible,
            "suitable": ROSTER_SIZE - complete >= MINIMUM_GAINS and feasible >= MINIMUM_GAINS,
        }
    return summary


def run(args):
    freeze = read(args.freeze)
    verify(freeze)
    if (not freeze.get("qualified") or freeze["settings"]["pooled_span_batch"] != 1
            or freeze["settings"]["routed_semantic_mode"] != "fitted-reconciliation"):
        raise ValueError("The candidate has not completed development and resource qualification")
    contract = {
        "freeze_sha256": digest(args.freeze), "registration_sha256": digest(args.registration),
        "roster_sha256": digest(args.roster),
    }
    if args.public.exists():
        raise FileExistsError("Choose a new aggregate output")
    registration = read(args.registration)
    if registration["freeze_sha256"] != contract["freeze_sha256"]:
        raise ValueError("The roster was registered for another candidate")
    cases = verified_roster(registration, args.roster)
    prior = None
    if args.phase == "baseline":
        if args.private_baseline.exists():
            raise FileExistsError("Choose an unused private baseline path")
    else:
        if args.suitability is None:
            raise ValueError("Candidate scoring requires the committed aggregate baseline")
        prior = read(args.private_baseline)
        preflight = read(args.suitability)
        if prior["contract"] != contract or preflight["contract"] != contract:
            raise ValueError("The baseline was computed for another candidate or roster")
        expected = summarize_baseline(prior["rows"])
        if expected != preflight["summary"] or not all(s["suitable"] for s in expected.values()):
            raise ValueError("The registered population did not pass suitability")
        if digest(args.private_baseline) != preflight["private_baseline_sha256"]:
            raise ValueError("The private baseline differs from the committed preflight")
    by_history = defaultdict(list)
    for case in cases:
        by_history[tuple(Message(**row) for row in case["history"])].append(case)
    capacity = CountOnlyCapacity(DEFAULT.with_name("qwen-count-only-mapped"))
    calibration = read(CALIBRATION)["calibration"]["individual"]
    settings = load_settings(freeze) if prior is not None else None
    recorded = {}
    totals = {arm: {"gains": 0, "losses": 0, "complete": 0, "compression_complete": 0}
              for arm in ARMS}
    for originals, group in by_history.items():
        history = {message.id: Source(i, message) for i, message in enumerate(originals, 1)}
        with TemporaryDirectory(dir=args.private_baseline.parent) as directory:
            root = Path(directory)
            with FastStockRuntime(root / "index.sqlite3", token_capacity=capacity) as runtime:
                runtime.extend(originals)
                for case in group:
                    key = case["case_id"]
                    if prior is None:
                        recorded[key] = baseline_row(
                            runtime, case, Message(**case["question"]), history, calibration,
                            capacity,
                        )
                        continue
                    reviewed = case | {"alternatives": reply_closed_groups(case, history)}
                    rows = measure(
                        runtime, root, reviewed, capacity, settings, root / "pooled.npz",
                        freeze["settings"]["routed_semantic_mode"], canonical_spans=True,
                    )
                    for row in rows:
                        arm = row["arm"]
                        reference = prior["rows"][key][arm]
                        if row["stock"] != reference["stock"]:
                            raise ValueError("Candidate request used different Compression")
                        if row["before_complete"] != reference["complete"]:
                            raise ValueError("The two phases used different evidence groups")
                        for target, field in (("complete", "complete"), ("gains", "gains"),
                                              ("losses", "losses"),
                                              ("compression_complete", "before_complete")):
                            totals[arm][target] += int(row[field])
    if prior is None:
        write(args.private_baseline, {"contract": contract, "rows": recorded})
        summary = summarize_baseline(recorded)
        write(args.public, {
            "contract": contract, "summary": summary, "answering_calls": 0,
            "private_baseline_sha256": digest(args.private_baseline),
            "suitable": all(s["suitable"] for s in summary.values()),
        })
    else:
        passed = all(s["gains"] >= MINIMUM_GAINS and s["losses"] == 0 for s in totals.values())
        write(args.public, {
            "contract": contract, "summary": totals, "answering_calls": 0,
            "suitability_sha256": digest(args.suitability),
            "passed": passed,
        })


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("phase", choices=("baseline", "candidate"))
    for name in ("freeze", "registration", "roster", "private-baseline", "public"):
        parser.add_argument(f"--{name}", type=Path, required=True)
    parser.add_argument("--suitability", type=Path)
    run(parser.parse_args())


if __name__ == "__main__":
    main()
