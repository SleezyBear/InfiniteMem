"""Package a requirement-binding checkpoint for CPU-only mapped token lookup."""

import argparse
from pathlib import Path

import numpy as np

from llm_memory_lab.store import Message
from research.context_selection.data import digest, read

from .counterfactual_compact_encoder import float16_lookup, separate_lookup
from .counterfactual_data import write_new
from .counterfactual_student import MergedLinguisticBackbone
from .requirement_binding import (
    TOKENIZER,
    BindingTokens,
    EncodedBinding,
    binding_scores,
    originals_for,
    request_metadata,
)
from .requirement_binding_evaluation import BOARDS
from .requirement_binding_index import ContiguousTokens


class MappedBinding(EncodedBinding):
    def __init__(self, directory, checkpoint, *, threads=2):
        manifest = read(directory / "representation.json")
        graph = directory / "encoder.onnx"
        lookup = directory / "lookup.bin"
        head = checkpoint / "head.npz"
        if (digest(graph) != manifest["encoder_sha256"] or
                digest(lookup) != manifest["lookup_sha256"] or
                digest(head) != manifest["head_sha256"] or
                digest(TOKENIZER) != manifest["tokenizer_sha256"] or
                digest(checkpoint / "model.onnx") != manifest["original_model_sha256"]):
            raise ValueError("One component of the mapped binding package changed")
        self.encoder = MergedLinguisticBackbone(
            graph, threads=threads, cpu_memory_arena=False, disable_prepacking=True,
            lookup=lookup, lookup_name=manifest["lookup_name"],
            lookup_dtype=manifest["lookup_dtype"],
        )
        self.tokenizer = BindingTokens.load()
        with np.load(head, allow_pickle=False) as weights:
            self.weights = {name: weights[name] for name in weights.files}
        if "slots" not in self.weights:
            raise ValueError("The mapped package requires a fitted requirement-binding head")
        self.is_control = False


def pack(checkpoint, output, *, compact):
    base, head = checkpoint / "model.onnx", checkpoint / "head.npz"
    pin = read(checkpoint / "receipt.json")
    if (digest(base), digest(head)) != (pin["graph_sha256"], pin["head_sha256"]):
        raise ValueError("The source encoder or binding head changed")
    raw = base.read_bytes()
    graph, lookup, name, rows, datatype = separate_lookup(float16_lookup(raw) if compact else raw)
    output.mkdir()
    encoder_file = output / "encoder.onnx"
    table_file = output / "lookup.bin"
    encoder_file.write_bytes(graph)
    table_file.write_bytes(lookup)
    write_new(output / "representation.json", {
        "encoder_sha256": digest(encoder_file), "lookup_sha256": digest(table_file),
        "lookup_name": name, "lookup_dtype": datatype, "lookup_rows": rows,
        "head_sha256": digest(head), "tokenizer_sha256": digest(TOKENIZER),
        "original_model_sha256": pin["graph_sha256"], "answering_calls": 0,
    })


def verify(checkpoint, output, board, *, contiguous=False):
    source, baseline = BOARDS[board]
    receipt = read(baseline)
    if digest(source) != receipt["roster_sha256"]:
        raise ValueError("A saved live route receipt differs from its request roster")
    tokenizer = EncodedBinding(checkpoint / "model.onnx", checkpoint / "head.npz", threads=1)
    mapped = MappedBinding(output, checkpoint, threads=1)
    cases = {c["case_id"]: c for c in read(source)["cases"]}
    changes, compared = [], 0
    highest = 0.0
    seen = {}
    for record in receipt["records"]:
        case = cases[record["case_id"]]
        key = record["case_id"], tuple(record["routed"])
        if key not in seen:
            original = {m["id"]: Message(**m) for m in case["history"]}
            history = [original[mid] for mid in key[1]]
            question = Message(**case["question"])
            base = tokenizer.scores(question, history)
            if contiguous:
                projected, length, owners = mapped.encode(question, history)
                metadata, parents = request_metadata(question, history)
                packed = binding_scores(projected, length, owners, metadata, parents,
                                        mapped.weights, ContiguousTokens)
            else:
                packed = mapped.scores(question, history)
            for a, b in zip(base, packed, strict=True):
                if a is not None:
                    highest = max(highest, float(np.max(np.abs(a - b))))
            base_ids, base_states = originals_for(*base[:2], history)
            packed_ids, packed_states = originals_for(*packed[:2], history)
            seen[key] = base_ids == packed_ids and np.array_equal(base_states, packed_states)
        if not seen[key]:
            changes.append({"case_id": record["case_id"], "allowance": record["arm"]})
        compared += 1
    suffix = "-contiguous" if contiguous else ""
    write_new(output / f"parity-{board}{suffix}.json", {
        "routed_requests_and_allowances": compared, "identical": compared - len(changes),
        "maximum_absolute_score_difference": highest, "changed": changes,
        "answering_calls": 0, "source_sha256": digest(source), "route_sha256": digest(baseline),
    })
    if changes:
        raise ValueError("Mapped storage changed a requirement state or selected original")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("checkpoint", type=Path)
    parser.add_argument("package", type=Path)
    parser.add_argument("--compact", action="store_true")
    parser.add_argument("--verify", choices=BOARDS)
    parser.add_argument("--contiguous-reduction", action="store_true")
    args = parser.parse_args()
    if not args.package.exists():
        pack(args.checkpoint, args.package, compact=args.compact)
    if args.verify:
        verify(args.checkpoint, args.package, args.verify, contiguous=args.contiguous_reduction)
