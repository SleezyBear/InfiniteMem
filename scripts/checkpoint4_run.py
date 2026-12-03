"""Run or resume the frozen Checkpoint 4 evaluation from the project virtual environment."""

import argparse
import base64
import os
import subprocess
import sys
from contextlib import contextmanager
from hashlib import file_digest
from importlib.metadata import distribution
from pathlib import Path

from checkpoint4_local.engine import ResourceLimit, cold, panel_stream
from checkpoint4_local.localio import Channel, digest, encode, loads

from llm_memory_lab.checkpoint4 import implementation
from llm_memory_lab.checkpoint4_eval import BUDGET, GATES, POLICIES

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "outputs/checkpoint4/independent"
SCRIPT = Path(__file__).resolve()
APPROVAL = "4b1f0034cf402a972a714a292989d28bb9b6c8ac7c547e2461d81c1834eb1c47"
FREEZE = "855c3851ce7249b73f56c1faeab432c607360adb4173baf6a41f1df4b40712db"
DATASET_MANIFEST = "59a7f04f24719e1eaf3a11e3ee11427ba5384c57a8f6a05e8fa0ad35d74abdeb"
CALIBRATION = "5ac0a5ec56e216e8a18c0985336820b3f499fe1296f84850dfc650098d42cc34"
PROFILE = "c09344ef964e4cc7f5665b7cfb0cf1f68c4c7c33d5f4d96724d9065ab4c1df1a"


def check(condition):
    if not condition:
        raise ValueError("Checkpoint 4 frozen scope or checkpoint verification failed")


def adapter_pins():
    return {
        p.relative_to(SCRIPT.parent).as_posix(): digest(p)
        for p in (SCRIPT, *sorted(SCRIPT.with_name("checkpoint4_local").glob("*.py")))
    }


def preflight():
    freeze_path = Path("docs/checkpoint4.freeze.json")
    rules_path = Path("docs/checkpoint4.approval-contract.json")
    check(digest(freeze_path) == FREEZE and digest(rules_path) == APPROVAL)
    check(digest("docs/datasets.manifest.json") == DATASET_MANIFEST)
    freeze, rules = [loads(path.read_bytes()) for path in (freeze_path, rules_path)]
    check(implementation() == freeze["implementation"])
    check(
        rules["policy_order"] == list(POLICIES)
        and rules["acceptance"] == GATES
        and rules["budget_characters"] == BUDGET
    )
    for name in freeze["implementation"]["dependency_pins"]["installed"]:
        package = distribution(name)
        for file in package.files:
            if file.hash is None or file.hash.mode != "sha256":
                continue
            with package.locate_file(file).open("rb") as handle:
                actual = file_digest(handle, "sha256").digest()
            check(base64.urlsafe_b64encode(actual).decode().rstrip("=") == file.hash.value)
    calibration()
    return freeze, rules


def calibration():
    path = Path("outputs/iteration9/selection.json")
    check(digest(path) == CALIBRATION)
    return loads(path.read_bytes())["calibration"]["individual"]


@contextmanager
def panel(root):
    """A local child keeps the engine RAM measurement separate from evaluation state."""
    with subprocess.Popen(
        [sys.executable, "-sB", str(SCRIPT), "_panel", str(root)],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
    ) as child:
        try:
            yield Channel(child.stdout, child.stdin)
            child.stdin.close()
            check(child.wait() == 0)
        finally:
            if child.poll() is None:
                child.kill()


def cold_process(payload, root):
    result = subprocess.run(
        [sys.executable, "-sB", str(SCRIPT), "_cold", str(root)],
        input=encode(payload),
        stdout=subprocess.PIPE,
        check=False,
    )
    if result.returncode == 3:
        raise ResourceLimit
    if result.returncode != 0:
        raise ValueError(f"Cold profiling subprocess exited with code {result.returncode}")
    return loads(result.stdout)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("run", "resume", "_panel", "_cold"))
    parser.add_argument("scratch", nargs="?", type=Path, help=argparse.SUPPRESS)
    args = parser.parse_args(argv)
    os.chdir(ROOT)
    try:
        if args.mode in ("_panel", "_cold"):
            check(args.scratch is not None)
            if args.mode == "_panel":
                channel = Channel(sys.stdin.buffer, sys.stdout.buffer)
                try:
                    panel_stream(channel, calibration(), args.scratch)
                except ResourceLimit:
                    channel.send({"error": "resource-ceiling"})
                    raise
            else:
                result = cold(loads(sys.stdin.buffer.read()), calibration(), args.scratch)
                sys.stdout.buffer.write(encode(result))
        else:
            check(args.scratch is None)
            from checkpoint4_local.evaluate import evaluate

            evaluate(OUT, args.mode)
        return 0
    except ResourceLimit:
        print("Checkpoint 4 stopped at the frozen engine RAM ceiling.", file=sys.stderr)
        return 3
    except (KeyboardInterrupt, EOFError):
        print("Checkpoint 4 interrupted. Use resume to continue committed work.", file=sys.stderr)
        return 2
    except (OSError, ValueError) as error:
        print(f"Checkpoint 4 stopped. {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
