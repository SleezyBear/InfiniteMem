"""Convert the pinned public memory-specific BERT checkpoint without executing remote code."""

import json
import sys
from pathlib import Path

import numpy as np

from research.context_selection.data import digest, write

SOURCE = Path(".model-cache/convmemory-v2")
REVISION = "1dc4b55b08965e2d4378c7d05d308f07752a1be4"
CHECKPOINT = "f1cd3bf011c49efd5681b40dfba4166a39c6be38520200c9f66d77a191e8b264"


def weights(path):
    with path.open("rb") as file:
        size = int.from_bytes(file.read(8), "little")
        if not 1 <= size <= 500_000:
            raise ValueError("Unexpected safetensors metadata size")
        spec = json.loads(file.read(size))
    for key, tensor in spec.items():
        if key == "__metadata__":
            continue
        shape = tuple(tensor["shape"])
        start, end = tensor["data_offsets"]
        if tensor["dtype"] != "F32" or end - start != 4 * np.prod(shape):
            raise ValueError(f"Unexpected checkpoint tensor {key}")
        yield key, np.memmap(path, mode="r", dtype="<f4", shape=shape, offset=8 + size + start)


class Export:
    def __init__(self, onnx, tensors, cfg):
        self.onnx = onnx
        self.tensors = tensors
        self.cfg = cfg
        self.nodes = []
        self.initializers = []
        self.constants = {}

    def node(self, op, *names, **attrs):
        key = f"t{len(self.nodes)}"
        self.nodes.append(self.onnx.helper.make_node(op, list(names), [key], **attrs))
        return key

    def initializer(self, name, value):
        self.initializers.append(self.onnx.numpy_helper.from_array(np.asarray(value), name))
        return name

    def constant(self, value):
        a = np.asarray(value)
        key = (a.shape, a.dtype.str, a.tobytes())
        if key not in self.constants:
            self.constants[key] = self.initializer(f"c{len(self.constants)}", a)
        return self.constants[key]

    def linear(self, x, prefix):
        weight = self.initializer(prefix + ".matrix", self.tensors[prefix + ".weight"].T)
        bias = self.initializer(prefix + ".bias", self.tensors[prefix + ".bias"])
        return self.node("Add", self.node("MatMul", x, weight), bias)

    def norm(self, x, prefix):
        weight = self.initializer(prefix + ".weight", self.tensors[prefix + ".weight"])
        bias = self.initializer(prefix + ".bias", self.tensors[prefix + ".bias"])
        return self.node(
            "LayerNormalization", x, weight, bias, axis=-1, epsilon=self.cfg["layer_norm_eps"]
        )

    def gather_embedding(self, suffix, index):
        name = f"bert.embeddings.{suffix}_embeddings.weight"
        return self.node("Gather", self.initializer(name, self.tensors[name]), index, axis=0)

    def layer(self, x, dmask, prefix):
        heads = self.cfg["num_attention_heads"]
        size = self.cfg["hidden_size"]
        depth = size // heads
        shape = self.constant(np.asarray([0, 0, heads, depth], dtype="int64"))
        q, k, v = [
            self.node("Reshape", self.linear(x, f"{prefix}.attention.self.{key}"), shape)
            for key in ("query", "key", "value")
        ]
        q = self.node("Transpose", q, perm=[0, 2, 1, 3])
        k = self.node("Transpose", k, perm=[0, 2, 3, 1])
        v = self.node("Transpose", v, perm=[0, 2, 1, 3])
        attention = self.node(
            "Mul", self.node("MatMul", q, k), self.constant(np.float32(1 / np.sqrt(depth)))
        )
        attention = self.node("Softmax", self.node("Add", attention, dmask), axis=-1)
        proposal = self.node("Transpose", self.node("MatMul", attention, v), perm=[0, 2, 1, 3])
        proposal = self.node("Reshape", proposal, self.constant(np.asarray([0, 0, size], "int64")))
        h = self.norm(
            self.node("Add", x, self.linear(proposal, prefix + ".attention.output.dense")),
            prefix + ".attention.output.LayerNorm",
        )
        u = self.linear(h, prefix + ".intermediate.dense")
        half = self.constant(np.float32(0.5))
        shifted = self.node(
            "Add",
            self.node("Erf", self.node("Mul", u, self.constant(np.float32(1 / np.sqrt(2))))),
            self.constant(np.float32(1)),
        )
        activated = self.node("Mul", self.node("Mul", u, half), shifted)
        return self.norm(
            self.node("Add", h, self.linear(activated, prefix + ".output.dense")),
            prefix + ".output.LayerNorm",
        )

    def make(self):
        o = self.onnx
        c = self.constant
        length = self.node("Gather", self.node("Shape", "ids"), c(np.int64(1)), axis=0)
        seq = self.node("Range", c(np.int64(0)), length, c(np.int64(1)))
        enc = self.node(
            "Add", self.gather_embedding("word", "ids"), self.gather_embedding("position", seq)
        )
        enc = self.node("Add", enc, self.gather_embedding("token_type", "types"))
        enc = self.norm(enc, "bert.embeddings.LayerNorm")
        mask = self.node("Cast", "mask", to=o.TensorProto.FLOAT)
        mask = self.node("Mul", self.node("Sub", c(np.float32(1)), mask), c(np.float32(-10000)))
        mask = self.node("Unsqueeze", mask, c(np.asarray([1, 2], "int64")))
        for index in range(self.cfg["num_hidden_layers"]):
            enc = self.layer(enc, mask, f"bert.encoder.layer.{index}")
        cls = self.node("Gather", enc, c(np.int64(0)), axis=1)
        summary = self.node("Tanh", self.linear(cls, "bert.pooler.dense"))
        raw = self.linear(summary, "classifier")
        self.nodes.append(o.helper.make_node("Identity", [raw], ["logits"]))
        inputs = [
            o.helper.make_tensor_value_info(k, o.TensorProto.INT64, ["batch", "sequence"])
            for k in ("ids", "mask", "types")
        ]
        output = o.helper.make_tensor_value_info("logits", o.TensorProto.FLOAT, ["batch", 1])
        graph = o.helper.make_graph(
            self.nodes, "ConvMemory v2", inputs, [output], self.initializers
        )
        return o.helper.make_model(
            graph, opset_imports=[o.helper.make_opsetid("", 17)], ir_version=10
        )


def main():
    src = SOURCE / "model.safetensors"
    if digest(src) != CHECKPOINT:
        raise ValueError("Upstream ConvMemory v2 weights differ")
    sys.path.insert(0, str(SOURCE / "conversion-tools"))
    import onnx
    from onnxruntime.quantization import QuantType, quantize_dynamic

    cfg = json.loads((SOURCE / "config.json").read_text(encoding="utf8"))
    if (
        cfg["architectures"] != ["BertForSequenceClassification"]
        or cfg["hidden_act"] != "gelu"
        or cfg["position_embedding_type"] != "absolute"
        or len(cfg["id2label"]) != 1
    ):
        raise ValueError("Checkpoint architecture differs")
    tensors = dict(weights(src))
    fp = SOURCE / "model.fp32.onnx"
    int8 = SOURCE / "model.int8.onnx"
    if not fp.exists():
        model = Export(onnx, tensors, cfg).make()
        onnx.checker.check_model(model)
        onnx.save(model, fp)
        del model
    quantize_dynamic(fp, int8, per_channel=True, weight_type=QuantType.QInt8)
    write(
        SOURCE / "conversion.json",
        {
            "revision": REVISION,
            "checkpoint": CHECKPOINT,
            "weights": sum(int(a.size) for a in tensors.values()),
            "tokenizer_sha256": digest(SOURCE / "tokenizer.json"),
            "fp32_sha256": digest(fp),
            "int8_sha256": digest(int8),
        },
    )


if __name__ == "__main__":
    main()
