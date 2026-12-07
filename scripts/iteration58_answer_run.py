"""Execute and resume only the 12 approved Iteration 58 formatting requests."""

import argparse
import json
import os
from pathlib import Path

import httpx
from iteration29_run import StopRun, encode, read, save, sha
from iteration38_run import valid
from iteration45_run import model_snapshot, route_model_snapshot
from iteration53_wire import BYTE_CAP, CAP, compact
from iteration54_run import capture
from iteration54_run import frozen as frozen54
from iteration55_answer_run import RUN as RUN55
from iteration55_answer_run import finished as finished55
from iteration55_answer_run import preflight as preflight55
from iteration55_formatting import wire_view
from iteration58_wire import check_refined, refined

OUT = Path("outputs/iteration58")
RUN = OUT / "formatting-answers"
PANEL = OUT / "proposed-answer-panel.json"
PIN = "cc5c3e40d08b3091c3dd8cd1e692850d6d8aa5d8657532489ba4094506934f93"


def require(condition, message):
    if not condition:
        raise StopRun(message)


def preflight():
    require(sha(PANEL.read_bytes()) == PIN, "Approved Iteration 58 panel hash differs.")
    plan = read(PANEL)
    for path, pin in plan["prior_completion_pins"].items():
        require(sha(Path(path).read_bytes()) == pin, "Prior completion marker differs.")
    serializer = Path("scripts/iteration58_wire.py")
    require(sha(serializer.read_bytes()) == plan["serializer_sha256"], "Serializer hash differs.")
    old_plan, model, requests55, controls54 = preflight55()
    receipts55 = finished55(requests55, model)
    require(receipts55 == read(RUN55 / "complete.json")["receipts"] and len(receipts55) == 12,
            "Prior Iteration 55 receipts differ.")
    panel54, pin54, requests54, _ = frozen54()
    require(model == plan["model"] and pin54 == plan["prior_panel_sha256"], "Prior model differs.")
    slots54 = {(s["id"], s["request_sha256"]): s for s in panel54["calls"]}
    slots55 = {s["sha256"]: s for s in old_plan["candidates"]}
    requests, controls = {}, {}
    for candidate in plan["candidates"]:
        case, req, key = (candidate[k] for k in ("case", "request", "request_sha256"))
        ref = candidate["controls"]
        compact_key, stock_key, probe_key = (
            ref[k] for k in ("iteration53_compact", "original", "iteration55_verified")
        )
        old_probe = slots55[probe_key]
        require(
            old_probe["case"] == case
            and old_probe["reuse_control_request_sha256"] == compact_key
            and old_probe["original_stock_request_sha256"] == stock_key,
            "Proposed controls differ from original review slots.",
        )
        compact_slot = slots54[case, compact_key]
        doc, originals = wire_view(compact_slot)
        stock_doc, stock_originals = wire_view(slots54[case, stock_key])
        require(
            originals == stock_originals and doc["question"] == stock_doc["question"]
            == candidate["question"],
            "A formatting comparison changed the original evidence or question.",
        )
        names = {
            i: name for name, turns in doc.get("verified_speakers_by_turn", {}).items()
            for i in turns
        }
        speakers = {
            original["id"]: names[row[0]]
            for row, original in zip(doc["messages"], originals, strict=True)
            if row[0] in names
        }
        payload = req["input"]
        expected = refined(doc["question"], originals, speakers)
        check_refined(json.loads(payload), originals, speakers)
        require(
            payload == compact(expected)
            and req == requests54[compact_key] | {"input": payload}
            and key == sha(encode(req)) and key not in requests
            and key not in requests54 and key not in requests55
            and len(payload) == candidate["refined"]["characters"] <= CAP
            and len(payload.encode("utf-8")) == candidate["refined"]["bytes"] <= BYTE_CAP,
            "A request differs from its exact approved format or frozen limits.",
        )
        requests[key] = req
        controls[key] = {
            "original": controls54[stock_key],
            "compact": controls54[compact_key],
            "iteration55": read(RUN55 / f"{probe_key}.json"),
        }
    require(
        len(requests) == plan["new_qwen_requests"] == 12
        and len({x["case"] for x in plan["candidates"]}) == plan["unique_questions"] == 8,
        "Frozen request or question count differs.",
    )
    return plan, model, requests, controls


def inventory(requests, model):
    receipts = {}
    for key in requests:
        path = RUN / f"{key}.json"
        if not path.exists():
            continue
        row = read(path)
        checksum = row.pop("payload_sha256", None)
        require(
            checksum == sha(encode(row)) and row.get("panel_sha256") == PIN,
            "A saved answer failed panel or payload verification.",
        )
        valid(row, key, model)
        receipts[key] = sha(path.read_bytes())
    return receipts


def completion(receipts):
    return {"panel_sha256": PIN, "receipts": receipts}


def run(check=False):
    _, model, requests, _ = preflight()
    receipts = inventory(requests, model)
    if check:
        print(f"Approved panel verified. {len(receipts)}/12 new answers saved. 36 control slots.")
        return
    token = os.environ.get("LM_API_TOKEN", "").strip()
    if len(receipts) < len(requests) and not token:
        raise StopRun("LM_API_TOKEN is unavailable in this terminal.")

    import msvcrt

    RUN.mkdir(exist_ok=True)
    with (RUN / "runner.lock").open("a+b") as lock:
        lock.seek(0)
        try:
            msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
        except OSError:
            raise StopRun("Another Iteration 58 answering runner is active.") from None
        receipts = inventory(requests, model)
        complete = RUN / "complete.json"
        if complete.exists():
            require(read(complete) == completion(receipts) and len(receipts) == len(requests),
                    "Completion marker differs from valid receipts.")
        pending = [key for key in requests if key not in receipts]
        if pending:
            with httpx.Client(
                headers={"Authorization": f"Bearer {token}"},
                trust_env=False,
                event_hooks={"request": [route_model_snapshot]},
                timeout=httpx.Timeout(None, connect=10),
            ) as client:
                require(model_snapshot(client) == model, "Loaded Qwen model or settings differ.")
                for key in pending:
                    answer = capture(client, requests[key], key)
                    try:
                        valid(answer, key, model)
                    except StopRun:
                        save(RUN / f"{key}.invalid.json", answer)
                        raise
                    answer["panel_sha256"] = PIN
                    answer["payload_sha256"] = sha(encode(answer))
                    path = RUN / f"{key}.json"
                    save(path, answer)
                    receipts[key] = sha(path.read_bytes())
                    print(f"Iteration 58 answers {len(receipts)}/12", flush=True)
        if not complete.exists():
            save(complete, completion(receipts))
        print("Verified all 12 refined-format answers.", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    try:
        run(parser.parse_args().check)
    except (StopRun, httpx.HTTPError) as exc:
        raise SystemExit(str(exc)) from None
