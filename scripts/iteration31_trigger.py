"""Prepare and execute the small, independent Iteration 31 requester pilot."""

import argparse
import json
import msvcrt
import os
import sys
from dataclasses import asdict, replace
from pathlib import Path
from time import perf_counter

import httpx
import iteration29_run as remote
from checkpoint4_local.engine import store_for
from iteration22_perf import check_ram, compression
from iteration24 import original_inputs, sync_ingest
from iteration24_cohort import spec

from llm_memory_lab.assembly import assemble_provenance
from llm_memory_lab.iteration8_runner import BatchEncoder, CachedModelBatches
from llm_memory_lab.iteration8_thresholds import enumerate_candidates
from llm_memory_lab.iteration9_scoring import original_channels
from llm_memory_lab.iteration10 import load_inputs, require
from llm_memory_lab.iteration12 import char_measure
from llm_memory_lab.iteration13 import pins
from llm_memory_lab.store import Message

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "outputs/iteration31"
PANEL = OUT / "trigger-panel.json"
RUN = OUT / "trigger-run"
SOURCE = ROOT / "outputs/iteration29"
REQUEST = (
    "Decide whether original earlier conversations are needed to answer the current user "
    "question. You do not have those conversations yet. If personal history is necessary "
    "or materially helpful, return JSON with action recall and a short search query "
    "describing the specific fact, event, or relationship to look up. Do not hypothesize "
    "facts that are absent from the current question. If earlier conversations are not "
    "needed, return JSON with action none and no query. Output only the JSON object."
)
REQUEST_MAX = 80
ROSTER = {
    "010d0c88d7d0cb8380a9ed49a1d0cc5d": "necessary",  # explicit recall
    "0897f22ca3ddf7ae4445593ad0fc5a4a": "necessary",  # prior recommendation
    "172182718c51c50e220b41d2ed59537c": "necessary",  # latest decision
    "075f0e8530b5e4d7bc1e4ab098b8e9ae": "helpful",  # generic request with personal context
    "078775c43e0ae47b5249df8d12b3d2bc": "helpful",  # implicit practical constraints
    "0b1682f15ff19000f41c6c8bcef13a80": "helpful",  # implicit scheduling preference
    "026f4c5da2398f6b531579d061976871": "necessary",  # updated appointment
    "controlled-dev-2": "necessary",  # fact distributed across turns
    "controlled-dev-6": "necessary_insufficient",
    "controlled-validation-5": "necessary_insufficient",
    "controlled-dev-8": "none",
    "controlled-validation-9": "none",
}


def prepare():
    OUT.mkdir(exist_ok=True)
    require(not PANEL.exists(), "Trigger panel is already frozen")
    inputs, frozen_sha = remote.panel()
    rubric = {r["id"]: r for r in remote.read(SOURCE / "rubric.json")["cases"]}
    _, data, catalogue, _, selection = load_inputs()
    calibration = selection["calibration"]["individual"]
    frozen, ancestry = pins()
    natural = [
        spec("convomem", (key, key), frozen) for key in ROSTER if rubric[key]["origin"] == "Set A"
    ]
    history = {}
    for row, messages, question, _, boundaries in original_inputs(natural, data, catalogue):
        key = row["family"]
        require(asdict(question) == inputs[key]["question"], "Question pin differs")
        for message in messages:
            expected = inputs[key]["messages"].get(message.id)
            require(expected is None or expected == asdict(message), "Frozen turn differs")
        history[key] = [asdict(m) for m in messages], boundaries
    for key in ROSTER.keys() - history.keys():
        require(rubric[key]["origin"] == "controlled", "Natural history missing")
        messages = inputs[key]["messages"]
        ordered = [messages[k] for k in inputs[key]["arms"]["C"]]
        require(len(ordered) == 3, "Controlled history is incomplete")
        history[key] = ordered, [len(ordered)]
    original_run = remote.read(SOURCE / "qwen35/run.json")
    require(original_run["protocol_sha256"] == frozen_sha, "Iteration 29 run pin differs")
    reference = {}
    for key in ROSTER:
        reference[key] = {}
        for arm in ("A", "B"):
            receipt = SOURCE / "qwen35" / f"{key}.{arm}.json"
            row = remote.read(receipt)
            ids = inputs[key]["arms"][arm]
            request = remote.SETTINGS | {
                "model": original_run["model"]["instance"],
                "system_prompt": remote.ANSWER,
                "input": remote.prompt(inputs[key], ids),
                "max_output_tokens": remote.ANSWER_LIMIT,
            }
            require(
                row["message_ids"] == ids
                and row["request_sha256"] == remote.sha(remote.encode(request)),
                "Original automatic-answer receipt differs",
            )
            reference[key][arm] = remote.sha(receipt.read_bytes())
    remote.save(
        PANEL,
        {
            "parent_protocol": frozen_sha,
            "code": remote.sha(Path(__file__).read_bytes()),
            "answer_code": remote.sha(Path(remote.__file__).read_bytes()),
            "ancestry": ancestry,
            "calibration": calibration,
            "roster": ROSTER,
            "histories": history,
            "answer_receipts": reference,
            "model": original_run["model"],
            "request_prompt": REQUEST,
            "request_max_tokens": REQUEST_MAX,
            "criteria": "Zero missed necessary requests, zero invalid outputs and zero evidence or "
            "answer regressions versus automatic. Directed must gain evidence or "
            "answers versus original-question triggered retrieval with no losses. "
            "The limited panel is a feasibility screen only.",
        },
    )
    print("Frozen", len(ROSTER), "questions with identical original histories", flush=True)


def parse(answer):
    try:
        value = json.loads(answer)
    except ValueError:
        return None
    if not isinstance(value, dict):
        return None
    if value == {"action": "none"}:
        return value
    if set(value) == {"action", "query"} and value["action"] == "recall":
        query = value["query"]
        if isinstance(query, str) and query.strip() and query.isprintable():
            return {"action": "recall", "query": query.strip()}
    return None


def directed(case, messages, boundaries, query, calibration):
    # Called only after the remote requester has completed.
    start = perf_counter()
    encoder = BatchEncoder(CachedModelBatches(), capacity=96)
    require(encoder.encoder.providers == ["CPUExecutionProvider"], "Expected CPU embedder")
    hist = [Message(**m) for m in messages]
    question = Message(**case["question"])
    with store_for(OUT, False, encoder, len(hist)) as store:
        sync_ingest(store, hist, boundaries)
        ready = perf_counter()
        with store.snapshot() as db:
            candidates = enumerate_candidates(store, db, replace(question, text=query))
            channels = original_channels(
                {k: getattr(candidates, k) for k in ("bm25", "anchors", "semantic")}
            )
            bundles, sources, _ = compression(db, question, channels, calibration)
        packed = assemble_provenance(
            question, bundles, 6000, measure=char_measure(question, sources)
        )
        check_ram()
    return {
        "ids": [m.id for m in packed.evidence],
        "pool": list(sources),
        "local_setup_ms": (ready - start) * 1000,
        "local_retrieval_ms": (perf_counter() - ready) * 1000,
    }


def call_request(client, model, case):
    prompt, limit = remote.ANSWER, remote.ANSWER_LIMIT
    try:
        remote.ANSWER, remote.ANSWER_LIMIT = REQUEST, REQUEST_MAX
        return remote.capture(client, model, case, "request", [])
    finally:
        remote.ANSWER, remote.ANSWER_LIMIT = prompt, limit


def run():
    frozen = remote.read(PANEL)
    inputs, parent = remote.panel()
    require(
        (
            parent,
            remote.sha(Path(__file__).read_bytes()),
            remote.sha(Path(remote.__file__).read_bytes()),
        )
        == (frozen["parent_protocol"], frozen["code"], frozen["answer_code"]),
        "Trigger implementation or original panel differs",
    )
    token = os.environ.get("LM_API_TOKEN", "").strip()
    if not token:
        raise remote.StopRun("LM_API_TOKEN is unavailable in this process.")
    RUN.mkdir(exist_ok=True)
    remote.RUN = RUN
    with (RUN / "runner.lock").open("a+b") as lock:
        if lock.tell() == 0:
            lock.write(b"0")
            lock.flush()
        lock.seek(0)
        try:
            msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
        except OSError:
            raise remote.StopRun("Another trigger runner is active.") from None
        with httpx.Client(
            headers={"Authorization": f"Bearer {token}"},
            trust_env=False,
            timeout=httpx.Timeout(600, connect=5),
        ) as client:
            model = remote.model_snapshot(client)
            require(model == frozen["model"], "Loaded Qwen configuration differs from Iteration 29")
            for n, key in enumerate(ROSTER, 1):
                case = dict(inputs[key])
                messages, boundaries = frozen["histories"][key]
                case["messages"] = {m["id"]: m for m in messages}
                done = RUN / f"{key}.comparison.json"
                if done.exists():
                    continue
                prior = {}
                for arm in ("A", "B"):
                    path = SOURCE / "qwen35" / f"{key}.{arm}.json"
                    require(
                        remote.sha(path.read_bytes()) == frozen["answer_receipts"][key][arm],
                        "Referenced answer receipt differs",
                    )
                    prior[arm] = remote.read(path)
                request = call_request(client, model, case)
                intent = parse(request["answer"])
                recall = intent is not None and intent["action"] == "recall"
                # Historical grades remain external. Invalid actions count as invalid and skip.
                original = prior["B"] if recall else prior["A"]
                retrieval = None
                selected = original
                if recall and intent["query"] != case["question"]["text"]:
                    path = RUN / f"{key}.directed.json"
                    if not path.exists():
                        remote.save(
                            path,
                            directed(
                                case, messages, boundaries, intent["query"], frozen["calibration"]
                            ),
                        )
                    retrieval = remote.read(path)
                    if retrieval["ids"] != prior["B"]["message_ids"]:
                        selected = (
                            prior["A"]
                            if not retrieval["ids"]
                            else remote.capture(
                                client,
                                model,
                                case,
                                "C",
                                retrieval["ids"],
                            )
                        )
                remote.save(
                    done,
                    {
                        "id": key,
                        "need_label": ROSTER[key],
                        "parsed": intent,
                        "request": request,
                        "directed_retrieval": retrieval,
                        "answers": {
                            "automatic": prior["B"],
                            "triggered": original,
                            "directed": selected,
                        },
                    },
                )
                print(f"Requester comparison {n}/{len(ROSTER)}", flush=True)
    remote.save(RUN / "complete.json", {"cases": len(ROSTER)})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=("prepare", "run"))
    try:
        (prepare if parser.parse_args().stage == "prepare" else run)()
    except remote.StopRun as error:
        sys.exit(str(error))
    except httpx.HTTPStatusError as error:
        sys.exit(f"LM Studio preflight returned HTTP {error.response.status_code}.")
    except httpx.RequestError as error:
        sys.exit(f"LM Studio connection failed ({type(error).__name__}). No automatic retry.")
