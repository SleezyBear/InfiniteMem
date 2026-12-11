"""Prospective original-evidence evaluation on the author-released QAConv test split."""

import argparse
import json
import re
from collections import Counter, defaultdict, deque
from hashlib import sha1, sha256
from pathlib import Path, PurePosixPath
from urllib.request import Request, urlopen
from zipfile import ZipFile

from llm_memory_lab.memory import Source, _serialize
from llm_memory_lab.store import Message
from research.context_repair.runtime import CAPACITY_RECEIPT
from research.context_repair.tools.count_only_qwen import DEFAULT, CountOnlyCapacity
from research.context_selection.data import digest, read, write

from .audit_live_continuation import live_records
from .data import OUT
from .evaluate_evidence_state import ARMS, summarize
from .validate_realtalk import LEGACY, feasibility, verify

PROJECT = "salesforce/QAConv"
REVISION = "b1f140c39580dd4dadb4ecd35e9a247a90016407"
FILES = {
    "dataset/QAConv-V1.1.zip": (26889018, "e2e66cecfafe6347a8033a2dddc96e3af41773a2"),
    "LICENSE.txt": (1483, "0ece690c012abe30c3bec9b03510f0d894de87ca"),
}
TARGET = 120
HELD_OUT_POLICY = "continuation"
ASSETS = ("tst.json", "article_full.json", "article_segment.json")
PUBLISHED_SCHEMA_EXAMPLE = "tst-0"


def freeze(path, candidate, attributed, keep, boards, preserve, live_boards, profiles,
           verification):
    required = {"archive": 46, "previous": 18, "fresh": 18, "crowded": 8}
    observed = {}
    candidate_hash, keeper_hash = digest(candidate), digest(keep)
    for board in boards:
        receipt = read(board)
        correct_model = receipt["model_sha256"] == candidate_hash
        correct_removal = keeper_hash in receipt["inputs"].values()
        if not correct_model or not correct_removal:
            raise ValueError(f"Development receipt {board} uses different model files")
        observed.update(receipt["boards"])
    for name in (*required, "locomo-exposed", "personamem-exposed", "halumem-early"):
        board = observed[name]
        for arm in ARMS:
            metric = board["summary"][f"{arm}:{HELD_OUT_POLICY}"]
            if (metric["losses"] or metric["losses_vs_unified"] or metric["new_reply_omissions"]
                    or metric["known_competitor_originals_added"]):
                raise ValueError(f"Development preservation failed on {name} {arm}")
            if name in required and metric["complete"] != required[name]:
                raise ValueError(f"Incomplete regression board {name} {arm}")
            if name == "personamem-exposed" and metric["gains"] < 10:
                raise ValueError(f"Development gain requirement failed in {arm}")
            if any(r["policy"] == HELD_OUT_POLICY and r["arm"] == arm
                   and r["incumbent_complete"] and not r["complete"] for r in board["records"]):
                raise ValueError(f"Previously verified recovery lost on {name} {arm}")
    live = {}
    for receipt_path in live_boards:
        receipt = read(receipt_path)
        verify(receipt)
        if not {candidate_hash, digest(attributed), keeper_hash} <= set(receipt["pins"].values()):
            raise ValueError(f"Live audit uses a different candidate at {receipt_path}")
        live[receipt["board"]] = receipt
    prior = {}
    for receipt_path in preserve:
        prior.update(read(receipt_path)["boards"])
    for name, fixture in observed.items():
        # Archived human/human records include assistant-role turns with no model
        # identifier. Their exact historical serialization is exercised in replay.
        if name == "archive" and name not in live:
            continue
        if name not in live:
            raise ValueError(f"Missing live deployment audit on {name}")
        for arm in ARMS:
            metric = live[name]["summary"][f"{arm}:{HELD_OUT_POLICY}"]
            actual = {r["id"]: r for r in live[name]["records"]
                      if r["policy"] == HELD_OUT_POLICY and r["arm"] == arm}
            registered = {r["id"] for r in fixture["records"]
                          if r["policy"] == HELD_OUT_POLICY and r["arm"] == arm}
            verified = {r["id"] for r in prior[name]["records"]
                        if r["policy"] == "episode-repairs" and r["arm"] == arm and r["complete"]}
            if (actual.keys() != registered or metric["losses"] or metric["losses_vs_unified"]
                    or metric["known_competitor_originals_added"] or metric["new_reply_omissions"]
                    or any(not actual[i]["complete"] for i in verified)):
                raise ValueError(f"Live deployment does not preserve the scored result on {name}")
            if name == "personamem-exposed" and metric["gains"] < 10:
                raise ValueError(f"Live development gain requirement failed in {arm}")
    discovery = [r for r in live["locomo-exposed"]["records"]
                 if r["policy"] == HELD_OUT_POLICY and r["gains"]
                 and set(r["essential_source_gains"]) & set(r["outside_routed_originals"])]
    if not discovery:
        raise ValueError("The live candidate has no complete gain from newly discovered evidence")
    measured = set()
    for receipt_path in profiles:
        receipt = read(receipt_path)
        verify(receipt)
        arm = receipt["arm"]
        if (receipt["histories"] < 25_000 or len(receipt["rows"]) < 30
                or not receipt["linked_append_visible"]
                or receipt["memory"]["peak_working_set_bytes"] >= 500_000_000
                or not {candidate_hash, keeper_hash, digest(attributed)}
                <= set(receipt["pins"].values())):
            raise ValueError(f"Current CPU profile does not qualify for freeze at {receipt_path}")
        measured.add(arm)
    if measured != set(ARMS):
        raise ValueError("Need a complete profile for both allowances")
    code = sorted(Path("research/context_development").glob("*.py"))
    config = [
        CAPACITY_RECEIPT, Path("outputs/iteration9/selection.json"),
        Path("outputs/context-selection-phase2/full.npz"), Path("src/llm_memory_lab/minilm.json"),
        Path("scripts/iteration64_packing.py"), Path("research/context_repair/runtime.py"),
        Path("research/context_repair/tools/count_only_qwen.py"),
        Path("research/context_repair/tools/token_parts.py"),
        Path("outputs/context-selection-repair/qwen-tokenizer-pin.json"),
    ]
    heads = [OUT / f"unified-{name}.npz" for name in ("witness", "complete", "remove", "stock")]
    legacy = [OUT / name for name in LEGACY]
    for verified in verification:
        document = read(verified)
        if "pins" in document:
            verify(document)
    pins = [candidate, attributed, keep, *boards, *preserve, *live_boards, *profiles,
            *verification, *code, *config, *heads, *legacy]
    write(path, {
        "pins": {str(p): digest(p) for p in pins}, "origin": PROJECT, "revision": REVISION,
        "candidate": str(candidate), "attributed": str(attributed), "keep": str(keep),
        "method": HELD_OUT_POLICY, "target": TARGET, "capacities": [6000, 8064],
        "witness": "question-specific original groups verified before scoring",
        "inclusion": "human-authored item with a single natural history above both allowances",
        "sampling": "SHA-256 round-robin across domains with distinct question and history IDs",
        "threshold": {"gains": 10, "losses": 0}, "answering_calls": 0,
    })


def acquire(lockfile, destination):
    lock = read(lockfile)
    verify(lock)
    if (lock["origin"], lock["revision"]) != (PROJECT, REVISION):
        raise ValueError("Release identity differs from the frozen population")
    destination.mkdir(parents=True, exist_ok=True)
    pins = {}
    for relative, (size, blob) in FILES.items():
        path = destination / PurePosixPath(relative).name
        if path.exists():
            contents = path.read_bytes()
        else:
            url = f"https://raw.githubusercontent.com/{PROJECT}/{REVISION}/{relative}"
            request = Request(url, headers={"User-Agent": "InfiniteMem-evaluation"})
            with urlopen(request, timeout=90) as stream:
                contents = stream.read()
        observed = sha1(f"blob {len(contents)}\0".encode() + contents).hexdigest()
        if observed != blob or len(contents) != size:
            raise ValueError(f"Git blob differs at {relative}")
        if not path.exists():
            path.write_bytes(contents)
        pins[str(path)] = digest(path)
    write(destination / "release.json", {"freeze_sha256": digest(lockfile), "pins": pins})


def load(zip_path):
    with ZipFile(zip_path) as archive:
        filenames = defaultdict(list)
        for item in archive.namelist():
            filenames[PurePosixPath(item).name].append(item)
        if any(len(filenames[name]) != 1 for name in ASSETS):
            raise ValueError("Expected one copy of each registered QAConv input file")
        return tuple(json.loads(archive.read(filenames[name][0])) for name in ASSETS)


def normalized(text):
    return " ".join(re.findall(r"\w+", text.casefold()))


def originals(published, family):
    first = published[0]["speaker"]
    return [
        {"id": f"{family}:{m['id']}", "conversation_id": family, "timestamp": "",
         "role": "user" if m["speaker"] == first else "assistant",
         "model": None if m["speaker"] == first else f"human speaker: {m['speaker']}",
         "text": f"{m['speaker']}: {m['text']}", "reply_to": None}
        for m in published if m["text"].strip()
    ]


def source_candidates(test, articles, segments, capacity=None):
    strata, totals = defaultdict(list), Counter()
    above_allowance = {}
    for row in test:
        totals["test_items"] += 1
        if row["id"] == PUBLISHED_SCHEMA_EXAMPLE:
            totals["previously_viewed_examples"] += 1
            continue
        question = row["question"]
        aliases = row["answers"]
        pairs = row["article_full_id"]
        if (row["QG"] is not False or not normalized(question) or len(pairs) != 1 or not aliases
                or all(normalized(a) in {"", "unanswerable", "no answer"} for a in aliases)):
            totals["ineligible_question_source_or_label"] += 1
            continue
        article = pairs[0]
        published = articles.get(article)
        segment = segments.get(row["article_segment_id"], {}).get("seg_dialog", ())
        if not published or not segment:
            totals["missing_source_annotation"] += 1
            continue
        lookup = {m["id"]: m for m in published}
        if len(lookup) != len(published) or any(lookup.get(m["id"]) != m for m in segment):
            totals["ambiguous_original_mapping"] += 1
            continue
        if any(not m["text"].strip() for m in segment):
            totals["missing_original_text"] += 1
            continue
        identity = f"qaconv:{row['id']}"
        prefix = f"qaconv:{article}"
        if capacity is not None and article not in above_allowance:
            history = [Message(**m) for m in originals(published, prefix)]
            sources = {m.id: Source(i, m) for i, m in enumerate(history)}
            query = Message("qaconv-history-size", prefix, "", "user", "")
            # Select for the full conversation's size before reviewing questions
            # or running any selector.
            above_allowance[article] = len(_serialize(query, sources)[1]) > 6000 and (
                capacity.exact(query, sources, sources) > capacity.limit
            )
        if capacity is not None and not above_allowance[article]:
            totals["history_within_an_allowance"] += 1
            continue
        domain = row["article_segment_id"].split("-", 1)[0]
        strata[domain].append({
            "case_id": identity, "family": prefix, "turns": published, "category": domain,
            "question": question, "answers": aliases, "segment_ids": [m["id"] for m in segment],
        })
        totals["eligible"] += 1
    queues = [deque(sorted(strata[k], key=lambda c: sha256(c["case_id"].encode()).digest()))
              for k in sorted(strata)]
    ordered = []
    while any(queues):
        for queue in queues:
            if queue:
                ordered.append(queue.popleft())
    return ordered, totals


def sample(ordered, reviews):
    picked, families, prompts = [], set(), set()
    for candidate in ordered:
        identity, family = candidate["case_id"], candidate["family"]
        prompt = normalized(candidate["question"])
        if family in families or prompt in prompts:
            continue
        review = reviews.get(identity)
        if review is None or not review.get("reason", "").strip():
            raise ValueError(f"Missing source-only evidence review for {identity}")
        if not review["groups"]:
            continue
        published = [m for m in candidate["turns"] if m["text"].strip()]
        source_ids = {m["id"] for m in published}
        if any(not group or not set(group) <= source_ids for group in review["groups"]):
            raise ValueError(f"Evidence review has an invalid original for {identity}")
        picked.append({
            "case_id": identity, "family": family, "history": originals(published, family),
            "alternatives": [[f"{family}:{i}" for i in group] for group in review["groups"]],
            "category": candidate["category"],
            "question": {"id": identity, "conversation_id": family, "timestamp": "",
                         "role": "user", "text": candidate["question"]},
        })
        families.add(family)
        prompts.add(prompt)
        if len(picked) == TARGET:
            return picked
    raise ValueError(f"Only {len(picked)} reviewed independent histories for {TARGET} cases")


def verified_release(freeze_path, release):
    lock = read(freeze_path)
    verify(lock)
    downloaded = read(release / "release.json")
    verify(downloaded)
    if downloaded["freeze_sha256"] != digest(freeze_path):
        raise ValueError("Release custody differs from the candidate freeze")
    return lock, downloaded


def evaluate(freeze_path, release, annotations, output):
    lock, downloaded = verified_release(freeze_path, release)
    reviews = read(annotations)
    verify(reviews)
    if (reviews["freeze_sha256"], reviews["release_sha256"]) != (
        digest(freeze_path), digest(release / "release.json")
    ):
        raise ValueError("Source evidence reviews do not match the registered release")
    population = output.with_suffix(".population.json")
    cases = output.with_suffix(".cases.json")
    capacity = CountOnlyCapacity(DEFAULT.with_name("qwen-count-only-mapped"))
    if population.exists():
        pinned = read(population)
        verify(pinned)
        if pinned["freeze_sha256"] != digest(freeze_path):
            raise ValueError("Previously materialized population differs from the freeze")
        parsed = read(cases)
    else:
        ordered, stats = source_candidates(*load(release / "QAConv-V1.1.zip"), capacity=capacity)
        parsed = sample(ordered, reviews["cases"])
        write(cases, parsed)
        pinned = {"pins": {str(p): digest(p) for p in (cases, annotations)},
                  "freeze_sha256": digest(freeze_path), "release": downloaded,
                  "eligibility": stats, "cases": len(parsed),
                  "domains": Counter(c["category"] for c in parsed)}
        write(population, pinned)
    paths = [Path(lock[k]) for k in ("attributed", "keep", "candidate")]
    records = list(live_records(parsed, capacity, paths, None))
    summary = summarize(records)
    passed = all(summary[f"{arm}:{HELD_OUT_POLICY}"]["gains"] >= 10
                 and summary[f"{arm}:{HELD_OUT_POLICY}"]["losses"] == 0
                 and summary[f"{arm}:{HELD_OUT_POLICY}"]["cases"] == TARGET for arm in ARMS)
    write(output, {
        "passed": passed, "freeze_sha256": digest(freeze_path), "population": pinned,
        "summary": summary, "records": records, "witness_capacity": feasibility(parsed, capacity),
        "answering_calls": 0,
    })
    print(json.dumps({"passed": passed, "summary": summary}), flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)
    registration = commands.add_parser("freeze")
    registration.add_argument("--output", type=Path, required=True)
    registration.add_argument("--model", type=Path, required=True)
    registration.add_argument("--attributed", type=Path, required=True)
    registration.add_argument("--keep", type=Path, required=True)
    registration.add_argument("--boards", nargs="+", type=Path, required=True)
    registration.add_argument("--preserve", nargs="+", type=Path, required=True)
    registration.add_argument("--live-boards", nargs="+", type=Path, required=True)
    registration.add_argument("--profiles", nargs="+", type=Path, required=True)
    registration.add_argument("--verification", nargs="+", type=Path, default=())
    for action in ("acquire", "source-review", "evaluate"):
        command = commands.add_parser(action)
        command.add_argument("--freeze", type=Path, required=True)
        command.add_argument("--release", type=Path, required=True)
        if action != "acquire":
            command.add_argument("--output", type=Path, required=True)
        if action == "evaluate":
            command.add_argument("--annotations", type=Path, required=True)
    args = parser.parse_args()
    if getattr(args, "output", None) is not None and args.output.exists():
        parser.error("Choose a fresh receipt path")
    if args.action == "freeze":
        freeze(args.output, args.model, args.attributed, args.keep, args.boards,
               args.preserve, args.live_boards, args.profiles, args.verification)
    elif args.action == "acquire":
        acquire(args.freeze, args.release)
    elif args.action == "source-review":
        verified_release(args.freeze, args.release)
        capacity = CountOnlyCapacity(DEFAULT.with_name("qwen-count-only-mapped"))
        files = load(args.release / "QAConv-V1.1.zip")
        ordered, stats = source_candidates(*files, capacity=capacity)
        write(args.output, {"order": [r["case_id"] for r in ordered], "eligibility": stats,
                            "freeze_sha256": digest(args.freeze),
                            "release_sha256": digest(args.release / "release.json")})
    else:
        evaluate(args.freeze, args.release, args.annotations, args.output)


if __name__ == "__main__":
    main()
