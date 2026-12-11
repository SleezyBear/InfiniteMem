"""Pinned CPU BGE encoder for evidence-conditioned discovery experiments."""

from hashlib import file_digest
from pathlib import Path

import numpy as np
import onnxruntime as ort
from tokenizers import Tokenizer

from llm_memory_lab.derived import SpanVector

from .semantic_features import SemanticFeatures

ROOT = Path(".model-cache/bge-small-en-v15")
REVISION = "aa8f8b060edb00e03bfdd08813a2949946c8ba55"
ARTIFACTS = {
    "tokenizer.json": "d241a60d5e8f04cc1b2b3e9ef7a4921b27bf526d9f6050ab90f9267a1f9e5c66",
    "model_optimized.onnx": "51f1bd0addd6e859e42c2c8021a5e5461385bb676a649f4b269aa445449f2431",
}
INSTRUCTION = "Represent this sentence for searching relevant passages: "


class BgeEncoder:
    def __init__(self, root=ROOT):
        for name, expected in ARTIFACTS.items():
            with (root / name).open("rb") as file:
                if file_digest(file, "sha256").hexdigest() != expected:
                    raise ValueError(f"BGE artifact hash differs for {name}")
        self.tokenizer = Tokenizer.from_file(str(root / "tokenizer.json"))
        self.tokenizer.enable_truncation(max_length=384, stride=0)
        self.tokenizer.enable_padding(pad_id=self.tokenizer.token_to_id("[PAD]"))
        options = ort.SessionOptions()
        options.intra_op_num_threads = 2
        options.inter_op_num_threads = 1
        options.enable_cpu_mem_arena = False
        options.enable_mem_pattern = False
        options.add_session_config_entry("session.intra_op.allow_spinning", "0")
        self.model = ort.InferenceSession(
            str(root / "model_optimized.onnx"), options, providers=["CPUExecutionProvider"]
        )

    def encode(self, texts):
        result = [[] for _ in texts]
        pending = []
        for i, text in enumerate(texts):
            first = self.tokenizer.encode(text)
            spans = [first, *first.overflowing]
            for span in spans:
                offsets = [(a, b) for a, b in span.offsets if b > a]
                start, end = (offsets[0][0], offsets[-1][1]) if offsets else (0, len(text))
                pending.append((i, start, end, span))
        for offset in range(0, len(pending), 8):
            batch = pending[offset:offset + 8]
            width = max(len(item.ids) for _, _, _, item in batch)
            ids = np.full((len(batch), width), self.tokenizer.padding["pad_id"], dtype=np.int64)
            mask = np.zeros_like(ids)
            types = np.zeros_like(ids)
            for j, (_, _, _, item) in enumerate(batch):
                size = len(item.ids)
                ids[j, :size] = item.ids
                mask[j, :size] = item.attention_mask
                types[j, :size] = item.type_ids
            (hidden,) = self.model.run(
                ["last_hidden_state"],
                {"input_ids": ids, "attention_mask": mask, "token_type_ids": types},
            )
            pooled = hidden[:, 0, :]
            pooled /= np.maximum(np.linalg.norm(pooled, axis=1, keepdims=True), 1e-8)
            for (i, start, end, _), vector in zip(batch, pooled, strict=True):
                result[i].append(SpanVector(start, end, vector.astype("<f4").tobytes()))
        return result


class BgeFeatures(SemanticFeatures):
    def __init__(self, cache_path):
        super().__init__(cache_path, BgeEncoder())

    def query(self, text):
        return self.vector(INSTRUCTION + text)

    def conditioned(self, question, anchors):
        return self.matrix(
            [f"{INSTRUCTION}{question}\nRelated original: {m.text[:750]}" for m in anchors]
        )
