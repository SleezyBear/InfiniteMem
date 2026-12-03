"""Pinned CPU cross-encoder used by the offline Iteration 22 experiment."""

from hashlib import file_digest
from json import loads
from pathlib import Path

import numpy as np
import onnxruntime as ort
from tokenizers import Tokenizer

from llm_memory_lab.semantic import CPU_THREADS

MANIFEST = Path(__file__).with_name("iteration22_model.json")
CACHE = Path(".model-cache/ms-marco-minilm-l2-v2")
ONNX = "onnx/model_quint8_avx2.onnx"
BATCH = 8


class CrossEncoder:
    def __init__(self, directory=CACHE):
        manifest = loads(MANIFEST.read_bytes())
        for relative, expected in manifest["artifacts"].items():
            with (directory / relative).open("rb") as artifact:
                if file_digest(artifact, "sha256").hexdigest() != expected:
                    raise ValueError(f"Cross-encoder artifact differs: {relative}")
        config = loads((directory / "config.json").read_bytes())
        tokenizer_config = loads((directory / "tokenizer_config.json").read_bytes())
        self.limit = min(config["max_position_embeddings"], tokenizer_config["model_max_length"])
        self.tokenizer = Tokenizer.from_file(str(directory / "tokenizer.json"))
        self.tokenizer.no_padding()
        self.tokenizer.no_truncation()
        self.cls, self.sep, self.pad = (
            self.tokenizer.token_to_id(tokenizer_config[k])
            for k in ("cls_token", "sep_token", "pad_token")
        )
        options = ort.SessionOptions()
        options.intra_op_num_threads = CPU_THREADS
        options.inter_op_num_threads = 1
        options.execution_mode = ort.ExecutionMode.ORT_SEQUENTIAL
        options.add_session_config_entry("session.intra_op.allow_spinning", "0")
        options.add_session_config_entry("session.inter_op.allow_spinning", "0")
        options.enable_cpu_mem_arena = False
        options.enable_mem_pattern = False
        self.session = ort.InferenceSession(
            str(directory / ONNX), options, providers=["CPUExecutionProvider"]
        )
        if self.session.get_providers() != ["CPUExecutionProvider"]:
            raise ValueError("Unexpected cross-encoder execution provider")
        if {i.name for i in self.session.get_inputs()} != {
            "input_ids",
            "attention_mask",
            "token_type_ids",
        } or [o.name for o in self.session.get_outputs()] != ["logits"]:
            raise ValueError("Unexpected quantized ONNX classifier interface")

    def logits(self, question, candidates):
        question = [self.cls, *question, self.sep]
        width = len(question) + max(map(len, candidates)) + 1
        shape = (len(candidates), width)
        ids = np.full(shape, self.pad, dtype=np.int64)
        masks = np.zeros(shape, dtype=np.int64)
        types = np.zeros(shape, dtype=np.int64)
        for i, candidate in enumerate(candidates):
            row = [*question, *candidate, self.sep]
            ids[i, : len(row)] = row
            masks[i, : len(row)] = 1
            types[i, len(question) : len(row)] = 1
        (output,) = self.session.run(
            ["logits"], {"input_ids": ids, "attention_mask": masks, "token_type_ids": types}
        )
        scores = output.reshape(-1)
        if len(scores) != len(candidates) or not np.isfinite(scores).all():
            raise ValueError("Unexpected cross-encoder logits")
        return scores.tolist()

    def score(self, question, texts, *, batch=BATCH, window_audit=False, check=lambda: None):
        tokens = self.tokenizer.encode(question, add_special_tokens=False).ids
        words = tokens[: self.limit - 4]
        source_window = self.limit - len(words) - 3
        out, overflow = [], []
        for offset in range(0, len(texts), batch):
            encoded = self.tokenizer.encode_batch(
                list(texts[offset : offset + batch]), add_special_tokens=False
            )
            windows = [part.ids for part in encoded]
            scores = self.logits(words, [ids[:source_window] for ids in windows])
            check()
            for index, (ids, head) in enumerate(zip(windows, scores, strict=True)):
                out.append(
                    {
                        "score": head,
                        "tokens": len(ids),
                        "kept": min(len(ids), source_window),
                        "best_window": head,
                        "extra_windows": 0,
                    }
                )
                if window_audit:
                    for start in range(source_window, len(ids), source_window):
                        overflow.append((offset + index, ids[start : start + source_window]))
                    if len(overflow) >= batch:
                        self.flush(words, overflow, out, check, batch)
        self.flush(words, overflow, out, check, batch)
        return out, len(tokens) - len(words)

    def flush(self, words, pending, out, check, batch):
        for offset in range(0, len(pending), batch):
            group = pending[offset : offset + batch]
            scores = self.logits(words, [ids for _, ids in group])
            check()
            for (index, _), score in zip(group, scores, strict=True):
                out[index]["best_window"] = max(out[index]["best_window"], score)
                out[index]["extra_windows"] += 1
        pending.clear()
