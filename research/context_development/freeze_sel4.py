"""Freeze the SEL4 continuation artifacts and exact exposed/independent results."""

import json
from hashlib import sha256
from pathlib import Path

from research.context_selection.data import write

OUT = Path("outputs/context-selection-development")


def digest(path):
    return sha256(Path(path).read_bytes()).hexdigest()


def totals(path):
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    return data.get("totals", data)


def main():
    models = {}
    for name in (
        "focused-context-verifier.npz",
        "complete-context-verifier.npz",
        "complete-context-topical-verifier.npz",
        "complete-context-live-verifier.npz",
        "stock-complete-verifier.npz",
        "stock-complete-topical-verifier.npz",
        "stock-complete-live-verifier.npz",
        "general-witness-verifier.npz",
        "locomo-witness-verifier.npz",
        "locomo-stock-verifier.npz",
    ):
        path = OUT / name
        if path.exists():
            models[name] = {"path": str(path), "sha256": digest(path)}
    code = {
        name: digest(name)
        for name in (
            "research/context_development/compact.py",
            "research/context_development/evaluate.py",
            "research/context_development/locomo.py",
            "research/context_development/locomo_selector.py",
            "research/context_development/freeze_locomo.py",
            "research/context_development/evaluate_locomo_independent.py",
        )
        if Path(name).exists()
    }
    results = {}
    for path in sorted(OUT.glob("*-sel4-results.json")):
        results[path.name] = {
            "path": str(path),
            "sha256": digest(path),
            "totals": path and totals(path),
        }
    locomo = OUT / "locomo-independent-sel4-results.json"
    payload = {
        "candidate": "sel4-active-preference-witness-guard",
        "models": models,
        "code": code,
        "results": results,
        "locomo_independent": {
            "path": str(locomo),
            "sha256": digest(locomo) if locomo.exists() else None,
            "totals": totals(locomo) if locomo.exists() else None,
        },
        "archive_token_diagnostic": {
            "0761ec5434741ef52054db0b": {
                "stock_tokens": 7985,
                "limit": 8064,
                "missing_complete": 0.905,
                "gain": -0.209,
                "hazard": 1.16,
                "outcome": "correct single edit blocked; ten-message package selected",
            },
            "26b988d40f9ab6431271bedb": {
                "stock_tokens": 8029,
                "limit": 8064,
                "missing_complete": 0.934,
                "gain": -0.746,
                "hazard": -0.87,
                "outcome": "final gain check rejects the capacity displacement",
            },
        },
        "answering_calls": 0,
    }
    write(OUT / "sel4-freeze.json", payload)
    print(json.dumps(payload, indent=1))


if __name__ == "__main__":
    main()
