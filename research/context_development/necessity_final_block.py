"""Training view of the frozen ModernBERT block with one native gain vector exposed."""

import numpy as np
import onnxruntime as ort

from .necessity_projection import OUTPUT
from .necessity_student import ContextEncoder
from .necessity_tokens import TokenNecessityStudent

PREFIX = "/transformer/layers.6/"
RESIDUAL = PREFIX + "Add_output_0"
MLP_INPUT = PREFIX + "mlp_norm/LayerNormalization_output_0"
GAIN = "transformer.layers.6.mlp_norm.weight"


def normalize(x):
    centered = x - x.mean(axis=-1, keepdims=True)
    inverse_scale = 1 / np.sqrt((centered**2).mean(axis=-1, keepdims=True) + 1e-5)
    return centered * inverse_scale, inverse_scale


def normalization_backward(normal, scale, upstream):
    return (
        upstream
        - upstream.mean(axis=-1, keepdims=True)
        - normal * (normal * upstream).mean(axis=-1, keepdims=True)
    ) * scale


def quantized_linear(x, weights, scale):
    lo, hi = min(x.min(), 0), max(x.max(), 0)
    step = np.float32(max((hi - lo) / 255, np.finfo("f").tiny))
    zero = np.rint(-lo / step)
    centered = np.clip(np.rint(x / step) + zero, 0, 255) - zero
    return (centered @ weights) * (step * scale)


def gelu(x):
    u = np.abs(x) / np.float32(np.sqrt(2))
    t = 1 / (1 + 0.3275911 * u)
    tail = (
        ((((1.061405429 * t - 1.453152027) * t + 1.421413741) * t - 0.284496736) * t + 0.254829592)
        * t
    ) * np.exp(-(u**2))
    cdf = 0.5 * (1 + np.sign(x) * (1 - tail))
    derivative = cdf + x * (np.float32(1 / np.sqrt(2 * np.pi)) * np.exp(-0.5 * x**2))
    return x * cdf, derivative


class FinalBlock:
    def __init__(self, artifact):
        self.gain = artifact.initializer(GAIN)
        self.output_gain = artifact.initializer("transformer.final_norm.weight")
        self.project = artifact.initializer("onnx::MatMul_1379")
        self.terminal = artifact.weights
        self.up, self.up_scale = self.quantized_weight(artifact, "onnx::MatMul_1377")
        self.down, self.down_scale = self.quantized_weight(artifact, "onnx::MatMul_1378")

    @staticmethod
    def quantized_weight(artifact, name):
        weights = artifact.initializer(name + "_quantized").astype("f")
        weights -= artifact.initializer(name + "_zero_point")
        return weights, artifact.initializer(name + "_scale")

    def forward(self, x, residual, gain):
        linear = quantized_linear(x * gain, self.up, self.up_scale)
        left, right = np.split(linear, 2, axis=-1)
        activated, derivative = gelu(left)
        mlp = quantized_linear(activated * right, self.down, self.down_scale)
        normal, scale = normalize(residual + mlp)
        output = (normal * self.output_gain) @ self.project @ self.terminal
        return output, (x, gain, right, activated, derivative, normal, scale)

    def gradients(self, state, upstream):
        x, gain, right, activated, derivative, normal, scale = state
        # Dynamic integer quantization is kept in the forward pass. Backward
        # uses its straight-through gradient and the existing float scales.
        d = (upstream @ self.terminal.T @ self.project.T) * self.output_gain
        residual_gradient = normalization_backward(normal, scale, d)
        d = (residual_gradient @ self.down.T) * self.down_scale
        d = np.concatenate((d * right * derivative, d * activated), axis=-1)
        mlp_gradient = (d @ self.up.T) * self.up_scale
        return mlp_gradient * gain, residual_gradient, (x * mlp_gradient).sum(axis=0)


class FinalBlockInputEncoder(ContextEncoder):
    def __init__(self, artifact):
        super().__init__()
        self.model = ort.InferenceSession(
            artifact.render(additional_outputs=((MLP_INPUT, 256), (RESIDUAL, 256))),
            sess_options=self.model.get_session_options(),
            providers=["CPUExecutionProvider"],
        )

    def windows_for_training(self, question, history):
        for tokens, owner in self.windows(question, history):
            ids = np.asarray([tokens], dtype="int64")
            native, x, residual = self.model.run(
                [OUTPUT, MLP_INPUT, RESIDUAL],
                {
                    "input_ids": ids,
                    "attention_mask": np.ones_like(ids),
                },
            )
            yield x[0], residual[0], native[0], np.asarray(owner, dtype=int)


class BlockGainStudent(TokenNecessityStudent):
    """Only the native pre-MLP gain and the existing set scorer may update."""

    def __init__(self, head, block, calibration, adapt):
        super().__init__({key: value.copy() for key, value in head.weights.items()})
        self.block = block
        self.center, scale = calibration
        self.scale = np.maximum(scale, 1e-5)
        self.factor = np.ones_like(block.gain)
        self.adapt = adapt
        if adapt:
            self.weights["encoder_mlp_gain"] = self.factor

    def forward(self, inputs, mask):
        prepared, owners = inputs
        parts, states = [], []
        for x, residual, native, baseline, kept in prepared:
            if self.adapt:
                output, state = self.block.forward(x, residual, self.factor)
                parts.append(native[kept] + (output - baseline)[kept])
                states.append((state, kept))
            else:
                parts.append(native[kept])
        standardized = (np.concatenate(parts) - self.center) / self.scale
        logits, head = super().forward((np.clip(standardized, -5, 5), owners), mask)
        return logits, (head, standardized, states)

    def backward(self, mask, state, d):
        head, standardized, states = state
        if not self.adapt:
            return super().backward(mask, head, d)
        grad, weights = self.token_gradient(mask, head, d)
        grad *= (np.abs(standardized) < 5) / self.scale
        offset, update = 0, np.zeros_like(self.factor)
        for block_state, kept in states:
            end = offset + kept.sum()
            values = np.zeros((len(kept), grad.shape[1]), dtype="f")
            values[kept] = grad[offset:end]
            update += self.block.gradients(block_state, values)[2]
            offset = end
        return weights | {"encoder_mlp_gain": update}
