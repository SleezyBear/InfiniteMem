"""Acquire and verify the tracked public artifacts without changing source files."""
import hashlib
import json
import subprocess
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def main():
    failures = []
    model = json.loads((ROOT / "src/llm_memory_lab/minilm.json").read_text())
    for name, expected in model["artifacts"].items():
        target = ROOT / ".model-cache/minilm" / name
        if not target.exists():
            target.parent.mkdir(parents=True, exist_ok=True)
            partial = target.with_suffix(target.suffix + ".partial")
            url = f"https://huggingface.co/{model['repository']}/resolve/{model['revision']}/{name}"
            result = subprocess.run(
                ["curl.exe", "-q", "--fail", "--location", "--silent", "--show-error",
                 "--connect-timeout", "20", "--max-time", "300", "--retry", "3",
                 url, "--output", str(partial)], check=False
            )
            if result.returncode or digest(partial) != expected:
                failures.append(name)
                continue
            partial.rename(target)
        if digest(target) == expected:
            print(f"{datetime.now().isoformat()} Verified {name} SHA-256 {expected}", flush=True)
        else:
            failures.append(name)

    manifest = json.loads((ROOT / "docs/datasets.manifest.json").read_text(encoding="utf-8"))
    priority = ["lufy", "rumba", "nolima", "convomem"]
    dataset_ids = priority + [row["id"] for row in manifest["datasets"] if row["id"] not in priority]
    for identifier in dataset_ids:
        print(f"{datetime.now().isoformat()} Acquiring {identifier}", flush=True)
        for _ in range(2):
            status = run("scripts/download_datasets.py", "--only", identifier)
            if status == 0:
                break
        if status:
            failures.append(identifier)
    if run("scripts/download_datasets.py", "--verify-only"):
        failures.append("full dataset verification")
    if run("scripts/validate_nolima.py"):
        failures.append("NoLiMa structural verification")
    print(f"{datetime.now().isoformat()} Failed stages: {failures}", flush=True)
    return int(bool(failures))


def digest(path):
    with path.open("rb") as source:
        return hashlib.file_digest(source, "sha256").hexdigest()


def run(*arguments):
    return subprocess.run([sys.executable, "-u", *arguments], cwd=ROOT, check=False).returncode


if __name__ == "__main__":
    sys.exit(main())
