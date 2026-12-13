"""List (and, with --delete, remove) bulky outputs that no further experiment needs.

Kept: everything any current entry point reads (traced: live full-scale route, training
roster and model load, frozen replay, margin sweep, cross-conversation selection), the
checkpoint lineage and comparison checkpoints, every small evaluation record, ledgers,
protected populations and datasets. Removed: activation and feature caches of finished
experiments, model weights of intermediate snapshots, superseded material, and scratch
stores that evaluation rebuilds (wave stores, resource-profile stores).
usage: prune_plan.py [--delete]
"""
import os
import shutil
import sys
from pathlib import Path

DEV = Path("outputs/context-selection-development/counterfactual-necessity-v2")
RB = Path("outputs/requirement-binding")
NV = RB / "natural-v1"
WHOLE = [DEV / "diverse-scale-v3/curve-first-expanded-stage/frozen-activations",
         DEV / "float32-native-feature-cache",
         NV / "superseded"]
# Checkpoints whose weights stay: resume point, its plan's start, comparison and lineage.
KEEP_CHECKPOINTS = {NV / "joint-e7/e01-004105", NV / "joint-e7/e01-002051",
                    NV / "joint-e6/e01-014362", NV / "joint-e5c/e01-010254",
                    NV / "joint-e4/e01", NV / "joint-e3/e01", NV / "joint-e2/e01-006157",
                    RB / "surplus-verified-relative/e01", Path("outputs/deep-encoder/d4/e01")}
WEIGHTS = {"model.onnx", "train.pt", "head.npz", "adam.pt", "weights.npz", "preflight.onnx",
           "optimizer.pt"}
STORE_SUFFIXES = (".sqlite3", ".sqlite3-wal", ".sqlite3-shm")


def candidates():
    for path in WHOLE:
        if path.exists():
            yield path
    for base in (RB, Path("outputs/deep-encoder")):
        for directory, subdirs, files in os.walk(base):
            d = Path(directory)
            if any(d == w or w in d.parents for w in WHOLE):
                subdirs[:] = []
                continue
            if d.name == "preflight" or d.name.startswith(("fullscale-wave-", "routes-wave-")) \
                    or (d.parent.name == "scalefit" and d.name.startswith("wave")):
                subdirs[:] = []
                yield d
                continue
            protected_checkpoint = d in KEEP_CHECKPOINTS
            for name in files:
                f = d / name
                if name in WEIGHTS and not protected_checkpoint:
                    yield f
                elif d.parent == RB and d.name.startswith("resource") and name.endswith(STORE_SUFFIXES):
                    yield f


def size(path):
    if path.is_file():
        return path.stat().st_size
    return sum(f.stat().st_size for f in path.rglob("*") if f.is_file())


def main():
    rows = [(size(p), p) for p in candidates()]
    total = sum(s for s, _ in rows)
    for s, p in sorted(rows, reverse=True)[:25]:
        print(f"{s / 1e9:7.2f} GB  {p}")
    print(f"{len(rows)} paths, {total / 1e9:.2f} GB")
    if "--delete" in sys.argv:
        for _, p in rows:
            shutil.rmtree(p) if p.is_dir() else p.unlink()
        print("deleted")


if __name__ == "__main__":
    main()
