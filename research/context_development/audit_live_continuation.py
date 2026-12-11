"""Score exposed continuation boards through the live research entry point."""

import argparse
import json
from collections import defaultdict
from pathlib import Path
from tempfile import TemporaryDirectory

from llm_memory_lab.store import Message
from research.context_repair.tools.count_only_qwen import DEFAULT, CountOnlyCapacity
from research.context_selection.data import digest, read, write
from research.context_selector.audit import archive_cases

from .bounded_runtime import FastStockRuntime
from .data import OUT
from .evaluate import CALIBRATION, load_constructor
from .evaluate_evidence_state import ARMS, baseline, compare, input_paths, summarize
from .fixture_eval import arm_meter
from .live_continuation import apply_continuation
from .live_episode_selector import select_with_repairs
from .selector import Model
from .semantic_features import LiveSemanticFeatures
from .semantic_selector import select_case as semantic_select
from .unified import Heads


def live_records(cases, capacity, paths, semantic_path):
    attributed, unbound, continuation = [Model.load(p) for p in paths]
    constructor, heads = load_constructor(), Heads.load()
    calibration = read(CALIBRATION)["calibration"]["individual"]
    histories = defaultdict(list)
    for case in cases:
        histories[tuple(Message(**row) for row in case["history"])].append(case)
    for originals, prompts in histories.items():
        with TemporaryDirectory(dir=OUT) as root:
            database = Path(root) / "memory.sqlite3"
            with FastStockRuntime(database, token_capacity=capacity) as engine:
                engine.extend(originals)
                cache = semantic_path or Path(root) / "semantic.npz"
                semantic = LiveSemanticFeatures(cache, engine.encoder.encoder)
                for case in prompts:
                    question = Message(**case["question"])
                    for arm in ARMS:
                        matched = arm == "matched-tokens"

                        def choose(frame, bank, base, full):
                            stock = full if matched else base
                            selected = select_with_repairs(
                                engine, frame, bank, stock, capacity, semantic, heads,
                                matched_tokens=matched, attributed=attributed, unbound=unbound,
                            )
                            count, cap = arm_meter(frame, capacity, arm)
                            unified, _ = baseline(frame, bank, stock, count, cap, semantic,
                                                  heads, arm)
                            references = {
                                "stock": frozenset(frame.ids[i] for i in stock),
                                "unified": unified,
                                "semantic": semantic_select(frame, semantic, stock, count, cap),
                                "episode-repairs": frozenset(
                                    frame.ids[i] for i in selected["selected"]
                                ),
                            }
                            return selected, references

                        def finalize(snapshot, selected):
                            current, references = selected
                            routed = current["frame"]
                            current = apply_continuation(
                                engine, current, capacity, semantic, continuation, unbound,
                                matched_tokens=matched, snapshot=snapshot,
                                alternative=references["semantic"], attributed=attributed,
                            )
                            return current, references, routed

                        (current, references, routed), _ = engine.request(
                            question, constructor, calibration, capacity, choose,
                            matched="token" if matched else False, bind_sessions=True,
                            finalize=finalize,
                        )
                        stock = current["stock"]
                        count, cap = arm_meter(routed, capacity, arm)
                        for name, selection in references.items():
                            yield compare(case, arm, name, routed, selection, stock, count, cap,
                                          capacity)
                        frame = current["frame"]
                        count, cap = arm_meter(frame, capacity, arm)
                        selection = frozenset(frame.ids[i] for i in current["selected"])
                        yield compare(case, arm, "continuation", frame, selection, stock, count,
                                      cap, capacity) | {
                            "outside_routed_originals": sorted(
                                set(current["selected"]) - routed.ids.keys()
                            ),
                            "continuation_removals": current["meta"].get(
                                "continuation_removals", []
                            ),
                            "semantic_removals": current["meta"].get(
                                "semantic_evidence_removals", []
                            ),
                        }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--board", required=True)
    parser.add_argument("--attributed", type=Path, required=True)
    parser.add_argument("--unbound", type=Path, required=True)
    parser.add_argument("--model", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--case", nargs="+")
    parser.add_argument("--semantic-cache", type=Path)
    args = parser.parse_args()
    if args.output.exists():
        parser.error("Choose a fresh live audit path")
    source = None if args.board == "archive" else input_paths(OUT, args.board)[0]
    cases = archive_cases() if source is None else read(source)
    if args.case:
        cases = [case for case in cases if case["case_id"] in args.case]
        if len(cases) != len(set(args.case)):
            parser.error("A requested case could not be found in this board")
    capacity = CountOnlyCapacity(DEFAULT.with_name("qwen-count-only-mapped"))
    weights = args.attributed, args.unbound, args.model
    code = [Path(__file__).with_name(name) for name in (
        "engine.py", "continuation_evidence.py", "live_continuation.py", "live_episode_selector.py",
        "semantic_evidence.py", "location_evidence.py", "explicit_fact_evidence.py",
        "claim_preservation.py", "experienced_activity.py",
    )]
    pins = [Path(__file__), *code, *weights,
            *(p for p in (source, args.semantic_cache) if p is not None)]
    identities = {str(p): digest(p) for p in pins}
    with args.output.with_suffix(".jsonl").open("x", encoding="utf-8") as stream:
        records = []
        for row in live_records(cases, capacity, weights, args.semantic_cache):
            stream.write(json.dumps(row) + "\n")
            stream.flush()
            records.append(row)
            if len(records) % 30 == 0:
                print("live original decisions", len(records), flush=True)
    summary = summarize(records)
    if any(digest(Path(name)) != value for name, value in identities.items()):
        raise ValueError("Live audit inputs changed while the original decisions were running")
    write(args.output, {"board": args.board, "summary": summary, "records": records,
                        "answering_calls": 0, "pins": identities})
    print(json.dumps(summary), flush=True)


if __name__ == "__main__":
    main()
