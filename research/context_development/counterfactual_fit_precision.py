"""Check whether the current scorer can fit exact selections on verified natural tasks."""

import argparse
from pathlib import Path
from time import perf_counter, process_time, time_ns

import numpy as np
import psutil

from research.context_selection.data import digest, read

from .counterfactual_data import write_new
from .counterfactual_live import replay_saved_route
from .counterfactual_recency_training import fitting_source
from .counterfactual_request_scope_data import OUT
from .counterfactual_request_scope_training import ARM
from .counterfactual_student import DirectNecessity, LinguisticBackbone
from .counterfactual_training import (
    PAIR_WEIGHT,
    Adam,
    FeatureCache,
    batches,
    diagnostic,
    empty_gradient,
    load_training_weights,
    paired_gradients,
    prepare,
    save_weights,
    train_epoch,
)
from .counterfactual_verified_scale import audited_pairs, reason_to_exclude

SOURCES = (
    "historical-reply-dependencies-fit", "historical-reply-supplement-fit",
    "conversation-meaning-fit",
    "verbatim-followup-fit", "meeting-scope-named-roles-fit", "meeting-scope-supplement-fit",
    "request-sufficiency-fit",
)


def fitting_objective(model, paired_inputs, count, *, exact_selection=False):
    gradient = empty_gradient(model.weights)
    objective = 0.0
    for left, right, contrast in paired_inputs:
        loss, pair_loss, local_grad = paired_gradients(
            model, left, right, contrast, True, focused_groups=("required", "optional"),
            exact_selection=exact_selection,
        )
        objective += loss + PAIR_WEIGHT * pair_loss
        for name, value in local_grad.items():
            gradient[name] += value
    return objective / count, {name: value / count for name, value in gradient.items()}


def stable_update(model, inputs, count, step, before, direction, *, exact_selection=False):
    origin = {name: value.copy() for name, value in model.weights.items()}
    for _ in range(12):
        for name, values in origin.items():
            model.weights[name][:] = values - step * direction[name]
        objective, gradient = fitting_objective(model, inputs, count,
                                                exact_selection=exact_selection)
        if np.isfinite(objective) and objective < before:
            return objective, gradient, step
        step *= 0.5
    for name, values in origin.items():
        model.weights[name][:] = values
    return before, direction, 0.0


def run(parent, destination, threads, passes, *, terminal_finetuning=False, full_batch=False,
        exact_selection=False):
    cases, edges, hashes = [], [], {}
    for name in SOURCES:
        path = OUT / f"{name}.json"
        source = fitting_source(path, OUT / f"{name}-receipt.json")
        cases.extend(source["cases"])
        edges.extend(source["pairs"])
        hashes[name] = digest(path)
    links, excluded = audited_pairs(cases, edges)
    if excluded or any(reason_to_exclude(r) for r in cases):
        raise ValueError("The precision diagnostic has invalid labeled originals")
    held = OUT / "historical-reply-development.json"
    sample = fitting_source(held, held.with_name(held.stem + "-receipt.json"))["cases"]
    held_dialogues = {sid for r in sample for sid in r["source_dialogues"]}
    if any(held_dialogues.intersection(r["source_dialogues"]) for r in cases):
        raise ValueError("A held conversational original appeared in fitting")
    source = read(parent)
    metadata = source["request_metadata"]
    previous_updates = source["cumulative_updates"][ARM]
    destination.mkdir(exist_ok=True)
    receipt = destination / "run-plan.json"
    plan = {"scope": "Fitting-capability diagnostic with a separate held conversation check",
            "request_metadata": metadata, "parent_sha256": digest(parent), "training_shas": hashes,
            "held_sha256": digest(held), "passes": passes, "threads": threads,
            "fit_requests_including_marked_variants": len(cases), "paired_comparisons": len(links),
            "answering_calls": 0}
    if terminal_finetuning:
        plan["terminal_finetuning"] = True
    if full_batch:
        plan["full_batch"] = True
    if exact_selection:
        plan["exact_selection_loss"] = True
    if receipt.exists():
        if read(receipt) != plan:
            raise ValueError("The diagnostic run plan changed")
    else:
        write_new(receipt, plan)
    encoder = LinguisticBackbone(threads=threads, request_metadata=metadata)
    cache = FeatureCache(encoder, destination / "activations",
                         min(512 * 2**20, psutil.virtual_memory().available // 4), use_disk=False)
    model = DirectNecessity(encoder.gain)
    load_training_weights(parent, ARM, model)
    if terminal_finetuning:
        model.enable_terminal_finetuning()
    optimizer = None if full_batch else Adam(model.weights)
    if full_batch:
        by_id = {row["case_id"]: prepare(cache, row) for row in cases}
        inputs = [(by_id[a], by_id.get(b), edge) for a, b, edge in batches(cases, links, 119)]
        objective, gradient = fitting_objective(model, inputs, len(cases),
                                                exact_selection=exact_selection)
        step = 0.125
    for epoch in range(passes + 1):
        snapshot = destination / f"epoch-{epoch:02}.json"
        if epoch and snapshot.exists():
            load_training_weights(snapshot, ARM, model)
            saved = read(snapshot)
            if full_batch:
                objective, gradient = fitting_objective(model, inputs, len(cases),
                                                        exact_selection=exact_selection)
                step = saved["accepted_step"]
            else:
                optimizer.restore(destination / f"opt-{epoch:02}.npz", saved["optimizer_sha256"])
        elif epoch:
            started, cpu = perf_counter(), process_time()
            if full_batch:
                before = objective
                objective, gradient, step = stable_update(
                    model, inputs, len(cases), step * 1.25 if epoch > 1 else step,
                    objective, gradient, exact_selection=exact_selection,
                )
                if not step:
                    print("No descending full-batch step remained", flush=True)
                    break
                loss = {"before": before, "after": objective}
            else:
                loss = train_epoch(
                    cache, {ARM: model}, {ARM: optimizer}, cases, links, 118 + epoch,
                    paired_arms=(ARM,), focus_by_arm={ARM: ("required", "optional")},
                )
            weights = destination / f"{ARM}-epoch-{epoch:02}.npz"
            opt = destination / f"opt-{epoch:02}.npz"
            for path in (weights, opt):
                if path.exists():
                    path.rename(path.with_name(f"{path.name}.interrupted-{time_ns()}"))
            steps = epoch if full_batch else optimizer.steps
            record = {
                "epoch": epoch, "request_metadata": metadata,
                "terminal_finetuning": terminal_finetuning,
                "cumulative_updates": {ARM: previous_updates + steps},
                "optimization_updates": steps, "training_loss": loss,
                "weights_sha256": {ARM: save_weights(weights, model)},
                "answering_calls": 0,
                "wall_seconds": perf_counter() - started, "cpu_seconds": process_time() - cpu,
            }
            if full_batch:
                record["accepted_step"] = step
            else:
                record["optimizer_sha256"] = optimizer.save(opt)
            write_new(snapshot, record)
        output = destination / f"fit-and-held-{epoch:02}.json"
        if not output.exists():
            by_set = {}
            for label, population in (("fit", cases), ("held", sample)):
                totals, rows = diagnostic(cache, {ARM: model}, population)
                by_set[label] = {"results": totals[ARM], "rows": rows}
            write_new(output, {"results": by_set, "answering_calls": 0})
            print(epoch, {name: row["results"] for name, row in by_set.items()}, flush=True)
    final = sorted(destination.glob("epoch-??.json"))
    if not final:
        return
    last = read(final[-1])["epoch"]
    for board in ("independent-natural-development", "authored-development", "development"):
        target = destination / f"{board}.json"
        if not target.exists():
            replay_saved_route(target, destination, last, 1, population=board, arms=(ARM,))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--parent", type=Path, default=OUT / "expanded/epoch-01.json")
    parser.add_argument("--output", type=Path, default=OUT / "fit-precision")
    parser.add_argument("--passes", type=int, default=10)
    parser.add_argument("--threads", type=int, default=4)
    parser.add_argument("--terminal-finetuning", action="store_true")
    parser.add_argument("--full-batch", action="store_true")
    parser.add_argument("--exact-selection", action="store_true")
    args = parser.parse_args()
    if args.exact_selection and not args.full_batch:
        parser.error("The exact likelihood comparison uses the fixed full-batch protocol")
    run(args.parent, args.output, args.threads, args.passes,
        terminal_finetuning=args.terminal_finetuning, full_batch=args.full_batch,
        exact_selection=args.exact_selection)
