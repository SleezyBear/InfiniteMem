"""Run only the three approved Iteration 63 capacity comparisons."""
import argparse
import os
from pathlib import Path

import httpx
from iteration29_run import StopRun, encode, read, save, sha
from iteration38_run import valid
from iteration45_run import (
    CAPACITY,
    frozen,
    model_snapshot,
    route_model_snapshot,
    schedule,
)
from iteration54_run import capture
from iteration63_tokens import build, formatted

OUT = Path("outputs/iteration64")
RUN = OUT / "verification-answers"
PANEL = Path("outputs/iteration63/proposed-capacity-panel.json")
PIN = "f0e192fccc510edd15facd5405440cf66ca098efff53bfdb1bdb3d48df620a42"


def require(condition, message):
    if not condition:
        raise StopRun(message)


def preflight():
    require(sha(PANEL.read_bytes()) == PIN, "Approved follow-up panel differs.")
    plan = read(PANEL)
    cases, _, _, pin45 = frozen()
    p45 = OUT.parent / "iteration45/answers"
    proof = read(p45 / "verification.json")
    model = read(p45 / "run.json")["model"]
    require(proof["protocol"] == pin45, "Original answer verification differs.")
    archived, slots = schedule(cases, model["instance"])
    capacity = read(OUT.parent / "iteration63/capacity-ledger.json")
    rows = {row["case"]: row for row in capacity["cases"]}
    tokenizer, _, metadata = build()
    require(
        capacity["token_accounting"]["model"] == model
        and encode(capacity["token_accounting"]["gguf"]) == encode(metadata)
        and model["config"]["context_length"] == CAPACITY,
        "Model context or tokenizer differs.",
    )
    requests, controls = {}, {}
    for row in plan["cases"]:
        key, request = row["request_sha256"], row["request"]
        control = dict(slots[row["case"]])["compression"]
        count = len(tokenizer.encode(formatted(request), add_special_tokens=False).ids)
        require(
            key == sha(encode(request)) and key not in requests and key not in archived
            and row["control_request_sha256"] == control
            and request == archived[control] | {"input": request["input"]}
            and request == rows[row["case"]][row["arm"]]["exact_request"]["request"]
            and count == row["input_tokens"]
            and request["max_output_tokens"] == row["reserved_output_tokens"]
            and count + request["max_output_tokens"] <= CAPACITY,
            "A prepared request or token envelope differs.",
        )
        path = p45 / f"{control}.json"
        require(sha(path.read_bytes()) == proof["receipt_sha256"][control],
                "An archived stock receipt differs.")
        response = read(path)
        valid(response, control, model)
        controls[key] = response
        requests[key] = request
    require(len(requests) == plan["additional_calls"] == 3, "Approved request count differs.")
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
        print(f"Approved requests verified. {len(receipts)}/3 saved responses.")
        return
    token = os.environ.get("LM_API_TOKEN", "").strip()
    require(len(receipts) == 3 or token, "LM_API_TOKEN is unavailable in this terminal.")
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
                    and len(receipts) == 3, "Completion marker differs.")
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
                    print(f"Iteration 64 verification {len(receipts)}/3", flush=True)
        if not complete.exists():
            save(complete, {"panel_sha256": PIN, "receipts": receipts})
    print("Verified all three Iteration 64 responses.", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    try:
        run(parser.parse_args().check)
    except (StopRun, httpx.HTTPError) as exc:
        raise SystemExit(str(exc)) from None


