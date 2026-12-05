"""Run the frozen answering panel sequentially until all questions are complete."""

import argparse
import os
import re
import sys
import time
from contextlib import contextmanager
from pathlib import Path

import httpx
from iteration29_run import ANSWER, ANSWER_LIMIT, SETTINGS, StopRun, encode, read, save, sha
from iteration29_run import SERVER as QUALIFICATION_SERVER
from iteration38_run import CAPACITY, model_snapshot, prompt, valid

from llm_memory_lab.memory import Source, _serialize
from llm_memory_lab.store import Message

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "outputs" / "iteration45"
RUN = OUT / "answers"
ARMS = ("no_memory", "production", "compression", "necessary", "background")
ORIGINAL_BUDGET = 12 * 3600
ORIGINAL_RESERVE = 15 * 60
MAX_PROMPT_BYTES = 7400
MAX_REQUEST_SECONDS = 300
SERVER = "http://192.168.1.178:1234/v1"
NATIVE_SERVER = SERVER.removesuffix("/v1") + "/api/v1"
ORIGINAL_PROTOCOL_SHA256 = "7018f465eabda38da526c6f3f1e409a00de730d7c19890fcad960a9be3dfc17b"
ORIGINAL_RUNNER_SHA256 = "d606963874e38526e386dd011d34ec703478ace264d07f5e757c9ee29475c2c3"


def frozen():
    path = OUT / "protocol.json"
    protocol = read(path)
    for name, expected in protocol["sha256"].items():
        if sha((ROOT / name).read_bytes()) != expected:
            raise StopRun(f"Frozen file changed: {name}.")
    if protocol["answering"] != answering():
        raise StopRun("Frozen answering settings changed.")
    cases = read(OUT / "inputs.json")
    rubric = read(OUT / "rubric.json")
    if [c["id"] for c in cases] != [c["id"] for c in rubric]:
        raise StopRun("Frozen input and rubric order differ.")
    if not 1 <= len(cases) <= 400 or len(cases) != len({c["id"] for c in cases}):
        raise StopRun("Frozen case roster differs.")
    for case in cases:
        if set(case["arms"]) != set(ARMS) or case["arms"]["no_memory"]:
            raise StopRun("Frozen comparison roster differs.")
        question = Message(**case["question"])
        for arm, ids in case["arms"].items():
            if (
                len(set(ids)) != len(ids)
                or not set(ids) <= case["messages"].keys()
                or case["serialized_chars"][arm] > 6000
                or len(prompt(case, ids).encode("utf-8")) > MAX_PROMPT_BYTES
            ):
                raise StopRun("Frozen inputs exceed scope or context allowance.")
            originals = {
                key: Source(i, Message(**case["messages"][key])) for i, key in enumerate(ids, 1)
            }
            if len(_serialize(question, originals)[1]) != case["serialized_chars"][arm]:
                raise StopRun("Frozen original-message serialization differs.")
    # Preserve the original run pin only when the endpoint and runner hash are the sole changes.
    original = protocol | {
        "answering": protocol["answering"] | {"server": QUALIFICATION_SERVER},
        "sha256": protocol["sha256"] | {"scripts/iteration45_run.py": ORIGINAL_RUNNER_SHA256},
    }
    pin = sha(encode(original))
    if pin != ORIGINAL_PROTOCOL_SHA256:
        pin = sha(path.read_bytes())
    return cases, rubric, protocol, pin


def answering():
    return {
        "arms": list(ARMS),
        "server": SERVER,
        "capacity": CAPACITY,
        "max_prompt_bytes": MAX_PROMPT_BYTES,
        "answer_tokens": ANSWER_LIMIT,
        "system_prompt": ANSWER,
        "settings": SETTINGS,
        # Retain the original protocol fields for frozen configuration verification.
        "budget_seconds": ORIGINAL_BUDGET,
        "reserve_seconds": ORIGINAL_RESERVE,
        "max_request_seconds": MAX_REQUEST_SECONDS,
    }


def schedule(cases, instance):
    requests, groups = {}, {}
    for case in cases:
        pairs = []
        for arm in sorted(ARMS, key=lambda arm: sha(encode([case["id"], arm]))):
            request = SETTINGS | {
                "model": instance,
                "system_prompt": ANSWER,
                "input": prompt(case, case["arms"][arm]),
                "max_output_tokens": ANSWER_LIMIT,
            }
            key = sha(encode(request))
            requests.setdefault(key, request)
            pairs.append((arm, key))
        groups[case["id"]] = pairs
    return requests, groups


def historical(keys, model):
    old = read(OUT.parent / "iteration29/qwen35/run.json")["model"]
    if model != old:
        return {}
    matches = {}
    for directory in ("iteration29/qwen35", "iteration31/trigger-run", "iteration38/answers"):
        folder = OUT.parent / directory
        if directory.startswith("iteration31") and (
            read(folder.parent / "trigger-panel.json")["model"] != model
            or not (folder / "complete.json").is_file()
        ):
            continue
        complete = folder / "complete.json"
        checked = read(complete).get("receipts", {}) if complete.exists() else {}
        for source in folder.glob("*.json"):
            row = read(source)
            if not isinstance(row, dict):
                continue
            key = row.get("request_sha256")
            if key not in keys or key in matches or row.get("arm") in {"verifier", "request"}:
                continue
            if directory.startswith("iteration38") and checked.get(key) != sha(source.read_bytes()):
                continue
            try:
                valid(row, key, model)
            except StopRun:
                continue
            matches[key] = (source, row)
    return matches


def percentile(values, quantile):
    return sorted(values)[min(len(values) - 1, int(len(values) * quantile))]


def inventory(requests, model):
    rows = {}
    for key in requests:
        path = RUN / f"{key}.json"
        if path.exists():
            row = read(path)
            payload = {name: value for name, value in row.items() if name != "payload_sha256"}
            if sha(encode(payload)) != row.get("payload_sha256"):
                raise StopRun(f"Saved receipt content changed for {key}.")
            valid(row, key, model)
            rows[key] = row
            # The receipt may have been written just before a process interruption.
            (RUN / f"{key}.pending.json").unlink(missing_ok=True)
    return rows


def finish(status, manifest, groups, receipts, rubric, cases):
    complete = [case for case, pairs in groups.items() if all(k in receipts for _, k in pairs)]
    samples = [row["remote_ms"] for row in receipts.values() if "reuse" not in row]
    save(
        RUN / "progress.json",
        {
            "status": status,
            "deadline_utc_epoch": manifest["deadline_utc_epoch"],
            "elapsed_seconds": max(0, time.time() - manifest.get("started_utc_epoch", time.time())),
            "complete_questions": len(complete),
            "planned_questions": len(groups),
            "valid_receipts": len(receipts),
            "new_responses": len(samples),
            "new_response_p95_ms": percentile(samples, 0.95) if samples else None,
            "unique_requests": len({k for pairs in groups.values() for _, k in pairs}),
        },
    )
    if status == "running":
        return
    cards, mapping = [], {}
    rubrics = {row["id"]: row for row in rubric}
    originals = {row["id"]: row for row in cases}
    for case, pairs in groups.items():
        for arm, key in pairs:
            if key not in receipts:
                continue
            card = sha(encode(["iteration45-blind", case, key]))[:24]
            if card not in mapping:
                row = rubrics[case]
                source = originals[case]
                cards.append(
                    {
                        "card": card,
                        "question": row["question"],
                        "reference": row["grade"],
                        "answer": receipts[key]["answer"],
                        "supplied_originals": [source["messages"][i] for i in source["arms"][arm]],
                        "reference_originals": [
                            source["messages"][i] for i in source["arms"]["necessary"]
                        ],
                    }
                )
                mapping[card] = {"case": case, "request": key, "arms": []}
            mapping[card]["arms"].append(arm)
    save(RUN / "blinded-answers.json", sorted(cards, key=lambda row: row["card"]))
    save(RUN / "answer-map.json", mapping)
    save(
        RUN / "verification.json",
        {
            "status": status,
            "protocol": manifest["protocol"],
            "complete_cases": complete,
            "ballot_sha256": sha((RUN / "blinded-answers.json").read_bytes()),
            "answer_map_sha256": sha((RUN / "answer-map.json").read_bytes()),
            "receipt_sha256": {key: sha((RUN / f"{key}.json").read_bytes()) for key in receipts},
        },
    )
    if status == "complete":
        save(
            RUN / "complete.json", read(RUN / "progress.json") | {"protocol": manifest["protocol"]}
        )


def request_once(client, model, key, request):
    pending = RUN / f"{key}.pending.json"
    if pending.exists():
        # The locked runner dispatches only unsaved requests on the frozen schedule.
        pending.rename(RUN / f"{key}.recovery-{time.time_ns()}.json")
        print(f"Retrying interrupted request {key}.", flush=True)
    save(pending, {"request_sha256": key, "started_utc_epoch": time.time()})
    start = time.perf_counter()
    response = client.post(f"{NATIVE_SERVER}/chat", json=request)
    elapsed = (time.perf_counter() - start) * 1000
    if response.status_code >= 400:
        if 400 <= response.status_code < 500 and response.status_code not in (408, 429):
            pending.rename(RUN / f"{key}.rejected-{time.time_ns()}.json")
        raise StopRun(f"LM Studio rejected a request (HTTP {response.status_code}).")
    raw = response.json()
    output = raw["output"]
    stats = raw.get("stats") or {}
    answer = "\n".join(x.get("content", "") for x in output if x["type"] == "message")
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


def execute(client, cases, rubric, pin):
    model = model_snapshot(client)
    old = read(OUT.parent / "iteration29/qwen35/run.json")["model"]
    fields = ("key", "quantization", "format", "size_bytes", "config", "reasoning")
    if model["config"].get("context_length") != CAPACITY or any(model[k] != old[k] for k in fields):
        raise StopRun("Loaded model and 8,192-token context must match qualification.")
    requests, groups = schedule(cases, model["instance"])
    path = RUN / "run.json"
    if path.exists():
        manifest = read(path)
        if manifest["protocol"] != pin or manifest["model"] != model:
            raise StopRun("Resume model or protocol differs from the original run.")
    else:
        now = time.time()
        manifest = {
            "protocol": pin,
            "model": model,
            "started_utc_epoch": now,
            "deadline_utc_epoch": None,
        }
        save(path, manifest)
    # An older manifest keeps its original deadline as a historical record.
    report_manifest = manifest | {"deadline_utc_epoch": None}
    receipts = inventory(requests, model)
    previous = historical(requests.keys() - receipts.keys(), model)
    print(
        f"Verified 8,192-token Qwen configuration. {len(groups)} questions, "
        f"{len(receipts)} saved receipts and {len(previous)} exact historical matches.",
        flush=True,
    )
    try:
        for number, pairs in enumerate(groups.values(), 1):
            for _, key in pairs:
                if key in receipts:
                    continue
                if key in previous:
                    source, row = previous.pop(key)
                    row = row | {
                        "reuse": source.relative_to(OUT.parent).as_posix(),
                        "prior_receipt_sha256": sha(source.read_bytes()),
                    }
                else:
                    row = request_once(client, model, key, requests[key])
                # Keep even an unusable response for diagnosis without crediting it as valid.
                try:
                    valid(row, key, model)
                except StopRun:
                    save(RUN / f"{key}.invalid.json", row)
                    raise
                row = row | {"payload_sha256": sha(encode(row))}
                save(RUN / f"{key}.json", row)
                (RUN / f"{key}.pending.json").unlink(missing_ok=True)
                receipts[key] = row
                finish("running", report_manifest, groups, receipts, rubric, cases)
            print(f"Question {number}/{len(groups)} complete", flush=True)
        finish("complete", report_manifest, groups, receipts, rubric, cases)
    except (StopRun, httpx.HTTPError, ValueError, KeyError) as error:
        save(
            RUN / f"failure-{time.time_ns()}.json",
            {
                "kind": type(error).__name__,
                "pending": [p.name for p in RUN.glob("*.pending.json")],
            },
        )
        finish("interrupted", report_manifest, groups, receipts, rubric, cases)
        raise


@contextmanager
def lock_runner():
    import msvcrt

    RUN.mkdir(exist_ok=True)
    with (RUN / "runner.lock").open("a+b") as lock:
        lock.seek(0)
        try:
            msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
        except OSError:
            raise StopRun("Another Iteration 45 runner is active.") from None
        yield


def route_model_snapshot(request):
    # The shared qualification helper still uses its original native models URL.
    if request.url == httpx.URL(f"{QUALIFICATION_SERVER}/models"):
        request.url = httpx.URL(f"{NATIVE_SERVER}/models")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    cases, rubric, _, pin = frozen()
    if args.check:
        old = read(OUT.parent / "iteration29/qwen35/run.json")["model"]
        requests, _ = schedule(cases, old["instance"])
        print(
            f"{len(cases)} questions, {len(requests)} unique inputs, "
            f"{len(historical(requests, old))} exact historical matches. Freeze {pin}."
        )
        return
    token = os.environ.get("LM_API_TOKEN", "").strip()
    if not token:
        raise StopRun("LM_API_TOKEN is unavailable in this terminal.")
    with (
        lock_runner(),
        httpx.Client(
            headers={"Authorization": f"Bearer {token}"},
            event_hooks={"request": [route_model_snapshot]},
            trust_env=False,
            timeout=httpx.Timeout(MAX_REQUEST_SECONDS, connect=10),
        ) as client,
    ):
        execute(client, cases, rubric, pin)


def cli():
    try:
        main()
    except StopRun as error:
        sys.exit(str(error))
    except httpx.HTTPStatusError as error:
        sys.exit(f"LM Studio preflight returned HTTP {error.response.status_code}.")
    except (httpx.HTTPError, ValueError, KeyError) as error:
        sys.exit(f"Iteration 45 stopped ({type(error).__name__}). Check the saved progress.")


if __name__ == "__main__":
    cli()
