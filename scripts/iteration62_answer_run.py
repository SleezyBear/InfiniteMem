"""Run only the approved Kyoto comparison."""
import argparse
import json
import os
from pathlib import Path

import httpx
from iteration29_run import StopRun, encode, read, save, sha
from iteration38_run import valid
from iteration45_run import MAX_PROMPT_BYTES, model_snapshot, route_model_snapshot
from iteration54_run import capture

OUT = Path("outputs/iteration62")
RUN = OUT / "verification-answers"
PANEL = Path("outputs/iteration61/proposed-answer-panel.json")
PIN = "bea7fa2aee4de2cb0b797c1f755fa939641027d4627c82cccb759ad899b3db7a"


def require(condition, message):
    if not condition:
        raise StopRun(message)


KEY = "1816674fde9615a609f48bbee6f83d9e14f2eee399d8340a5d8c706b6f731ded"


def preflight():
    require(sha(PANEL.read_bytes()) == PIN, "Approved Kyoto source panel differs.")
    panel = read(PANEL)
    slot, = [x for x in panel["cases"] if x["request_sha256"] == KEY]
    scope = slot["uses"]
    archive = read(OUT.parent / "iteration61/packing-results.json")
    case, = [r for r in archive["changes"] if r["id"] == "0f05e514562bba761347a74e"]
    new, old = (case["answers"][k] for k in ("after", "before"))
    request = slot["request"]
    model = read(OUT.parent / "iteration45/answers/run.json")["model"]
    require(
        scope == [{
            "scope": "archived_set_a_pair", "arm": "after", "case": case["id"],
            "question": "Which city in Japan are you planning to visit?",
        }]
        and new["request_sha256"] == KEY == sha(encode(request))
        and request == new["request"] == old["request"] | {"input": request["input"]}
        and json.loads(request["input"])["question"] == scope[0]["question"]
        and len(request["input"].encode()) <= MAX_PROMPT_BYTES,
        "The Kyoto request or settings differ.",
    )
    supplied = json.loads(request["input"])["history"]
    require([m["id"] for m in supplied] == case["proposed_ids"],
            "Kyoto originals or chronology differ.")
    witness, = old["reused"]
    control_path = Path(witness["path"])
    require(sha(control_path.read_bytes()) == witness["sha256"]
            == read(OUT.parent / "iteration45/answers/verification.json")[
                "receipt_sha256"
            ][old["request_sha256"]], "Archived Kyoto control differs.")
    control = read(control_path)
    valid(control, old["request_sha256"], model)
    return case, model, {KEY: request}, control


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
        print(f"Approved requests verified. {len(receipts)}/1 saved responses.")
        return
    token = os.environ.get("LM_API_TOKEN", "").strip()
    require(len(receipts) == 1 or token, "LM_API_TOKEN is unavailable in this terminal.")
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
                    and len(receipts) == 1, "Completion marker differs.")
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
                    print(f"Kyoto verification {len(receipts)}/1", flush=True)
        if not complete.exists():
            save(complete, {"panel_sha256": PIN, "receipts": receipts})
    print("Verified the single Kyoto response.", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    try:
        run(parser.parse_args().check)
    except (StopRun, httpx.HTTPError) as exc:
        raise SystemExit(str(exc)) from None

