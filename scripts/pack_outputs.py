"""Pack outputs/ (without the path-bound Python environments) into ~1 GB .tar.gz parts.

Join on the new machine (repo root):  copy /b part.000+part.001+... infinitemem-outputs.tar.gz
then extract:                         tar -xzf infinitemem-outputs.tar.gz
usage: pack_outputs.py DEST_DIR
"""
import os
import sys
import tarfile
import time
from pathlib import Path

PART = 1_000_000_000
SKIP = ("outputs/setup/python312", "outputs/setup/torch-cpu")


class Parts:
    def __init__(self, directory):
        self.directory, self.index, self.size = Path(directory), 0, 0
        self.handle = self._open()

    def _open(self):
        return open(self.directory / f"infinitemem-outputs.tar.gz.part.{self.index:03}", "wb")

    def write(self, data):
        view = memoryview(data)
        while view:
            room = PART - self.size
            chunk = view[:room]
            self.handle.write(chunk)
            self.size += len(chunk)
            view = view[len(chunk):]
            if self.size >= PART:
                self.handle.close()
                self.index, self.size = self.index + 1, 0
                self.handle = self._open()
        return len(data)

    def flush(self):
        self.handle.flush()

    def close(self):
        self.handle.close()


def main():
    dest = Path(sys.argv[1])
    dest.mkdir(parents=True, exist_ok=True)
    files = []
    for directory, subdirs, names in os.walk("outputs"):
        d = Path(directory).as_posix()
        if d.startswith(SKIP):
            subdirs[:] = []
            continue
        files += [Path(directory) / n for n in names]
    total = sum(f.stat().st_size for f in files)
    print(f"{len(files)} files, {total / 1e9:.2f} GB", flush=True)
    sink = Parts(dest)
    done, last = 0, time.time()
    with tarfile.open(fileobj=sink, mode="w:gz", compresslevel=1) as archive:
        for f in files:
            archive.add(f.as_posix(), recursive=False)
            done += f.stat().st_size
            if time.time() - last > 30:
                print(f"{done / total:6.1%}  {f.as_posix()}", flush=True)
                last = time.time()
    sink.close()
    print("done", flush=True)


if __name__ == "__main__":
    main()
