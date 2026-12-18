"""Restore the December 18 transfer into a clean checkout using Python 3.12."""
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


def restore(folder, key, root):
    checks = Path(__file__).resolve().parents[1] / "transfer/move-20261218.sha256"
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
        with tarfile.open(path, "r|gz", bufsize=1024 * 1024) as tar:
            for entry in tar:
                name = PurePosixPath(entry.name)
                if (not entry.isfile() or not name.parts or name.is_absolute()
                        or ".." in name.parts or "\\" in entry.name or ":" in entry.name
                        or (private and entry.name != ".env.protected")
                        or (not private and name.parts[0] not in {"outputs", ".model-cache", "datasets"})):
                    raise ValueError(f"Unexpected archive entry: {entry.name}")
                target = root.joinpath(*name.parts)
                if target.resolve() != target or target in seen:
                    raise ValueError(f"Duplicate or redirected path: {target}")
                seen.add(target)
                target.parent.mkdir(parents=True, exist_ok=True)
                with tar.extractfile(entry) as src:
                    if target.exists():
                        with target.open("rb") as current:
                            if digest(current) != digest(src):
                                raise FileExistsError(f"Different file already exists: {target}")
                        continue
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
        print(f"Restored {path.name}", flush=True)
    print(f"Ready: {len(seen)} files")
    if not key:
        print("Key archive omitted. Keep the private key offline and never commit it.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path, help="Downloaded OneDrive folder")
    parser.add_argument("--key", type=Path, help="Private InfiniteMem-key.tar.gz, transferred separately")
    args = parser.parse_args()
    if not Path("HANDOVER.md").is_file() or not Path("research/context_development").is_dir():
        parser.error("Run from the root of the new InfiniteMem checkout")
    restore(args.folder, args.key, Path.cwd())
