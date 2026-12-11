"""Check binding selection against saved live routes and genuine Compression."""

import argparse
import sys
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter

import numpy as np

from llm_memory_lab.store import Message
from research.context_selection.data import digest, read
from research.context_selection_phase2.model import CAP, DIM, Frame

from .counterfactual_data import DESTINATION, EXPOSED, write_new
from .counterfactual_live import CAPACITIES, SPAN_DIR
from .counterfactual_request_scope_data import OUT
from .requirement_binding import INACTIVE, EncodedBinding

BOARDS = {
    "natural": (
        OUT / "independent-natural-development.json",
        OUT / "independent-natural-live-development.json",
    ),
    "retained": (
        DESTINATION / "sgd-natural-history-development.json",
        DESTINATION / "live-development-baselines.json",
    ),
    "harder": (EXPOSED, SPAN_DIR / "development-witnesses.json"),
    "new-natural": (
        Path("outputs/requirement-binding/natural-development.json"),
        Path("outputs/requirement-binding/natural-baselines.json"),
    ),
}


def configuration(allowance):
    if allowance == "characters":
        return None
    if allowance != "matched-tokens":
        raise ValueError("An evaluation allowance must be specified")
    sys.path.insert(0, str(Path("scripts").resolve()))
    from research.context_repair.tools.count_only_qwen import DEFAULT, CountOnlyCapacity

    return CountOnlyCapacity(DEFAULT.with_name("qwen-count-only-mapped"))


def native_budget(frame, capacity):
    if capacity is None:
        return frame.price, CAP
    from research.context_repair.runtime import source_map

    meter = capacity.meter(frame.question, source_map(frame))

    def count(group):
        return meter.count(frame.history[i].id for i in group)

    return count, capacity.limit


def context_outcome(frame, selected, capacity):
    unsupported = [mid for mid in selected if mid not in frame.ids]
    if unsupported:
        raise ValueError("The model selected a message outside the routed originals")
    closure = frame.closure(frame.ids[mid] for mid in selected)
    measure, limit = native_budget(frame, capacity)
    cost = measure(closure)
    return ([frame.history[i].id for i in sorted(closure)], cost, limit)


def score_delivery(counts, predicted, failure, expected, support, misleading, stock):
    delivered = set(predicted) if not failure else set()
    exact = not failure and delivered in expected
    complete = not failure and any(ref <= delivered for ref in expected)
    stock_complete = any(ref <= stock for ref in expected)
    missed = min(expected, key=lambda ref: (len(ref - delivered), len(delivered - ref)))
    counts.update({
        "requests": 1, "exact": exact, "complete": complete,
        "capacity_failure": failure, "missing_originals": len(missed - delivered),
        "missing_support": len((missed & support) - delivered),
        "missing_facts_or_untyped_originals": len((missed - delivered) - support),
        "surplus_originals": len(delivered - missed),
        "verified_misleading": len(misleading & delivered),
        "false_empty": not predicted and set() not in expected,
        "correct_empty": exact and not delivered,
        "compression_complete": stock_complete,
        "gains": complete and not stock_complete,
        "losses": not complete and stock_complete,
    })


def capture_baselines():
    """Capture the new fixed development population through the unchanged live runtime."""
    from .counterfactual_live import saved_stack, ticket

    source, path = BOARDS["new-natural"]
    if path.exists():
        raise FileExistsError(path)
    roster = read(source)["cases"]
    encoders = saved_stack()
    token_capacity = configuration("matched-tokens")
    results = []
    for row in roster:
        for allowance in CAPACITIES:
            results.append(ticket(row, allowance, token_capacity, encoders, None, {}))
    write_new(path, {
        "population": "new-natural",
        "roster_sha256": digest(source),
        "records": results,
        "answering_calls": 0,
    })


def replay(model, source, baseline):
    prior = read(baseline)
    cases = read(source)["cases"]
    if prior["roster_sha256"] != digest(source):
        raise ValueError("Route receipt belongs to a different development roster")
    routes = {(row["case_id"], row["arm"]): row for row in prior["records"]}
    keys = {(row["case_id"], arm) for row in cases for arm in CAPACITIES}
    if routes.keys() != keys or len(prior["records"]) != len(routes):
        raise ValueError("A fixed request or allowance is missing from the paired route receipt")
    capacities = {arm: configuration(arm) for arm in CAPACITIES}
    totals = {arm: Counter() for arm in CAPACITIES}
    memory = {arm: Counter() for arm in CAPACITIES}
    outputs = []
    for row in cases:
        question = Message(**row["question"])
        originals = {m["id"]: Message(**m) for m in row["history"]}
        accepted = [set(ref) for ref in row["accepted_selections"]]
        support = set(row.get("supporting_originals") or ())
        misleading = set(row.get("verified_distractors") or ())
        for arm in CAPACITIES:
            route = routes[row["case_id"], arm]
            history = [originals[mid] for mid in route["routed"]]
            frame = Frame(question, history, np.zeros((len(history), DIM)),
                          np.zeros((1, DIM)), [])
            predicted, states = model.select(question, history)
            closed, cost, limit = context_outcome(frame, predicted, capacities[arm])
            overflow = cost > limit
            stock = set(route["selections"]["compression"] if "selections" in route
                        else route["compression"])
            score_delivery(totals[arm], closed, overflow, accepted, support, misleading, stock)
            if row["status"] != "no_history_needed":
                score_delivery(memory[arm], closed, overflow, accepted, support, misleading, stock)
            outputs.append({
                "case_id": row["case_id"], "arm": arm, "active_slots": (
                    None if states is None else int((states != INACTIVE).sum())
                ),
                "raw_union": list(predicted), "native_union": closed, "cost": cost,
                "limit": limit, "capacity_failure": overflow, "compression": sorted(stock),
            })
    return {"results": totals, "history_results": memory, "records": outputs}


def through_live(model, board, checkpoint):
    """Reproduce the fixed cases through fresh native stores and live delivery."""
    sys.path.insert(0, str(Path("scripts").resolve()))
    from .audit_live_inputs import load_settings
    from .bounded_runtime import FastStockRuntime
    from .requirement_binding_live import BindingCapacityFailure, live_binding
    from .semantic_features import LiveSemanticFeatures

    source, baseline = BOARDS[board]
    fixed = read(baseline)
    prior = read(checkpoint / f"replay-{board}.json")
    if (digest(source) != fixed["roster_sha256"] or digest(baseline) != prior["baseline_sha256"]
            or digest(checkpoint / "model.onnx") != prior["graph_sha256"]
            or digest(checkpoint / "head.npz") != prior["head_sha256"]):
        raise ValueError("Live verification requires the same fixed diagnostic inputs")
    frozen = DESTINATION.parent / "takeover-qaconv-freeze.json"
    settings = load_settings(read(frozen))
    cases = read(source)["cases"]
    records = {(r["case_id"], r["arm"]): r for r in prior["records"]}
    routes = {(r["case_id"], r["arm"]): r for r in fixed["records"]}
    capacities = {arm: configuration(arm) for arm in CAPACITIES}
    totals = {arm: Counter() for arm in CAPACITIES}
    differences, results = [], []
    for arm, capacity in capacities.items():
        for row in cases:
            case = row["case_id"]
            question = Message(**row["question"])
            originals = [Message(**message) for message in row["history"]]
            with TemporaryDirectory(dir=checkpoint) as directory:
                path = Path(directory)
                with FastStockRuntime(path / "history.sqlite3", token_capacity=capacity) as runtime:
                    runtime.extend(originals)
                    semantic = LiveSemanticFeatures(
                        path / "semantic.npz", runtime.encoder.encoder, canonical_spans=True,
                    )
                    semantic.configure_live(semantic.dynamic_limit)
                    try:
                        result = live_binding(
                            runtime, question, settings, capacity, semantic, model,
                            matched_tokens=arm == "matched-tokens",
                        )
                    except BindingCapacityFailure as error:
                        _, stock = runtime.stock_request(
                            question, settings[1], capacity,
                            matched="token" if arm == "matched-tokens" else False,
                        )
                        result = {"routed": error.routed, "raw_union": error.originals,
                                  "delivered": (), "capacity_failure": True,
                                  "exact_cost": error.cost, "compression": stock}
            expected, route = records[case, arm], routes[case, arm]
            refused = result.get("capacity_failure", False)
            compare = {
                "routed": (list(result.get("routed", ())), route["routed"]),
                "raw_union": (list(result.get("raw_union", ())), expected["raw_union"]),
                "delivered": (list(result["delivered"]),
                              [] if expected["capacity_failure"] else expected["native_union"]),
                "compression": (sorted(result.get("compression", ())), expected["compression"]),
                "capacity_failure": (refused, expected["capacity_failure"]),
            }
            altered = [name for name, (actual, recorded) in compare.items() if actual != recorded]
            if altered:
                differences.append({"case_id": case, "arm": arm, "fields": altered})
            score_delivery(
                totals[arm], result["delivered"], refused,
                [set(option) for option in row["accepted_selections"]],
                set(row.get("supporting_originals") or ()),
                set(row.get("verified_distractors") or ()), set(result["compression"]),
            )
            results.append({"case_id": case, "arm": arm, **result})
    evidence = {
        "results": totals, "differences": differences, "records": results,
        "runtime_settings_sha256": digest(frozen),
        "model_sha256": digest(checkpoint / "model.onnx"),
        "head_sha256": digest(checkpoint / "head.npz"), "answering_calls": 0,
    }
    write_new(checkpoint / f"live-{board}.json", evidence)
    return totals


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--checkpoint", type=Path)
    parser.add_argument("--capture-new-routes", action="store_true")
    parser.add_argument("--board", choices=BOARDS, default="natural")
    parser.add_argument("--threads", type=int, default=2)
    parser.add_argument("--through-live", action="store_true")
    args = parser.parse_args()
    if args.capture_new_routes:
        capture_baselines()
        return
    if not args.checkpoint:
        parser.error("Choose an exported checkpoint for replay")
    directory = args.checkpoint
    checkpoint = read(directory / "receipt.json")
    graph, head = directory / "model.onnx", directory / "head.npz"
    if digest(graph) != checkpoint["graph_sha256"] or digest(head) != checkpoint["head_sha256"]:
        raise ValueError("The exported checkpoint changed")
    model = EncodedBinding(graph, head, threads=args.threads)
    if args.through_live:
        print(through_live(model, args.board, directory))
        return
    source, baseline = BOARDS[args.board]
    begin = perf_counter()
    result = replay(model, source, baseline)
    write_new(directory / f"replay-{args.board}.json", result | {
        "scope": "fixed live-route replay with native capacity checks",
        "graph_sha256": checkpoint["graph_sha256"], "head_sha256": checkpoint["head_sha256"],
        "baseline_sha256": digest(baseline), "roster_sha256": digest(source),
        "elapsed_seconds": perf_counter() - begin, "answering_calls": 0,
    })
    print(result["results"])


if __name__ == "__main__":
    main()
