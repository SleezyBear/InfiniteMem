"""Pin a trained direct selector and merge its native update for CPU inference."""

import argparse
from hashlib import sha256
from os import environ
from pathlib import Path


def compile_checkpoint(checkpoint_receipt, arm, compact):
    import numpy as np

    from research.context_selection.data import digest

    from .counterfactual_compact_encoder import float16_lookup
    from .counterfactual_data import read
    from .counterfactual_student import (
        DOWN,
        FLOAT,
        FLOAT_SHA256,
        GAIN,
        NATIVE_HIDDEN,
        DirectNecessity,
    )
    from .necessity_projection import TerminalProjection

    receipt = read(checkpoint_receipt)
    head = checkpoint_receipt.parent / f"{arm}-epoch-{receipt['epoch']:02}.npz"
    if digest(head) != receipt["weights_sha256"][arm] or digest(FLOAT) != FLOAT_SHA256:
        raise ValueError("The fitted head or publisher backbone differs from its pin")
    graph = TerminalProjection(FLOAT)
    model = DirectNecessity(graph.initializer(GAIN))
    with np.load(head, allow_pickle=False) as arrays:
        if arrays.files != list(model.weights) or any(
            arrays[name].shape != value.shape or not np.isfinite(arrays[name]).all()
            for name, value in model.weights.items()
        ):
            raise ValueError("Unexpected fitted model shapes or values")
        model.weights = {name: arrays[name] for name in arrays.files}
    delta = model.weights["native_left"] @ model.weights["native_right"]
    source = graph.render(
        replacements={DOWN: graph.initializer(DOWN) + delta},
        additional_outputs=[(NATIVE_HIDDEN, 256)],
    )
    pinned = sha256(source).hexdigest()
    output = float16_lookup(source) if compact else source
    return output, head, pinned


def write_export(
    checkpoint_receipt, arm, output, compact, data, head, source_hash, request_metadata,
    *, native_weights_folded=False,
):
    from research.context_selection.data import digest

    from .counterfactual_data import write_new
    from .counterfactual_student import FLOAT_SHA256
    from .necessity_student import FOUNDATION

    if output.exists() or output.with_suffix(".json").exists():
        raise FileExistsError(output)
    with output.open("xb") as file:
        file.write(data)
    here = Path(__file__).parent
    components = (
        "counterfactual_student.py", "necessity_student.py", "counterfactual_profile.py",
        "bounded_runtime.py", "engine.py", "live_continuation.py", "continuation_evidence.py",
        "packet_proposals.py", "counterfactual_live.py", "counterfactual_compact_encoder.py",
        "compact.py", "selector.py", "unified.py", "live_selector.py", "live_episode_selector.py",
    )
    manifest = {
        "arm": arm,
        "checkpoint_receipt_sha256": digest(checkpoint_receipt),
        "head_file": str(head.resolve().relative_to(Path.cwd().resolve())),
        "head_sha256": digest(head),
        "model_sha256": sha256(data).hexdigest(),
        "publisher_backbone_sha256": FLOAT_SHA256,
        "pre_narrowing_sha256": source_hash,
        "lookup_storage": "float16" if compact else "float32",
        "tokenizer_sha256": digest(FOUNDATION / "tokenizer.json"),
        "request_metadata": request_metadata,
        "input_window": 512,
        "input_width": 256,
        "openblas_threads_at_export": environ.get("OPENBLAS_NUM_THREADS"),
        "code_sha256": {filename: digest(here / filename) for filename in components},
        "provider": "CPUExecutionProvider",
        "answering_calls": 0,
    }
    if native_weights_folded:
        manifest["native_weights_folded"] = True
    write_new(output.with_suffix(".json"), manifest)
    print(manifest, flush=True)


def export(checkpoint_receipt, arm, output, compact):
    from research.context_selection.data import read

    if checkpoint_receipt.name == "snapshot.json":
        raise ValueError("CPU export needs the completed epoch receipt and its pinned input mode")
    data, head, source_hash = compile_checkpoint(checkpoint_receipt, arm, compact)
    request_metadata = read(checkpoint_receipt).get("request_metadata", False)
    write_export(
        checkpoint_receipt, arm, output, compact, data, head, source_hash, request_metadata,
    )


def export_adapted(checkpoint_receipt, output, compact):
    import numpy as np

    from research.context_selection.data import digest, read

    from .counterfactual_compact_encoder import float16_lookup
    from .counterfactual_student import DirectNecessity

    receipt = read(checkpoint_receipt)
    run = checkpoint_receipt.parent.parent
    plan = read(run / "plan.json")
    graph = checkpoint_receipt.with_name("model.onnx")
    weights = checkpoint_receipt.with_name("weights.npz")
    data = graph.read_bytes()
    if sha256(data).hexdigest() != receipt["cpu_graph_sha256"] or (
        digest(weights) != receipt["weights_sha256"]
    ):
        raise ValueError("The trained model or CPU graph differs from its pin")
    sidecar = output.with_suffix(".npz")
    shapes = DirectNecessity(np.ones(256, dtype="f")).weights
    with np.load(weights, allow_pickle=False) as arrays:
        scorer = {name: arrays[name] for name in shapes if not name.startswith("native_")}
    if any(value.shape != shapes[name].shape or not np.isfinite(value).all()
           for name, value in scorer.items()):
        raise ValueError("The adapted scorer contains invalid weights")
    with sidecar.open("xb") as file:
        np.savez(file, **scorer)
    write_export(
        checkpoint_receipt, f"depth_{plan['depth']}", output, compact,
        float16_lookup(data) if compact else data, sidecar, receipt["cpu_graph_sha256"],
        plan["request_metadata"], native_weights_folded=True,
    )


def load_cpu_export(artifact, manifest, *, threads, mapped=None):
    import numpy as np

    from research.context_selection.data import digest, read

    from .counterfactual_student import DirectNecessity, MergedLinguisticBackbone
    from .necessity_student import FOUNDATION

    config = read(manifest)
    head_path = Path(config["head_file"])
    if (digest(artifact) != config["model_sha256"]
            or digest(head_path) != config["head_sha256"]
            or digest(FOUNDATION / "tokenizer.json") != config["tokenizer_sha256"]):
        raise ValueError("The CPU export, fitted weights or tokenizer differ from their pins")
    settings = {"threads": threads, "request_metadata": config.get("request_metadata", False),
                "window": config["input_window"]}
    if mapped is not None:
        pin = read(mapped / "mapped-lookup.json")
        artifact = mapped / "encoder.onnx"
        table = mapped / pin.get("lookup_file", "lookup.f16")
        if (pin["original_model_sha256"] != config["model_sha256"]
                or digest(artifact) != pin["graph_sha256"]
                or digest(table) != pin["lookup_sha256"]):
            raise ValueError("The mapped representation differs from the exported encoder")
        settings.update(cpu_memory_arena=False, lookup=table, lookup_name=pin["lookup_name"],
                        lookup_dtype=pin.get("lookup_dtype", "<f2"))
    encoder = MergedLinguisticBackbone(artifact, **settings)
    head = DirectNecessity(np.ones(256, dtype="f"))
    if config.get("native_weights_folded", False):
        head.weights = {name: value for name, value in head.weights.items()
                        if not name.startswith("native_")}
    with np.load(head_path, allow_pickle=False) as arrays:
        if arrays.files != list(head.weights) or any(
            arrays[name].shape != value.shape or not np.isfinite(arrays[name]).all()
            for name, value in head.weights.items()
        ):
            raise ValueError("The exported head has invalid shapes or values")
        head.weights = {name: arrays[name] for name in arrays.files}
    return encoder, head, config


if __name__ == "__main__":
    # Set the fold computation before importing NumPy or ONNX. Different
    # BLAS thread counts can change serialized float sums at the last bit.
    environ["OPENBLAS_NUM_THREADS"] = "1"
    parser = argparse.ArgumentParser(description=__doc__)
    receipts = parser.add_mutually_exclusive_group(required=True)
    receipts.add_argument("--epoch-receipt", type=Path)
    receipts.add_argument("--adapted-receipt", type=Path)
    parser.add_argument("--arm")
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--compact-lookup", action="store_true")
    args = parser.parse_args()
    if args.adapted_receipt:
        export_adapted(args.adapted_receipt, args.output, args.compact_lookup)
    else:
        if args.arm is None:
            parser.error("--arm is required with --epoch-receipt")
        export(args.epoch_receipt, args.arm, args.output, args.compact_lookup)
