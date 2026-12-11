"""Train existing encoder tensors and emit the unchanged CPU graph structure."""

from hashlib import sha256

import numpy as np
import onnxruntime as ort
import torch
from torch.nn import functional as F

from .counterfactual_student import (
    DOWN,
    FLOAT,
    FLOAT_SHA256,
    GAIN,
    NATIVE_HIDDEN,
    DirectNecessity,
    NecessityInput,
)
from .necessity_attention import COSINE, HEAD_WIDTH, HEADS, SINE
from .necessity_projection import TerminalProjection, fields, named


class EncoderPrefix(NecessityInput):
    """Expose only the frozen computation needed by the selected trainable blocks."""

    def __init__(self, graph, layers, threads, *, merged=None):
        self.initialize_tokens(window=512, request_metadata="marked")
        options = ort.SessionOptions()
        options.intra_op_num_threads, options.inter_op_num_threads = threads, 1
        if layers:
            rotary = ("batch_size", 1, "sequence_length", HEAD_WIDTH)
            mask = ("batch_size", 1, "queries", "keys")
            self.outputs = {
                layers[0].input: self.width,
                COSINE: rotary,
                SINE: rotary,
                **{layer.mask: mask for layer in layers},
            }
            tokens = ("batch_size", "sequence_length")
            binary = graph.training_view(dict.fromkeys(("input_ids", "attention_mask"), tokens),
                                         self.outputs)
        else:
            self.outputs = {NATIVE_HIDDEN: self.width}
            binary = merged
        self.session = ort.InferenceSession(
            binary, sess_options=options, providers=["CPUExecutionProvider"],
        )

    def features(self, question, history):
        windows, owners = [], []
        for inputs, groups, keep in self.encoded_inputs(question, history):
            state = self.session.run(list(self.outputs), inputs)
            windows.append((dict(zip(self.outputs, state, strict=True)), keep))
            owners.append(groups[keep])
        return windows, None, np.concatenate(owners)


class EncoderLayer:
    """Bind the six native weights and attention mask from the published ONNX graph."""

    def __init__(self, index, nodes):
        self.index = index
        layer = f"/transformer/layers.{index}/"
        self.names = tuple(nodes[layer + suffix][1] for suffix in (
            "attn_norm/LayerNormalization", "attn/Wqkv/MatMul", "attn/Wo/MatMul",
            "mlp_norm/LayerNormalization", "mlp/Wi/MatMul", "mlp/Wo/MatMul",
        ))
        self.mask = nodes[layer + "attn/Add_2"][1]
        self.input = f"/transformer/layers.{index - 1}/Add_1_output_0"

    def forward(self, hidden, cosine, sine, mask, weights):
        attn_gain, qkv, attn_out, mlp_gain, up, down = (weights[name] for name in self.names)
        batch, length, width = hidden.shape
        normalized = F.layer_norm(hidden, (width,), attn_gain, eps=1e-5)
        values = (normalized @ qkv).reshape(batch, length, 3, HEADS, HEAD_WIDTH)
        query, key, value = values.permute(0, 3, 2, 1, 4).unbind(dim=2)
        query = query * cosine + rotate(query) * sine
        key = key * cosine + rotate(key) * sine
        attended = F.scaled_dot_product_attention(query, key, value, attn_mask=mask)
        hidden = hidden + attended.transpose(1, 2).reshape(batch, length, width) @ attn_out
        gate, signal = (F.layer_norm(hidden, (width,), mlp_gain, eps=1e-5) @ up).chunk(2, dim=-1)
        return hidden + (F.gelu(gate) * signal) @ down


def rotate(values):
    first, second = values.chunk(2, dim=-1)
    return torch.cat((-second, first), dim=-1)


class DeepNecessity(DirectNecessity):
    """Use the former head and loss unchanged, with PyTorch gradients into the encoder."""

    def __init__(self, parent, depth, threads):
        if depth not in (0, 2, 4):
            raise ValueError("Use a fixed encoder or adapt its last two or four layers")
        if sha256(FLOAT.read_bytes()).hexdigest() != FLOAT_SHA256:
            raise ValueError("Encoder graph differs from the pinned pretrained backbone")
        self.graph = TerminalProjection(FLOAT)
        self.scale = parent.scale
        nodes = {}
        for number, node, _ in self.graph.graph:
            if number == 1:
                entries = list(fields(node))
                nodes[named(entries, 3)[0]] = named(entries, 1)
        self.layers = [EncoderLayer(index, nodes) for index in range(7 - depth, 7)]
        correction = parent.weights["native_left"] @ parent.weights["native_right"]
        self.down = self.graph.initializer(DOWN) + correction
        self.weights = {name: value.copy() for name, value in parent.weights.items()
                        if not name.startswith("native_")}
        self.native = {}
        if self.layers:
            for name in [*(name for layer in self.layers for name in layer.names), GAIN]:
                value = self.down.copy() if name == DOWN else self.graph.initializer(name)
                self.weights[f"native_{name}"] = value
                # Share CPU parameter storage with the existing optimizer and checkpoint format.
                self.native[name] = torch.from_numpy(value).requires_grad_()
        self.encoder = EncoderPrefix(
            self.graph, self.layers, threads, merged=None if depth else self.exported(),
        )

    def hidden(self, features):
        windows, _, owners = features
        if not self.layers:
            kept = [window[NATIVE_HIDDEN][0, keep] for window, keep in windows]
            return np.concatenate(kept), owners
        kept = []
        for window, keep in windows:
            hidden = torch.from_numpy(window[self.layers[0].input])
            cosine, sine = torch.from_numpy(window[COSINE]), torch.from_numpy(window[SINE])
            for layer in self.layers:
                mask = torch.from_numpy(window[layer.mask])
                hidden = layer.forward(hidden, cosine, sine, mask, self.native)
            hidden = F.layer_norm(hidden, (self.encoder.width,), self.native[GAIN], eps=1e-5)
            kept.append(hidden[0, keep])
        return torch.cat(kept), owners

    def forward(self, features):
        hidden, owners = self.hidden(features)
        logits, state = self._select(hidden.detach().numpy() if self.layers else hidden, owners)
        return logits, (hidden, state)

    def backward(self, state, upstream):
        hidden, select = state
        hidden_gradient, gradients = self.context_gradient(select, upstream)
        if self.layers:
            updates = torch.autograd.grad(hidden, tuple(self.native.values()),
                                          grad_outputs=torch.from_numpy(hidden_gradient))
            gradients.update({f"native_{name}": value.detach().numpy()
                              for name, value in zip(self.native, updates, strict=True)})
        return gradients

    def exported(self):
        replacements = {DOWN: self.down} | {name: self.weights[f"native_{name}"]
                                            for name in self.native}
        return self.graph.render(
            replacements=replacements, additional_outputs=[(NATIVE_HIDDEN, 256)],
        )
