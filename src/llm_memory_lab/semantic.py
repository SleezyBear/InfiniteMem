"""Optional synchronous CPU sentence embeddings using the pinned MiniLM artifact."""

import json
from hashlib import file_digest
from importlib.resources import files
from pathlib import Path

import psutil

from .derived import SpanVector

MODEL_DIR = Path(".model-cache/minilm")
MAX_TOKENS = 256
MODEL_BATCH = 8
MODEL_ARTIFACT = "onnx/model_quint8_avx2.onnx"
PREPROCESS = "wordpiece256-overflow0-maskedmean-l2-f32le-v1"
CPU_THREADS = 2


class MiniLM:
    dimensions = 384

    def __init__(self, directory: Path = MODEL_DIR):
        import numpy as np
        import onnxruntime as ort
        from tokenizers import Tokenizer

        manifest = json.loads(
            files(__package__).joinpath("minilm.json").read_text(encoding="utf-8")
        )
        for name, expected in manifest["artifacts"].items():
            path = directory / name
            if not path.is_file():
                raise ValueError(f"Required MiniLM artifact is missing at {path}. See README.")
            with path.open("rb") as artifact:
                if file_digest(artifact, "sha256").hexdigest() != expected:
                    raise ValueError(f"MiniLM checksum failed for {name}.")
        sentence = json.loads((directory / "sentence_bert_config.json").read_text())
        pooling = json.loads((directory / "1_Pooling/config.json").read_text())
        if sentence["max_seq_length"] != MAX_TOKENS or not pooling["pooling_mode_mean_tokens"]:
            raise ValueError("Unexpected MiniLM sequence length or pooling configuration.")
        self.signature = (
            f"{manifest['repository']}@{manifest['revision']}/{MODEL_ARTIFACT}:"
            f"{manifest['artifacts'][MODEL_ARTIFACT]}:{PREPROCESS}:ort-{ort.__version__}"
        )
        self.np = np
        self.tokenizer = Tokenizer.from_file(str(directory / "tokenizer.json"))
        self.tokenizer.no_padding()
        self.tokenizer.enable_truncation(max_length=MAX_TOKENS, stride=0)
        self.pad = self.tokenizer.token_to_id("[PAD]")
        options = ort.SessionOptions()
        options.intra_op_num_threads = CPU_THREADS
        options.inter_op_num_threads = 1
        options.execution_mode = ort.ExecutionMode.ORT_SEQUENTIAL
        options.add_session_config_entry("session.intra_op.allow_spinning", "0")
        options.add_session_config_entry("session.inter_op.allow_spinning", "0")
        options.enable_cpu_mem_arena = False
        options.enable_mem_pattern = False
        self.session = ort.InferenceSession(
            str(directory / MODEL_ARTIFACT), options, providers=["CPUExecutionProvider"]
        )
        self.providers = self.session.get_providers()
        self.inputs = {item.name for item in self.session.get_inputs()}
        if (
            self.providers != ["CPUExecutionProvider"]
            or self.pad is None
            or self.inputs
            != {
                "input_ids",
                "attention_mask",
                "token_type_ids",
            }
        ):
            raise ValueError("MiniLM runtime inputs or CPU provider differ from the pinned format.")

    def _embed(self, encodings) -> list[bytes]:
        np = self.np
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
        (hidden,) = self.session.run(
            ["last_hidden_state"],
            {"input_ids": ids, "attention_mask": mask, "token_type_ids": types},
        )
        pooled = np.einsum("btd,bt->bd", hidden, mask.astype(np.float32))
        pooled /= mask.sum(axis=1, keepdims=True)
        pooled /= np.maximum(np.linalg.norm(pooled, axis=1, keepdims=True), 1e-12)
        return [list_item.astype("<f4", copy=False).tobytes() for list_item in pooled]

    def encode(self, texts: list[str]) -> list[list[SpanVector]]:
        output: list[list[SpanVector]] = [[] for _ in texts]
        pending = []

        def flush():
            vectors = self._embed([entry[3] for entry in pending])
            for (index, start, end, _), vector in zip(pending, vectors, strict=True):
                output[index].append(SpanVector(start, end, vector))
            pending.clear()

        for index, text in enumerate(texts):
            first = self.tokenizer.encode(text)
            chunks = [first, *first.overflowing]
            # Offsets are source character indices. Assign separator whitespace to the prior span.
            boundaries = (
                [0]
                + [
                    next(start for (start, end) in chunk.offsets if end > start)
                    for chunk in chunks[1:]
                ]
                + [len(text)]
            )
            for offset, chunk in enumerate(chunks):
                pending.append((index, boundaries[offset], boundaries[offset + 1], chunk))
                if len(pending) == MODEL_BATCH:
                    flush()
        if pending:
            flush()
        return output

    def cosine(self, query: bytes, vectors: list[bytes]) -> list[float]:
        np = self.np
        matrix = np.frombuffer(b"".join(vectors), dtype="<f4").reshape(-1, self.dimensions)
        needle = np.frombuffer(query, dtype="<f4")
        return np.einsum("ij,j->i", matrix, needle).tolist()


def integration_check(directory: Path) -> dict:
    model = MiniLM(directory)
    short_texts = [
        "The dog chases a ball.",
        "A puppy runs after a ball.",
        "Cooking starts at noon.",
    ]
    long_text = "écho " * 800
    first, paraphrase, unrelated, spans = model.encode([*short_texts, long_text])
    scores = model.cosine(
        first[0].vector, [first[0].vector, paraphrase[0].vector, unrelated[0].vector]
    )
    offsets = [(item.start, item.end) for item in spans]
    if (
        abs(scores[0] - 1) > 1e-5
        or not scores[1] > scores[2]
        or len(spans) < 2
        or offsets[0][0] != 0
        or offsets[-1][1] != len(long_text)
        or any(
            first_end != next_start for (_, first_end), (next_start, _) in zip(offsets, offsets[1:])
        )
    ):
        raise ValueError(
            "MiniLM integration check failed normalization, similarity, or span coverage."
        )
    return {
        "provider": model.providers,
        "signature": model.signature,
        "dimensions": model.dimensions,
        "sequence_tokens": MAX_TOKENS,
        "cpu_threads": CPU_THREADS,
        "cosines": scores,
        "long_source_characters": len(long_text),
        "span_offsets": offsets,
        "os_peak_working_set_bytes": getattr(psutil.Process().memory_info(), "peak_wset", None),
    }
