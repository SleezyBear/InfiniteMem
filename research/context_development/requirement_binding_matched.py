"""Train the existing direct scorer on exactly the binding checkpoint's fitting prefix."""

import argparse
from pathlib import Path

import torch

from research.context_selection.data import digest, read

from .counterfactual_deep_training import pin, roster
from .requirement_binding_training import (
    TrainableBinding,
    additional_fitting,
    examples_for_pass,
    train,
)
from .requirement_supervision import prepare_annotations


def leading(rows, pairs, stop):
    """Reproduce whole paired groups in the already executed training order."""
    material, matched = [], []
    for group, edge in examples_for_pass(rows, pairs, 1):
        material.extend(group)
        if edge:
            matched.append(edge)
        if len(material) >= stop:
            break
    if len(material) != stop:
        raise ValueError("The checkpoint was not saved at a complete training group")
    return material, matched


def run(args):
    directory = args.output
    directory.mkdir(parents=True, exist_ok=True)
    binding = read(args.binding / "receipt.json")
    previous = read(args.correction / "receipt.json")
    if binding["epoch"] != 1 or previous["epoch"] != 1 or previous["seen"] > binding["seen"]:
        raise ValueError("Choose aligned checkpoints from the same first pass")
    plan = read(args.binding.parent / "plan.json")
    rows, pairs, scope, replies, inherited = roster()
    sources = [Path(path) for path in plan["additional_training_sha256"]]
    pairs, pins, _ = additional_fitting(sources, rows, pairs, scope + replies)
    if (pins, inherited) != (plan["additional_training_sha256"], plan["inherited_roster"]):
        raise ValueError("The matched fitting inputs differ from the published plan")
    annotations, capacity, _ = prepare_annotations(rows, pairs)
    subset, links = leading(rows, pairs, binding["seen"])
    prefix, prefix_links = leading(rows, pairs, previous["seen"])
    pin(directory / "matched-plan.json", {
        "binding_checkpoint_sha256": digest(args.binding / "receipt.json"),
        "binding_plan_sha256": digest(args.binding.parent / "plan.json"),
        "correction_checkpoint_sha256": digest(args.correction / "receipt.json"),
        "initial_unmatched_objective_exposures": len(prefix), "final_exposures": len(subset),
        "same_encoder_parent": plan["encoder_parent"],
        "same_counterfactual_pairs": len(links), "threads": args.threads, "answering_calls": 0,
    })
    model = TrainableBinding(capacity, args.threads, direct=True)
    optimizer = torch.optim.Adam([
        {"params": list(model.head.values()), "lr": 2e-4},
        {"params": list(model.backbone.native.values()), "lr": 2e-5},
    ], foreach=True)
    pre, post = directory / "before-objective-correction", directory / "matched"
    pre.mkdir(exist_ok=True)
    post.mkdir(exist_ok=True)
    train(model, optimizer, prefix, prefix_links, annotations, pre, 1)
    model.decision_matched = True
    if len(prefix) < len(subset):
        train(model, optimizer, subset, links, annotations, post, 1, pre / "e01")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("binding", type=Path)
    parser.add_argument("correction", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--threads", type=int, default=2)
    args = parser.parse_args()
    torch.set_num_threads(args.threads)
    torch.set_num_interop_threads(1)
    run(args)
