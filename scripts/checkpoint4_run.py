"""Fixture-verified local Checkpoint 4 runner. Live execution requires manual authorization."""

import argparse
import os
import subprocess
import sys
from contextlib import contextmanager
from importlib.metadata import distribution
from multiprocessing.connection import Client
from pathlib import Path
from threading import Event, Thread
from time import monotonic, sleep

import psutil

# The approved bundle stages the frozen package under its own src directory.
# The fallback is for repository fixture tests only.
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from checkpoint4_local.engine import (  # noqa: E402
    HARD,
    ResourceLimit,
    cold,
    guard_peak,
    panel_stream,
    peak,
)
from checkpoint4_local.localio import (  # noqa: E402
    Channel,
    accept_pipe,
    deny_read,
    digest,
    encode,
    identity,
    loads,
    offline,
)

from llm_memory_lab.checkpoint4 import runtime_pins  # noqa: E402

APPROVAL = "4b1f0034cf402a972a714a292989d28bb9b6c8ac7c547e2461d81c1834eb1c47"
FREEZE = "855c3851ce7249b73f56c1faeab432c607360adb4173baf6a41f1df4b40712db"
DATASET_MANIFEST = "59a7f04f24719e1eaf3a11e3ee11427ba5384c57a8f6a05e8fa0ad35d74abdeb"
ADAPTER = Path(__file__).resolve()
ACCOUNT_FIELDS = {"custodian", "retrieval", "development"}
FIELDS = ACCOUNT_FIELDS | {
    "schema",
    "run_id",
    "control",
    "source",
    "runtime",
    "scratch",
    "vault",
    "profile_sha256",
    "adapter",
    "datasets_manifest_sha256",
    "custodian_sid",
    "retrieval_sid",
}


def check(condition):
    if not condition:
        raise ValueError("Execution contract differs")


def manifest_code():
    return {
        file.relative_to(ADAPTER.parent).as_posix(): digest(file)
        for file in (ADAPTER, *sorted(ADAPTER.with_name("checkpoint4_local").glob("*.py")))
    }


def plain_path(path):
    path = Path(path)
    check(path.is_absolute() and not str(path).startswith("\\\\"))
    for link in (path, *path.parents):
        check(not link.is_symlink() and not link.is_junction())
    return path.resolve(strict=True)


def inputs(args, role):
    manifest = plain_path(args.manifest)
    check(digest(manifest) == args.sha256)
    spec = loads(manifest.read_bytes())
    check(spec.keys() == FIELDS and spec["schema"] == "checkpoint4-local-v1")
    check(
        all(type(v) is str for k, v in spec.items() if k != "adapter")
        and len(spec["run_id"]) == 32
        and all(c in "0123456789abcdef" for c in spec["run_id"])
        and len({spec[k].casefold() for k in ACCOUNT_FIELDS}) == len(ACCOUNT_FIELDS)
        and identity() == (spec[role].casefold(), spec[role + "_sid"])
        and spec["adapter"] == manifest_code()
        and spec["datasets_manifest_sha256"] == DATASET_MANIFEST
        and plain_path(spec["control"]) == manifest.parent
        and not any(os.getenv(name) for name in ("PYTHONPATH", "PYTHONHOME", "PYTHONSTARTUP"))
        and sys.flags.no_user_site
        and sys.dont_write_bytecode
    )
    offline()
    runtime = plain_path(spec["runtime"])
    check(ADAPTER.parent == runtime / "scripts")
    check(
        not Path(spec["vault"]).is_relative_to(runtime)
        and not Path(spec["vault"]).is_relative_to(Path(spec["source"]))
        and not Path(spec["vault"]).is_relative_to(Path(spec["control"]))
        and not Path(spec["scratch"]).is_relative_to(Path(spec["vault"]))
    )
    os.chdir(runtime)
    check(digest("docs/checkpoint4.freeze.json") == FREEZE)
    check(digest("docs/checkpoint4.approval-contract.json") == APPROVAL)
    freeze = loads(Path("docs/checkpoint4.freeze.json").read_bytes())
    rules = loads(Path("docs/checkpoint4.approval-contract.json").read_bytes())
    pins = freeze["implementation"]
    check(pins["dependency_pins"] == runtime_pins())
    import llm_memory_lab

    package = runtime / "src" / "llm_memory_lab"
    check(Path(llm_memory_lab.__file__).resolve().parent == package)
    check({p.name for p in package.glob("*.py")} == pins["implementation_sha256"].keys())
    check(not any(package.rglob("__pycache__")))
    check(not any(ADAPTER.parent.rglob("__pycache__")))
    for name, expected in pins["implementation_sha256"].items():
        check(digest(package / name) == expected)
    for name, expected in pins["model_artifacts_sha256"].items():
        check(digest(runtime / ".model-cache" / "minilm" / name) == expected)
    # Check supplied runtime bytes against the frozen installed RECORDs.
    import base64
    import hashlib

    for name in pins["dependency_pins"]["installed"]:
        installed = distribution(name)
        for file in installed.files:
            if file.hash is None or file.hash.mode != "sha256":
                continue
            with installed.locate_file(file).open("rb") as binary:
                actual = hashlib.file_digest(binary, "sha256").digest()
            check(base64.urlsafe_b64encode(actual).decode().rstrip("=") == file.hash.value)
    calibration_path = Path("outputs/iteration9/selection.json")
    check(digest(calibration_path) == rules["calibration_selection_sha256"])
    calibration = loads(calibration_path.read_bytes())["calibration"]["individual"]
    if role == "retrieval":
        deny_read(Path(spec["vault"]) / "private.canary")
        deny_read(Path(spec["source"]) / "datasets" / "checkpoint4.private.canary")
        plain_path(spec["scratch"])
    else:
        plain_path(spec["vault"])
        plain_path(spec["source"])
    return spec, freeze, rules, calibration


def connect(spec, phase, *, server):
    name = r"\\.\pipe\InfiniteMem-C4-" + spec["run_id"] + "-" + phase
    secret = (Path(spec["control"]) / "pipe.key").read_bytes()
    check(len(secret) == 32)
    if server:
        return accept_pipe(name, [spec["custodian_sid"], spec["retrieval_sid"]], secret)
    return Client(name, family="AF_PIPE", authkey=secret)


def profile_subprocess(payload, args):
    process = subprocess.Popen(
        [
            sys.executable,
            "-sB",
            str(ADAPTER),
            "_cold",
            str(args.manifest),
            args.sha256,
        ],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL,
    )
    engine_process = psutil.Process(process.pid)
    broker = psutil.Process()
    request = encode(payload)
    next_offline = monotonic() + 2
    try:
        while True:
            try:
                raw, _ = process.communicate(input=request, timeout=0.20)
                break
            except subprocess.TimeoutExpired:
                request = None
                if monotonic() >= next_offline:
                    offline()
                    next_offline = monotonic() + 2
                if process.poll() is None:
                    workers = [engine_process, *engine_process.children(recursive=True)]
                    resident = broker.memory_info().rss
                    for worker in workers:
                        try:
                            guard_peak(peak(worker))
                            resident += worker.memory_info().rss
                        except psutil.NoSuchProcess:
                            continue
                    guard_peak(resident)
        if process.returncode == 3:
            raise ResourceLimit
        check(process.returncode == 0)
        return loads(raw)
    finally:
        if process.poll() is None:
            for child in reversed(engine_process.children(recursive=True)):
                try:
                    child.kill()
                except psutil.NoSuchProcess:
                    pass
            process.kill()
            process.wait()


@contextmanager
def panel_limit(channel):
    finished = Event()

    def monitor():
        next_offline = monotonic() + 2
        while not finished.wait(0.15):
            error = None
            if peak() > HARD:
                error = "resource-ceiling"
            if monotonic() >= next_offline:
                try:
                    offline()
                except ValueError:
                    error = "offline-boundary"
                next_offline = monotonic() + 2
            if error:
                try:
                    channel.send({"error": error})
                finally:
                    os._exit(3 if error == "resource-ceiling" else 1)

    watchdog = Thread(target=monitor, daemon=True)
    watchdog.start()
    try:
        yield
    finally:
        finished.set()
        watchdog.join()


def worker(args, spec, calibration):
    scratch = Path(spec["scratch"])
    if args.mode == "_cold":
        # Broker already authenticated and byte-pinned the runtime. The child inherits its
        # account and offline context. No repeated full model/DLL reads in profile preparation.
        result = cold(loads(sys.stdin.buffer.read()), calibration, scratch)
        sys.stdout.buffer.write(encode(result))
        return
    with connect(spec, args.mode, server=False) as conn:
        channel = Channel(conn)
        try:
            if args.mode == "panel":
                with panel_limit(channel):
                    panel_stream(channel, calibration, scratch)
            else:
                while (payload := channel.receive()) != {"op": "finished"}:
                    channel.send(profile_subprocess(payload, args))
                channel.send({"state": "finished"})
        except ResourceLimit:
            channel.send({"error": "resource-ceiling"})
            raise
        except (ValueError, RuntimeError, TypeError, KeyError):
            channel.send({"error": "engine-failed"})
            raise


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("pins", "roster", "run", "panel", "profile", "_cold"))
    parser.add_argument("manifest", nargs="?", type=Path)
    parser.add_argument("sha256", nargs="?")
    args = parser.parse_args(argv)
    if args.mode == "pins":
        print(encode(manifest_code()).decode())
        return 0
    try:
        check(os.name == "nt" and args.manifest is not None and args.sha256 is not None)
        args.manifest = plain_path(args.manifest)
        if args.mode == "_cold":
            # Only reachable by the label-free worker. Retrieving from stdin requires no
            # evaluator authority or vault access. Validate all cold parameters in cold().
            spec = loads(args.manifest.read_bytes())
            check(
                digest(args.manifest) == args.sha256
                and identity()[0] == spec["retrieval"].casefold()
            )
            check(Path.cwd() == Path(spec["runtime"]))
            offline()
            calibration = loads(Path("outputs/iteration9/selection.json").read_bytes())[
                "calibration"
            ]["individual"]
            worker(args, spec, calibration)
        elif args.mode in ("panel", "profile"):
            spec, _, _, calibration = inputs(args, "retrieval")
            # Allow time for the operator to return to the custodian terminal.
            for _ in range(600):
                try:
                    worker(args, spec, calibration)
                    return 0
                except FileNotFoundError as error:
                    if getattr(error, "winerror", None) != 2:
                        raise
                    sleep(1)
            return 1
        else:
            from checkpoint4_local.custodian import custody

            spec, freeze, rules, _ = inputs(args, "custodian")
            custody(args, spec, freeze, rules)
        return 0
    except ResourceLimit:
        print("Checkpoint 4 resource ceiling exceeded.", file=sys.stderr)
        return 3
    except (EOFError, KeyboardInterrupt):
        print("Checkpoint 4 interrupted. Custodian may resume the same run.", file=sys.stderr)
        return 2
    except Exception:
        # Payloads, paths from exceptions, private labels and case keys never reach the console.
        print(
            "Checkpoint 4 stopped. Verify the local execution contract in custody.", file=sys.stderr
        )
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
