"""Expose the verified checkpoint's joint BERT state for supervised context edits."""

import sys

from research.context_selection.data import digest, read, write

from .export_teacher import SOURCE


def main():
    meta = read(SOURCE / "conversion.json")
    prior = SOURCE / "model.int8.onnx"
    if digest(prior) != meta["int8_sha256"]:
        raise ValueError("The reference CPU graph differs")
    sys.path.insert(0, str(SOURCE / "conversion-tools"))
    import onnx

    model = onnx.load(prior)
    (state,) = [node.output[0] for node in model.graph.node if node.op_type == "Tanh"]
    model.graph.node.append(onnx.helper.make_node("Identity", [state], ["joint_readout"]))
    model.graph.output.append(
        onnx.helper.make_tensor_value_info("joint_readout", onnx.TensorProto.FLOAT, ["batch", 384])
    )
    onnx.checker.check_model(model)
    target = SOURCE / "joint-readout.int8.onnx"
    onnx.save(model, target)
    write(
        SOURCE / "joint-readout.json",
        {
            "artifact": digest(target),
            "reference": meta["int8_sha256"],
            "width": 384,
            "bytes": target.stat().st_size,
        },
    )


if __name__ == "__main__":
    main()
