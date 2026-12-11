"""Matched training from the full binding pass with verified conditional redundancy."""

import argparse
from dataclasses import replace
from functools import partial
from pathlib import Path
from shutil import copyfile

import torch

from research.context_selection.data import digest, read

from .counterfactual_data import write_new
from .counterfactual_deep_training import pin
from .requirement_binding_rehearsal import FrozenPrefixMemo, absolute_exclusions, fitting_probe
from .requirement_binding_training import (
    OUTPUT,
    TrainableBinding,
    additional_fitting,
    annotated_loss,
    load,
    preflight,
    train,
)
from .requirement_conditional_surplus import conditional_surplus
from .requirement_scope_exclusion_training import materialize
from .requirement_supervision import prepare_annotations


def scoped_loss(model, scores, annotation, history, *, relative=False):
    loss, inclusion, matched = annotated_loss(model, scores, annotation, history)
    positions = {message.id: i for i, message in enumerate(history)}
    adjustment = conditional_surplus(*scores[:2], annotation, positions, relative=relative)
    return loss + adjustment, inclusion, matched


def additional_exclusions(case, annotation, outside, within):
    known = frozenset(outside.get(case, ())) | frozenset(
        record["id"] for record in within.get(case, ())
    )
    if known & frozenset().union(*annotation.selections):
        raise ValueError("An added negative conflicts with a verified sufficient alternative")
    return replace(annotation, excluded=annotation.excluded | known)


def run(args):
    stage = read(args.parent.parent / "plan.json")
    final = read(args.parent / "receipt.json")
    reference = OUTPUT / "rehearsal/plan.json"
    if (final["seen"] != stage["fitting_views"]
            or "graph_sha256" not in final
            or digest(reference) != stage["matched_reference_plan_sha256"]):
        raise ValueError("Begin from the completed and pinned scope-supervised fitting pass")
    prior = read(reference)
    rows, pairs, _ = materialize(prior)
    new_source = OUTPUT / "natural-scoped-contrast-fit.json"
    pairs, pins, new = additional_fitting([new_source], rows, pairs, ())
    annotations, capacity, sources = prepare_annotations(rows, pairs)
    if capacity != stage["slot_capacity"]:
        raise ValueError("Reviewed annotations changed the existing slot capacity")
    absolute_exclusions(rows, pairs, annotations)
    outside_path = OUTPUT / "verified-outside-scope-exclusions.json"
    within_path = OUTPUT / "verified-within-scope-exclusions.json"
    within = read(within_path)
    if (digest(outside_path) != stage["source_exclusion_sha256"]
            or within["typed_bindings_sha256"] != prior["typed_source_binding_sha256"]):
        raise ValueError("A certified training exclusion refers to another fitting roster")
    outside = read(outside_path)["exclusions"]
    for case, annotation in annotations.items():
        annotations[case] = additional_exclusions(case, annotation, outside, within["exclusions"])
    source_files = {name: Path(__file__).with_name(name) for name in (
        "requirement_binding.py", "requirement_binding_training.py", "requirement_supervision.py",
        "requirement_conditional_surplus.py", Path(__file__).name,
    )}
    code = {name: digest(path) for name, path in source_files.items()}
    args.output.mkdir(parents=True, exist_ok=True)
    pin(args.output / "plan.json", {
        "initial_checkpoint_sha256": digest(args.parent / "receipt.json"),
        "inherited_updates": stage["inherited_updates"] + final["updates"],
        "fitting_views": len(rows), "fitting_pairs": len(pairs), "slot_capacity": capacity,
        "additional_sources": pins, "new_verbatim_requests": new,
        "source_annotations": dict(sources), "within_scope_exclusions_sha256": digest(within_path),
        "outside_scope_exclusions_sha256": digest(outside_path), "code_sha256": code,
        "conditional_redundancy": args.conditional, "relative_surplus": args.relative_surplus,
        "threads": args.threads, "answering_calls": 0,
    })
    saved_code = args.output / "code"
    saved_code.mkdir(exist_ok=True)
    for name, source in source_files.items():
        destination = saved_code / name
        if not destination.exists():
            copyfile(source, destination)
        elif digest(destination) != code[name]:
            raise ValueError(f"The saved fitting implementation changed: {name}")

    model = TrainableBinding(capacity, args.threads, decision_matched=True)
    encoder = model.backbone.encoder
    encoder.session = FrozenPrefixMemo(encoder.session)
    optimizer = torch.optim.Adam([
        {"params": list(model.head.values()), "lr": 2e-4},
        {"params": list(model.backbone.native.values()), "lr": 2e-5},
    ], foreach=True)
    load(args.parent, model, optimizer)
    objective = annotated_loss
    if args.conditional or args.relative_surplus:
        objective = partial(scoped_loss, relative=args.relative_surplus)
    first = args.output / "preflight.json"
    if not first.exists():
        write_new(first, preflight(model, rows, annotations, args.output, loss_function=objective))
    before = args.output / "fitting-probe-before.json"
    if not before.exists():
        write_new(before, fitting_probe(model, rows, annotations))
    train(model, optimizer, rows, pairs, annotations, args.output, 1, loss_function=objective)
    after = args.output / "fitting-probe-after.json"
    if not after.exists():
        write_new(after, fitting_probe(model, rows, annotations))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("parent", type=Path)
    parser.add_argument("output", type=Path)
    supervision = parser.add_mutually_exclusive_group()
    supervision.add_argument("--conditional", action="store_true")
    supervision.add_argument("--relative-surplus", action="store_true")
    parser.add_argument("--threads", type=int, default=3)
    args = parser.parse_args()
    torch.set_num_threads(args.threads)
    torch.set_num_interop_threads(1)
    run(args)
