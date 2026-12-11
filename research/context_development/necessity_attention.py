"""Adapt existing parameters in the final quantized attention layer."""

import numpy as np
import onnxruntime as ort

from .necessity_final_block import FinalBlock, gelu, normalization_backward, normalize
from .necessity_projection import OUTPUT
from .necessity_student import ContextEncoder
from .necessity_tokens import TokenNecessityStudent

GAIN = "transformer.layers.6.attn_norm.weight"
QKV = "onnx::MatMul_1357_quantized"
LAYER = "/transformer/layers.6/"
ATTENTION_INPUT = LAYER + "attn_norm/LayerNormalization_output_0"
BLOCK_INPUT = "/transformer/layers.5/Add_1_output_0"
COSINE = "/transformer/layers.0/attn/Unsqueeze_1_output_0"
SINE = "/transformer/layers.0/attn/Unsqueeze_2_output_0"
BIAS = "/transformer/Where_1_output_0"
HEADS, HEAD_WIDTH = 4, 64
SCALE = np.float32(HEAD_WIDTH**-0.5)
INPUTS = {
    ATTENTION_INPUT: HEADS * HEAD_WIDTH,
    BLOCK_INPUT: HEADS * HEAD_WIDTH,
    COSINE: ("batch_size", 1, "sequence_length", HEAD_WIDTH),
    SINE: ("batch_size", 1, "sequence_length", HEAD_WIDTH),
    BIAS: ("batch_size", 1, "queries", "keys"),
}


def rotate_half(x):
    left, right = np.split(x, 2, axis=-1)
    return np.concatenate((-right, left), axis=-1)


def attention_backward(q, k, v, probability, upstream):
    score_gradient = upstream @ v.swapaxes(-1, -2)
    score_gradient -= (probability * score_gradient).sum(axis=-1, keepdims=True)
    score_gradient *= probability * SCALE
    return (
        score_gradient @ k,
        score_gradient.swapaxes(-1, -2) @ q,
        probability.swapaxes(-1, -2) @ upstream,
    )


class AttentionInputEncoder(ContextEncoder):
    """Expose the pinned layer inputs during fitting only."""

    def __init__(self, artifact):
        super().__init__()
        self.model = ort.InferenceSession(
            artifact.render(additional_outputs=INPUTS.items()),
            sess_options=self.model.get_session_options(),
            providers=["CPUExecutionProvider"],
        )
        self.positions = {}

    def traces(self, prompt, history):
        for tokens, owners in self.windows(prompt, history):
            ids = np.asarray([tokens], dtype="int64")
            native, x, residual, cosine, sine, bias = self.model.run(
                [OUTPUT, ATTENTION_INPUT, BLOCK_INPUT, COSINE, SINE, BIAS],
                {"input_ids": ids, "attention_mask": np.ones_like(ids)},
            )
            saved = self.positions.get(len(tokens))
            if saved is not None:
                a, b, mask = saved
                if not (
                    np.array_equal(a, cosine[0])
                    and np.array_equal(b, sine[0])
                    and (not np.any(bias) if mask is None else np.array_equal(mask, bias[0]))
                ):
                    raise ValueError("Native positions for equal unpadded windows differed")
            else:
                saved = cosine[0], sine[0], bias[0] if np.any(bias) else None
                self.positions[len(tokens)] = saved
            yield x[0], residual[0], saved, native[0], np.asarray(owners)


class LastAttention:
    def __init__(self, artifact, *, mutable_query_key=False):
        self.mlp = FinalBlock(artifact)
        self.mlp_ones = np.ones_like(self.mlp.gain)
        self.gain = artifact.initializer(GAIN)
        self.qkv, self.qkv_scale = self.mlp.quantized_weight(artifact, "onnx::MatMul_1357")
        self.raw_qkv = artifact.initializer(QKV) if mutable_query_key else None
        self.output, self.output_scale = self.mlp.quantized_weight(artifact, "onnx::MatMul_1376")
        head = ("batch_size", HEADS, "sequence_length", HEAD_WIDTH)
        self.native_values = {
            OUTPUT: 48,
            LAYER + "attn/Add_output_0": head,
            LAYER + "attn/Add_1_output_0": head,
            LAYER + "attn/Squeeze_2_output_0": head,
            LAYER + "attn/Softmax_output_0": ("batch_size", HEADS, "queries", "keys"),
            LAYER + "Add_output_0": HEADS * HEAD_WIDTH,
            LAYER + "mlp_norm/LayerNormalization_output_0": HEADS * HEAD_WIDTH,
            LAYER + "mlp/Wi/MatMul_output_0": self.mlp.up.shape[1],
            LAYER + "Add_1_output_0": HEADS * HEAD_WIDTH,
        }
        options = ort.SessionOptions()
        options.intra_op_num_threads = options.inter_op_num_threads = 1
        inputs = dict(INPUTS)
        if self.raw_qkv is not None:
            if not np.array_equal(self.qkv, self.raw_qkv):
                raise ValueError("Native query–key adaptation requires a zero weight zero-point")
            inputs[QKV] = self.raw_qkv.shape
        self.session = ort.InferenceSession(
            artifact.training_view(inputs, self.native_values),
            sess_options=options,
            providers=["CPUExecutionProvider"],
        )
        self.zero_bias = np.zeros((1, 1, 1, 1), dtype="f")

    def forward(self, x, residual, positions, factor, weights=None):
        cosine, sine, bias = positions
        payload = {
            ATTENTION_INPUT: (x * factor)[None, ...],
            BLOCK_INPUT: residual[None, ...],
            COSINE: cosine[None, ...],
            SINE: sine[None, ...],
            BIAS: self.zero_bias if bias is None else bias[None, ...],
        }
        if self.raw_qkv is not None:
            payload[QKV] = self.raw_qkv if weights is None else weights
        states = self.session.run(list(self.native_values), payload)
        result, q, k, v, probability, residual, at_mlp, mlp_linear, last = (a[0] for a in states)
        norm, inv_std = normalize(residual)
        final_norm, final_scale = normalize(last)
        left, right = np.split(mlp_linear, 2, axis=-1)
        activated, derivative = gelu(left)
        mlp_state = at_mlp, self.mlp_ones, right, activated, derivative, final_norm, final_scale
        return result, (x, q, k, v, cosine, sine, probability, norm, inv_std, mlp_state)

    def projection_upstream(self, state, upstream):
        x, q, k, v, cosine, sine, probability, norm, inv_std, mlp = state
        mlp_input, residual, _ = self.mlp.gradients(mlp, upstream)
        residual += normalization_backward(norm, inv_std, mlp_input * self.mlp.gain)
        # As in the final MLP replay, backpropagate through quantization using
        # the existing float scales and evaluate the exported native graph.
        joined = (residual @ self.output.T) * self.output_scale
        joined = joined.reshape(len(x), HEADS, HEAD_WIDTH).transpose(1, 0, 2)
        query, key, value = attention_backward(q, k, v, probability, joined)
        query, key = (a * cosine - rotate_half(a * sine) for a in (query, key))
        combined = np.stack((query, key, value), axis=1).transpose(2, 1, 0, 3).reshape(len(x), -1)
        return x, combined

    def gradient(self, state, upstream):
        x, combined = self.projection_upstream(state, upstream)
        return (x * ((combined @ self.qkv.T) * self.qkv_scale)).sum(axis=0)

    def query_key_gradient(self, state, upstream):
        x, combined = self.projection_upstream(state, upstream)
        return x.T @ combined[:, : 2 * HEADS * HEAD_WIDTH]


class AttentionGainStudent(TokenNecessityStudent):
    def __init__(self, retained, layer, calibration, update_attention, *, query_key=False):
        super().__init__({name: value.copy() for name, value in retained.weights.items()})
        self.layer = layer
        self.center, scale = calibration
        self.scale = np.maximum(scale, 1e-5)
        self.update_attention = update_attention
        self.factor = np.ones_like(layer.gain)
        self.query_key = query_key
        self.parameter = "attention_query_key" if query_key else "attention_gain"
        if update_attention:
            if query_key:
                width = 2 * HEADS * HEAD_WIDTH
                self.weights[self.parameter] = (
                    layer.raw_qkv[:, :width].astype("f") * layer.qkv_scale
                )
            else:
                self.weights[self.parameter] = self.factor

    def quantized_attention(self):
        shadow = self.weights[self.parameter]
        levels = shadow / self.layer.qkv_scale
        result = self.layer.raw_qkv.copy()
        result[:, : shadow.shape[1]] = np.clip(np.rint(levels), -128, 127).astype("int8")
        return result

    def forward(self, inputs, mask):
        windows, owners = inputs
        pieces, states = [], []
        matrix = self.quantized_attention() if self.query_key else None
        for x, residual, positions, native, baseline, kept in windows:
            if self.update_attention:
                output, state = self.layer.forward(x, residual, positions, self.factor, matrix)
                pieces.append(native + (output[kept] - baseline))
                states.append((state, kept))
            else:
                pieces.append(native)
        normalized = (np.concatenate(pieces) - self.center) / self.scale
        score, head = super().forward((np.clip(normalized, -5, 5), owners), mask)
        return score, (head, normalized, states)

    def backward(self, mask, state, upstream):
        head, normalized, windows = state
        if not self.update_attention:
            return super().backward(mask, head, upstream)
        gradient, weights = self.token_gradient(mask, head, upstream)
        gradient *= (np.abs(normalized) < 5) / self.scale
        numeric_gradient = self.layer.query_key_gradient if self.query_key else self.layer.gradient
        offset, update = 0, np.zeros_like(self.weights[self.parameter])
        for window, kept in windows:
            end = offset + kept.sum()
            dense = np.zeros((len(kept), gradient.shape[1]), dtype="f")
            dense[kept] = gradient[offset:end]
            update += numeric_gradient(window, dense)
            offset = end
        if self.query_key:
            levels = self.weights[self.parameter] / self.layer.qkv_scale
            update *= (levels >= -128) & (levels <= 127)
        return weights | {self.parameter: update}
