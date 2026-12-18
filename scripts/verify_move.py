"""Check portable inputs from the repository root. No training or answering calls."""
import os
import sys
from pathlib import Path

root = Path.cwd()
nv = Path("outputs/requirement-binding/natural-v1")
sys.path[:0] = [str(root), str(root / "src"), str(nv.resolve()), str(root / "scripts")]
for k in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS"):
    os.environ[k] = "1"
from e8_recover import check, read, sha

seen = set()


def trace(event, args):
    if event != "open" or not isinstance(args[0], (str, os.PathLike)):
        return
    path = Path(os.path.abspath(args[0]))
    if not path.is_relative_to(root):
        return
    p = path.relative_to(root)
    if p.parts and p.parts[0] in {"outputs", "datasets", ".model-cache"}:
        if not p.is_relative_to("outputs/setup") and p.suffix not in (".py", ".pyc"):
            if "confirmation" in p.name.lower() or "reserved" in p.name.lower():
                raise RuntimeError("Closed population")
            seen.add(p.as_posix())


def evaluate():
    from research.context_development.requirement_binding_fullscale import (
        DESTINATION, MAP, SAMPLE, EncodedJointBinding, board_cases, configuration,
    )
    from research.context_development.audit_live_inputs import load_settings
    from research.context_development.requirement_binding_joint_evaluation import JOINT_BOARDS
    check()
    for ck in [nv/"joint-e6/e01-014362", *[p.parent for p in (nv/"joint-e7").glob("*/receipt.json")]]:
        receipt = read(ck/"receipt.json")
        for f, key in (("train.pt", "state"), ("model.onnx", "graph"), ("head.npz", "head")):
            if sha(ck/f) != receipt[key + "_sha256"]:
                raise ValueError(ck/f)
    for name, digest in read(nv/"joint-e8/plan.json")["accounting"]["pins"].items():
        if sha(Path(name)) != digest:
            raise ValueError(name)
    assert len(board_cases(SAMPLE)) == 364 and len(board_cases(["xconv-dev"])) == 227
    for b in ("new-natural", "natural", "continuation-dev", "convomem-dev", "retained"):
        read(JOINT_BOARDS[b][1])
    load_settings(read(DESTINATION.parent / "takeover-qaconv-freeze.json"))
    assert configuration("matched-tokens").limit == 8064
    pin = read(MAP / "manifest.json")
    assert sha(MAP / "vectors.npy") == pin["vectors_sha256"]
    assert sha(MAP / "text-hashes.bin") == pin["keys_sha256"]
    ck = nv / "joint-e8/e01-034862"
    EncodedJointBinding(ck/"model.onnx", ck/"head.npz", threads=1)
    print("OK: checkpoints, code, fitting pins, both databases, boards, live settings, map, meter and ONNX")


def training():
    sys.path.append(str(root/".venv/Lib/site-packages"))
    import torch
    torch.set_num_threads(1)
    torch.set_num_interop_threads(1)
    from research.context_development.requirement_binding_joint_training import TrainableJointBinding
    from research.context_development.requirement_scope_exclusion_training import materialize
    rows, pairs, _ = materialize(read(nv.parent/"rehearsal/plan.json"))
    TrainableJointBinding(9, 1, relation=True)
    print("OK: inherited roster and trainable backbone", len(rows), len(pairs))


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Use normal Python verification, without -O")
    sys.addaudithook(trace)
    if sys.argv[1:] == ["training"]:
        training()
    elif sys.argv[1:] == ["evaluation"]:
        evaluate()
    else:
        raise SystemExit("Specify training or evaluation")
    for p in sorted(seen):
        if Path(p).is_file():
            print("INPUT", p)
