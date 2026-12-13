"""Keep only what further experiments need; list (or, with --delete, remove) the rest.

Kept:
* every file read by the traced entry points (live full-scale route, training roster and
  model load, frozen replay, margin sweep, cross-conversation selection) - TRACED list;
* the e7 run (resume point and the replay-parity snapshot) and e6@14362 (its plan's start);
* the requirement-binding working set: boards, fitting files, receipts, route captures,
  base stores, scale-fit plan and routes, cross-conversation sources, ledger and scripts;
* supervision sources: SGD and CCPE sources, ConvoMem core benchmark, the 25k registration;
* protected populations and their custody records (never opened by any model);
* every file under 5 MB elsewhere in outputs/ (receipts, pins, small records);
* the Python runtime in outputs/setup and the two model caches the pipeline loads.
Everything else under outputs/, datasets/ and .model-cache/ is removed.
usage: lean_plan.py TRACED.txt [--delete]
"""
import os
import re
import sys
from pathlib import Path

SMALL = 5 * 1024 * 1024
NV = "outputs/requirement-binding/natural-v1/"
KEEP_PREFIXES = (
    NV + "joint-e7/", NV + "joint-e6/e01-014362/", NV + "joint-e6/plan.json",
    NV + "fullscale/base", NV + "fullscale/routes-", NV + "scalefit/", NV + "xconv/",
    "outputs/context-selection-development/sgd-source/",
    "outputs/context-selection-development/ccpe-source/",
    "outputs/context-selection-development/scale/",
    "outputs/context-selection/data/",
    "outputs/context-selection-repair/qwen-count-only-mapped/",
    "outputs/iteration8/", "outputs/checkpoint4", "outputs/iteration59/",
    "outputs/deep-encoder/d4/e01/",
    "outputs/setup/python312/", "outputs/setup/torch-cpu/",
    "datasets/convomem/core_benchmark/",
    ".model-cache/minilm/", ".model-cache/mxbai-edge-colbert-17m/",
)
# Not needed although under the kept natural-v1 top level: replaced or obsolete material.
DROP_PREFIXES = (NV + "xconv-fit.json", NV + "scalefit/wave")
PROTECTED = re.compile(r"held-?out|heldout|confirmation|validation|reserved|protected|sealed",
                       re.IGNORECASE)
ROOTS = ("outputs", "datasets", ".model-cache")


def keep(rel, traced, size):
    if rel in traced:
        return True
    if rel.startswith(DROP_PREFIXES):
        return False
    if rel.startswith(KEEP_PREFIXES) or PROTECTED.search(rel):
        return True
    if rel.startswith(NV) and "/" not in rel[len(NV):]:
        return True  # natural-v1 top level: boards, fits, receipts, ledger, scripts, logs
    if rel.startswith("outputs/") and size < SMALL:
        return True
    return False


def main():
    traced = {line.strip().replace("\\", "/") for line in
              Path(sys.argv[1]).read_text().splitlines() if line.strip()}
    doomed, freed, kept_bytes = [], 0, 0
    for root in ROOTS:
        for directory, _, files in os.walk(root):
            for name in files:
                path = Path(directory) / name
                rel = path.as_posix()
                size = path.stat().st_size
                if keep(rel, traced, size):
                    kept_bytes += size
                else:
                    doomed.append(path)
                    freed += size
    print(f"keep {kept_bytes / 1e9:.2f} GB; remove {len(doomed)} files, {freed / 1e9:.2f} GB")
    tops = {}
    for p in doomed:
        top = "/".join(p.as_posix().split("/")[:3])
        tops[top] = tops.get(top, 0) + p.stat().st_size
    for top, b in sorted(tops.items(), key=lambda kv: -kv[1])[:30]:
        print(f"  {b / 1e9:6.2f} GB  {top}")
    missing = [t for t in traced if not Path(t).exists()]
    print("traced missing before removal:", len(missing))
    if "--delete" in sys.argv:
        for p in doomed:
            p.unlink()
        for root in ROOTS:
            for directory, _, _ in sorted(os.walk(root), key=lambda w: -len(w[0])):
                if not os.listdir(directory):
                    os.rmdir(directory)
        print("removed")


if __name__ == "__main__":
    main()
