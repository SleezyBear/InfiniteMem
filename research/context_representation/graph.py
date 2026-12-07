"""Export optional, read-only ONNX outputs for the final MiniLM layer."""

import numpy as np

from llm_memory_lab.semantic import MODEL_ARTIFACT, MODEL_DIR, MiniLM
from research.context_selection.data import digest, write

from .encoder import DIM, GRAPH, OUT, RANK, READOUT, TappedMiniLM


def main():
    # Graph tooling is needed only for export, not at runtime.
    import onnx
    from onnx import TensorProto, helper, numpy_helper

    base = MODEL_DIR / MODEL_ARTIFACT
    stock = MiniLM()
    model = onnx.load(base)
    rng = np.random.default_rng(92)
    right = np.linalg.qr(rng.standard_normal((DIM, READOUT)))[0].astype(np.float32)
    left = (rng.integers(0, 2, (DIM * 4, RANK)) * 2 - 1).astype(np.float32) / np.sqrt(DIM * 4)
    left = left.astype(np.float32)
    init = {
        x.name: numpy_helper.to_array(x)
        for x in model.graph.initializer
        if x.name.startswith("encoder.layer.5.output.LayerNorm.")
    }
    residual = "/encoder/layer.5/output/Add_output_0"
    activated = "/encoder/layer.5/intermediate/intermediate_act_fn/Mul_1_output_0"
    provided = {x for node in model.graph.node for x in node.output}
    if not {residual, activated} <= provided:
        raise ValueError("Final layer graph has changed")
    model.graph.initializer.append(numpy_helper.from_array(left, "selector_lora_left"))
    model.graph.node.extend(
        [
            helper.make_node("Identity", [residual], ["selector_residual"]),
            helper.make_node("MatMul", [activated, "selector_lora_left"], ["selector_low"]),
        ]
    )
    model.graph.output.extend(
        [
            helper.make_tensor_value_info(
                "selector_residual", TensorProto.FLOAT, ["batch", "tokens", DIM]
            ),
            helper.make_tensor_value_info(
                "selector_low", TensorProto.FLOAT, ["batch", "tokens", RANK]
            ),
        ]
    )
    onnx.checker.check_model(model)
    onnx.save(model, GRAPH)
    np.savez_compressed(
        OUT / "projection.npz",
        left=left,
        readout=right,
        gamma=init["encoder.layer.5.output.LayerNorm.weight"],
        bias=init["encoder.layer.5.output.LayerNorm.bias"],
    )
    texts = [
        "",
        "I rescheduled the museum booking for that Friday.",
        "The warehouse shipped on Monday, then Tuesday.",
        "I agreed to the change because the window was too small. " * 85,
    ]
    original = stock.encode(texts)
    del stock
    tapped = TappedMiniLM()
    check = tapped.encode(texts)
    errors = [
        float(np.max(np.abs(np.frombuffer(a.vector, "<f4") - np.frombuffer(b.vector, "<f4"))))
        for reference, observed in zip(original, check, strict=True)
        for a, b in zip(reference, observed, strict=True)
    ]
    if max(errors) > 3e-6 or not np.isfinite(tapped.signals).all():
        raise ValueError("Encoder instrumentation changed discovery or returned invalid states")
    write(
        OUT / "encoder-provenance.json",
        {
            "base_signature": tapped.signature,
            "base_sha256": digest(base),
            "tapped_graph_sha256": digest(GRAPH),
            "projection_sha256": digest(OUT / "projection.npz"),
            "onnx_export_version": onnx.__version__,
            "ordinary_output_max_absolute_difference": max(errors),
            "lora_effective_layer": "encoder.layer.5.output.dense",
            "retained_span_count": sum(map(len, original)),
            "providers": tapped.providers,
        },
    )


if __name__ == "__main__":
    main()
