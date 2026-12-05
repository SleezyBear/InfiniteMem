"""Run only the frozen Iteration 53 answering requests, with automatic resume."""

import argparse
import os
import re
from pathlib import Path
from time import perf_counter

import httpx
from iteration29_run import ANSWER, ANSWER_LIMIT, SETTINGS, StopRun, encode, read, save, sha
from iteration38_run import valid
from iteration45_run import NATIVE_SERVER, model_snapshot, route_model_snapshot

PANEL = Path("outputs/iteration53/answer-verification-panel.json")
OUT = Path("outputs/iteration54")
RUN = OUT / "answers"


def frozen():
    pin = sha(PANEL.read_bytes())
    if read(PANEL.parent / "summary.json")["answer_verification_panel"] != pin:
        raise StopRun("The approved panel hash differs.")
    panel = read(PANEL)
    if (panel["unique_new_calls"], panel["question_count"], panel["condition_slots"]) != (
        54,
        18,
        90,
    ):
        raise StopRun("The approved panel scope differs.")
    requests, old = {}, {}
    for slot in panel["calls"]:
        request, key = slot["request"], slot["request_sha256"]
        expected = SETTINGS | {
            "input": request["input"],
            "system_prompt": ANSWER,
            "model": panel["model"]["instance"],
            "max_output_tokens": ANSWER_LIMIT,
        }
        if sha(encode(request)) != key or request != expected:
            raise StopRun("An answering request differs from the approved manifest.")
        requests[key] = request
        if link := slot["existing_response"]:
            source = Path(link["path"])
            if source != Path("outputs/iteration45/answers") / f"{key}.json":
                raise StopRun("An archived response path differs.")
            if sha(source.read_bytes()) != link["sha256"]:
                raise StopRun("An archived response hash differs.")
            row = read(source)
            valid(row, key, panel["model"])
            old[key] = (row, link)
    if len(requests) != 85 or len(old) != 31 or len(requests.keys() - old.keys()) != 54:
        raise StopRun("The unique archive or request totals differ.")
    return panel, pin, requests, old


def capture(client, request, key):
    start = perf_counter()
    response = client.post(f"{NATIVE_SERVER}/chat", json=request)
    elapsed = (perf_counter() - start) * 1000
    if response.status_code >= 400:
        raise StopRun(f"LM Studio rejected a prepared request (HTTP {response.status_code}).")
    raw = response.json()
    output, stats = raw["output"], raw.get("stats") or {}
    answer = "\n".join(item.get("content", "") for item in output if item["type"] == "message")
    return {
        "request_sha256": key,
        "answer": answer,
        "stats": stats,
        "thinking_observed": bool(
            stats.get("reasoning_output_tokens")
            or any(x["type"] == "reasoning" and x.get("content", "").strip() for x in output)
            or re.search(r"<think>\s*[^<\s]", answer, re.I)
        ),
        "model_instance_id": raw.get("model_instance_id"),
        "remote_ms": elapsed,
        "finish_reason": raw.get("stop_reason", raw.get("finish_reason")),
    }


def inventory(requests, old, panel, pin):
    receipts = {}
    for key in requests.keys() - old.keys():
        path = RUN / f"{key}.json"
        if path.exists():
            row = read(path)
            checksum = row.pop("payload_sha256")
            if sha(encode(row)) != checksum or row["panel_sha256"] != pin:
                raise StopRun("A saved receipt failed its panel or payload check.")
            valid(row, key, panel["model"])
            receipts[key] = sha(path.read_bytes())
    return receipts


def write_progress(pin, receipts, status):
    save(
        RUN / "progress.json",
        {
            "status": status,
            "panel_sha256": pin,
            "new_complete": len(receipts),
            "new_required": 54,
            "archived_reused": 31,
        },
    )


def run(check=False):
    panel, pin, requests, old = frozen()
    receipts = inventory(requests, old, panel, pin)
    if check:
        print(f"Verified panel {pin}. {len(receipts)}/54 new receipts. 31 archive matches.")
        return
    token = os.environ.get("LM_API_TOKEN", "").strip()
    pending = requests.keys() - old.keys() - receipts.keys()
    if pending and not token:
        raise StopRun("LM_API_TOKEN is unavailable in this terminal.")
    import msvcrt

    RUN.mkdir(parents=True, exist_ok=True)
    with (RUN / "runner.lock").open("a+b") as lock:
        lock.seek(0)
        try:
            msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
        except OSError:
            raise StopRun("Another Iteration 54 answering runner is active.") from None
        receipts = inventory(requests, old, panel, pin)
        pending = requests.keys() - old.keys() - receipts.keys()
        write_progress(pin, receipts, "running")
        try:
            if pending:
                with httpx.Client(
                    headers={"Authorization": f"Bearer {token}"},
                    trust_env=False,
                    event_hooks={"request": [route_model_snapshot]},
                    timeout=httpx.Timeout(None, connect=10),
                ) as client:
                    if model_snapshot(client) != panel["model"]:
                        raise StopRun("The loaded model, instance or configuration differs.")
                    for key in sorted(pending):
                        try:
                            row = capture(client, requests[key], key)
                            valid(row, key, panel["model"])
                        except StopRun:
                            if "row" in locals() and row["request_sha256"] == key:
                                save(RUN / f"{key}.invalid.json", row)
                            raise
                        row["panel_sha256"] = pin
                        row["payload_sha256"] = sha(encode(row))
                        path = RUN / f"{key}.json"
                        save(path, row)
                        receipts[key] = sha(path.read_bytes())
                        write_progress(pin, receipts, "running")
                        print(f"Iteration 54 new answers {len(receipts)}/54", flush=True)
            save(
                RUN / "complete.json",
                {
                    "panel_sha256": pin,
                    "receipts": receipts,
                    "archive": {k: v[1] for k, v in old.items()},
                },
            )
            write_progress(pin, receipts, "complete")
        except BaseException:
            write_progress(pin, receipts, "interrupted")
            raise


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    try:
        run(parser.parse_args().check)
    except (StopRun, httpx.HTTPError) as exc:
        raise SystemExit(str(exc)) from None
