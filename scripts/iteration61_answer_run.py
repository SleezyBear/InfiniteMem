"""Run exactly the twelve approved Iteration 60 context comparisons."""
import argparse
import json
import os
from pathlib import Path

import httpx
from iteration29_run import StopRun, encode, read, save, sha
from iteration38_run import valid
from iteration45_run import (
    MAX_PROMPT_BYTES,
    frozen,
    model_snapshot,
    prompt,
    route_model_snapshot,
    schedule,
)
from iteration54_run import capture

OUT = Path("outputs/iteration61")
RUN = OUT / "verification-answers"
PANEL = Path("outputs/iteration60/proposed-context-comparisons.json")
PIN = "d44f01e8eadbf5e11157cc004117c7ddb4ad410d7b206e0a85dfc51fdaf30185"


def require(condition, message):
    if not condition:
        raise StopRun(message)


def preflight():
    require(sha(PANEL.read_bytes()) == PIN, "Approved twelve-call panel hash differs.")
    panel = read(PANEL)
    cases, _, _, prior_pin = frozen()
    prior = Path("outputs/iteration45/answers")
    model = read(prior / "run.json")["model"]
    completion = read(prior / "verification.json")
    require(completion["protocol"] == prior_pin, "Prior verification differs.")
    archived, slots = schedule(cases, model["instance"])
    roster = {case["id"]: case for case in cases}
    requests, controls = {}, {}
    for row in panel["cases"]:
        key, request, control = (
            row[k] for k in ("request_sha256", "request", "control_request_sha256")
        )
        case = roster[row["case"]]
        known = dict(slots[case["id"]])
        earlier = requests.get(control)
        require(
            key == sha(encode(request)) and key not in requests and key not in archived
            and (control in known.values() or earlier is not None)
            and row["requires_new_control"] == (earlier is not None)
            and request == (earlier or archived[control]) | {"input": request["input"]}
            and row["original_ids"] == [m["id"] for m in json.loads(request["input"])["history"]]
            and prompt(case, row["original_ids"]) == request["input"]
            and len(request["input"].encode()) == row["prompt_bytes"] <= MAX_PROMPT_BYTES,
            "An approved request, original context or control differs.",
        )
        if earlier is not None:
            controls[key] = control
        else:
            path = prior / f"{control}.json"
            require(sha(path.read_bytes()) == completion["receipt_sha256"][control],
                    "An archived control receipt differs.")
            response = read(path)
            valid(response, control, model)
            controls[key] = response
        requests[key] = request
    require(len(requests) == panel["planned_calls"] == 12, "Approved request count differs.")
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
        print(f"Approved requests verified. {len(receipts)}/12 saved responses.")
        return
    token = os.environ.get("LM_API_TOKEN", "").strip()
    require(len(receipts) == 12 or token, "LM_API_TOKEN is unavailable in this terminal.")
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
                    and len(receipts) == 12, "Completion marker differs.")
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
                    print(f"Iteration 61 verification {len(receipts)}/12", flush=True)
        if not complete.exists():
            save(complete, {"panel_sha256": PIN, "receipts": receipts})
    print("Verified all 12 Iteration 61 responses.", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    try:
        run(parser.parse_args().check)
    except (StopRun, httpx.HTTPError) as exc:
        raise SystemExit(str(exc)) from None
