"""Export an immutable diagnostic copy of a resumed training checkpoint."""

import argparse
from pathlib import Path

import numpy as np
import torch

from llm_memory_lab.store import Message
from research.context_selection.data import digest, read

from .counterfactual_data import write_new
from .requirement_binding import EncodedBinding, originals_for
from .requirement_binding_evaluation import BOARDS
from .requirement_binding_training import TrainableBinding


def export_snapshot(source, destination):
    checkpoint = read(source / "receipt.json")
    training = source / "train.pt"
    if digest(training) != checkpoint["state_sha256"]:
        raise ValueError("The resumed checkpoint differs from its training receipt")
    state = torch.load(training, weights_only=True, map_location="cpu")
    head = state["head"]
    direct = "slots" not in head
    slots = 1 if direct else len(head["slots"])
    model = TrainableBinding(slots, 1, direct=direct)
    if head.keys() != model.head.keys() or state["native"].keys() != model.backbone.native.keys():
        raise ValueError("The saved weights differ from the configured encoder or binding graph")
    for name, values in (("native", model.backbone.native), ("head", model.head)):
        with torch.no_grad():
            for label, value in values.items():
                value.copy_(state[name][label])
    if not all(tensor.isfinite().all() for tensor in model.parameters):
        raise ValueError("The checkpoint contains a non-finite trained parameter")
    destination.mkdir()
    graph, weights = destination / "model.onnx", destination / "head.npz"
    graph.write_bytes(model.backbone.exported())
    np.savez(weights, **{name: value.detach().numpy() for name, value in model.head.items()})
    write_new(destination / "receipt.json", checkpoint | {
        "slot_capacity": slots, "checkpoint_receipt_sha256": digest(source / "receipt.json"),
        "graph_sha256": digest(graph), "head_sha256": digest(weights),
        "kind": "diagnostic_snapshot",
    })


def verify_trained(checkpoint, board):
    """Compare saved training weights and deployed decisions on pinned live routes."""
    pin = read(checkpoint / "receipt.json")
    training = checkpoint / "train.pt"
    graph, head = checkpoint / "model.onnx", checkpoint / "head.npz"
    for path, key in ((training, "state"), (graph, "graph"), (head, "head")):
        if digest(path) != pin[key + "_sha256"]:
            raise ValueError("The fitted CPU verification received an altered checkpoint")
    state = torch.load(training, weights_only=True, map_location="cpu")
    model = TrainableBinding(len(state["head"]["slots"]), 1)
    deployed = EncodedBinding(graph, head, threads=1)
    source, routes = BOARDS[board]
    frozen = read(routes)
    if digest(source) != frozen["roster_sha256"]:
        raise ValueError("The fitted parity test received different source conversations")
    cases = {case["case_id"]: case for case in read(source)["cases"]}
    difference, changes, weight_deltas = 0.0, [], {}
    with torch.no_grad():
        for group, weights in (("head", model.head), ("native", model.backbone.native)):
            for name, value in weights.items():
                new = state[group][name]
                if group == "native":
                    weight_deltas[name] = float((new - value).abs().max())
                value.copy_(new)
        for row in frozen["records"]:
            case = cases[row["case_id"]]
            question = Message(**case["question"])
            originals = {m["id"]: Message(**m) for m in case["history"]}
            history = [originals[identity] for identity in row["routed"]]
            weights = [tensor.numpy() if tensor is not None else None
                       for tensor in model.scores(question, history)]
            onnx = deployed.scores(question, history)
            for expected, actual in zip(weights, onnx, strict=True):
                if expected is not None:
                    difference = max(difference, float(np.max(np.abs(expected - actual))))
            selection_a, states_a = originals_for(*weights[:2], history)
            selection_b, states_b = originals_for(*onnx[:2], history)
            if selection_a != selection_b or not np.array_equal(states_a, states_b):
                changes.append({"case_id": row["case_id"], "allowance": row["arm"]})
    write_new(checkpoint / f"trained-cpu-parity-{board}.json", {
        "compared": len(frozen["records"]), "changes": changes,
        "maximum_absolute_score_difference": difference,
        "native_weight_maximum_changes": weight_deltas,
        "head_parameters": sum(tensor.numel() for tensor in model.head.values()),
        "source_sha256": digest(source), "route_sha256": digest(routes), "answering_calls": 0,
    })
    if changes:
        raise ValueError("The fitted CPU encoder or head changed a live-route decision")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("checkpoint", type=Path)
    parser.add_argument("output", type=Path, nargs="?")
    parser.add_argument("--verify-trained", choices=BOARDS)
    args = parser.parse_args()
    torch.set_num_threads(1)
    torch.set_num_interop_threads(1)
    if args.verify_trained:
        verify_trained(args.checkpoint, args.verify_trained)
    elif args.output:
        export_snapshot(args.checkpoint, args.output)
    else:
        parser.error("Supply an export output or select a fixed parity diagnostic")
