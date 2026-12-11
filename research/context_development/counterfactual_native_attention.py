"""Study float query/key adaptation inside the existing direct-selection backbone."""

import numpy as np
import onnxruntime as ort

from .counterfactual_student import (
    DOWN,
    FLOAT,
    GAIN,
    NATIVE_HIDDEN,
    DirectNecessity,
    NecessityInput,
)
from .necessity_attention import (
    ATTENTION_INPUT,
    COSINE,
    HEAD_WIDTH,
    HEADS,
    INPUTS,
    LAYER,
    SINE,
    attention_backward,
    rotate_half,
)
from .necessity_final_block import gelu, normalization_backward, normalize
from .necessity_projection import TerminalProjection

QKV = "onnx::MatMul_1357"
QUERY_KEY_WIDTH = 2 * HEADS * HEAD_WIDTH
ATTENTION_OUTPUT = "onnx::MatMul_1376"
UP = "onnx::MatMul_1377"
MLP_GAIN = "transformer.layers.6.mlp_norm.weight"
ATTN_SHAPE = ("batch_size", HEADS, "sequence_length", HEAD_WIDTH)
MASK_SHAPE = ("batch_size", HEADS, "queries", "keys")
STATES = {
    NATIVE_HIDDEN: 256,
    LAYER + "attn/Add_output_0": ATTN_SHAPE,
    LAYER + "attn/Add_1_output_0": ATTN_SHAPE,
    LAYER + "attn/Squeeze_2_output_0": ATTN_SHAPE,
    LAYER + "attn/Softmax_output_0": MASK_SHAPE,
    LAYER + "Add_output_0": 256,
    LAYER + "mlp/Wi/MatMul_output_0": 768,
    LAYER + "Add_1_output_0": 256,
}


class FloatAttentionInputs(NecessityInput):
    def __init__(self, model, *, request_metadata, threads):
        self.initialize_tokens(window=512, request_metadata=request_metadata)
        self.graph = TerminalProjection(FLOAT)
        self.qkv = self.graph.initializer(QKV)
        self.query_key = self.qkv[:, :QUERY_KEY_WIDTH].copy()
        self.down = (self.graph.initializer(DOWN)
                     + model.weights["native_left"] @ model.weights["native_right"])
        self.up = self.graph.initializer(UP)
        self.output = self.graph.initializer(ATTENTION_OUTPUT)
        self.mlp_gain = self.graph.initializer(MLP_GAIN)
        self.final_gain = self.graph.initializer(GAIN)
        config = ort.SessionOptions()
        config.intra_op_num_threads, config.inter_op_num_threads = threads, 1
        self.prefix = ort.InferenceSession(
            self.graph.render(replacements={DOWN: self.down}, additional_outputs=(
                *INPUTS.items(), (NATIVE_HIDDEN, 256),
            )), sess_options=config, providers=["CPUExecutionProvider"],
        )
        self.attention = ort.InferenceSession(
            self.graph.training_view(INPUTS | {QKV: self.qkv.shape, DOWN: self.down.shape}, STATES),
            sess_options=config, providers=["CPUExecutionProvider"],
        )

    def features(self, question, history):
        windows, owners = [], []
        for inputs, groups, keep in self.encoded_inputs(question, history):
            data = self.prefix.run([*INPUTS, NATIVE_HIDDEN], inputs)
            payload = dict(zip(INPUTS, data[:-1], strict=True)) | {DOWN: self.down}
            reference = self.attention.run([NATIVE_HIDDEN], payload | {QKV: self.qkv})[0][0]
            windows.append((payload, keep, data[-1][0, keep], reference[keep]))
            owners.append(groups[keep])
        return windows, None, np.concatenate(owners)

    def matrix(self, query_key):
        return np.concatenate((query_key, self.qkv[:, QUERY_KEY_WIDTH:]), axis=1)

    def exported(self, query_key):
        return self.graph.render(replacements={QKV: self.matrix(query_key), DOWN: self.down},
                                 additional_outputs=[(NATIVE_HIDDEN, 256)])

    def backward(self, payload, states, gradient):
        _, q, k, v, p, residual, up, last = (state[0] for state in states)
        n, s = normalize(last)
        last_gradient = normalization_backward(n, s, gradient * self.final_gain)
        left, right = np.split(up, 2, axis=-1)
        activated, derivative = gelu(left)
        gate = last_gradient @ self.down.T
        d_up = np.concatenate((gate * right * derivative, gate * activated), axis=-1)
        norm, inverse = normalize(residual)
        after_attention = last_gradient + normalization_backward(
            norm, inverse, (d_up @ self.up.T) * self.mlp_gain,
        )
        joined = (after_attention @ self.output.T).reshape(-1, HEADS, HEAD_WIDTH)
        d_q, d_k, _ = attention_backward(q, k, v, p, joined.transpose(1, 0, 2))
        cosine, sine = payload[COSINE][0], payload[SINE][0]
        d_q = d_q * cosine - rotate_half(d_q * sine)
        d_k = d_k * cosine - rotate_half(d_k * sine)
        joined = np.stack((d_q, d_k), axis=1).transpose(2, 1, 0, 3).reshape(-1, QUERY_KEY_WIDTH)
        return payload[ATTENTION_INPUT][0].T @ joined


class AttentionFit(DirectNecessity):
    def __init__(self, parent, encoder, *, adapt):
        self.encoder = encoder
        self.adapt = adapt
        self.gain, self.scale = parent.gain, parent.scale
        self.weights = {key: value.copy() for key, value in parent.weights.items()
                        if not key.startswith("native_")}
        if self.adapt:
            self.weights["native_query_key"] = encoder.query_key.copy()

    def forward(self, features):
        windows, _, owners = features
        hidden, states = [], []
        if self.adapt:
            matrix = self.encoder.matrix(self.weights["native_query_key"])
            for payload, keep, native, reference in windows:
                states_out = self.encoder.attention.run(list(STATES), payload | {QKV: matrix})
                hidden.append(native + (states_out[0][0, keep] - reference))
                states.append((payload, keep, states_out))
        else:
            hidden = [native for _, _, native, _ in windows]
        logits, head = self._select(np.concatenate(hidden), owners)
        return logits, (head, states)

    def backward(self, state, upstream):
        head, windows = state
        hidden_grad, gradients = self.context_gradient(head, upstream)
        if not self.adapt:
            return gradients
        native_gradient = np.zeros_like(self.weights["native_query_key"])
        pos = 0
        for payload, keep, native in windows:
            size = int(keep.sum())
            incoming = np.zeros_like(native[0][0])
            incoming[keep] = hidden_grad[pos:pos + size]
            native_gradient += self.encoder.backward(payload, native, incoming)
            pos += size
        return gradients | {"native_query_key": native_gradient}
