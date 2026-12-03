"""Recover the interrupted Iteration 29 verifier request."""

import argparse
import sys
from types import SimpleNamespace

import httpx
import iteration29_run as runner

CASE = "09da4629e94b2494cec6be1f1f229e40"
READ_TIMEOUT_SECONDS = 600


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--confirmed-idle", action="store_true", required=True)
    parser.parse_args()
    saved_run = runner.read(runner.RUN / "run.json")
    if runner.sha(runner.Path(runner.__file__).read_bytes()) != saved_run["implementation_sha256"]:
        raise runner.StopRun("Original runner checksum differs.")
    original_run = runner.run

    def resume(client, inputs, model, protocol_sha):
        if (model, protocol_sha) != (saved_run["model"], saved_run["protocol_sha256"]):
            raise runner.StopRun("Loaded model or frozen panel differs.")
        final = runner.receipt(CASE, "verifier")
        pending = final.with_suffix(".pending.json")
        if pending.exists() and not final.exists():
            preserved = pending.with_suffix(".interrupted")
            if preserved.exists():
                raise runner.StopRun("This recovery was already attempted. Preserve both markers.")
            pending.rename(preserved)
        print(f"Resuming with a {READ_TIMEOUT_SECONDS}-second API read timeout.", flush=True)
        original_run(client, inputs, model, protocol_sha)

    runner.run = resume
    runner.httpx = SimpleNamespace(
        Client=httpx.Client,
        Timeout=lambda _seconds, **kw: httpx.Timeout(READ_TIMEOUT_SECONDS, **kw),
    )
    runner.main()


if __name__ == "__main__":
    try:
        main()
    except httpx.HTTPStatusError as error:
        sys.exit(f"LM Studio preflight returned HTTP {error.response.status_code}.")
    except httpx.RequestError as error:
        sys.exit(f"LM Studio connection failed ({type(error).__name__}). No automatic retry.")
    except runner.StopRun as error:
        sys.exit(str(error))
