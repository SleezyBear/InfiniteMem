"""Run only the four approved Iteration 62 comparisons."""
import argparse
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

OUT = Path("outputs/iteration63")
RUN = OUT / "verification-answers"
PANEL = Path("outputs/iteration62/proposed-answer-panel.json")
PIN = "931204fae612e7aaba3d9e18a8609a24517375466db950092e915346a6821a89"


def require(condition, message):
    if not condition:
        raise StopRun(message)


def preflight():
    require(sha(PANEL.read_bytes()) == PIN, "Approved follow-up panel differs.")
    plan = read(PANEL)
    cases, _, _, pin45 = frozen()
    roster = {r["id"]: r for r in cases}
    p45 = OUT.parent / "iteration45/answers"
    proof = read(p45 / "verification.json")
    model = read(p45 / "run.json")["model"]
    require(proof["protocol"] == pin45, "Original answer verification differs.")
    archived, slots = schedule(cases, model["instance"])
    replay = read(OUT.parent / "iteration62/tentative-replay.json")
    one, = [r for r in replay["cases"] if r["case"] == "971caf2bd7c7291502b8a04b"]
    requests, controls = {}, {}
    for row in plan["rows"]:
        key, request = (row[k] for k in ("request_sha256", "request"))
        require(
            key == sha(encode(request)) and key not in requests and key not in archived
            and len(request["input"].encode()) <= MAX_PROMPT_BYTES,
            "A prepared request differs.",
        )
        if row["case"] == one["case"]:
            arm = one["answers"][row["arm"]]
            require(key == arm["request_sha256"] and request == arm["request"],
                    "The OneDrive comparison differs.")
        else:
            case = roster[row["case"]]
            control = dict(slots[case["id"]])["compression"]
            ids = [i for i in case["arms"]["compression"] if i not in row["removed"]]
            require(
                row["control_request_sha256"] == control and len(row["removed"]) == 1
                and request == archived[control] | {"input": prompt(case, ids)},
                "The single-removal comparison differs.",
            )
            path = p45 / f"{control}.json"
            require(sha(path.read_bytes()) == proof["receipt_sha256"][control],
                    "An archived control receipt differs.")
            response = read(path)
            valid(response, control, model)
            controls[key] = response
        requests[key] = request
    require(len(requests) == plan["new_calls"] == 4 and len(controls) == 2,
            "Approved request or control count differs.")
    return plan, model, requests, controls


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
                    print(f"Iteration 63 verification {len(receipts)}/4", flush=True)
        if not complete.exists():
            save(complete, {"panel_sha256": PIN, "receipts": receipts})
    print("Verified all four Iteration 63 responses.", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    try:
        run(parser.parse_args().check)
    except (StopRun, httpx.HTTPError) as exc:
        raise SystemExit(str(exc)) from None

