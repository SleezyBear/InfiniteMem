"""Read and adapt the terminal float projection of the pinned ONNX encoder."""

from pathlib import Path

import numpy as np
import onnxruntime as ort

from .necessity_student import FOUNDATION, ContextEncoder
from .necessity_tokens import TokenNecessityStudent

ARTIFACT = FOUNDATION / "model_int8.onnx"
OUTPUT = "embeddings"


def read_varint(data, first):
    value = 0
    for offset in range(10):
        byte = data[first + offset]
        value |= (byte & 127) << (7 * offset)
        if byte < 128:
            return value, first + offset + 1
    raise ValueError("Invalid protobuf varint")


def varint(number):
    encoded = bytearray()
    while number >= 128:
        encoded.append((number & 127) | 128)
        number >>= 7
    encoded.append(number)
    return bytes(encoded)


def fields(data):
    """Yield field number, decoded payload and original bytes for the ONNX wire format."""
    pos = 0
    while pos < len(data):
        start = pos
        tag, pos = read_varint(data, pos)
        number, wire = divmod(tag, 8)
        if wire == 0:
            payload, pos = read_varint(data, pos)
        elif wire == 2:
            size, pos = read_varint(data, pos)
            payload = data[pos : pos + size]
            pos += size
        elif wire in (1, 5):
            end = pos + (8 if wire == 1 else 4)
            payload, pos = data[pos:end], end
        else:
            raise ValueError(f"Unsupported protobuf wire type {wire}")
        if pos > len(data):
            raise ValueError("Truncated protobuf field")
        yield number, payload, data[start:pos]


def length_field(number, payload):
    return varint(number * 8 + 2) + varint(len(payload)) + bytes(payload)


def named(entries, field):
    return [bytes(value).decode("utf-8") for number, value, _ in entries if number == field]


def exactly_one(entries, field):
    (value,) = (v for n, v, _ in entries if n == field)
    return value


def dimensions(entries):
    result = []
    for number, value, _ in entries:
        if number != 1:
            continue
        if isinstance(value, int):
            result.append(value)
        else:
            cursor = 0
            while cursor < len(value):
                item, cursor = read_varint(value, cursor)
                result.append(item)
    return tuple(result)


def tensor_value(name, shape, datatype=1):
    if isinstance(shape, int):
        shape = ("batch_size", "sequence_length", shape)
    dims = (
        b"\x08" + varint(dim) if isinstance(dim, int) else length_field(2, dim.encode())
        for dim in shape
    )
    encoded_shape = b"".join(length_field(1, entry) for entry in dims)
    tensor_type = b"\x08" + varint(datatype) + length_field(2, encoded_shape)
    return length_field(1, name.encode()) + length_field(2, length_field(1, tensor_type))


class TerminalProjection:
    """Retain all pretrained nodes and replace only the existing projection tensor."""

    def __init__(self, path=ARTIFACT):
        self.source = list(fields(memoryview(path.read_bytes())))
        self.graph = list(fields(exactly_one(self.source, 7)))
        if [named(list(fields(v)), 1) for n, v, _ in self.graph if n == 12] != [[OUTPUT]]:
            raise ValueError("Expected exactly the pinned encoder token output")
        nodes = [list(fields(v)) for n, v, _ in self.graph if n == 1]
        (terminal,) = (n for n in nodes if named(n, 2) == [OUTPUT])
        if named(terminal, 4) != ["MatMul"]:
            raise ValueError("Expected the pretrained projection to be a terminal MatMul")
        self.hidden, self.name = named(terminal, 1)
        tensors = [list(fields(v)) for n, v, _ in self.graph if n == 5]
        self.tensors = {named(t, 8)[0]: t for t in tensors}
        tensor = self.tensors[self.name]
        shape = dimensions(tensor)
        if len(shape) != 2 or shape[1] != 48 or exactly_one(tensor, 2) != 1:
            raise ValueError("Unexpected pretrained projection shape or data type")
        self.weights = np.frombuffer(exactly_one(tensor, 9), dtype="<f4").reshape(shape).copy()

    def training_view(self, inputs, outputs):
        """Extract original ONNX nodes, retaining the types of supplied initializers."""
        nodes = {}
        producers = {}
        original_inputs = {}
        for index, (number, value, _) in enumerate(self.graph):
            if number == 1:
                node = list(fields(value))
                nodes[index] = named(node, 1)
                producers.update({name: index for name in named(node, 2) if name})
            elif number == 11:
                (name,) = named(list(fields(value)), 1)
                original_inputs[name] = self.graph[index][2]
        external = set(inputs) | {""}
        required_nodes, initializers = set(), set()
        pending = list(outputs)
        while pending:
            name = pending.pop()
            if name in external:
                continue
            if name in self.tensors:
                initializers.add(name)
                continue
            index = producers[name]
            if index not in required_nodes:
                required_nodes.add(index)
                pending.extend(nodes[index])
        graph = []
        for index, (number, value, raw) in enumerate(self.graph):
            if index in required_nodes or number == 2:
                graph.append(raw)
            elif number == 5 and named(list(fields(value)), 8)[0] in initializers:
                graph.append(raw)
        for name, shape in inputs.items():
            if name in original_inputs:
                graph.append(original_inputs[name])
            else:
                tensor = self.tensors.get(name)
                datatype = 1 if tensor is None else exactly_one(tensor, 2)
                graph.append(length_field(11, tensor_value(name, shape, datatype)))
        graph.extend(length_field(12, tensor_value(name, shape)) for name, shape in outputs.items())
        replacement = length_field(7, b"".join(graph))
        return b"".join(replacement if n == 7 else raw for n, _, raw in self.source)

    def initializer(self, name):
        tensor = self.tensors[name]
        datatype = exactly_one(tensor, 2)
        raw = [v for k, v, _ in tensor if k == 9]
        if datatype == 1:
            data = raw or [v for k, v, _ in tensor if k == 4]
            return np.frombuffer(b"".join(data), dtype="<f4").reshape(dimensions(tensor)).copy()
        if datatype == 3:
            if raw:
                return np.frombuffer(raw[0], dtype="i1").reshape(dimensions(tensor)).copy()
            values = []
            for k, v, _ in tensor:
                if k == 5 and isinstance(v, int):
                    values.append(v)
                elif k == 5:
                    i = 0
                    while i < len(v):
                        item, i = read_varint(v, i)
                        values.append(item)
            signed = [((value + 128) % 256) - 128 for value in values]
            return np.asarray(signed, dtype="i1").reshape(dimensions(tensor))
        raise ValueError(f"Unsupported pinned initializer type {datatype}")

    def render(
        self, *, expose_hidden=False, weights=None, additional_outputs=(), replacements=None
    ):
        parameters = dict(replacements or {})
        if weights is not None:
            parameters[self.name] = weights
        if not parameters.keys() <= self.tensors.keys():
            raise ValueError("Parameter replacement requires a native initializer")
        graph = []
        for number, value, original in self.graph:
            if number == 5 and parameters:
                tensor = list(fields(value))
                (key,) = named(tensor, 8)
                if key in parameters:
                    updated = parameters[key]
                    datatype = exactly_one(tensor, 2)
                    if updated.shape != dimensions(tensor):
                        raise ValueError(f"Wrong shape for native tensor {key}")
                    if datatype == 1 and np.all(np.isfinite(updated)):
                        payload = updated.astype("<f4").tobytes()
                    elif datatype == 3 and updated.dtype == np.dtype("int8"):
                        payload = updated.tobytes()
                    else:
                        raise ValueError(f"Invalid replacement for native tensor {key}")
                    exactly_one(tensor, 9)
                    raw = length_field(9, payload)
                    original = length_field(5, b"".join(raw if k == 9 else f for k, _, f in tensor))
            graph.append(original)
        outputs = list(additional_outputs)
        if expose_hidden:
            outputs.append((self.hidden, self.weights.shape[0]))
        for output_name, shape in outputs:
            graph.append(length_field(12, tensor_value(output_name, shape)))
        replacement = length_field(7, b"".join(graph))
        return b"".join(replacement if n == 7 else raw for n, _, raw in self.source)


class ProjectionInputEncoder(ContextEncoder):
    def __init__(self, projection):
        super().__init__()
        options = self.model.get_session_options()
        self.model = ort.InferenceSession(
            projection.render(expose_hidden=True),
            sess_options=options,
            providers=["CPUExecutionProvider"],
        )
        self.hidden = projection.hidden

    def token_batches(self, question, messages):
        for tokens, source in self.windows(question, messages):
            ids = np.asarray([tokens], dtype="int64")
            native, hidden = self.model.run(
                [OUTPUT, self.hidden],
                {
                    "input_ids": ids,
                    "attention_mask": np.ones_like(ids),
                },
            )
            owners = np.asarray(source, dtype=int)
            kept = owners >= 0
            yield hidden[0, kept], native[0, kept], owners[kept]


class ProjectionStudent(TokenNecessityStudent):
    """Backpropagate through the pretrained terminal projection when enabled."""

    def __init__(self, head, projection, calibration, adapt, anchor=None):
        super().__init__({key: value.copy() for key, value in head.weights.items()})
        self.projection = projection.copy()
        self.original = projection
        self.center, self.scale = calibration
        self.scale = np.maximum(self.scale, 1e-5)
        self.adapt = adapt
        self.anchor = None if anchor is None else anchor / np.linalg.norm(anchor)
        if adapt:
            self.weights["encoder_projection"] = self.projection

    def centered_update(self, change):
        if self.anchor is None:
            return change
        return change - self.anchor[:, None] * (self.anchor @ change)

    def effective_projection(self):
        if self.anchor is None:
            return self.projection
        return self.original + self.centered_update(self.projection - self.original)

    def forward(self, inputs, mask):
        hidden, owners = inputs
        standardized = (hidden @ self.effective_projection() - self.center) / self.scale
        normalized = np.clip(standardized, -5, 5)
        logits, state = super().forward((normalized, owners), mask)
        return logits, (state, hidden, standardized)

    def backward(self, mask, state, d):
        head, hidden, standardized = state
        if not self.adapt:
            return super().backward(mask, head, d)
        inputs, gradients = self.token_gradient(mask, head, d)
        inputs *= (np.abs(standardized) < 5) / self.scale
        return gradients | {"encoder_projection": self.centered_update(hidden.T @ inputs)}


def save_model(path: Path, projection: TerminalProjection, weights):
    with path.open("xb") as file:
        file.write(projection.render(weights=weights))
