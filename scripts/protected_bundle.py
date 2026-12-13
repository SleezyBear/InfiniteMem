"""Move the DPAPI-sealed Set B records off this Windows account without exposing them.

``export``: decrypt every ``*.dpapi`` payload under the sealed tree with this account's
DPAPI key, check it parses as JSON, and write one bundle file (relative path -> payload
text) to a staging path. Nothing is printed except counts and hashes; no payload text is
read by anything else. ``scripts/protected_bundle.ps1`` then encrypts the bundle with a
portable AES-256-CBC + HMAC-SHA256 key and removes the plaintext.

``verify``: compare a bundle against the sealed tree (count and per-file SHA-256) without
printing contents.

The Set B records are evaluator-only: no training, routing or selection code reads them.
usage: protected_bundle.py export SEALED_ROOT OUT.json
       protected_bundle.py verify SEALED_ROOT BUNDLE.json
"""
import ctypes
import hashlib
import json
import sys
from ctypes import wintypes
from pathlib import Path


class Blob(ctypes.Structure):
    _fields_ = [("size", wintypes.DWORD), ("data", ctypes.c_void_p)]


def unprotect(data):
    raw = ctypes.create_string_buffer(data, len(data))
    source = Blob(len(data), ctypes.cast(raw, ctypes.c_void_p))
    destination = Blob()
    call = ctypes.WinDLL("crypt32", use_last_error=True).CryptUnprotectData
    call.argtypes = (ctypes.POINTER(Blob), ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p,
                     ctypes.c_void_p, wintypes.DWORD, ctypes.POINTER(Blob))
    call.restype = wintypes.BOOL
    if not call(ctypes.byref(source), None, None, None, None, 1, ctypes.byref(destination)):
        raise ctypes.WinError(ctypes.get_last_error())
    free = ctypes.WinDLL("kernel32", use_last_error=True).LocalFree
    free.argtypes = (ctypes.c_void_p,)
    free.restype = ctypes.c_void_p
    try:
        return ctypes.string_at(destination.data, destination.size)
    finally:
        free(destination.data)


def payloads(root):
    for path in sorted(Path(root).rglob("*.dpapi")):
        text = unprotect(path.read_bytes()).decode("utf-8")
        json.loads(text)  # must parse; content is never printed
        yield path.relative_to(root).as_posix(), text, hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    command, root, target = sys.argv[1:4]
    if command == "export":
        bundle = {"format": "infinitemem-setb-sealed-v1", "files": {}, "dpapi_sha256": {}}
        for name, text, cipher in payloads(root):
            bundle["files"][name] = text
            bundle["dpapi_sha256"][name] = cipher
        data = json.dumps(bundle, ensure_ascii=False, sort_keys=True).encode("utf-8")
        Path(target).write_bytes(data)
        print(json.dumps({"files": len(bundle["files"]), "bytes": len(data),
                          "sha256": hashlib.sha256(data).hexdigest()}))
    elif command == "verify":
        bundle = json.loads(Path(target).read_text(encoding="utf-8"))
        mismatched = 0
        count = 0
        for name, text, cipher in payloads(root):
            count += 1
            mismatched += bundle["files"].get(name) != text or bundle["dpapi_sha256"].get(name) != cipher
        print(json.dumps({"sealed": count, "bundle": len(bundle["files"]),
                          "mismatched": mismatched}))
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main()
