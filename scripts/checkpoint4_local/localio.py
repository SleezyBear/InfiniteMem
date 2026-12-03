"""Local JSON checkpoints and subprocess input/output for Checkpoint 4."""

import json
import os
from contextlib import contextmanager
from hashlib import file_digest, sha256
from pathlib import Path
from uuid import uuid4


def unique(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("Duplicate JSON key")
        result[key] = value
    return result


def reject(_):
    raise ValueError("Invalid JSON number")


def loads(raw):
    return json.loads(raw, object_pairs_hook=unique, parse_constant=reject)


def encode(value):
    return json.dumps(
        value, sort_keys=True, separators=(",", ":"), allow_nan=False, ensure_ascii=True
    ).encode("utf-8")


def hash_value(value):
    return sha256(encode(value)).hexdigest()


def digest(path):
    with Path(path).open("rb") as file:
        return file_digest(file, "sha256").hexdigest()


class Channel:
    def __init__(self, reader, writer):
        self.reader = reader
        self.writer = writer

    def receive(self):
        raw = self.reader.readline()
        if not raw:
            raise EOFError("Retrieval subprocess closed its output")
        return loads(raw)

    def send(self, value):
        self.writer.write(encode(value) + b"\n")
        self.writer.flush()


def write_once(path, raw):
    """Flush and publish one new record by same-directory rename under the run lock."""
    if path.exists():
        raise FileExistsError(path)
    temporary = path.parent / f".pending-{uuid4().hex}"
    try:
        with temporary.open("xb") as file:
            file.write(raw)
            file.flush()
            os.fsync(file.fileno())
        os.replace(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)


@contextmanager
def locked(root):
    import msvcrt

    with (root / "run.lock").open("a+b") as file:
        file.seek(0)
        try:
            msvcrt.locking(file.fileno(), msvcrt.LK_NBLCK, 1)
        except OSError:
            raise ValueError("Checkpoint 4 output is in use by another runner") from None
        try:
            yield
        finally:
            file.seek(0)
            msvcrt.locking(file.fileno(), msvcrt.LK_UNLCK, 1)


class Checkpoints:
    def __init__(self, root, run):
        self.root = root
        self.run = run

    def path(self, kind, key):
        return self.root / f"{kind}-{hash_value(key)}.json"

    def save(self, kind, key, value):
        location = [self.run, kind, key]
        record = {"location": location, "data": value, "sha256": hash_value([location, value])}
        write_once(self.path(kind, key), encode(record))

    def load(self, kind, key):
        path = self.path(kind, key)
        if not path.exists():
            return None
        record = loads(path.read_bytes())
        location = [self.run, kind, loads(encode(key))]
        if (
            record.keys() != {"location", "data", "sha256"}
            or record["location"] != location
            or record["sha256"] != hash_value([location, record["data"]])
        ):
            raise ValueError("Checkpoint is corrupt or belongs to a different run")
        return record["data"]
