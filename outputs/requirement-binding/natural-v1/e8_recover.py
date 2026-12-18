"""Verify the two base stores and pinned artifacts read-only from repository root."""
import hashlib
import json
import sqlite3
from pathlib import Path

D = Path("outputs/requirement-binding/natural-v1")


def sha(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def read(path):
    return json.loads(path.read_text(encoding="utf8"))


def check():
    lines = []

    def verify(path, expected=None):
        digest = sha(path)
        if expected is not None and digest != expected:
            raise ValueError(f"hash mismatch: {path}")
        lines.append(f"{path.as_posix()} {digest}")

    receipts = sorted((D / "joint-e8").glob("*/receipt.json"))
    late = D / "joint-e8/avg-028711-034862"
    if late.exists() and not (late / "receipt.json").is_file():
        raise ValueError("invalid late mean")
    if len(receipts) != 19 + int(late.exists()):
        raise ValueError("expected 19 e8 receipts")
    for receipt in [*receipts, D / "joint-e7/avg-002051-006156/receipt.json"]:
        pins = read(receipt)
        for name, key in [("train.pt", "state"), ("model.onnx", "graph"), ("head.npz", "head")]:
            verify(receipt.parent / name, pins[key + "_sha256"])
    for name, digest in read(D / "joint-e8/plan.json")["code_sha256"].items():
        verify(Path("research/context_development") / name, digest)
    verify(D / "value-swap-fit.json", read(D / "value-swap-fit-receipt.json")["sha256"])
    path = D / "fullscale/routes-both-v2.jsonl"
    verify(path)
    with path.open(encoding="utf8") as f:
        keys = [(r["case_id"], r["arm"]) for r in map(json.loads, f)]
    ids = {i for i, a in keys}
    if len(ids) != 364 or len(keys) != 728 or set(keys) != {
            (i, arm) for i in ids for arm in ("characters", "matched-tokens")}:
        raise ValueError("incomplete or duplicate routes")
    for name in ["base.sqlite3", "base.tokens.sqlite3"]:
        path = D / "fullscale" / name
        db = sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True)
        try:
            result = db.execute("PRAGMA quick_check").fetchall()
            if result != [("ok",)]:
                raise ValueError((name, result))
        finally:
            db.close()
        verify(path)
    return "\n".join(lines)


if __name__ == "__main__":
    print(check())
    print("All e8 receipts and e7 mean, code pins, swap file, 728 routes and both quick_check OK")
