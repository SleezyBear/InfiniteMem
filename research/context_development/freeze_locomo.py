"""Freeze the natural-conversation selector before opening the independent split."""

import json
from hashlib import sha256
from pathlib import Path

from research.context_selection.data import write

OUT = Path("outputs/context-selection-development")
SOURCE = Path("datasets/locomo/locomo10.json")


def digest(path):
    return sha256(Path(path).read_bytes()).hexdigest()


def main():
    models = {
        name: {
            "path": str(OUT / name),
            "sha256": digest(OUT / name),
            "bytes": (OUT / name).stat().st_size,
        }
        for name in ("locomo-witness-verifier.npz", "locomo-stock-verifier.npz")
    }
    code = {
        name: digest(name)
        for name in (
            "research/context_development/locomo_selector.py",
            "research/context_development/locomo.py",
            "research/context_development/compact.py",
            "research/context_development/train_locomo_witness.py",
            "outputs/context-selection-development/train_locomo_witness.py",
        )
        if Path(name).exists()
    }
    data = {
        name: {
            "path": str(OUT / name),
            "sha256": digest(OUT / name),
        }
        for name in (
            "locomo-development.json",
            "locomo-witness-train.npz",
            "locomo-stock-train.npz",
            "locomo-witness-receipt.json",
            "locomo-dev-full-general-80.json",
        )
        if (OUT / name).exists()
    }
    payload = {
        "candidate": "locomo-witness-first-sel4",
        "source": str(SOURCE),
        "source_sha256": digest(SOURCE),
        "license": "CC-BY-NC-4.0 (research use; no production integration)",
        "models": models,
        "code": code,
        "data": data,
        "feature_dimension": 541,
        "thresholds": {
            "stock": 0.50,
            "add": 0.50,
            "protect": 0.50,
            "max_add": 4,
        },
        "development": {
            "conversations": ["conv-26", "conv-30", "conv-41"],
            "cases": 80,
            "before_complete": 43,
            "complete": 48,
            "gains": 5,
            "losses": 0,
        },
        "independent_split": {
            "conversations": [
                "conv-42",
                "conv-43",
                "conv-44",
                "conv-47",
                "conv-48",
                "conv-49",
                "conv-50",
            ],
            "sample": "category-stratified first 120 by locomo-split sha256",
            "sample_limit": 120,
            "opened": (OUT / "locomo-independent-sel4-results.json").exists(),
            "result_sha256": digest(OUT / "locomo-independent-sel4-results.json")
            if (OUT / "locomo-independent-sel4-results.json").exists()
            else None,
        },
        "acceptance": {
            "character": {
                "minimum_gains": 10,
                "maximum_losses": 0,
                "candidate_has_witness_rate": 0.95,
            },
            "matched_tokens": {
                "minimum_gains": 10,
                "maximum_losses": 0,
                "candidate_has_witness_rate": 0.95,
            },
            "substantial": "at least 10 independent completions gained in each arm",
            "answering_calls": 0,
        },
        "post_freeze_equivalence": {
            "note": (
                "The only post-run source change removed an unused import and formatted "
                "locomo_selector.py; selector behavior, models, features and thresholds "
                "are unchanged."
            ),
            "locomo_selector_at_run_sha256": json.loads(
                (OUT / "locomo-freeze-at-run.json").read_text(encoding="utf-8")
            )["code"]["research/context_development/locomo_selector.py"],
        },
        "answering_calls": 0,
    }
    write(OUT / "locomo-freeze.json", payload)
    print(json.dumps(payload, indent=1))


if __name__ == "__main__":
    main()
