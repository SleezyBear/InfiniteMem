"""Continue the same fitting schedule with additional certified scope exclusions."""

import argparse
from collections import Counter
from dataclasses import replace
from pathlib import Path

import torch

from research.context_selection.data import digest, read

from .counterfactual_data import write_new
from .counterfactual_deep_training import pin, roster
from .requirement_binding_rehearsal import (
    SUPPLEMENTS,
    FrozenPrefixMemo,
    absolute_exclusions,
)
from .requirement_binding_training import (
    OUTPUT,
    TrainableBinding,
    additional_fitting,
    load,
    preflight,
    train,
)
from .requirement_supervision import prepare_annotations
from .requirement_verified_slots import restore


def materialize(plan):
    rows, pairs, scope, replies, inherited = roster()
    if inherited != plan["inherited_roster"]:
        raise ValueError("The in-pass continuation needs the original fitting roster")
    source_sha, restored = restore(rows, inherited)
    paths = [OUTPUT / (name + ".json") for name in SUPPLEMENTS]
    pairs, pins, _ = additional_fitting(paths, rows, pairs, scope + replies)
    annotations, capacity, provenance = prepare_annotations(rows, pairs)
    known, _ = absolute_exclusions(rows, pairs, annotations)
    observed = (source_sha, restored, pins, capacity, dict(provenance), known,
                len(rows), len(pairs))
    earlier = tuple(plan[field] for field in (
        "typed_source_binding_sha256", "restored_typed_source_bindings",
        "additional_training_sha256", "slot_capacity", "annotation_sources",
        "verified_absolute_transition_exclusions", "fitting_views", "fitting_pairs",
    ))
    if observed != earlier:
        raise ValueError("The supervised continuation changed the inputs or comparison schedule")
    return rows, pairs, annotations


def run(args):
    parent = args.parent
    plan_path = parent.parent / "plan.json"
    plan, previous = read(plan_path), read(parent / "receipt.json")
    if previous["epoch"] != 1 or not 0 < previous["seen"] < plan["fitting_views"]:
        raise ValueError("Use an immutable partial checkpoint from the verified fitting pass")
    for name, fingerprint in plan["code_sha256"].items():
        if digest(Path(__file__).with_name(name)) != fingerprint:
            raise ValueError(f"The active fitting implementation changed: {name}")
    rows, pairs, annotations = materialize(plan)
    exclusion_path = OUTPUT / "verified-outside-scope-exclusions.json"
    evidence = read(exclusion_path)
    fit_sha = plan["inherited_roster"]["fit_case_ids_sha256"]
    if (evidence["typed_binding_sha256"] != plan["typed_source_binding_sha256"]
            or evidence["fitting_case_ids_sha256"] != fit_sha):
        raise ValueError("The certified exclusions have a different source roster")
    counts = Counter()
    for case, ids in evidence["exclusions"].items():
        annotation = annotations[case]
        added = frozenset(ids) - annotation.excluded
        if added & frozenset().union(*annotation.selections):
            raise ValueError("A scope exclusion would remove a verified alternative")
        annotations[case] = replace(annotation, excluded=annotation.excluded | added)
        counts["affected_requests"] += bool(added)
        counts["new_verified_exclusions"] += len(added)
    args.output.mkdir(parents=True, exist_ok=True)
    pin(args.output / "plan.json", {
        "matched_reference_plan_sha256": digest(plan_path),
        "start_state_sha256": previous["state_sha256"], "start_exposures": previous["seen"],
        "start_updates": previous["updates"], "inherited_updates":
        plan["optimizer_updates_before_this_phase"], "fitting_views": len(rows),
        "slot_capacity": plan["slot_capacity"], "source_exclusion_sha256": digest(exclusion_path),
        "added_supervision": dict(counts), "threads": args.threads,
        "runner_sha256": digest(Path(__file__)), "answering_calls": 0,
    })
    model = TrainableBinding(plan["slot_capacity"], args.threads, decision_matched=True)
    encoder = model.backbone.encoder
    encoder.session = FrozenPrefixMemo(encoder.session)
    optimizer = torch.optim.Adam([
        {"params": list(model.head.values()), "lr": 2e-4},
        {"params": list(model.backbone.native.values()), "lr": 2e-5},
    ], foreach=True)
    receipt = args.output / "preflight.json"
    if not receipt.exists():
        load(parent, model, optimizer)
        write_new(receipt, preflight(model, rows, annotations, args.output))
    train(model, optimizer, rows, pairs, annotations, args.output, 1, parent)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("parent", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--threads", type=int, default=1)
    args = parser.parse_args()
    torch.set_num_threads(args.threads)
    torch.set_num_interop_threads(1)
    run(args)
