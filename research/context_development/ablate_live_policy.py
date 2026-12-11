"""Measure selection components on exposed originals through the live request engine."""

import argparse
import re
from contextlib import ExitStack
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from llm_memory_lab.store import Message
from research.context_interaction import model as attribution_features
from research.context_repair.tools.count_only_qwen import DEFAULT, CountOnlyCapacity
from research.context_selection.data import digest, read, write
from research.context_selection_phase2.model import Frame

from . import compact, continuation_evidence, live_continuation, retention
from .bounded_runtime import FastStockRuntime
from .data import OUT
from .evaluate import CALIBRATION, load_constructor
from .evaluate_evidence_state import ARMS, baseline, compare, input_paths, summarize
from .fixture_eval import arm_meter
from .live_episode_selector import repair_episode, select_with_repairs
from .live_selector import select_originals
from .selector import Model
from .semantic_features import LiveSemanticFeatures
from .semantic_selector import select_case as semantic_select
from .unified import Heads
from .validate_realtalk import verify

BOARDS = ("locomo-exposed", "personamem-exposed", "previous", "fresh", "crowded", "halumem-early")
ORIGINAL_ROLE = attribution_features.role_signals
ORIGINAL_ADJACENT = continuation_evidence.select


def ordinary_role(full, cue, message):
    values = ORIGINAL_ROLE(full, cue, message)
    voice = (message.model or "").removeprefix("speaker:").casefold()
    phrase = (full + " " + cue).casefold()
    values[2] = len(voice) > 1 and bool(
        re.search(r"(?<!\w)" + re.escape(voice) + r"(?!\w)", phrase)
    )
    return values


def ordinary_features(stack):
    original_init = Frame.__init__

    def initializer(frame, *args, **kwargs):
        original_init(frame, *args, **kwargs)
        frame.query_anchors = frame.words

    stack.enter_context(patch.object(Frame, "__init__", initializer))
    stack.enter_context(patch.object(attribution_features, "role_signals", ordinary_role))
    stack.enter_context(patch.object(compact, "role_signals", ordinary_role))


def no_candidates(*args, **kwargs):
    return ()


def no_protected(*args, **kwargs):
    return frozenset()


def allow_claims(*args, **kwargs):
    return True


def no_learned_adjacent(view, incumbent, choices, count, limit, model, removal=None, **kwargs):
    return ORIGINAL_ADJACENT(view, incumbent, (), count, limit, model, removal, **kwargs)


def ablate_request(engine, question, constructor, calibration, capacity, semantic, heads, weights,
                   *, matched):
    attributed, unbound, continuation = weights
    arm = "matched-tokens" if matched else "characters"

    def choose(frame, bank, characters, tokens):
        stock_ids = tokens if matched else characters
        count, limit = arm_meter(frame, capacity, arm)
        stock = frozenset(frame.ids[i] for i in stock_ids)
        semantic_ids = semantic_select(frame, semantic, stock_ids, count, limit)
        unified, _ = baseline(frame, bank, stock_ids, count, limit, semantic, heads, arm)
        with patch.object(retention, "competing_accounts", no_protected):
            learned = select_originals(
                engine, frame, bank, stock_ids, capacity, semantic, heads, matched_tokens=matched,
                attributed=attributed, unbound=unbound, first_person=True,
            )
        integrated = select_with_repairs(
            engine, frame, bank, stock_ids, capacity, semantic, heads, matched_tokens=matched,
            attributed=attributed, unbound=unbound,
        )
        originals = tuple(m for session in frame.session_originals.values() for m in session)
        repaired, _ = repair_episode(frame, originals, semantic, stock, stock, count, limit)
        rules = dict(integrated, selected=[frame.history[i].id for i in sorted(repaired)], meta={})
        controls = {"stock": stock, "semantic": semantic_ids, "unified": unified}
        return learned, integrated, rules, controls, stock_ids

    def finalize(snapshot, initial):
        learned, integrated, rules, controls, stock = initial
        routed = integrated["frame"]

        def run(starting, alternative, *, risk=unbound, bound=attributed):
            result = live_continuation.apply_continuation(
                engine, dict(starting, meta=dict(starting["meta"])), capacity, semantic,
                continuation, risk, matched_tokens=matched, snapshot=snapshot,
                alternative=alternative, attributed=bound,
            )
            frame = result["frame"]
            return frame, frozenset(frame.ids[i] for i in result["selected"])

        variants = {name: (routed, selection) for name, selection in controls.items()}
        variants["learned-base"] = (routed, frozenset(routed.ids[i] for i in learned["selected"]))
        variants["full"] = run(integrated, controls["semantic"])
        variants["full-minus-semantic-exchange"] = run(integrated, frozenset())
        with patch.object(continuation_evidence, "select", no_learned_adjacent):
            variants["full-minus-continuation-head"] = run(integrated, controls["semantic"])
            variants["rules-only"] = run(rules, frozenset(), risk=None, bound=None)
        with ExitStack() as disabled:
            for name in ("location_units", "fact_units", "activity_units"):
                disabled.enter_context(patch.object(live_continuation, name, no_candidates))
            disabled.enter_context(patch.object(continuation_evidence, "explicit_support",
                                                no_protected))
            disabled.enter_context(patch.object(continuation_evidence, "competing_accounts",
                                                no_protected))
            disabled.enter_context(patch.object(continuation_evidence, "retains_claims",
                                                allow_claims))
            variants["learned-only"] = run(learned, controls["semantic"])
        return variants, stock

    selected, _ = engine.request(
        question, constructor, calibration, capacity, choose, matched="token" if matched else False,
        bind_sessions=True, finalize=finalize,
    )
    return selected


def run_board(args, board, lock, provenance):
    source = input_paths(OUT, board)[0]
    corpus = read(source)
    ordered = sorted(corpus, key=lambda row: sha256(row["case_id"].encode()).digest())
    end = args.offset + args.limit if args.limit is not None else None
    cases = ordered[args.offset:end]
    if not cases:
        raise ValueError(f"No cases in the requested range for {board}")
    evidence_inputs = provenance | {str(source): digest(source)}
    configuration = {"ordinary_features": args.ordinary_features, "limit": args.limit,
                     "offset": args.offset}
    completed = {}
    for position, case in enumerate(cases, 1):
        checkpoint = args.output / board / f"{position:03}.json"
        if checkpoint.exists():
            saved = read(checkpoint)
            if (saved["pins"] != evidence_inputs or saved["case"] != case["case_id"]
                    or saved["configuration"] != configuration):
                raise ValueError(f"Checkpoint has different inputs: {checkpoint}")
            completed[case["case_id"]] = saved["results"]
    capacity = CountOnlyCapacity(DEFAULT.with_name("qwen-count-only-mapped"))
    weights = [Model.load(Path(lock[name])) for name in ("attributed", "keep", "candidate")]
    constructor, heads = load_constructor(), Heads.load()
    calibration = read(CALIBRATION)["calibration"]["individual"]
    with ExitStack() as features:
        if args.ordinary_features:
            ordinary_features(features)
        histories = {}
        for position, case in enumerate(cases, 1):
            if case["case_id"] in completed:
                continue
            history = tuple(Message(**row) for row in case["history"])
            histories.setdefault(history, []).append((position, case))
        for history, prompts in histories.items():
            with TemporaryDirectory(dir=OUT) as temp:
                database = Path(temp) / "memory.sqlite3"
                with FastStockRuntime(database, token_capacity=capacity) as engine:
                    engine.extend(history)
                    semantic = LiveSemanticFeatures(
                        Path(temp) / "semantic.npz", engine.encoder.encoder,
                    )
                    for position, case in prompts:
                        question = Message(**case["question"])
                        results = []
                        for arm in ARMS:
                            variants, stock = ablate_request(
                                engine, question, constructor, calibration, capacity, semantic,
                                heads, weights, matched=arm == "matched-tokens",
                            )
                            for policy, (frame, choice) in variants.items():
                                count, limit = arm_meter(frame, capacity, arm)
                                results.append(compare(case, arm, policy, frame, choice, stock,
                                                       count, limit, capacity))
                        completed[case["case_id"]] = results
                        write(args.output / board / f"{position:03}.json", {
                            "pins": evidence_inputs, "configuration": configuration,
                            "case": case["case_id"], "results": results,
                        })
                        print(board, f"{len(completed)}/{len(cases)}", flush=True)
    rows = [r for case in cases for r in completed[case["case_id"]]]
    write(args.output / f"{board}.json", {"pins": evidence_inputs, "board": board,
          "configuration": configuration, "records": rows,
          "summary": summarize(rows), "answering_calls": 0})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--freeze", type=Path, required=True)
    parser.add_argument("--board", choices=BOARDS, nargs="+", required=True)
    parser.add_argument("--limit", type=int)
    parser.add_argument("--offset", type=int, default=0)
    parser.add_argument("--ordinary-features", action="store_true")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.limit is not None and args.limit < 1:
        parser.error("--limit must be positive")
    if args.offset < 0:
        parser.error("--offset cannot be negative")
    lock = read(args.freeze)
    verify(lock)
    sources = (args.freeze, Path(__file__),
               Path("research/context_interaction/model.py"),
               Path("research/context_selection_phase2/model.py"))
    provenance = {str(path): digest(path) for path in sources}
    for board in args.board:
        completed = args.output / f"{board}.json"
        if completed.is_file():
            saved = read(completed)
            verify(saved)
            if saved["configuration"] != {
                "ordinary_features": args.ordinary_features, "limit": args.limit,
                "offset": args.offset,
            }:
                raise ValueError(f"Completed board has different options: {completed}")
            continue
        run_board(args, board, lock, provenance)


if __name__ == "__main__":
    main()
