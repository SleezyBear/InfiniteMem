"""Write a reproducible freeze manifest for the completeness-guided selector."""

import hashlib
import json
from datetime import UTC, datetime
from pathlib import Path

from research.context_development.data import OUT

ROOT = Path(__file__).resolve().parents[2]
MODELS = {
    "focused": OUT / "focused-context-verifier.npz",
    "complete_archive": OUT / "complete-context-verifier.npz",
    "complete_topical": OUT / "complete-context-topical-verifier.npz",
    "complete_live": OUT / "complete-context-live-verifier.npz",
    "stock_archive": OUT / "stock-complete-verifier.npz",
    "stock_topical": OUT / "stock-complete-topical-verifier.npz",
    "stock_live": OUT / "stock-complete-live-verifier.npz",
}
RECEIPTS = {
    "focused": OUT / "focused-receipt.json",
    "complete_archive": OUT / "complete-context-receipt.json",
    "complete_topical": OUT / "complete-context-topical-receipt.json",
    "complete_live": OUT / "complete-context-live-receipt.json",
    "stock_archive": OUT / "stock-complete-archive-receipt.json",
    "stock_topical": OUT / "stock-complete-topical-receipt.json",
    "stock_live": OUT / "stock-complete-live-receipt.json",
}
DATA = {
    "focused_prepared": OUT / "focused-prepared.json",
    "complete_train": OUT / "complete-context-train.npz",
    "complete_live_train": OUT / "complete-live-train.npz",
    "stock_train": OUT / "stock-complete-train.npz",
    "stock_live_train": OUT / "stock-live-train.npz",
}
CODE = [
    "research/context_development/compact.py",
    "research/context_development/completeness.py",
    "research/context_development/completeness_live.py",
    "research/context_development/evaluate.py",
    "research/context_development/engine.py",
    "research/context_development/archive.py",
    "research/context_development/data.py",
    "research/context_development/train.py",
    "research/context_development/selector.py",
    "research/context_development/token_grounding.py",
    "research/context_development/scale.py",
    "research/context_development/freeze.py",
    "research/context_selection_phase2/model.py",
    "research/context_interaction/model.py",
    "research/context_interaction/tokens.py",
    "src/llm_memory_lab/memory.py",
    "src/llm_memory_lab/assembly.py",
    "src/llm_memory_lab/store.py",
]


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def main():
    models = {}
    for name, path in MODELS.items():
        receipt = json.loads(RECEIPTS[name].read_text(encoding="utf-8"))
        models[name] = {
            "path": path.resolve().relative_to(ROOT).as_posix(),
            "sha256": digest(path),
            "bytes": path.stat().st_size,
            "parameters": receipt.get("parameters") or receipt.get("stock_parameters"),
            "receipt": RECEIPTS[name].resolve().relative_to(ROOT).as_posix(),
        }
    data = {
        name: {
            "path": path.resolve().relative_to(ROOT).as_posix(),
            "sha256": digest(path),
            "bytes": path.stat().st_size,
        }
        for name, path in DATA.items()
        if path.exists()
    }
    code = {
        path: {"sha256": digest(ROOT / path), "bytes": (ROOT / path).stat().st_size}
        for path in CODE
    }
    total = sum(int(item["parameters"] or 0) for item in models.values())
    panel_files = {}
    for pattern in (
        "archive-*-sel3-results.json",
        "previous-*-sel3-results.json",
        "crowded-*-sel3-results.json",
        "fresh-omissions-*-sel3-results.json",
        "development-*-sel3-results.json",
        "held-out-*-sel3-results.json",
    ):
        for path in sorted(OUT.glob(pattern)):
            panel_files[path.name] = {
                "sha256": digest(path),
                "bytes": path.stat().st_size,
            }
    manifest = {
        "created_utc": datetime.now(UTC).isoformat(),
        "select_version": "sel3",
        "capacity": {
            "characters": 6000,
            "matched_tokens": 8064,
            "reserved_output_tokens": 128,
        },
        "models": models,
        "total_trainable_dense_parameters": total,
        "data": data,
        "code": code,
        "panel_results": panel_files,
        "independent_status": (
            "held-out evaluated once after freeze: characters 1 gain / 1 loss, "
            "matched tokens 3 gains / 0 losses; protected Set B closed"
        ),
        "answering_calls": 0,
    }
    target = OUT / "final-freeze.json"
    target.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(target, "parameters", total, flush=True)


if __name__ == "__main__":
    main()
