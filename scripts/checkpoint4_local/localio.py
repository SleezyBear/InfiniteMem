"""Local Windows transport and encrypted, atomic, account-bound run records."""

import ctypes
import json
import os
import subprocess
from contextlib import contextmanager
from ctypes import wintypes
from hashlib import file_digest, sha256
from pathlib import Path
from threading import Lock
from uuid import uuid4

MAGIC = b"InfiniteMem/Checkpoint4/local/v1\0"
LIMIT = 128 * 1024 * 1024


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
    def __init__(self, conn):
        self.conn = conn
        self.lock = Lock()

    def receive(self):
        return loads(self.conn.recv_bytes(LIMIT))

    def send(self, value):
        data = encode(value)
        if len(data) > LIMIT:
            raise ValueError("Message exceeds transport limit")
        with self.lock:
            self.conn.send_bytes(data)


class Blob(ctypes.Structure):
    _fields_ = [("size", wintypes.DWORD), ("data", ctypes.c_void_p)]


def dpapi(raw, context, *, decrypt=False):
    if os.name != "nt":
        raise OSError("Windows DPAPI is required")

    def blob(data):
        buffer = ctypes.create_string_buffer(data)
        return buffer, Blob(len(data), ctypes.cast(buffer, ctypes.c_void_p))

    source_buffer, source = blob(raw)
    entropy_buffer, entropy = blob(MAGIC + context)
    crypt = ctypes.WinDLL("crypt32", use_last_error=True)
    operation = crypt.CryptUnprotectData if decrypt else crypt.CryptProtectData
    operation.argtypes = (
        ctypes.POINTER(Blob),
        ctypes.c_void_p,
        ctypes.POINTER(Blob),
        ctypes.c_void_p,
        ctypes.c_void_p,
        wintypes.DWORD,
        ctypes.POINTER(Blob),
    )
    operation.restype = wintypes.BOOL
    release = ctypes.WinDLL("kernel32", use_last_error=True).LocalFree
    release.argtypes = (ctypes.c_void_p,)
    release.restype = ctypes.c_void_p
    dest = Blob()
    ok = operation(
        ctypes.byref(source), None, ctypes.byref(entropy), None, None, 1, ctypes.byref(dest)
    )
    # Keep the backing buffers alive across the native operation.
    del source_buffer, entropy_buffer
    if not ok:
        raise ctypes.WinError(ctypes.get_last_error())
    try:
        return ctypes.string_at(dest.data, dest.size)
    finally:
        release(dest.data)


def write_once(path, raw):
    """Commit one flushed file by same-directory rename, without overwriting on Windows."""
    temporary = path.parent / f".pending-{uuid4().hex}"
    try:
        with temporary.open("xb") as file:
            file.write(raw)
            file.flush()
            os.fsync(file.fileno())
        os.rename(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)


@contextmanager
def locked(root):
    import msvcrt

    with (root / "run.lock").open("a+b") as file:
        file.seek(0)
        msvcrt.locking(file.fileno(), msvcrt.LK_NBLCK, 1)
        try:
            yield
        finally:
            file.seek(0)
            msvcrt.locking(file.fileno(), msvcrt.LK_UNLCK, 1)


class Vault:
    def __init__(self, root, run):
        self.root = root
        self.run = run

    def context(self, kind, key):
        return encode([self.run, kind, key])

    def path(self, kind, key):
        return self.root / f"{kind}-{hash_value(key)}.c4"

    def save(self, kind, key, value):
        path = self.path(kind, key)
        sealed = dpapi(encode(value), self.context(kind, key))
        write_once(path, MAGIC + sealed)

    def load(self, kind, key):
        path = self.path(kind, key)
        if not path.exists():
            return None
        raw = path.read_bytes()
        if not raw.startswith(MAGIC):
            raise ValueError("Invalid local checkpoint envelope")
        return loads(dpapi(raw[len(MAGIC) :], self.context(kind, key), decrypt=True))


def offline():
    """Live use requires disabled/disconnected non-loopback IP interfaces."""
    import ipaddress

    import psutil

    stats = psutil.net_if_stats()
    for name, addresses in psutil.net_if_addrs().items():
        if name in stats and stats[name].isup:
            for address in addresses:
                try:
                    ip = ipaddress.ip_address(address.address.split("%", 1)[0])
                except ValueError:
                    continue
                if not ip.is_loopback and not ip.is_unspecified:
                    raise ValueError("Active non-loopback interface")


def identity():
    path = Path(os.environ["SystemRoot"]) / "System32" / "whoami.exe"
    output = subprocess.check_output([path, "/user", "/fo", "csv", "/nh"], text=True)
    import csv

    account, sid = next(csv.reader(output.splitlines()))
    return account.casefold(), sid


def deny_read(path):
    # An absent canary is a setup failure.
    try:
        with open(path, "rb"):
            pass
    except PermissionError:
        return
    raise ValueError("Isolation canary readable")


def accept_pipe(name, sids, secret):
    """Create a duplex local-only pipe whose DACL names only the two approved accounts."""
    import _winapi
    import re
    from multiprocessing.connection import PipeConnection, answer_challenge, deliver_challenge

    if len(set(sids)) != 2 or any(not re.fullmatch(r"S-1-(?:\d+-)*\d+", sid) for sid in sids):
        raise ValueError("Invalid pipe identities")

    class Attributes(ctypes.Structure):
        _fields_ = [
            ("length", wintypes.DWORD),
            ("descriptor", ctypes.c_void_p),
            ("inherit", wintypes.BOOL),
        ]

    win = ctypes.WinDLL("kernel32", use_last_error=True)
    convert = ctypes.WinDLL("advapi32", use_last_error=True)
    convert = convert.ConvertStringSecurityDescriptorToSecurityDescriptorW
    convert.argtypes = [
        wintypes.LPCWSTR,
        wintypes.DWORD,
        ctypes.POINTER(ctypes.c_void_p),
        ctypes.c_void_p,
    ]
    convert.restype = wintypes.BOOL
    descriptor = ctypes.c_void_p()
    dacl = "D:P" + "".join(f"(A;;GRGW;;;{sid})" for sid in sids)
    if not convert(dacl, 1, ctypes.byref(descriptor), None):
        raise ctypes.WinError(ctypes.get_last_error())

    create = win.CreateNamedPipeW
    create.argtypes = [
        wintypes.LPCWSTR,
        wintypes.DWORD,
        wintypes.DWORD,
        wintypes.DWORD,
        wintypes.DWORD,
        wintypes.DWORD,
        wintypes.DWORD,
        ctypes.POINTER(Attributes),
    ]
    create.restype = wintypes.HANDLE
    release = win.LocalFree
    release.argtypes = [ctypes.c_void_p]
    release.restype = ctypes.c_void_p
    attributes = Attributes(ctypes.sizeof(Attributes), descriptor, False)
    try:
        flags = _winapi.PIPE_ACCESS_DUPLEX | _winapi.FILE_FLAG_OVERLAPPED
        flags |= _winapi.FILE_FLAG_FIRST_PIPE_INSTANCE
        mode = _winapi.PIPE_TYPE_MESSAGE | _winapi.PIPE_READMODE_MESSAGE | 8  # Reject remote.
        handle = create(name, flags, mode, 1, 65536, 65536, 1000, ctypes.byref(attributes))
    finally:
        release(descriptor)
    if handle == ctypes.c_void_p(-1).value:
        raise ctypes.WinError(ctypes.get_last_error())
    conn = PipeConnection(handle)
    try:
        waiting = _winapi.ConnectNamedPipe(handle, overlapped=True)
        try:
            _winapi.WaitForMultipleObjects([waiting.event], False, _winapi.INFINITE)
        except BaseException:
            waiting.cancel()
            raise
        finally:
            _, error = waiting.GetOverlappedResult(True)
        if error:
            raise ctypes.WinError(error)
        deliver_challenge(conn, secret)
        answer_challenge(conn, secret)
    except BaseException:
        conn.close()
        raise
    return conn
