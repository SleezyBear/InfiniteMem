"""Inspect published manifests and unprotected model headers for the transfer."""

import hashlib
import json
import math
import re
import zipfile
from collections import Counter
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "transfer"
DEV = ROOT / "outputs/context-selection-development"
PROTECTED = re.compile(r"held.?out|reserved|set.?b|ciphertext|sealed|private", re.I)
RECEIPTS = {
    "training.json",
    "training-receipt.json",
    "contrast-receipt.json",
    "student-receipt.json",
    "transition-receipt.json",
    "student-transition-receipt.json",
    "contextual-receipt.json",
    "native-contextual-receipt.json",
    "compact-receipt.json",
    "focused-receipt.json",
    "token-grounding-receipt.json",
    "complete-context-receipt.json",
    "complete-context-topical-receipt.json",
    "complete-context-live-receipt.json",
    "stock-complete-archive-receipt.json",
    "stock-complete-topical-receipt.json",
    "stock-complete-live-receipt.json",
    "final-freeze.json",
}


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def save(path, value):
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def sha(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def path_id(path):
    return path.relative_to(ROOT).as_posix()


def datasets():
    manifest = ROOT / "docs/datasets.manifest.json"
    snapshots = []
    summary = Counter()
    for dataset in read(manifest)["datasets"]:
        files = []
        for item in dataset["files"]:
            rel = item["path"]
            p = ROOT / rel
            try:
                found = p.stat().st_size
            except FileNotFoundError:
                found = None
                state = "missing"
            except OSError as exc:
                found = None
                state = f"inaccessible: {exc}"
            else:
                state = "present" if found == item["bytes"] else "size-mismatch"
            summary[state] += 1
            files.append(
                {
                    "path": rel,
                    "manifest_status": item.get("status"),
                    "observed": state,
                    "expected_bytes": item["bytes"],
                    "observed_bytes": found,
                    "expected_sha256": item.get("sha256"),
                    "source_revision": item.get("source_revision"),
                }
            )
        snapshots.append(
            {k: dataset[k] for k in ("id", "directory", "license", "status")}
            | {
                "files": files,
                "acquired_bytes_per_manifest": dataset.get("bytes_downloaded"),
                "alternate_archive": dataset.get("alternate_archive"),
            }
        )
    save(
        OUT / "dataset-presence.json",
        {
            "manifest": path_id(manifest),
            "manifest_sha256": sha(manifest),
            "counts": dict(summary),
            "datasets": snapshots,
            "dataset_payloads_opened": 0,
        },
    )


def describe(path):
    array_headers = {}
    with zipfile.ZipFile(path) as packet:
        for name in packet.namelist():
            if not name.endswith(".npy"):
                continue
            with packet.open(name) as stream:
                version = np.lib.format.read_magic(stream)
                if version == (1, 0):
                    header = np.lib.format.read_array_header_1_0(stream)
                elif version == (2, 0):
                    header = np.lib.format.read_array_header_2_0(stream)
                else:
                    raise ValueError(f"Unexpected NumPy header version {version}")
                shape, _, dtype = header
            array_headers[name[:-4]] = {
                "shape": list(shape),
                "dtype": str(dtype),
                "values": math.prod(shape),
            }
    parameters = (
        sum(array_headers[k]["values"] for k in ("first", "bias", "last", "final"))
        if {"first", "bias", "last", "final"} <= array_headers.keys()
        else None
    )
    scalars = {}
    if path.parent == DEV:
        with np.load(path, allow_pickle=False) as arrays:
            for k in ("epochs", "completed", "pin", "registered", "step", "inventory", "round"):
                if k in array_headers and array_headers[k]["shape"] == []:
                    scalars[k] = arrays[k].item()
    return {
        "path": path_id(path),
        "bytes": path.stat().st_size,
        "sha256": sha(path),
        "arrays": array_headers,
        "trainable_dense_head_parameters": parameters,
        "checkpoint_scalars": scalars,
    }


def models():
    data, receipts, unavailable = [], {}, {}
    for folder in sorted((ROOT / "outputs").glob("context-selection*")):
        if not folder.is_dir():
            continue
        for path in sorted(folder.glob("*.npz")):
            if PROTECTED.search(path.name):
                continue
            try:
                data.append(describe(path))
            except (ValueError, OSError, zipfile.BadZipFile) as exc:
                unavailable[path_id(path)] = str(exc)
        for name in sorted(RECEIPTS):
            path = folder / name
            if path.exists():
                contents = read(path)
                # Keep the archived source-ID registrations at the original
                # path while copying portable aggregate configuration.
                suppress = {"training_case_ids", "validation_case_ids"}
                receipts[path_id(path)] = {k: v for k, v in contents.items() if k not in suppress}
    save(
        OUT / "model-artifacts.json",
        {
            "weights_and_checkpoints": data,
            "training_receipts": receipts,
            "errors": unavailable,
            "count": len(data),
            "scope": "direct NPZ artifacts of the eight dedicated research output roots",
        },
    )


def interrupted():
    record = {}
    for name in (
        "joint-parts",
        "joint-native-parts",
        "compact-parts",
        "focused-parts",
        "focused-checked-parts",
        "token-grounding-parts",
    ):
        folder = DEV / name
        counts, errors, staged = Counter(), {}, []
        for path in sorted(folder.glob("*.npz")):
            if path.name.endswith(".next.npz"):
                staged.append(path_id(path))
                continue
            try:
                with zipfile.ZipFile(path) as archive:
                    bad = archive.testzip()
                    if bad is not None:
                        errors[path_id(path)] = f"CRC mismatch in {bad}"
                    else:
                        counts[path.name.split("-", 1)[0]] += 1
            except (OSError, zipfile.BadZipFile) as exc:
                errors[path_id(path)] = str(exc)
        record[name] = {"crc_passed": dict(counts), "errors": errors, "staged": staged}
    outputs = {}
    for name in (
        "focused-progress.npz",
        "focused-stride2-progress.npz",
        "focused-stride4-progress.npz",
        "focused-context-verifier.npz",
        "focused-receipt.json",
        "query-role.npz",
        "token-grounding-progress.npz",
        "token-grounding.npz",
        "token-grounding-receipt.json",
        "compact-tokens.sqlite3-journal",
        "token-grounding.sqlite3-journal",
    ):
        path = DEV / name
        outputs[path_id(path)] = (
            {"present": True, "bytes": path.stat().st_size} if path.exists() else {"present": False}
        )
    save(
        OUT / "interruption-state.json",
        {
            "feature_directories": record,
            "model_outputs": outputs,
            "checks": "read-only ZIP integrity and filename/status; journals not replayed.",
        },
    )


if __name__ == "__main__":
    datasets()
    models()
    interrupted()
