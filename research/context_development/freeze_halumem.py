"""Freeze the semantic HaluMem candidate before opening its independent users."""

import json
from hashlib import sha256
from pathlib import Path

from research.context_selection.data import write

OUT = Path("outputs/context-selection-development")
MINILM = Path(".model-cache/minilm")
HALUEMM = Path("datasets/halumem/HaluMem-Medium.jsonl")


def digest(path):
    return sha256(Path(path).read_bytes()).hexdigest()


def main():
    models = {}
    for name in (
        MINILM / "onnx/model_quint8_avx2.onnx",
        MINILM / "tokenizer.json",
        MINILM / "sentence_bert_config.json",
        MINILM / "1_Pooling/config.json",
    ):
        if Path(name).exists():
            models[str(name)] = {"path": str(name), "sha256": digest(name)}
    code = {}
    for name in (
        "research/context_development/semantic_features.py",
        "research/context_development/semantic_selector.py",
        "research/context_development/halumem.py",
        "research/context_development/evaluate_halumem_independent.py",
        "research/context_development/evaluate.py",
        "src/llm_memory_lab/semantic.py",
    ):
        if Path(name).exists():
            code[name] = {"path": name, "sha256": digest(name)}
    payload = {
        "candidate": "halumem-semantic-bi-encoder-sel5",
        "source": str(HALUEMM),
        "source_sha256": digest(HALUEMM),
        "license": "CC BY-NC-ND 4.0; evaluation only, no training or redistribution",
        "models": models,
        "code": code,
        "dev": {
            "path": str(OUT / "halumem-development-early.json"),
            "sha256": digest(OUT / "halumem-development-early.json"),
            "cases": 36,
            "users": 5,
            "characters": {"before": 21, "after": 32, "gains": 11, "losses": 0},
            "matched_tokens": {"before": 21, "after": 32, "gains": 11, "losses": 0},
        },
        "sanitized_warning": (
            "The same semantic rule lost four LoCoMo development cases; it is not yet a "
            "general arbitrary-conversation selector. HaluMem is a new independent source, "
            "not a substitute for broad generalization."
        ),
        "independent_split": {
            "users": 15,
            "max_session": 10,
            "sample_limit": 120,
            "stock": "first 20 messages",
            "top_k": 4,
            "protect_cosine": 0.5,
            "opened": False,
        },
        "acceptance": {
            "characters": {
                "minimum_gains": 10,
                "maximum_losses": 0,
                "candidate_has_witness_rate": 0.95,
            },
            "matched_tokens": {
                "minimum_gains": 10,
                "maximum_losses": 0,
                "candidate_has_witness_rate": 0.95,
            },
            "answering_calls": 0,
        },
        "answering_calls": 0,
    }
    write(OUT / "halumem-freeze.json", payload)
    print(json.dumps(payload, indent=1))


if __name__ == "__main__":
    main()
