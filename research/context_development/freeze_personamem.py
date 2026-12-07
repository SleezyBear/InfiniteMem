"""Freeze the PersonaMem unified candidate before its independent personas are opened."""

import json
from hashlib import sha256
from pathlib import Path

from research.context_selection.data import write

OUT = Path("outputs/context-selection-development")
ROOT = Path("datasets/personamem")
MINILM = Path(".model-cache/minilm")


def digest(path):
    return sha256(Path(path).read_bytes()).hexdigest()


def main():
    models = {}
    for name in (
        OUT / "personamem-witness.npz",
        OUT / "personamem-complete.npz",
        OUT / "personamem-stock.npz",
        MINILM / "onnx/model_quint8_avx2.onnx",
        MINILM / "tokenizer.json",
    ):
        models[str(name)] = {"path": str(name), "sha256": digest(name)}
    code = {}
    for name in (
        "research/context_development/personamem.py",
        "research/context_development/personamem_selector.py",
        "research/context_development/semantic_features.py",
        "research/context_development/evaluate_personamem_independent.py",
    ):
        code[name] = {"path": name, "sha256": digest(name)}
    data = {}
    for name in (
        ROOT / "questions_32k.csv",
        ROOT / "shared_contexts_32k.jsonl",
        OUT / "personamem-development.json",
        OUT / "personamem-independent.json",
    ):
        data[str(name)] = {"path": str(name), "sha256": digest(name)}
    payload = {
        "candidate": "personamem-semantic-witness-complete-sel6",
        "source": str(ROOT / "questions_32k.csv"),
        "license": (
            "MIT; 32k variant only. 128k/1M share personas and questions and are not independent."
        ),
        "models": models,
        "code": code,
        "data": data,
        "halu_mem_overlap": {
            "medium_long_users": "20/20 shared",
            "medium_long_question_texts": "3,189/3,189 exact shared",
            "note": "HaluMem Medium and Long are not independent; Long was not used.",
        },
        "dev": {
            "personas": 5,
            "cases": 60,
            "stock": "first 5 messages",
            "characters": {"before": 5, "after": 11, "gains": 6, "losses": 0},
            "matched_tokens": {"before": 5, "after": 51, "gains": 46, "losses": 0},
        },
        "independent_split": {
            "personas": 15,
            "cases": 120,
            "stock": "first 5 messages",
            "selector": "semantic + witness + complete, no stock gate",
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
    write(OUT / "personamem-freeze.json", payload)
    print(json.dumps(payload, indent=1))


if __name__ == "__main__":
    main()
