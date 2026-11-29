"""Reproduce the verified dataset files listed in docs/datasets.manifest.json."""

import argparse
import hashlib
import json
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.parse import urlsplit

REPO = Path(__file__).resolve().parents[1]
SEGMENT = 16 * 1024 * 1024
HEADROOM = 10_000_000_000


def verify(path: Path, asset: dict) -> bool:
    if not path.is_file() or path.stat().st_size != asset["bytes"]:
        return False
    with path.open("rb") as file:
        return hashlib.file_digest(file, "sha256").hexdigest() == asset["sha256"]


def curl(url: str, path: Path, size: int, bounds: tuple[int, int] | None = None) -> None:
    args = [
        "curl.exe",
        "-q",
        "--fail",
        "--location",
        "--silent",
        "--show-error",
        "--retry",
        "2",
        "--retry-max-time",
        "900",
        "--connect-timeout",
        "20",
        "--max-time",
        "300",
        "--max-filesize",
        str(size),
        "--output",
        str(path),
    ]
    if bounds:
        start, end = bounds
        args.extend(["--range", f"{start}-{end}", "--write-out", "%{http_code}"])
        separator = "&" if "?" in url else "?"
        url += f"{separator}infinitemem_range={start}-{end}"
    result = subprocess.run([*args, url], check=True, capture_output=True, text=True)
    if (bounds and result.stdout != "206") or path.stat().st_size != size:
        raise ValueError("Server returned an unexpected byte range or size.")


def download(asset: dict, root: Path, *, verify_only: bool) -> None:
    target = (REPO / asset["path"]).resolve()
    if not target.is_relative_to(root):
        raise ValueError(f"Manifest destination escapes datasets/: {asset['path']}")
    remote = urlsplit(asset["url"])
    if remote.scheme != "https" or remote.netloc not in {
        "raw.githubusercontent.com",
        "huggingface.co",
    }:
        raise ValueError("Manifest URL must use a supported official host over HTTPS.")
    if verify(target, asset):
        return
    if verify_only or target.exists():
        raise ValueError(f"File missing or differs from the manifest: {asset['path']}")
    target.parent.mkdir(parents=True, exist_ok=True)
    size = asset["bytes"]
    with TemporaryDirectory(prefix=".download-", dir=target.parent) as directory:
        scratch = Path(directory)
        combined = scratch / "complete.partial"
        if size <= SEGMENT:
            curl(asset["url"], combined, size)
        else:

            def segment(start: int) -> Path:
                end = min(start + SEGMENT, size) - 1
                part = scratch / f"{start}.partial"
                curl(asset["url"], part, end - start + 1, (start, end))
                return part

            with combined.open("wb") as output, ThreadPoolExecutor(max_workers=4) as pool:
                for part in pool.map(segment, range(0, size, SEGMENT)):
                    with part.open("rb") as source:
                        shutil.copyfileobj(source, output)
                    part.unlink()
        if not verify(combined, asset):
            raise ValueError(f"Downloaded file failed SHA-256 validation: {asset['path']}")
        combined.rename(target)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--only", action="append", help="dataset ID, repeat to select several")
    parser.add_argument("--verify-only", action="store_true", help="check local files offline")
    args = parser.parse_args()
    manifest = json.loads((REPO / "docs/datasets.manifest.json").read_text(encoding="utf-8"))
    datasets = manifest["datasets"]
    if set(args.only or ()) - {row["id"] for row in datasets}:
        parser.error("Unknown dataset ID in --only.")
    files = [
        file
        for row in datasets
        if not args.only or row["id"] in args.only
        for file in row["files"]
        if file["status"] == "downloaded"
    ]
    if not files:
        parser.error("The selection has no verified files to reproduce.")
    root = (REPO / "datasets").resolve()
    if not root.is_relative_to(REPO):
        parser.error("The datasets directory must resolve within the repository.")
    if not args.verify_only:
        missing = sum(file["bytes"] for file in files if not (REPO / file["path"]).exists())
        if shutil.disk_usage(REPO).free < missing * 2 + HEADROOM:
            parser.error("Available storage cannot cover staging plus the 10 GB reserve.")
    failures = 0
    with ThreadPoolExecutor(max_workers=4) as pool:
        jobs = [pool.submit(download, file, root, verify_only=args.verify_only) for file in files]
        for file, job in zip(files, jobs, strict=True):
            try:
                job.result()
            except (OSError, ValueError, subprocess.SubprocessError) as exc:
                print(f"{file['path']}: {exc}", file=sys.stderr)
                failures += 1
    print(f"Verified {len(files) - failures}/{len(files)} files.")
    return int(bool(failures))


if __name__ == "__main__":
    sys.exit(main())
