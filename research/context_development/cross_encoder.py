"""Small CPU cross-encoder for question/candidate compatibility."""

import json
from pathlib import Path

import numpy as np


class CrossEncoder:
    def __init__(self, directory=".model-cache/ms-marco-minilm-l2-v2"):
        import onnxruntime as ort
        from tokenizers import Tokenizer

        directory = Path(directory)
        config = json.loads((directory / "config.json").read_text(encoding="utf-8"))
        if config.get("hidden_size") != 384:
            raise ValueError("Unexpected cross-encoder hidden size")
        self.tokenizer = Tokenizer.from_file(str(directory / "tokenizer.json"))
        self.tokenizer.no_padding()
        self.tokenizer.enable_truncation(max_length=384)
        self.pad = self.tokenizer.token_to_id("[PAD]")
        options = ort.SessionOptions()
        options.intra_op_num_threads = 2
        options.inter_op_num_threads = 1
        options.execution_mode = ort.ExecutionMode.ORT_SEQUENTIAL
        options.add_session_config_entry("session.intra_op.allow_spinning", "0")
        options.add_session_config_entry("session.inter_op.allow_spinning", "0")
        options.enable_cpu_mem_arena = False
        options.enable_mem_pattern = False
        path = directory / "onnx" / "model_quint8_avx2.onnx"
        self.session = ort.InferenceSession(
            str(path), options, providers=["CPUExecutionProvider"]
        )
        self.output = self.session.get_outputs()[0].name
        self.inputs = {item.name for item in self.session.get_inputs()}

    def _encode(self, query, passage):
        try:
            return self.tokenizer.encode(query, passage)
        except TypeError:
            return self.tokenizer.encode(query + " [SEP] " + passage)

    def scores(self, pairs):
        if not pairs:
            return np.zeros(0, dtype="f")
        encodings = [self._encode(q, p) for q, p in pairs]
        size = max(len(item.ids) for item in encodings)
        shape = (len(encodings), size)
        ids = np.full(shape, self.pad, dtype=np.int64)
        mask = np.zeros(shape, dtype=np.int64)
        types = np.zeros(shape, dtype=np.int64)
        for row, item in enumerate(encodings):
            count = len(item.ids)
            ids[row, :count] = item.ids
            mask[row, :count] = item.attention_mask
            types[row, :count] = item.type_ids
        output = self.session.run(
            [self.output],
            {"input_ids": ids, "attention_mask": mask, "token_type_ids": types},
        )[0]
        return np.asarray(output, dtype="f").reshape(len(pairs), -1)[:, 0]
