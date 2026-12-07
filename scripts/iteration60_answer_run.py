"""Run exactly the four approved Iteration 59 context verification requests."""
import argparse
import os
from pathlib import Path

import httpx
from iteration29_run import StopRun, encode, read, save, sha
from iteration38_run import valid
from iteration45_run import frozen, model_snapshot, route_model_snapshot, schedule
from iteration54_run import capture

OUT = Path("outputs/iteration60")
RUN = OUT / "verification-answers"
PANEL = Path("outputs/iteration59/proposed-answer-panel.json")
PIN = "1669163b3bb3e7a26d346c5e90195795086fdd70b5f1f9f2fd1d58da53c26b1f"


def require(condition, message):
    if not condition:
        raise StopRun(message)


def preflight():
    require(sha(PANEL.read_bytes()) == PIN, "Approved four-call panel hash differs.")
    panel = read(PANEL)
    cases, _, _, prior_pin = frozen()
    prior = Path("outputs/iteration45/answers")
    model = read(prior / "run.json")["model"]
    completion = read(prior / "verification.json")
    require(completion["protocol"] == prior_pin, "Prior verification differs.")
    archived, slots = schedule(cases, model["instance"])
    requests, controls = {}, {}
    for row in panel["cases"]:
        key, request, control = (row[k] for k in ("request_sha256", "request", "baseline_receipt"))
        require(
            key == sha(encode(request)) and key not in requests and key not in archived
            and ("necessary", control) in slots[row["case"]]
            and request == archived[control] | {"input": request["input"]},
            "One approved request or control differs.",
        )
        path = prior / f"{control}.json"
        require(sha(path.read_bytes()) == completion["receipt_sha256"][control],
                "An archived control receipt differs.")
        response = read(path)
        valid(response, control, model)
        controls[key] = response
        requests[key] = request
    require(len(requests) == panel["new_calls"] == 4, "Approved request count differs.")
    return panel, model, requests, controls


def inventory(requests, model):
    receipts = {}
    for key in requests:
        path = RUN / f"{key}.json"
        if path.exists():
            row = read(path)
            checksum = row.pop("payload_sha256", None)
            require(checksum == sha(encode(row)) and row["panel_sha256"] == PIN,
                    "A saved receipt failed verification.")
            valid(row, key, model)
            receipts[key] = sha(path.read_bytes())
    return receipts


def run(check=False):
    _, model, requests, _ = preflight()
    receipts = inventory(requests, model)
    if check:
        print(f"Approved requests verified. {len(receipts)}/4 saved responses.")
        return
    token = os.environ.get("LM_API_TOKEN", "").strip()
    require(len(receipts) == 4 or token, "LM_API_TOKEN is unavailable in this terminal.")
    import msvcrt

    RUN.mkdir(parents=True, exist_ok=True)
    with (RUN / "runner.lock").open("a+b") as lock:
        lock.seek(0)
        try:
            msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
        except OSError:
            raise StopRun("The verification runner is already active.") from None
        receipts = inventory(requests, model)
        complete = RUN / "complete.json"
        if complete.exists():
            require(read(complete) == {"panel_sha256": PIN, "receipts": receipts}
                    and len(receipts) == 4, "Completion marker differs.")
        pending = [k for k in requests if k not in receipts]
        if pending:
            with httpx.Client(
                headers={"Authorization": f"Bearer {token}"},
                trust_env=False,
                event_hooks={"request": [route_model_snapshot]},
                timeout=httpx.Timeout(None, connect=10),
            ) as client:
                require(model_snapshot(client) == model, "Loaded model or settings differ.")
                for key in pending:
                    receipt = capture(client, requests[key], key)
                    try:
                        valid(receipt, key, model)
                    except StopRun:
                        save(RUN / f"{key}.invalid.json", receipt)
                        raise
                    receipt["panel_sha256"] = PIN
                    receipt["payload_sha256"] = sha(encode(receipt))
                    path = RUN / f"{key}.json"
                    save(path, receipt)
                    receipts[key] = sha(path.read_bytes())
                    print(f"Iteration 60 verification {len(receipts)}/4", flush=True)
        if not complete.exists():
            save(complete, {"panel_sha256": PIN, "receipts": receipts})
    print("Verified all four Iteration 60 responses.", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    try:
        run(parser.parse_args().check)
    except (StopRun, httpx.HTTPError) as exc:
        raise SystemExit(str(exc)) from None
