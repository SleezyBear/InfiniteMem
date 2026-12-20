"""Restore a December 18 or 20 transfer without launching any research jobs."""
import argparse
import hashlib
import os
import shutil
import tarfile
from pathlib import Path, PurePosixPath
from tempfile import NamedTemporaryFile


def digest(stream):
    return hashlib.file_digest(stream, "sha256").hexdigest()


def native(path):
    """Use extended absolute paths even on Windows without a long-path policy."""
    if os.name != "nt" or str(path).startswith("\\\\?\\"):
        return path
    value = str(path.absolute())
    if value.startswith("\\\\"):
        return Path("\\\\?\\UNC\\" + value[2:])
    return Path("\\\\?\\" + value)


def restore(folder, key, root, snapshot=None, verify_only=False):
    if snapshot is None:
        snapshot = ("20261220" if folder.name.endswith("20261220")
                    or (folder / "InfiniteMem-12.tar.xz").exists() else "20261218")
    if snapshot not in ("20261218", "20261220"):
        raise ValueError("Unknown transfer snapshot")
    checks = Path(__file__).resolve().parents[1] / "transfer" / f"move-{snapshot}.sha256"
    allowed = {"outputs", ".model-cache", "datasets"}
    if snapshot == "20261220":
        allowed.add(".experiment-tmp")
    files = []
    for line in checks.read_text(encoding="ascii").splitlines():
        expected, relative = line.split("  ")
        private = relative.startswith("Private/")
        if private and not key:
            continue
        path = key if private else folder / Path(relative).name
        if not path.is_file() or not 0 < path.stat().st_size < 1_000_000_000:
            raise ValueError(f"Missing or invalid transfer file: {path}")
        with path.open("rb") as stream:
            if digest(stream) != expected:
                raise ValueError(f"SHA256 failed, download this file again: {path}")
        files.append((path, private))
    if not files:
        raise ValueError("Empty transfer list")
    print(f"Verified {len(files)} archive checksums", flush=True)
    seen = set()
    root = native(root.resolve(strict=True))
    for path, private in files:
        mode = "r|xz" if path.suffix == ".xz" else "r|gz"
        with tarfile.open(path, mode, bufsize=1024 * 1024) as tar:
            for entry in tar:
                name = PurePosixPath(entry.name)
                if (not entry.isfile() or not name.parts or name.is_absolute()
                        or ".." in name.parts or "\\" in entry.name or ":" in entry.name
                        or (private and entry.name != ".env.protected")
                        or (not private and name.parts[0] not in allowed)):
                    raise ValueError(f"Unexpected archive entry: {entry.name}")
                target = root.joinpath(*name.parts)
                if target.resolve() != target or target in seen:
                    raise ValueError(f"Duplicate or redirected path: {target}")
                seen.add(target)
                if not verify_only:
                    target.parent.mkdir(parents=True, exist_ok=True)
                with tar.extractfile(entry) as src:
                    if target.exists():
                        with target.open("rb") as current:
                            if digest(current) != digest(src):
                                raise FileExistsError(f"Different file already exists: {target}")
                        continue
                    if verify_only:
                        raise FileNotFoundError(target)
                    with NamedTemporaryFile(dir=target.parent, delete=False) as tmp:
                        temp = Path(tmp.name)
                        try:
                            shutil.copyfileobj(src, tmp, 1024 * 1024)
                            if tmp.tell() != entry.size:
                                raise ValueError(f"Short file: {target}")
                        except BaseException:
                            tmp.close()
                            temp.unlink(missing_ok=True)
                            raise
                    try:
                        if target.exists():
                            raise FileExistsError(target)
                        os.rename(temp, target)
                    finally:
                        temp.unlink(missing_ok=True)
        print(f"{'Verified' if verify_only else 'Restored'} {path.name}", flush=True)
    print(f"Ready: {len(seen)} files")
    if not key:
        print("Key archive omitted. Keep the private key offline and never commit it.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path, help="Downloaded OneDrive folder")
    parser.add_argument("--key", type=Path, help="Private InfiniteMem-key.tar.gz, transferred separately")
    parser.add_argument("--snapshot", choices=("20261218", "20261220"),
                        help="Choose the Git-pinned manifest explicitly")
    parser.add_argument("--verify-only", action="store_true",
                        help="Compare every archived file to this checkout without writing")
    args = parser.parse_args()
    if not Path("HANDOVER.md").is_file() or not Path("research/context_development").is_dir():
        parser.error("Run from the root of the new InfiniteMem checkout")
    restore(args.folder, args.key, Path.cwd(), args.snapshot, args.verify_only)
