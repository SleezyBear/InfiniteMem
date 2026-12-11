"""Reduce merged encoder storage by casting only the looked-up token rows."""

import argparse
from hashlib import sha256
from pathlib import Path

import numpy as np

from .counterfactual_data import read, write_new
from .necessity_projection import (
    dimensions,
    exactly_one,
    fields,
    length_field,
    named,
    tensor_value,
    varint,
)

TABLE = "transformer.embeddings.tok_embeddings.weight"
FLOAT, FLOAT16 = 1, 10


def separate_lookup(source):
    """Read the exact stored embedding rows outside ORT and supply the same float input."""
    document = list(fields(memoryview(source)))
    graph = list(fields(exactly_one(document, 7)))
    nodes = {i: list(fields(raw)) for i, (n, raw, _) in enumerate(graph) if n == 1}
    tables = {i: list(fields(raw)) for i, (n, raw, _) in enumerate(graph) if n == 5}
    (table_index,) = (i for i, tensor in tables.items() if named(tensor, 8) == [TABLE])
    table = tables[table_index]
    datatype = exactly_one(table, 2)
    if datatype not in (FLOAT, FLOAT16):
        raise ValueError("Expected a float token embedding table")
    rows, width = dimensions(table)
    (gather_index,) = (i for i, node in nodes.items() if TABLE in named(node, 1))
    gather = nodes[gather_index]
    if named(gather, 4) != ["Gather"] or named(gather, 1) != [TABLE, "input_ids"]:
        raise ValueError("The compact lookup has unexpected inputs")
    output, = named(gather, 2)
    target = output
    removed = {table_index, gather_index}
    if datatype == FLOAT16:
        (cast_index,) = (i for i, node in nodes.items() if output in named(node, 1))
        cast = nodes[cast_index]
        if named(cast, 4) != ["Cast"] or named(cast, 3) != ["CastLookedUpTokenRows"]:
            raise ValueError("Expected the original compact-to-float lookup cast")
        target, = named(cast, 2)
        removed.add(cast_index)
    lookup = exactly_one(table, 9)
    storage = "<f2" if datatype == FLOAT16 else "<f4"
    if width != 256 or len(lookup) != rows * width * np.dtype(storage).itemsize:
        raise ValueError("Invalid embedding table shape")
    merged = b"".join(raw for i, (_, _, raw) in enumerate(graph) if i not in removed)
    graph = length_field(7, merged + length_field(11, tensor_value(target, width)))
    result = b"".join(graph if number == 7 else raw for number, _, raw in document)
    return result, lookup, target, rows, storage


def export_separate_lookup(source, metadata, destination):
    raw = source.read_bytes()
    if sha256(raw).hexdigest() != read(metadata)["model_sha256"]:
        raise ValueError("The retained encoder differs from its pin")
    graph, table, input_name, rows, storage = separate_lookup(raw)
    destination.mkdir()
    filename = "lookup.f16" if storage == "<f2" else "lookup.f32"
    artifact, embedding_file = destination / "encoder.onnx", destination / filename
    for path, contents in ((artifact, graph), (embedding_file, table)):
        with path.open("xb") as handle:
            handle.write(contents)
    result = {
        "original_model_sha256": sha256(raw).hexdigest(),
        "graph_sha256": sha256(graph).hexdigest(), "lookup_sha256": sha256(table).hexdigest(),
        "lookup_name": input_name, "lookup_rows": rows, "lookup_file": filename,
        "lookup_dtype": storage, "answering_calls": 0,
    }
    write_new(destination / "mapped-lookup.json", result)
    return result


def float16_lookup(source):
    plan = list(fields(memoryview(source)))
    nodes = list(fields(exactly_one(plan, 7)))
    replacements = []
    tensor_replaced, lookup_replaced = 0, 0
    for field, data, original in nodes:
        if field == 5:
            t = list(fields(data))
            if named(t, 8) == [TABLE]:
                if exactly_one(t, 2) != FLOAT:
                    raise ValueError("The embedding initializer is not float32")
                weights = np.frombuffer(exactly_one(t, 9), dtype="<f4")
                if not np.isfinite(weights).all():
                    raise ValueError("Embedding weights contain nonfinite values")
                compact = weights.astype("<f2")
                if not np.isfinite(compact).all():
                    raise ValueError("The narrowed embedding weights contain nonfinite values")
                tensor = []
                for number, _, raw in t:
                    if number == 2:
                        raw = varint(2 << 3) + varint(FLOAT16)
                    elif number == 9:
                        raw = length_field(9, compact.tobytes())
                    tensor.append(bytes(raw))
                original = length_field(5, b"".join(tensor))
                tensor_replaced += 1
        if field == 1:
            node = list(fields(data))
            if TABLE in named(node, 1):
                if named(node, 4) != ["Gather"]:
                    raise ValueError("An additional node reads the token embedding initializer")
                output, = named(node, 2)
                compact_output = output + "_storage_fp16"
                gather = [
                    length_field(2, compact_output.encode()) if number == 2 else bytes(raw)
                    for number, _, raw in node
                ]
                original = length_field(1, b"".join(gather))
                replacements.append(original)
                # ONNX AttributeProto fields name=1, integer value=3,
                # attribute type=20 and INT enum=2.
                to_float = length_field(1, b"to") + varint(3 << 3) + varint(FLOAT)
                to_float += varint(20 << 3) + varint(2)
                cast = (
                    length_field(1, compact_output.encode()) + length_field(2, output.encode())
                    + length_field(3, b"CastLookedUpTokenRows")
                    + length_field(4, b"Cast") + length_field(5, to_float)
                )
                original = length_field(1, cast)
                lookup_replaced += 1
        replacements.append(original)
    if (tensor_replaced, lookup_replaced) != (1, 1):
        raise ValueError("Expected one embedding tensor and one native lookup operation")
    graph = length_field(7, b"".join(replacements))
    return b"".join(graph if number == 7 else raw for number, _, raw in plan)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--merged", type=Path, required=True)
    parser.add_argument("--receipt", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    source = args.merged.read_bytes()
    anchor = sha256(source).hexdigest()
    if read(args.receipt)["merged_sha256"] != anchor:
        raise ValueError("The source merged checkpoint differs")
    result = float16_lookup(source)
    with args.output.open("xb") as handle:
        handle.write(result)
    receipt = {
        "source_float_sha256": anchor,
        "compact_sha256": sha256(result).hexdigest(),
        "old_bytes": len(source),
        "new_bytes": len(result),
        "answering_calls": 0,
    }
    write_new(args.output.with_suffix(".json"), receipt)
    print(receipt, flush=True)
