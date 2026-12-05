"""Execute the 12 approved formatting probes and preserve resumable receipts."""

import argparse
import os
from pathlib import Path

import httpx
from iteration29_run import StopRun, encode, read, save, sha
from iteration38_run import valid
from iteration45_run import model_snapshot, route_model_snapshot
from iteration54_run import RUN as PRIOR
from iteration54_run import capture
from iteration54_run import frozen as prior_frozen

OUT = Path("outputs/iteration55")
RUN = OUT / "formatting-answers"
PANEL = OUT / "proposed-answer-panel.json"
PIN = "942bf06eff0a6f3db388988a2053f274f4f7853a826a9263ca9a8c1511b750ed"


def preflight():
    if sha(PANEL.read_bytes()) != PIN:
        raise StopRun("The approved formatting panel differs.")
    plan = read(PANEL)
    prior, prior_pin, previous_requests, archived = prior_frozen()
    complete = read(PRIOR / "complete.json")
    if plan["prior_panel_sha256"] != prior_pin or complete["panel_sha256"] != prior_pin:
        raise StopRun("The prior answer panel differs.")
    requests, controls = {}, {}
    for candidate in plan["candidates"]:
        req, key = candidate["request"], candidate["sha256"]
        base_key = candidate["reuse_control_request_sha256"]
        stock_key = candidate["original_stock_request_sha256"]
        base = previous_requests[base_key]
        payload = req["input"]
        if (
            sha(encode(req)) != key
            or req != base | {"input": payload}
            or key in previous_requests
            or not candidate["eligible"]
            or len(payload) != candidate["chars"]
            or len(payload.encode()) != candidate["utf8_bytes"]
            or len(payload) > 6000
            or len(payload.encode()) > 7400
        ):
            raise StopRun("A proposed request differs or exceeds the approved scope.")
        requests[key] = req
        for old_key in (base_key, stock_key):
            if old_key in controls:
                continue
            if old_key in archived:
                receipt = archived[old_key][0]
            else:
                source = PRIOR / f"{old_key}.json"
                if sha(source.read_bytes()) != complete["receipts"][old_key]:
                    raise StopRun("An Iteration 54 control receipt differs.")
                receipt = read(source)
            valid(receipt, old_key, prior["model"])
            controls[old_key] = receipt
    if len(requests) != len(plan["candidates"]) or len(requests) != 12 or len(controls) != 24:
        raise StopRun("The request or control count differs.")
    return plan, prior["model"], requests, controls


def finished(requests, model):
    result = {}
    for key in requests:
        path = RUN / f"{key}.json"
        if path.exists():
            row = read(path)
            checksum = row.pop("payload_sha256")
            if sha(encode(row)) != checksum or row["panel_sha256"] != PIN:
                raise StopRun("A saved formatting receipt failed validation.")
            valid(row, key, model)
            result[key] = sha(path.read_bytes())
    return result


def run(check=False):
    _, expected, requests, controls = preflight()
    receipts = finished(requests, expected)
    if check:
        print(f"Approved panel verified. {len(receipts)}/12 new answers. {len(controls)} controls.")
        return
    token = os.environ.get("LM_API_TOKEN", "").strip()
    if len(receipts) < 12 and not token:
        raise StopRun("LM_API_TOKEN is unavailable in this terminal.")
    import msvcrt

    RUN.mkdir(exist_ok=True)
    with (RUN / "runner.lock").open("a+b") as lock:
        lock.seek(0)
        try:
            msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
        except OSError:
            raise StopRun("The formatting runner is already active.") from None
        receipts = finished(requests, expected)
        pending = requests.keys() - receipts.keys()
        if pending:
            with httpx.Client(
                headers={"Authorization": f"Bearer {token}"},
                trust_env=False,
                event_hooks={"request": [route_model_snapshot]},
                timeout=httpx.Timeout(None, connect=10),
            ) as client:
                if model_snapshot(client) != expected:
                    raise StopRun("The loaded Qwen model, instance or settings differ.")
                for key in sorted(pending):
                    row = capture(client, requests[key], key)
                    try:
                        valid(row, key, expected)
                    except StopRun:
                        save(RUN / f"{key}.invalid.json", row)
                        raise
                    row["panel_sha256"] = PIN
                    row["payload_sha256"] = sha(encode(row))
                    path = RUN / f"{key}.json"
                    save(path, row)
                    receipts[key] = sha(path.read_bytes())
                    print(f"Formatting answers {len(receipts)}/12", flush=True)
        save(RUN / "complete.json", {"panel_sha256": PIN, "receipts": receipts})
        print("Verified all 12 formatting responses.", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    try:
        run(parser.parse_args().check)
    except (StopRun, httpx.HTTPError) as exc:
        raise SystemExit(str(exc)) from None
