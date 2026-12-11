"""Run a matched direct-selection trial with and without native attention updates."""

import argparse
from pathlib import Path
from time import perf_counter, process_time, time_ns

from research.context_selection.data import digest, read

from .counterfactual_data import write_new
from .counterfactual_fit_precision import SOURCES
from .counterfactual_native_attention import AttentionFit, FloatAttentionInputs
from .counterfactual_recency_training import fitting_source
from .counterfactual_request_scope_data import OUT
from .counterfactual_request_scope_training import ARM
from .counterfactual_student import DirectNecessity, LinguisticBackbone
from .counterfactual_training import (
    Adam,
    diagnostic,
    load_training_weights,
    prepare,
    save_weights,
    train_epoch,
)
from .counterfactual_verified_scale import audited_pairs, reason_to_exclude


class PinnedFeatures:
    def __init__(self, encoder, rows):
        self.inputs = {row["question"]["id"]: prepare(encoder, row)[0] for row in rows}

    def features(self, question, history):
        return self.inputs[question.id]


def run(parent, destination, threads, passes):
    cases, comparisons, hashes = [], [], {}
    for name in SOURCES:
        path = OUT / f"{name}.json"
        source = fitting_source(path, OUT / f"{name}-receipt.json")
        cases.extend(source["cases"])
        comparisons.extend(source["pairs"])
        hashes[name] = digest(path)
    links, excluded = audited_pairs(cases, comparisons)
    if excluded or any(reason_to_exclude(r) for r in cases):
        raise ValueError("The native adaptation diagnostic has invalid fitting data")
    held = OUT / "historical-reply-development.json"
    sample = fitting_source(held, held.with_name(held.stem + "-receipt.json"))["cases"]
    held_dialogues = {sid for row in sample for sid in row["source_dialogues"]}
    if any(held_dialogues.intersection(row["source_dialogues"]) for row in cases):
        raise ValueError("An unseen original appeared in the fitting input")
    saved = read(parent)
    metadata = saved["request_metadata"]
    previous_updates = saved["cumulative_updates"][ARM]
    destination.mkdir(exist_ok=True)
    plan = destination / "run-plan.json"
    spec = {"parent_sha256": digest(parent), "request_metadata": metadata,
            "training_sha256": hashes, "held_sha256": digest(held), "passes": passes,
            "threads": threads, "fit_inputs": len(cases), "paired_comparisons": len(links),
            "answering_calls": 0}
    if plan.exists():
        if read(plan) != spec:
            raise ValueError("The resume plan differs from the pinned experiment")
    else:
        write_new(plan, spec)
    backbone = LinguisticBackbone(threads=threads, request_metadata=metadata)
    original = DirectNecessity(backbone.gain)
    load_training_weights(parent, ARM, original)
    encoder = FloatAttentionInputs(original, request_metadata=metadata, threads=threads)
    features = PinnedFeatures(encoder, cases + sample)
    for label, adapt in (("fixed", False), ("adapted", True)):
        directory = destination / label
        directory.mkdir(exist_ok=True)
        model = AttentionFit(original, encoder, adapt=adapt)
        optimizer = Adam(model.weights)
        for epoch in range(passes + 1):
            receipt = directory / f"epoch-{epoch:02}.json"
            if epoch and receipt.exists():
                load_training_weights(receipt, ARM, model)
                expected = read(receipt)["optimizer_sha256"]
                optimizer.restore(directory / f"opt-{epoch:02}.npz", expected)
            elif epoch:
                started, cpu = perf_counter(), process_time()
                losses = train_epoch(
                    features, {ARM: model}, {ARM: optimizer}, cases, links, 118 + epoch,
                    paired_arms=(ARM,), focus_by_arm={ARM: ("required", "optional")},
                )
                weights = directory / f"{ARM}-epoch-{epoch:02}.npz"
                opt = directory / f"opt-{epoch:02}.npz"
                for path in (weights, opt):
                    if path.exists():
                        path.rename(path.with_name(f"{path.name}.interrupted-{time_ns()}"))
                write_new(receipt, {
                    "epoch": epoch, "request_metadata": metadata, "updated_native_query_key": adapt,
                    "optimization_updates": optimizer.steps,
                    "cumulative_updates": {ARM: previous_updates + optimizer.steps},
                    "weights_sha256": {ARM: save_weights(weights, model)},
                    "optimizer_sha256": optimizer.save(opt), "losses": losses,
                    "wall_seconds": perf_counter() - started, "cpu_seconds": process_time() - cpu,
                    "answering_calls": 0,
                })
            result = directory / f"fit-and-held-{epoch:02}.json"
            if not result.exists():
                summary = {}
                for kind, rows in (("fit", cases), ("held", sample)):
                    totals, logs = diagnostic(features, {ARM: model}, rows)
                    summary[kind] = {"results": totals[ARM], "rows": logs}
                write_new(result, {"results": summary, "answering_calls": 0})
                counts = {key: value["results"] for key, value in summary.items()}
                print(label, epoch, counts, flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--parent", type=Path, default=OUT / "expanded/epoch-01.json")
    parser.add_argument("--output", type=Path, default=OUT / "attn-fit")
    parser.add_argument("--passes", type=int, default=4)
    parser.add_argument("--threads", type=int, default=2)
    args = parser.parse_args()
    run(args.parent, args.output, args.threads, args.passes)
