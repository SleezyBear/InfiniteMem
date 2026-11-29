"""Adapt source-backed ConvoMem questions and resume frozen retrieval baselines."""

import argparse
from collections import Counter, defaultdict, deque
from dataclasses import asdict, dataclass
from itertools import islice
from pathlib import Path
from random import Random
from time import perf_counter

import psutil

from .external import safe_output, write_json
from .external_data import opaque
from .iteration8 import digest, read
from .iteration8_continue import PREVIOUS, ROOT, serial_hash
from .iteration8_external import normalize
from .iteration8_runner import (
    BatchEncoder,
    CachedModelBatches,
    Checkpoints,
    benchmark_history,
    config_manifest,
)
from .store import Message

SEED = "iteration8-convomem-v1"
MANIFEST = Path("docs/datasets.manifest.json")


@dataclass(frozen=True)
class Candidate:
    source: str
    row: int
    persona: str
    category: str
    question_group: str
    scenario_group: str
    conversations: tuple[str, ...]

    @property
    def key(self):
        return opaque(SEED, self.source, self.row)

    def grouping_keys(self):
        keys = {self.question_group, *self.conversations}
        if self.scenario_group:
            keys.add(self.scenario_group)
        return keys


def verify_question_groups(candidates, selected):
    """Reject chosen questions linked indirectly through any eligible source row."""
    parents = {case.key: case.key for case in candidates}
    seen = {}

    def root(key):
        while key != parents[key]:
            parents[key] = parents[parents[key]]
            key = parents[key]
        return key

    for case in candidates:
        for key in case.grouping_keys():
            earlier = seen.setdefault(key, case.key)
            parents[root(earlier)] = root(case.key)
    chosen = [root(case["key"]) for cohort in selected.values() for case in cohort]
    if len(set(chosen)) != len(chosen):
        raise ValueError("Chosen ConvoMem questions share a transitive question or source group.")


def annotation(row):
    flagged = {i for i, conv in enumerate(row["conversations"]) if conv.get("containsEvidence")}
    matches = defaultdict(list)
    for i, conversation in enumerate(row["conversations"]):
        for j, msg in enumerate(conversation["messages"]):
            matches[msg["speaker"], msg["text"]].append((i, j))
    gold = row["message_evidences"]
    if not gold:
        return "empty_message_annotations", [], flagged
    keys = [(msg["speaker"], msg["text"]) for msg in gold]
    if len(keys) != len(set(keys)):
        return "duplicate_annotations", [], flagged
    if any(not matches[key] for key in keys):
        return "unmatched_exact_annotation", [], flagged
    if any(len(matches[key]) != 1 for key in keys):
        return "ambiguous_exact_annotation", [], flagged
    positions = [matches[key][0] for key in keys]
    if {index for index, _ in positions} != flagged:
        return "message_conversation_disagreement", [], flagged
    if not row["question"].strip():
        return "answer_level_or_empty_question", [], flagged
    return "eligible", positions, flagged


def fingerprint(convo):
    return serial_hash([(msg["speaker"], normalize(msg["text"])) for msg in convo["messages"]])


def sources(verify=True):
    entry = next(d for d in read(MANIFEST)["datasets"] if d["id"] == "convomem")
    files = {file["path"]: file["sha256"] for file in entry["files"]}
    if verify:
        for path, expected in files.items():
            if digest(Path(path)) != expected:
                raise ValueError(f"ConvoMem source differs from release pin: {path}")
    return files, entry["sources"]


def inspect(files):
    parents = {}
    material = {}
    candidates = []
    counts = defaultdict(Counter)
    filler = {}
    all_convos = set()
    flagged_convos = set()

    def root(key):
        while parents[key] != key:
            key = parents[key]
        return key

    def link(persona, pool):
        parents.setdefault(persona, persona)
        for conversation in pool:
            if not conversation["messages"]:
                raise ValueError("Empty ConvoMem conversation.")
            key = fingerprint(conversation)
            all_convos.add(key)
            previous = material.setdefault(key, persona)
            first, second = sorted((root(previous), root(persona)))
            parents[second] = first
            yield key

    for path in sorted(files):
        if "/filler_conversations/" in path:
            persona = Path(path).name[:36]
            filler[persona] = path
            for row in read(Path(path))["evidence_items"]:
                if row.get("personId") not in {None, persona}:
                    raise ValueError("Filler file disagrees with its persona.")
                if row["conversations"]:
                    tuple(link(persona, row["conversations"]))
    for path in sorted(files):
        if "/evidence_questions/" not in path:
            continue
        persona = Path(path).name[:36]
        category = Path(path).parent.parent.name
        for index, row in enumerate(read(Path(path))["evidence_items"]):
            if row.get("personId") != persona:
                raise ValueError(f"Evidence file disagrees with its release path: {path}")
            conversations = tuple(link(persona, row["conversations"]))
            status, _, flagged = annotation(row)
            flagged_convos.update(conversations[i] for i in flagged)
            counts[category]["released"] += 1
            counts[category][status if category != "abstention_evidence" else "abstention"] += 1
            if status != "eligible" or category == "abstention_evidence":
                continue
            description = normalize(row["scenario_description"] or "")
            candidates.append(
                Candidate(
                    path,
                    index,
                    persona,
                    category,
                    opaque(persona, normalize(row["question"])),
                    opaque(persona, description) if description else "",
                    conversations,
                )
            )
    if set(parents) != filler.keys():
        raise ValueError("Evidence and filler cohorts do not cover the same personas.")
    ordered = sorted(candidates, key=lambda case: case.key)
    dedup = set()
    strata = {"A": defaultdict(deque), "B": defaultdict(deque)}
    grouped = Counter()
    for case in ordered:
        keys = case.grouping_keys()
        duplicate = bool(dedup & keys)
        dedup.update(keys)
        if duplicate:
            grouped["correlated_variant_excluded"] += 1
            continue
        component = root(case.persona)
        pop = "AB"[int(opaque(SEED, component), 16) % 2]
        strata[pop][case.persona, case.category].append(case)
        grouped[f"{pop}_eligible_families"] += 1
    selected = {}
    for pop, groups in strata.items():
        remaining = sorted(groups, key=lambda key: opaque(SEED, *key))
        cases = []
        while remaining and len(cases) < 500:
            for key in islice(remaining, 500 - len(cases)):
                cases.append(groups[key].popleft())
            remaining = [key for key in remaining if groups[key]]
        selected[pop] = [
            asdict(case) | {"key": case.key, "component": root(case.persona)} for case in cases
        ]
    verify_question_groups(candidates, selected)
    return (
        selected,
        filler,
        {
            "annotation_status_by_category": counts,
            "grouped": grouped,
            "source_conversations": len(all_convos),
            "flagged_conversations": len(flagged_convos),
            "personas": len(parents),
            "source_components": len({root(p) for p in parents}),
        },
    )


def register(output):
    files, revisions = sources()
    path = output / "convomem-amendment.json"
    original = digest(PREVIOUS / "conversational/external-plan.json")
    if path.exists():
        plan = read(path)
        if (plan["seed"], plan["files"], plan["previous"], plan["policies"]) != (
            SEED,
            files,
            original,
            config_manifest(),
        ):
            raise ValueError("ConvoMem amendment differs from the frozen inputs.")
        return plan, digest(path)
    selected, filler, audit = inspect(files)
    plan = {
        "seed": SEED,
        "previous": original,
        "files": files,
        "revisions": revisions,
        "policies": config_manifest(),
        "assignments": selected,
        "filler": filler,
        "audit": audit,
    }
    write_json(path, plan, pretty=True)
    return read(path), digest(path)


def build(case, row, fillers):
    status, gold, _ = annotation(row)
    if (
        status != "eligible"
        or [fingerprint(conv) for conv in row["conversations"]] != case["conversations"]
    ):
        raise ValueError("ConvoMem evidence no longer matches its frozen identity.")
    original = [(i, conv) for i, conv in enumerate(row["conversations"])]
    rng = Random(opaque(SEED, case["key"], "past-conversations"))
    # All selected filler items come from this persona and carry no operational labels.
    for filler in rng.sample(fillers, 2):
        original.insert(rng.randrange(len(original) + 1), (None, filler))
    turns = []
    mapping = {}
    for position, (source, conv) in enumerate(original):
        thread = opaque(case["key"], position)
        for j, msg in enumerate(conv["messages"]):
            role = {"User": "user", "Assistant": "assistant"}[msg["speaker"]]
            identity = opaque(thread, j)
            turns.append(
                Message(
                    identity,
                    thread,
                    "",
                    role,
                    msg["text"],
                    conv.get("model_name") if role == "assistant" else None,
                )
            )
            if source is not None:
                mapping[source, j] = identity
    question = Message(
        opaque(case["key"], "q"), opaque(case["key"], "thread"), "", "user", row["question"]
    )
    return turns, question, [[mapping[key]] for key in gold]


def run(output, plan, plan_hash, pop, limit):
    done = Checkpoints(output, pop, "convomem", plan_hash)
    encoder = BatchEncoder(CachedModelBatches(), capacity=128)
    count = 0
    start = perf_counter()
    grouped = defaultdict(list)
    for case in plan["assignments"][pop]:
        grouped[case["persona"], case["source"]].append(case)
    current = None
    for (persona, source), cases in sorted(grouped.items()):
        pending = [case for case in cases if not done.completed(case["key"], [case["key"]])]
        if not pending:
            continue
        if current != persona:
            pool = read(Path(plan["filler"][persona]))["evidence_items"][:8]
            fillers = [cv for row in pool for cv in row["conversations"] if cv["messages"]]
            current = persona
        records = read(Path(source))["evidence_items"]
        for case in pending:
            if limit and count >= limit:
                return
            turns, question, groups = build(case, records[case["row"]], fillers)
            score = benchmark_history(output, encoder, turns, question, groups, [], {})
            done.save(case["key"], [case["key"]], {case["key"]: score})
            count += 1
            if count == 1 or count % 50 == 0:
                print(f"Set {pop} ConvoMem: {count} new cases", flush=True)
    memory = psutil.Process().memory_info()
    print(
        f"Set {pop} ConvoMem: {count} new cases in {perf_counter() - start:.1f}s; "
        f"peak working set {getattr(memory, 'peak_wset', None)} bytes.",
        flush=True,
    )


def coverage(output, plan, plan_hash):
    populations = {}
    for pop, cases in plan["assignments"].items():
        done = Checkpoints(output, pop, "convomem", plan_hash)
        completed = [case for case in cases if done.completed(case["key"], [case["key"]])]
        populations[pop] = {
            "registered": len(cases),
            "completed": len(completed),
            "planned_by_category": Counter(case["category"] for case in cases),
            "completed_by_category": Counter(case["category"] for case in completed),
            "personas": len({case["persona"] for case in cases}),
            "components": len({case["component"] for case in cases}),
            "conversations": len({key for case in cases for key in case["conversations"]}),
        }
    result = {"plan": plan_hash, "audit": plan["audit"], "populations": populations}
    write_json(output / "convomem-coverage.json", result, pretty=True)
    import json

    print(json.dumps(result, indent=2))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("plan", "baseline", "coverage"))
    parser.add_argument("--output", type=Path, default=ROOT)
    parser.add_argument("--set", choices=("A", "B"), default="A")
    parser.add_argument("--limit", type=int, default=0)
    args = parser.parse_args()
    if args.limit < 0:
        parser.error("The case limit must be nonnegative.")
    output = safe_output(args.output)
    plan, plan_hash = register(output)
    if args.mode == "baseline":
        run(output, plan, plan_hash, args.set, args.limit)
    else:
        coverage(output, plan, plan_hash)


if __name__ == "__main__":
    main()
