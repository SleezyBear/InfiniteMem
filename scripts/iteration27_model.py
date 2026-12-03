"""Local QNLI adapter for the isolated Iteration 27 experiment."""

from hashlib import file_digest
from json import loads
from pathlib import Path

import numpy as np
import onnxruntime as ort
from iteration22_cross import ONNX, CrossEncoder
from tokenizers import Tokenizer

from llm_memory_lab.semantic import CPU_THREADS

MANIFEST = Path(__file__).with_name("iteration27_model.json")
CACHE = Path(".model-cache/qnli-distilroberta-base")


class AnswerEncoder(CrossEncoder):
    def __init__(self):
        pins = loads(MANIFEST.read_bytes())
        for name, expected in pins["artifacts"].items():
            with (CACHE / name).open("rb") as source:
                if file_digest(source, "sha256").hexdigest() != expected:
                    raise ValueError(f"QNLI model artifact differs: {name}")
        config = loads((CACHE / "config.json").read_bytes())
        self.tokenizer = Tokenizer.from_file(str(CACHE / "tokenizer.json"))
        self.tokenizer.no_padding()
        self.tokenizer.no_truncation()
        self.cls, self.sep, self.pad = (
            config[key] for key in ("bos_token_id", "eos_token_id", "pad_token_id")
        )
        self.limit = config["max_position_embeddings"] - self.pad - 1
        options = ort.SessionOptions()
        options.intra_op_num_threads = CPU_THREADS
        options.inter_op_num_threads = 1
        options.execution_mode = ort.ExecutionMode.ORT_SEQUENTIAL
        options.add_session_config_entry("session.intra_op.allow_spinning", "0")
        options.add_session_config_entry("session.inter_op.allow_spinning", "0")
        options.enable_cpu_mem_arena = False
        options.enable_mem_pattern = False
        self.session = ort.InferenceSession(
            str(CACHE / ONNX), options, providers=["CPUExecutionProvider"]
        )
        inputs = {value.name for value in self.session.get_inputs()}
        if (
            inputs != {"input_ids", "attention_mask"}
            or self.session.get_providers() != ["CPUExecutionProvider"]
            or [value.name for value in self.session.get_outputs()] != ["logits"]
        ):
            raise ValueError("Unexpected QNLI ONNX interface")

    def logits(self, question, candidates):
        prefix = [self.cls, *question, self.sep, self.sep]
        shape = len(candidates), len(prefix) + max(map(len, candidates)) + 1
        ids = np.full(shape, self.pad, dtype=np.int64)
        masks = np.zeros(shape, dtype=np.int64)
        for i, candidate in enumerate(candidates):
            row = [*prefix, *candidate, self.sep]
            ids[i, : len(row)] = row
            masks[i, : len(row)] = 1
        (output,) = self.session.run(["logits"], {"input_ids": ids, "attention_mask": masks})
        result = output.reshape(-1)
        if len(result) != len(candidates) or not np.isfinite(result).all():
            raise ValueError("Unexpected QNLI output")
        return result.tolist()
