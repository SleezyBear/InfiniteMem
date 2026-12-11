"""Bounded resource preflight for the merged direct selector."""

import argparse
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter, process_time

import numpy as np
import psutil

from llm_memory_lab.store import Message
from research.context_selection.data import digest

from .counterfactual_data import DESTINATION, read, write_new
from .counterfactual_live import direct_context
from .counterfactual_student import DirectNecessity, MergedLinguisticBackbone

RAM_LIMIT = 250_000_000


def peak(process):
    state = process.memory_info()
    return getattr(state, "peak_wset", state.rss)


def measure_request(
    runtime, question, constructor, calibration, capacity, graph, head, arm,
    include_token_cards,
):
    from .live_continuation import budget

    matched = arm == "matched-tokens"
    mode = "token" if matched else False
    routed = []

    def select(frame, bank, stock, full):
        del bank, stock, full
        routed.extend(message.id for message in frame.history)
        hidden, owners = graph.hidden_tokens(question, frame.history)
        logits = head.forward_merged(hidden, owners)
        measure, limit = budget(runtime, frame, capacity, matched)
        chosen = direct_context(logits, list(range(len(frame.history))), frame, measure, limit)
        return [frame.history[i].id for i in sorted(chosen)]

    start, cpu = perf_counter(), process_time()
    runtime.stock_request(question, calibration, capacity, matched=mode)
    stock = (perf_counter() - start) * 1000, (process_time() - cpu) * 1000
    start, cpu = perf_counter(), process_time()
    selection, runtime_stats = runtime.request(
        question, constructor, calibration, capacity, select, matched=mode,
        bind_sessions=True, include_token_cards=include_token_cards,
    )
    return {
        "arm": arm,
        "selected": len(selection),
        "selected_ids": selection,
        "routed_ids": routed,
        "stock_wall_ms": stock[0],
        "stock_cpu_ms": stock[1],
        "direct_wall_ms": (perf_counter() - start) * 1000,
        "direct_cpu_ms": (process_time() - cpu) * 1000,
        "route_ms": runtime_stats["route_and_source_read_ms"],
        "token_cards_ms": runtime_stats["token_cards_ms"],
    }


def measure_case(case, setup, process):
    from .bounded_runtime import FastStockRuntime

    constructor, calibration, capacity, graph, head, include_token_cards = setup
    question = Message(**case["question"])
    history = [Message(**item) for item in case["history"]]
    results = []
    with TemporaryDirectory(dir=DESTINATION) as temp:
        with FastStockRuntime(Path(temp) / "memory.sqlite3", token_capacity=capacity) as runtime:
            start = perf_counter()
            runtime.extend(history)
            index = (perf_counter() - start) * 1000
            if peak(process) > RAM_LIMIT:
                return results, "memory initialization and indexing exceeded the limit"
            for arm in ("characters", "matched-tokens"):
                outcome = measure_request(
                    runtime, question, constructor, calibration, capacity, graph, head, arm,
                    include_token_cards,
                )
                results.append(outcome | {
                    "messages": len(history),
                    "initial_index_ms": index,
                    "peak_bytes": peak(process),
                })
                if peak(process) > RAM_LIMIT:
                    return results, "the index and completed request exceeded the limit"
    return results, None


def run(artifact, output, threads, compact, include_token_cards, export_manifest=None):
    sys.path.insert(0, str(Path("scripts").resolve()))
    from research.context_repair.tools.count_only_qwen import DEFAULT, CountOnlyCapacity

    from .evaluate import CALIBRATION, load_constructor

    if output.exists():
        raise FileExistsError(output)
    process = psutil.Process()
    if export_manifest:
        from .counterfactual_export import load_cpu_export

        graph, head, export = load_cpu_export(artifact, export_manifest, threads=threads)
        expected = export["model_sha256"]
    else:
        export = read(artifact.parent / "export.json")
        weights = DESTINATION / "curve-1000/requests-1000/counterfactual-epoch-03.npz"
        pin = read(artifact.with_suffix(".json")) if compact else export
        expected = pin["compact_sha256"] if compact else pin["merged_sha256"]
        if compact and pin["source_float_sha256"] != export["merged_sha256"]:
            raise ValueError("The compact model does not descend from the pinned float model")
        if digest(weights) != export["head_sha256"] or digest(artifact) != expected:
            raise ValueError("The fitted head or fused model differs")
        graph = MergedLinguisticBackbone(artifact, threads=threads)
        head = DirectNecessity(np.ones(256, dtype="f"))
        with np.load(weights, allow_pickle=False) as parameters:
            head.weights = {name: parameters[name] for name in parameters.files}
    tokenizer = CountOnlyCapacity(DEFAULT.with_name("qwen-count-only-mapped"))
    calibration = read(CALIBRATION)["calibration"]["individual"]
    setup = load_constructor(), calibration, tokenizer, graph, head, include_token_cards
    roster = DESTINATION / "sgd-natural-history-development.json"
    cases = read(roster)["cases"]
    rows = []
    stopped = None
    for i in (7, 58, 123):
        if peak(process) > RAM_LIMIT:
            stopped = "startup or prior request exceeded the limit"
            break
        measured, stopped = measure_case(cases[i], setup, process)
        rows.extend(measured)
        if stopped:
            break
    result = {
        "scope": "indexed RAM preflight, without latency or scalability clearance",
        "artifact_sha256": expected,
        "roster_sha256": digest(roster),
        "threads": threads,
        "computed_legacy_token_cards": include_token_cards,
        "latest_peak_bytes": peak(process),
        "limit_bytes": RAM_LIMIT,
        "stopped_on_capacity": stopped,
        "requests": rows,
        "answering_calls": 0,
    }
    write_new(output, result)
    print({k: v for k, v in result.items() if k != "requests"}, flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--artifact", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--threads", type=int, default=2)
    parser.add_argument("--compact", action="store_true")
    parser.add_argument("--include-token-cards", action="store_true")
    parser.add_argument("--export-manifest", type=Path)
    args = parser.parse_args()
    run(
        args.artifact, args.output, args.threads, args.compact, args.include_token_cards,
        args.export_manifest,
    )
