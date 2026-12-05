"""CPU-only, offset-preserving MobileBERT SQuAD v2 inference."""

from dataclasses import dataclass
from hashlib import file_digest, sha1
from json import loads
from pathlib import Path
from time import perf_counter

import numpy as np
import onnxruntime as ort
from tokenizers import Tokenizer

from llm_memory_lab.semantic import CPU_THREADS

REPO = "onnx-community/mobilebert-uncased-squad-v2-ONNX"
REVISION = "a8d7291835b8b6481505577f2aa98db0d3a4f601"
CACHE = Path(".model-cache/mobilebert-squad-v2")
MODEL = "model_int8.onnx"
MODEL_HASH = "a59cc2b740b9ad10299e3280bc9e7ef325a3fa98b9e39f1d9a8ebfb9d2384083"
PUBLISHED_BLOBS = {
    "config.json": "f45aab7e2754459c8da44fa739effa59368b7933",
    "tokenizer.json": "688882a79f44442ddc1f60d70334a7ff5df0fb47",
}
WINDOW = 320
OVERLAP = 128
MAX_ANSWER = 30
BATCH = 4


@dataclass(frozen=True)
class Prediction:
    start: int
    end: int
    margin: float


def verified_model():
    model_path = CACHE / MODEL
    with model_path.open("rb") as stream:
        if file_digest(stream, "sha256").hexdigest() != MODEL_HASH:
            raise ValueError("MobileBERT INT8 checksum differs from the published model")
    files = {MODEL: MODEL_HASH}
    for name, expected in PUBLISHED_BLOBS.items():
        data = (CACHE / name).read_bytes()
        prefix = f"blob {len(data)}\0".encode()
        if sha1(prefix + data, usedforsecurity=False).hexdigest() != expected:
            raise ValueError(f"MobileBERT published file identity differs: {name}")
        with (CACHE / name).open("rb") as stream:
            files[name] = file_digest(stream, "sha256").hexdigest()
    return {"repo": REPO, "revision": REVISION, "sha256": files}


class Extractor:
    def __init__(self):
        self.manifest = verified_model()
        config = loads((CACHE / "config.json").read_bytes())
        if (
            config["architectures"] != ["MobileBertForQuestionAnswering"]
            or config["model_type"] != "mobilebert"
            or config["max_position_embeddings"] < WINDOW
        ):
            raise ValueError("Unexpected MobileBERT checkpoint configuration")
        self.tokenizer = Tokenizer.from_file(str(CACHE / "tokenizer.json"))
        self.tokenizer.no_truncation()
        self.tokenizer.no_padding()
        self.cls, self.sep, self.pad = (
            self.tokenizer.token_to_id(s) for s in ("[CLS]", "[SEP]", "[PAD]")
        )
        probe = self.tokenizer.encode("What?", "Here.")
        if (
            self.cls is None
            or self.sep is None
            or self.pad != config["pad_token_id"]
            or probe.ids[0] != self.cls
            or probe.ids[-1] != self.sep
            or probe.type_ids != [0, 0, 0, 0, 1, 1, 1]
        ):
            raise ValueError("Unexpected MobileBERT question/passage token boundaries")
        options = ort.SessionOptions()
        options.intra_op_num_threads = CPU_THREADS
        options.inter_op_num_threads = 1
        options.execution_mode = ort.ExecutionMode.ORT_SEQUENTIAL
        options.add_session_config_entry("session.intra_op.allow_spinning", "0")
        options.enable_cpu_mem_arena = False
        options.enable_mem_pattern = False
        start = perf_counter()
        self.session = ort.InferenceSession(
            str(CACHE / MODEL), options, providers=["CPUExecutionProvider"]
        )
        self.load_ms = (perf_counter() - start) * 1000
        if (
            {i.name: i.type for i in self.session.get_inputs()}
            != dict.fromkeys(("input_ids", "attention_mask", "token_type_ids"), "tensor(int64)")
            or {i.name for i in self.session.get_outputs()} != {"start_logits", "end_logits"}
            or self.session.get_providers() != ["CPUExecutionProvider"]
        ):
            raise ValueError("Unexpected CPU MobileBERT QA interface")

    def predict(self, question, texts, check_ram):
        """Return the strongest context span versus CLS, including negative margins."""
        qids = self.tokenizer.encode(question, add_special_tokens=False).ids
        size = WINDOW - len(qids) - 3
        if size <= 0:
            return [None for _ in texts], dict(windows=0, long_passages=0, inference_ms=0)
        start = perf_counter()
        output = [None for _ in texts]
        # Exact duplicate passage bytes have identical token IDs and offsets.
        unique = {}
        for index, passage in enumerate(texts):
            unique.setdefault(passage, []).append(index)
        batch = []
        windows = long_passages = 0
        inference_ms = 0.0
        for passage, positions in unique.items():
            encoded = self.tokenizer.encode(passage, add_special_tokens=False)
            if len(encoded.ids) > size:
                long_passages += 1
            for off in range(0, len(encoded.ids), max(1, size - min(OVERLAP, size // 2))):
                end = off + size
                batch.append((positions[0], encoded.ids[off:end], encoded.offsets[off:end]))
                windows += 1
                if len(batch) == BATCH:
                    inference_ms += self._batch(qids, batch, output)
                    check_ram()
                    batch.clear()
                if end >= len(encoded.ids):
                    break
        if batch:
            inference_ms += self._batch(qids, batch, output)
            check_ram()
        for positions in unique.values():
            for index in positions[1:]:
                output[index] = output[positions[0]]
        return output, {
            "passages": len(texts),
            "distinct_passages": len(unique),
            "long_passages": long_passages,
            "windows": windows,
            "inference_ms": inference_ms,
            "model_ms": (perf_counter() - start) * 1000,
        }

    def _batch(self, question, rows, output):
        context_start = len(question) + 2
        width = context_start + max(len(ids) for _, ids, _ in rows) + 1
        shape = len(rows), width
        ids = np.full(shape, self.pad, dtype=np.int64)
        mask = np.zeros(shape, dtype=np.int64)
        types = np.zeros(shape, dtype=np.int64)
        for row, (_, passage, _) in enumerate(rows):
            tokens = [self.cls, *question, self.sep, *passage, self.sep]
            ids[row, : len(tokens)] = tokens
            mask[row, : len(tokens)] = 1
            types[row, context_start : len(tokens)] = 1
        start = perf_counter()
        starts, ends = self.session.run(
            ["start_logits", "end_logits"],
            {"input_ids": ids, "attention_mask": mask, "token_type_ids": types},
        )
        elapsed = (perf_counter() - start) * 1000
        if (
            starts.shape != shape
            or ends.shape != shape
            or not (np.isfinite(starts).all() and np.isfinite(ends).all())
        ):
            raise ValueError("Invalid MobileBERT answer logits")
        for row, (index, _, offsets) in enumerate(rows):
            if not offsets:
                continue
            end = context_start + len(offsets)
            candidate = best_span(starts[row], ends[row], context_start, end, offsets)
            prior = output[index]
            if prior is None or candidate.margin > prior.margin:
                output[index] = candidate
        return elapsed


def best_span(starts, ends, first, stop, offsets):
    # Limit decoded spans as in standard SQuAD scoring, independently of assembly.
    start_index = np.arange(stop - first)[:, None]
    end_index = start_index + np.arange(MAX_ANSWER)
    scores = starts[first:stop, None] + ends[first + np.minimum(end_index, stop - first - 1)]
    scores[end_index >= stop - first] = -np.inf
    begin, length = np.unravel_index(scores.argmax(), scores.shape)
    margin = float(scores[begin, length] - starts[0] - ends[0])
    return Prediction(offsets[begin][0], offsets[begin + length][1], margin)
