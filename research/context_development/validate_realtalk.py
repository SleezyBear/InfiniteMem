"""Freeze an exposed-board candidate and score original evidence on REALTALK."""

import argparse
import hashlib
import json
import re
from collections import defaultdict, deque
from pathlib import Path
from urllib.parse import quote
from urllib.request import Request, urlopen

from llm_memory_lab.iteration12 import char_measure
from llm_memory_lab.memory import Source
from llm_memory_lab.store import Message
from research.context_repair.runtime import CAPACITY_RECEIPT
from research.context_repair.tools.compact_tokenizer import CompactCapacity
from research.context_selection.data import digest, read, write
from research.context_selection_phase2.data import OUT as PHASE2
from research.context_selector.data import witnesses

from .data import OUT
from .evaluate import CALIBRATION
from .evaluate_evidence_state import process_board, summarize
from .fixtures import build
from .selector import Model
from .unified import Heads

DEVELOPMENT = (
    OUT / "takeover-personal-qualified-main.json",
    OUT / "takeover-personal-qualified-regressions.json",
)
POLICY = "personal-repack"
REVISION = "48b3ab884a34baf659243d3188df478dd401a70a"
TARGET = 120
ARMS = ("characters", "matched-tokens")
BOARDS = ("archive", "locomo-exposed", "personamem-exposed", "previous", "fresh",
          "crowded", "halumem-early")
LEGACY = (
    "general-witness-verifier.npz", "stock-complete-verifier.npz",
    "stock-complete-topical-verifier.npz", "stock-complete-live-verifier.npz",
)


def verify(lock):
    for file, expected in lock["pins"].items():
        if digest(Path(file)) != expected:
            raise ValueError(f"Frozen input differs at {file}")


def freeze(path, attributed, unbound):
    boards = {}
    for receipt in DEVELOPMENT:
        evaluation = read(receipt)
        if (
            evaluation["model_sha256"] != digest(attributed)
            or digest(unbound) not in evaluation["inputs"].values()
        ):
            raise ValueError(f"The tested model identities differ from {receipt}")
        boards.update(evaluation["boards"])
    for name in BOARDS:
        for arm in ARMS:
            summary = boards[name]["summary"][f"{arm}:{POLICY}"]
            if summary["losses"] or summary["losses_vs_unified"]:
                raise ValueError(f"{name} loses verified evidence in {arm}")
            if summary["new_reply_omissions"] or summary["known_competitor_originals_added"]:
                raise ValueError(f"{name} fails the antecedent or known competitor check in {arm}")
            if name in {"archive", "crowded"} and summary["complete"] != summary["cases"]:
                raise ValueError(f"{name} is incomplete in {arm}")
            if name == "personamem-exposed" and summary["gains"] < 10:
                raise ValueError(f"Development gains below ten in {arm}")
    registered = read(OUT / "unified-final-receipt.json")
    primary = {OUT / f"unified-{name}.npz": value for name, value in registered["models"].items()}
    for model, expected in primary.items():
        if digest(model) != expected:
            raise ValueError(f"The unified artifact changed at {model}")
    code = [
        *Path("research/context_development").glob("*.py"),
        Path("research/context_repair/runtime.py"),
        Path("research/context_repair/tools/compact_tokenizer.py"),
        Path("research/context_repair/tools/token_parts.py"),
        Path("research/context_interaction/tokens.py"),
        Path("research/context_selector/data.py"),
        Path("src/llm_memory_lab/minilm.json"),
        Path("scripts/iteration64_packing.py"),
        *Path(".model-cache/minilm").rglob("*.*"),
    ]
    pins = {
        str(item): digest(item) for item in [
            attributed, unbound, *DEVELOPMENT, *primary, *(OUT / n for n in LEGACY), *code,
            CALIBRATION, CAPACITY_RECEIPT, PHASE2 / "full.npz",
        ]
    }
    write(path, {
        "policy": POLICY,
        "attributed": str(attributed),
        "unbound": str(unbound),
        "pins": pins,
        "capacity": {"characters": 6000, "matched_tokens": 8064},
        "development": {board: boards[board]["summary"] for board in BOARDS},
        "independent_population": {
            "release": "danny911kr/REALTALK",
            "release_revision": REVISION,
            "size": TARGET,
            "sampler": "round-robin by conversation and question category, ordered by SHA-256",
            "eligibility": "distinct questions with all evidence in released original text",
            "source_format": "released speaker prefix followed by the entire released text",
            "gains_per_scope": 10,
            "losses_per_scope": 0,
        },
        "answering_calls": 0,
    })


def acquire(freeze_path, destination):
    lock = read(freeze_path)
    verify(lock)
    revision = lock["independent_population"]["release_revision"]
    project = lock["independent_population"]["release"]

    def get(url):
        request = Request(url, headers={"User-Agent": "InfiniteMem-evaluation"})
        with urlopen(request, timeout=40) as response:
            return response.read()

    root = f"https://api.github.com/repos/{project}"
    tree = json.loads(get(f"{root}/git/trees/{revision}?recursive=1"))
    if tree["truncated"]:
        raise ValueError("Official release tree is truncated")
    files = {
        Path(row["path"]).name: row for row in tree["tree"]
        if re.fullmatch(r"data/Chat_\d+_[^/]+\.json|LICENSE|README\.md", row["path"])
    }
    if len(files) != 12:
        raise ValueError("Expected ten preprocessed histories and two release notices")
    destination.mkdir(parents=True, exist_ok=True)
    checks = {}
    for name, item in sorted(files.items()):
        local = destination / name
        data = local.read_bytes() if local.exists() else get(
            f"https://raw.githubusercontent.com/{project}/{revision}/{quote(item['path'])}"
        )
        blob = hashlib.sha1(f"blob {len(data)}\0".encode() + data).hexdigest()
        if blob != item["sha"] or len(data) != item["size"]:
            raise ValueError(f"Official release hash or size differs for {name}")
        if not local.exists():
            local.write_bytes(data)
        checks[name] = {"source": item["path"], "blob_sha1": blob, "sha256": digest(local)}
    write(destination / "release.json", {
        "origin": project, "revision": revision, "files": checks,
        "first_freeze_sha256": digest(freeze_path),
    })


def turns(raw, prefix):
    sessions = sorted(
        (int(m[1]), name)
        for name in raw if (m := re.fullmatch(r"session_(\d+)", name))
    )
    speakers = list(dict.fromkeys(
        row["speaker"] for _, session in sessions for row in raw[session]
    ))
    if len(speakers) != 2:
        raise ValueError(f"Expected two original speakers in {prefix}")
    originals = []
    locators = {}
    for _, session in sessions:
        for index, item in enumerate(raw[session]):
            original = item.get("clean_text", item.get("text"))
            if not isinstance(original, str) or not original.strip():
                continue
            label = item.get("dia_id")
            identity = f"{prefix}:{session}:{index}"
            if label:
                if label in locators:
                    raise ValueError(f"Ambiguous evidence locator in {prefix}")
                locators[label] = identity
            speaker = item["speaker"]
            user = speaker == speakers[0]
            originals.append({
                "id": identity,
                "conversation_id": f"{prefix}:{session}",
                "timestamp": raw[f"{session}_date_time"],
                "role": "user" if user else "assistant",
                "text": f"{speaker}: {original}",
                "model": None if user else f"human speaker: {speaker}",
                "reply_to": None,
            })
    return originals, locators


def evidence_ids(values):
    result = []
    for value in values:
        if not isinstance(value, str):
            return ()
        normalized = value.strip().rstrip(".")
        if not normalized:
            continue
        parts = re.split(r"[;,]\s*", normalized)
        if any(re.fullmatch(r"D\d+:\d+", part.strip()) is None for part in parts):
            return ()
        result.extend(part.strip() for part in parts)
    return result


def sample(release):
    groups = defaultdict(list)
    totals = defaultdict(int)
    hashes = {}
    for source in sorted(release.glob("Chat_*.json")):
        hashes[source.name] = digest(source)
        raw = read(source)
        prefix = f"realtalk:{source.stem}"
        originals, locators = turns(raw.get("conversation", raw), prefix)
        same_question = {}
        for ordinal, question in enumerate(raw["qa"]):
            totals["release_questions"] += 1
            evidence = question.get("evidence")
            if not isinstance(evidence, list) or not evidence:
                totals["missing_evidence_annotations"] += 1
                continue
            evidence = evidence_ids(evidence)
            if not evidence or any(locator not in locators for locator in evidence):
                totals["evidence_unavailable_as_original_text"] += 1
                continue
            text = question["question"]
            identity = f"{prefix}:q:{ordinal}"
            # Repeated identical requests count once. Preserve all annotated requirements.
            group = set(locators[locator] for locator in evidence)
            if text in same_question:
                same_question[text]["witness"].update(group)
                totals["duplicate_requests"] += 1
                continue
            same_question[text] = {
                "case_id": identity, "family": prefix, "history": originals, "witness": group,
                "cohort": "REALTALK", "category": str(question["category"]),
                "question": {
                    "id": identity, "conversation_id": prefix, "timestamp": "",
                    "role": "user", "text": text,
                },
            }
        for item in same_question.values():
            item["groups"] = [[identity] for identity in sorted(item.pop("witness"))]
            groups[(prefix, item["category"])].append(item)
            totals["eligible_distinct_requests"] += 1
    if len(hashes) != 10 or totals["eligible_distinct_requests"] < TARGET:
        raise ValueError(f"REALTALK requires ten released conversations and 120 eligible cases. "
                         f"Found {len(hashes)} conversations and {dict(totals)}.")
    ready = [
        deque(sorted(groups[key], key=lambda c: hashlib.sha256(c["case_id"].encode()).digest()))
        for key in sorted(groups)
    ]
    selected, prompts = [], set()
    while len(selected) < TARGET and any(ready):
        for group in ready:
            if group and len(selected) < TARGET:
                case = group.popleft()
                normalized = " ".join(case["question"]["text"].casefold().split())
                if normalized not in prompts:
                    selected.append(case)
                    prompts.add(normalized)
    if len(selected) != TARGET:
        raise ValueError(f"Only {len(selected)} distinct eligible evaluation questions remain")
    return selected, dict(totals), hashes


def feasibility(cases, capacity):
    trials = []
    for case in cases:
        question = Message(**case["question"])
        pool = {
            row["id"]: Source(i, Message(**row)) for i, row in enumerate(case["history"], 1)
        }
        measure = char_measure(question, pool)
        minimum = {"characters": [], "matched-tokens": []}
        for group in witnesses(case):
            minimum["characters"].append(measure(group))
            minimum["matched-tokens"].append(capacity.exact(question, pool, group))
        costs = {arm: min(values) for arm, values in minimum.items()}
        trials.append({"id": case["case_id"], **costs})
    return trials


def evaluate(freeze_path, release, output, schema_amendment):
    lock = read(freeze_path)
    if schema_amendment is not None:
        amendment = read(schema_amendment)
        reader = str(Path("research/context_development/validate_realtalk.py"))
        if (amendment["freeze_sha256"] != digest(freeze_path)
                or amendment["old_reader_sha256"] != lock["pins"][reader]):
            raise ValueError("The reader amendment names a different freeze")
        lock["pins"][reader] = amendment["reader_sha256"]
    verify(lock)
    manifest = read(release / "release.json")
    if (manifest["revision"] != lock["independent_population"]["release_revision"]
            or manifest["first_freeze_sha256"] != digest(freeze_path)):
        raise ValueError("The release was acquired under a different freeze")
    verify({"pins": {str(release / name): details["sha256"]
                     for name, details in manifest["files"].items()}})
    cases_path = output.with_suffix(".cases.json")
    inventory = output.with_suffix(".population.json")
    if inventory.exists():
        readout = read(inventory)
        if (
            readout["freeze_sha256"] != digest(freeze_path)
            or readout["cases_sha256"] != digest(cases_path)
        ):
            raise ValueError("The existing evaluation population differs from the freeze")
    else:
        cases, eligibility, source_hashes = sample(release)
        write(cases_path, cases)
        readout = {
            "freeze_sha256": digest(freeze_path), "cases_sha256": digest(cases_path),
            "schema_amendment_sha256": digest(schema_amendment) if schema_amendment else None,
            "eligibility": eligibility, "source_hashes": source_hashes,
            "selected": len(cases),
        }
        write(inventory, readout)
    fixtures = output.with_suffix(".fixtures.jsonl")
    build(cases_path, fixtures, reuse_history=True)
    # Read-through caches are isolated with the evaluation artifacts.
    tokens = output.with_suffix(".tokens.sqlite3")
    pooled = output.with_suffix(".pooled.sqlite3")
    tokens.touch(exist_ok=True)
    pooled.touch(exist_ok=True)
    capacity = CompactCapacity()
    feasible = feasibility(read(cases_path), capacity)
    records = list(process_board(
        (cases_path, fixtures, output.with_suffix(".semantic.npz"), tokens, pooled),
        capacity,
        heads=Heads.load(), candidate=Model.load(Path(lock["attributed"])),
        removal_model=Model.load(Path(lock["unbound"])), method=POLICY,
    ))
    summary = summarize(records)
    passed = all(
        summary[f"{arm}:{POLICY}"]["cases"] == TARGET
        and summary[f"{arm}:{POLICY}"]["gains"] >= 10
        and summary[f"{arm}:{POLICY}"]["losses"] == 0
        for arm in ARMS
    )
    write(output, {
        "frozen_candidate": digest(freeze_path),
        "population": readout,
        "summary": summary,
        "passed": passed,
        "records": records,
        "witness_capacity": feasible,
        "answering_calls": 0,
    })
    print(json.dumps({"passed": passed, "summary": summary}, indent=2), flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    sealing = commands.add_parser("freeze")
    sealing.add_argument("--output", type=Path, required=True)
    sealing.add_argument("--attributed", type=Path, required=True)
    sealing.add_argument("--unbound", type=Path, required=True)
    download = commands.add_parser("acquire")
    download.add_argument("--freeze", type=Path, required=True)
    download.add_argument("--destination", type=Path, required=True)
    running = commands.add_parser("evaluate")
    running.add_argument("--freeze", type=Path, required=True)
    running.add_argument("--release", type=Path, required=True)
    running.add_argument("--output", type=Path, required=True)
    running.add_argument("--schema-amendment", type=Path)
    args = parser.parse_args()
    if getattr(args, "output", None) is not None and args.output.exists():
        parser.error("The requested receipt already exists")
    if args.command == "freeze":
        freeze(args.output, args.attributed, args.unbound)
    elif args.command == "acquire":
        acquire(args.freeze, args.destination)
    else:
        evaluate(args.freeze, args.release, args.output, args.schema_amendment)


if __name__ == "__main__":
    main()
