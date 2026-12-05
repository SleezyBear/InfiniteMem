"""Run and resume frozen answering-only Qwen requests for Iteration 38."""

import argparse
import msvcrt
import os
import re
import sys
from pathlib import Path
from time import perf_counter

import httpx
from iteration29_run import (
    ANSWER,
    ANSWER_LIMIT,
    SERVER,
    SETTINGS,
    StopRun,
    encode,
    model_snapshot,
    prompt,
    read,
    save,
    sha,
)

OUT = Path(__file__).resolve().parents[1] / "outputs" / "iteration38"
RUN = OUT / "answers"
CAPACITY = 8192
ARMS = ("compression", "verified_connections", "necessary", "with_background")
HISTORY = ("iteration29/qwen35", "iteration31/trigger-run")


def frozen():
    path = OUT / "protocol.json"
    protocol = read(path)
    checks = {
        OUT / "inputs.json": protocol["inputs_sha256"],
        OUT / "rubric.json": protocol["rubric_sha256"],
        Path(__file__): protocol["runner_sha256"],
        Path(__file__).with_name("iteration29_run.py"): protocol["native_adapter_sha256"],
        OUT.parent / "iteration29/qwen35/run.json": protocol["prior_model_manifest_sha256"],
    }
    for file, expected in checks.items():
        if sha(file.read_bytes()) != expected:
            raise StopRun(f"Frozen checksum differs for {file.name}.")
    if (
        protocol["capacity"],
        protocol["answer_tokens"],
        protocol["settings"],
        protocol["system_prompt"],
        protocol["server"],
    ) != (CAPACITY, ANSWER_LIMIT, SETTINGS, ANSWER, SERVER):
        raise StopRun("Frozen generation settings differ.")
    inputs = read(OUT / "inputs.json")["cases"]
    if len(inputs) != len({x["id"] for x in inputs}) or len(inputs) != protocol["cases"]:
        raise StopRun("Frozen case roster differs.")
    for case in inputs:
        if set(case["arms"]) != set(ARMS):
            raise StopRun("Frozen arm roster differs.")
        for arm, ids in case["arms"].items():
            if (
                len(set(ids)) != len(ids)
                or any(k not in case["messages"] for k in ids)
                or len(prompt(case, ids).encode("utf-8")) > protocol["max_prompt_bytes"]
                or case["serialized_chars"][arm] > protocol["context_chars"]
            ):
                raise StopRun("Frozen history or allowance differs.")
    return inputs, protocol, sha(path.read_bytes())


def schedule(inputs, instance):
    groups = {}
    order = sorted(
        ((case, arm) for case in inputs for arm in ARMS),
        key=lambda pair: sha(encode(["iteration38-order", pair[0]["id"], pair[1]])),
    )
    for case, arm in order:
        request = SETTINGS | {
            "model": instance,
            "system_prompt": ANSWER,
            "input": prompt(case, case["arms"][arm]),
            "max_output_tokens": ANSWER_LIMIT,
        }
        key = sha(encode(request))
        if key not in groups:
            groups[key] = {"request": request, "uses": []}
        groups[key]["uses"].append({"case": case["id"], "arm": arm})
    return groups


def historical(groups, model):
    if model != read(OUT.parent / "iteration29/qwen35/run.json")["model"]:
        return {}
    old = {}
    for directory in HISTORY:
        for p in sorted((OUT.parent / directory).glob("*.json")):
            item = read(p)
            key = item.get("request_sha256")
            if (
                key in groups
                and isinstance(item.get("answer"), str)
                and item.get("arm") != "verifier"
                and item.get("thinking_observed") is False
                and item.get("model_instance_id") == model["instance"]
            ):
                old.setdefault(key, (p, item))
    return old


def valid(row, key, model):
    stats = row.get("stats") or {}
    if (
        row.get("request_sha256") != key
        or row.get("model_instance_id") != model["instance"]
        or row.get("thinking_observed") is not False
        or not isinstance(row.get("answer"), str)
        or not isinstance(stats.get("input_tokens"), int)
        or not 0 < stats["input_tokens"] <= CAPACITY - ANSWER_LIMIT
        or not isinstance(stats.get("total_output_tokens"), int)
        or not 0 <= stats["total_output_tokens"] <= ANSWER_LIMIT
        or stats.get("reasoning_output_tokens", 0) != 0
    ):
        raise StopRun("Completed answer failed identity, reasoning, or token-budget verification.")


def answer(client, model, key, request):
    pending = RUN / f"{key}.pending.json"
    if pending.exists():
        raise StopRun(
            f"Completion unknown for {key[:12]}. Confirm server idleness before recovery."
        )
    save(pending, {"request_sha256": key})
    start = perf_counter()
    response = client.post(f"{SERVER}/chat", json=request)
    elapsed = (perf_counter() - start) * 1000
    if response.status_code >= 400:
        if 400 <= response.status_code < 500 and response.status_code not in (408, 429):
            pending.unlink()
        raise StopRun(f"LM Studio rejected a request (HTTP {response.status_code}).")
    raw = response.json()
    output = raw["output"]
    stats = raw.get("stats") or {}
    text = "\n".join(x.get("content", "") for x in output if x["type"] == "message")
    thinking = bool(
        stats.get("reasoning_output_tokens")
        or any(x["type"] == "reasoning" and x.get("content", "").strip() for x in output)
        or re.search(r"<think>\s*[^<\s]", text, re.I)
    )
    return {
        "request_sha256": key,
        "answer": text,
        "stats": stats,
        "thinking_observed": thinking,
        "model_instance_id": raw.get("model_instance_id"),
        "remote_ms": elapsed,
        "finish_reason": raw.get("stop_reason", raw.get("finish_reason")),
        "output_types": [x["type"] for x in output],
    }


def ballot(inputs, groups, receipts):
    by_id = {x["id"]: x for x in inputs}
    rubric = {x["id"]: x for x in read(OUT / "rubric.json")["cases"]}
    cards, mapping = [], {}
    for key, group in groups.items():
        case_id = group["uses"][0]["case"]
        case = by_id[case_id]
        card_id = sha(encode(["iteration38-blind", key]))[:20]
        mapping[card_id] = {"request_sha256": key, "uses": group["uses"]}
        cards.append(
            {
                "card": card_id,
                "question": case["question"]["text"],
                "answer": receipts[key]["answer"],
                "grading": rubric[case_id]["grade"],
            }
        )
    save(RUN / "blinded-answers.json", sorted(cards, key=lambda x: x["card"]))
    save(RUN / "answer-map.json", mapping)


def execute(client, inputs, protocol, pin):
    model = model_snapshot(client)
    old = read(OUT.parent / "iteration29/qwen35/run.json")["model"]
    if (
        model["config"].get("context_length") != CAPACITY
        or any(model.get(k) != old.get(k) for k in ("key", "quantization", "format", "size_bytes"))
        or model["config"] != old["config"]
    ):
        raise StopRun(
            "Loaded model, settings or 8,192-token context differs from the qualified run."
        )
    manifest = {"protocol": pin, "model": model, "settings": protocol["settings"]}
    path = RUN / "run.json"
    if path.exists() and read(path) != manifest:
        raise StopRun("The resumed run differs from its original settings.")
    if not path.exists():
        save(path, manifest)
    groups = schedule(inputs, model["instance"])
    previous = historical(groups, model)
    receipts = {}
    for i, (key, group) in enumerate(groups.items(), 1):
        path = RUN / f"{key}.json"
        if path.exists():
            row = read(path)
        elif key in previous:
            source, prior = previous[key]
            row = {
                k: prior[k]
                for k in (
                    "request_sha256",
                    "answer",
                    "stats",
                    "thinking_observed",
                    "model_instance_id",
                    "remote_ms",
                )
            } | {
                "reuse": source.relative_to(OUT.parent).as_posix(),
                "prior_receipt_sha256": sha(source.read_bytes()),
            }
            save(path, row)
        else:
            row = answer(client, model, key, group["request"])
            save(path, row)
        valid(row, key, model)
        (RUN / f"{key}.pending.json").unlink(missing_ok=True)
        receipts[key] = row
        print(f"Answer {i}/{len(groups)} verified", flush=True)
    ballot(inputs, groups, receipts)
    save(
        RUN / "complete.json",
        {
            "protocol": pin,
            "cases": len(inputs),
            "conditions": len(inputs) * len(ARMS),
            "unique_requests": len(groups),
            "historical_reuse": sum("reuse" in r for r in receipts.values()),
            "receipts": {k: sha((RUN / f"{k}.json").read_bytes()) for k in receipts},
        },
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--check", action="store_true", help="Verify the freeze without contacting LM Studio"
    )
    args = parser.parse_args()
    inputs, protocol, pin = frozen()
    if args.check:
        instance = read(OUT.parent / "iteration29/qwen35/run.json")["model"]
        groups = schedule(inputs, instance["instance"])
        print(
            f"{len(inputs)} frozen cases, {len(groups)} unique requests, "
            f"{len(historical(groups, instance))} saved exact matches."
        )
        return
    token = os.environ.get("LM_API_TOKEN", "").strip()
    if not token:
        raise StopRun("LM_API_TOKEN is unavailable in this terminal.")
    RUN.mkdir(exist_ok=True)
    with (RUN / "runner.lock").open("a+b") as lock:
        lock.seek(0)
        try:
            msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
        except OSError:
            raise StopRun("An Iteration 38 runner is already active.") from None
        with httpx.Client(
            headers={"Authorization": f"Bearer {token}"},
            trust_env=False,
            timeout=httpx.Timeout(600, connect=10),
        ) as client:
            execute(client, inputs, protocol, pin)


if __name__ == "__main__":
    try:
        main()
    except httpx.HTTPStatusError as error:
        sys.exit(f"LM Studio preflight returned HTTP {error.response.status_code}.")
    except httpx.RequestError as error:
        sys.exit(f"LM Studio connection failed ({type(error).__name__}). No automatic retry.")
    except StopRun as error:
        sys.exit(str(error))
