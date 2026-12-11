"""Matched CPU adaptation of the existing encoder on verified counterfactuals."""

import argparse
import gc
import os
from pathlib import Path
from time import perf_counter, time_ns

import numpy as np
import psutil
import torch

from research.context_selection.data import digest, read

from .counterfactual_data import key, write_new
from .counterfactual_deep_encoder import DeepNecessity
from .counterfactual_live import replay_saved_route
from .counterfactual_recency_training import fitting_source
from .counterfactual_request_scope_data import OUT
from .counterfactual_request_scope_training import ARM, schedule
from .counterfactual_student import (
    FLOAT,
    FLOAT_SHA256,
    GAIN,
    DirectNecessity,
    MergedLinguisticBackbone,
)
from .counterfactual_training import (
    Adam,
    diagnostic,
    direct_pick,
    load_training_weights,
    paired_gradients,
    prepare,
    save_weights,
    train_epoch,
)
from .counterfactual_verified_scale import audited_pairs, reason_to_exclude
from .necessity_projection import TerminalProjection

ROOT = Path("outputs/deep-encoder")
PARENT = OUT / "expanded" / "epoch-01.json"
SUPPLEMENTS = (
    "historical-reply-dependencies-fit",
    "historical-reply-supplement-fit",
    "meeting-scope-supplement-fit",
    "verbatim-followup-fit",
    "conversation-meaning-fit",
    "request-sufficiency-fit",
)


def roster():
    archived = read(PARENT.with_name("run-plan.json"))
    rows, pairs, scope, manifest = schedule(8200, saved_sources=archived["additional_sources"])
    for field in ("fit_case_ids_sha256", "distinct_requests", "additional_sources"):
        if manifest[field] != archived[field]:
            raise ValueError(f"The archived fitting roster differs in {field}")
    reply = read(OUT / "historical-reply-development.json")
    natural = read(OUT / "independent-natural-development.json")
    held = {source for board in (scope, reply, natural)
            for row in board["cases"] for source in row["source_dialogues"]}
    row_map = {row["case_id"]: row for row in rows}
    pins = {}
    for name in SUPPLEMENTS:
        path = OUT / f"{name}.json"
        data = fitting_source(path, path.with_name(f"{name}-receipt.json"))
        for row in data["cases"]:
            if reason_to_exclude(row) or row.get("case_id") is None:
                raise ValueError(f"An added case failed source checks: {name}")
            previous = row_map.setdefault(row["case_id"], row)
            if previous != row:
                raise ValueError(f"Conflicting verified source record: {name}")
        pairs.extend(data["pairs"])
        pins[name] = digest(path)
    rows = list(row_map.values())
    if any(held.intersection(row["source_dialogues"]) for row in rows):
        raise ValueError("Held conversation sources overlap the fitting roster")
    pairs, excluded = audited_pairs(rows, pairs)
    plan = {
        "original_distinct_requests": archived["distinct_requests"],
        "original_training_views": 11355,
        "supplementary_views": len(rows) - 11355,
        "supplements_sha256": pins,
        "fit_case_ids_sha256": key(*(row["case_id"] for row in rows)),
        "comparisons_sha256": key(*(key(edge["left"], edge["right"], edge["type"])
                                    for edge in pairs)),
        "comparisons": len(pairs),
        "excluded_comparisons": excluded,
        "parent_receipt_sha256": digest(PARENT),
        "parent_weights_sha256": read(PARENT)["weights_sha256"][ARM],
        "backbone_sha256": FLOAT_SHA256,
        "tokenizer_sha256": digest(FLOAT.with_name("tokenizer.json")),
        "request_metadata": "marked",
        "answering_calls": 0,
    }
    return rows, pairs, scope["cases"], reply["cases"], plan


def warm_model():
    parent = DirectNecessity(TerminalProjection(FLOAT).initializer(GAIN))
    load_training_weights(PARENT, ARM, parent)
    return parent


def peak_bytes():
    info = psutil.Process().memory_info()
    return getattr(info, "peak_wset", info.rss)


def pin(path, record):
    if path.exists():
        if read(path) != record:
            raise ValueError(f"The saved comparison configuration differs: {path}")
    else:
        write_new(path, record)


class AdaptationAdam(Adam):
    """Use the established batch normalization and clipping with lower full-matrix rates."""

    def __init__(self, model):
        super().__init__(model.weights)
        self.parameters = {name: torch.from_numpy(array) for name, array in model.weights.items()}
        native = [value for name, value in self.parameters.items() if name.startswith("native_")]
        head = [value for name, value in self.parameters.items() if not name.startswith("native_")]
        groups = [{"params": head, "lr": 2e-4}]
        if native:
            groups.append({"params": native, "lr": 2e-5})
        self.optimizer = torch.optim.Adam(groups, foreach=True)

    def step(self, weights, gradients, count):
        del weights
        for name, value in self.parameters.items():
            value.grad = torch.from_numpy(gradients[name] / count)
        torch.nn.utils.clip_grad_norm_(list(self.parameters.values()), 5, error_if_nonfinite=True)
        self.optimizer.step()
        self.optimizer.zero_grad(set_to_none=True)
        self.steps += 1

    def save(self, path):
        with path.open("xb") as handle:
            torch.save({"optimizer": self.optimizer.state_dict(), "steps": self.steps}, handle)
        return digest(path)

    def restore(self, path, expected):
        if digest(path) != expected:
            raise ValueError("The saved optimizer state changed")
        saved = torch.load(path, map_location="cpu", weights_only=True)
        self.optimizer.load_state_dict(saved["optimizer"])
        self.steps = saved["steps"]


def restore(model, optimizer, folder, saved):
    path = folder / "weights.npz"
    if digest(path) != saved["weights_sha256"]:
        raise ValueError("The saved deep-adaptation checkpoint changed")
    with np.load(path, allow_pickle=False) as arrays:
        if set(arrays.files) != model.weights.keys():
            raise ValueError("The checkpoint's trainable tensors differ")
        for name, value in model.weights.items():
            if arrays[name].shape != value.shape or not np.isfinite(arrays[name]).all():
                raise ValueError(f"Invalid weight tensor: {name}")
            value[...] = arrays[name]
    optimizer.restore(folder / "adam.pt", saved["optimizer_sha256"])


def save(folder, model, optimizer, seen, losses, wall_seconds, *, final):
    temporary = folder.with_name(f"{folder.name}-pending-{time_ns()}")
    temporary.mkdir()
    record = {
        "seen": seen,
        "losses": losses,
        "updates": optimizer.steps,
        "training_wall_seconds": wall_seconds,
        "peak_process_bytes": peak_bytes(),
        "weights_sha256": save_weights(temporary / "weights.npz", model),
        "optimizer_sha256": optimizer.save(temporary / "adam.pt"),
        "answering_calls": 0,
    }
    if final:
        export = temporary / "model.onnx"
        export.write_bytes(model.exported())
        record.update(cpu_graph_sha256=digest(export), cpu_graph_bytes=export.stat().st_size)
    write_new(temporary / "receipt.json", record)
    os.rename(temporary, folder)
    return record


class ExportedModel:
    def __init__(self, model):
        self.scorer = model

    def forward(self, features):
        return self.scorer.forward_merged(*features), None


def preflight(model, rows, *, gradient_check):
    graph = ROOT / "preflight.onnx"
    graph.write_bytes(model.exported())
    merged = MergedLinguisticBackbone(graph, threads=1, request_metadata="marked")
    max_hidden, max_logit, count = 0.0, 0.0, 0
    with torch.no_grad():
        for row in rows:
            inputs, _, _, _ = prepare(model.encoder, row)
            hidden, owners = model.hidden(inputs)
            expected, expected_owners = prepare_features(merged, row)
            np.testing.assert_array_equal(owners, expected_owners)
            actual = hidden.numpy() if model.layers else hidden
            max_hidden = max(max_hidden, float(np.max(np.abs(expected - actual))))
            logits = model.forward_merged(actual, owners)
            reference = model.forward_merged(expected, owners)
            max_logit = max(max_logit, float(np.max(np.abs(reference - logits))))
            count += direct_pick(logits) == direct_pick(reference)
    if count != len(rows) or max_hidden > 3e-4 or max_logit > 1e-4:
        raise ValueError(f"Export parity failed: {count}/{len(rows)}, {max_hidden=}, {max_logit=}")
    norms = {}
    if gradient_check:
        sample = prepare(model.encoder, rows[0])
        _, _, gradients = paired_gradients(model, sample, None, None, True,
                                          focused_groups=("required", "optional"))
        for name in model.native:
            norm = float(np.linalg.norm(gradients[f"native_{name}"]))
            if not np.isfinite(norm) or norm == 0:
                raise ValueError(f"Unusable gradient in {name}")
            norms[name] = norm
    return {"admission_parity": count, "requests": len(rows), "max_hidden_error": max_hidden,
            "max_logit_error": max_logit, "native_gradient_norms": norms,
            "peak_process_bytes": peak_bytes(), "answering_calls": 0}


def prepare_features(encoder, row):
    from llm_memory_lab.store import Message
    return encoder.hidden_tokens(Message(**row["question"]), [Message(**m) for m in row["history"]])


def fit(model, output, rows, pairs, tuning, epochs):
    optimizer = AdaptationAdam(model)
    for epoch in range(1, epochs + 1):
        prefix = f"e{epoch:02d}"
        final = output / prefix
        if final.exists():
            restore(model, optimizer, final, read(final / "receipt.json"))
        else:
            partial = sorted(output.glob(f"{prefix}-[0-9]*"))
            before = read(partial[-1] / "receipt.json") if partial else {}
            if partial:
                restore(model, optimizer, partial[-1], before)
            cursor = before.get("seen", 0)
            started = perf_counter()
            earlier_time = before.get("training_wall_seconds", 0.0)

            def checkpoint(count, losses):
                nonlocal cursor
                if count - cursor >= 256 and count < len(rows):
                    duration = earlier_time + perf_counter() - started
                    save(output / f"{prefix}-{count:05d}", model, optimizer, count, losses,
                         duration, final=False)
                    cursor = count

            losses = train_epoch(
                model.encoder, {"adaptation": model}, {"adaptation": optimizer}, rows, pairs,
                epoch + 62, paired_arms=("adaptation",),
                focus_by_arm={"adaptation": ("required", "optional")},
                start_examples=before.get("seen", 0), earlier_losses=before.get("losses"),
                on_checkpoint=checkpoint,
            )
            save(final, model, optimizer, len(rows), losses,
                 earlier_time + perf_counter() - started, final=True)
        if not (final / "diagnostic.json").exists():
            with torch.no_grad():
                result = diagnostic(model.encoder, {"adaptation": model}, tuning)
            write_new(final / "diagnostic.json", {"results": result[0], "selections": result[1]})


def compare_exports(arm, model, target, boards, *, threads):
    receipt = read(target / "receipt.json")
    artifact = target / "model.onnx"
    if digest(artifact) != receipt["cpu_graph_sha256"]:
        raise ValueError("The saved CPU export changed")
    merged = MergedLinguisticBackbone(artifact, threads=threads, request_metadata="marked")
    merged.source_sha256 = FLOAT_SHA256

    def load_export(*args, **kwargs):
        return merged, {arm: ExportedModel(model)}, {arm: receipt["weights_sha256"]}

    # Use the general replay with archived routing, exact capacities and bona fide Compression.
    merged.features = merged.hidden_tokens
    for board in boards:
        path = target / f"{board}.json"
        if not path.exists():
            replay_saved_route(
                path, target, 0, threads, board, arms=(arm,), load_models=load_export,
            )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--threads", type=int, default=3)
    parser.add_argument("--depth", type=int, choices=(0, 2, 4), required=True)
    parser.add_argument("--epochs", type=int, default=1)
    parser.add_argument("--preflight", action="store_true")
    parser.add_argument("--evaluate-epoch", type=int)
    args = parser.parse_args()
    if torch.version.cuda is not None or torch.version.hip is not None:
        raise RuntimeError("An official CPU-only PyTorch build is required")
    torch.set_num_threads(args.threads)
    torch.set_num_interop_threads(1)
    ROOT.mkdir(exist_ok=True)
    output = ROOT / f"d{args.depth}"
    output.mkdir(exist_ok=True)
    model = DeepNecessity(warm_model(), args.depth, args.threads)
    if args.evaluate_epoch is not None:
        target = output / f"e{args.evaluate_epoch:02d}"
        restore(model, AdaptationAdam(model), target, read(target / "receipt.json"))
        compare_exports(f"depth_{args.depth}", model, target,
                        ("development", "exposed", "independent-natural-development",
                         "published-request-development", "authored-development",
                         "fresh-open-development"), threads=args.threads)
        return
    rows, pairs, scope, reply, plan = roster()
    plan.update({
        "depth": args.depth,
        "encoder_threads": args.threads,
        "layer_indices": [layer.index for layer in model.layers],
        "trainable_native_parameters": sum(model.weights[f"native_{name}"].size
                                           for name in model.native),
        "optimizer": "Adam; 2e-5 native, 2e-4 scorer, norm clipping at 5",
        "torch": torch.__version__,
        "numeric_type": "float32",
        "training_code_sha256": digest(Path(__file__)),
        "encoder_code_sha256": digest(Path(__file__).with_name("counterfactual_deep_encoder.py")),
    })
    pin(output / "plan.json", plan)
    check = output / "preflight.json"
    if not check.exists():
        sample = [*reply, *sorted(rows, key=lambda row: key(row["case_id"]))[:16]]
        result = preflight(model, sample, gradient_check=True)
        write_new(check, result)
        print(result, flush=True)
        gc.collect()
    if not args.preflight:
        fit(model, output, rows, pairs, [*scope, *reply], args.epochs)


if __name__ == "__main__":
    main()
