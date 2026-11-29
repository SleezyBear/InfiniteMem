"""Plan grouped RUMBA and LUFY tracks and replay fixed lexical baselines on Set A."""

import argparse
import json
from bisect import bisect_left
from collections import Counter, defaultdict
from dataclasses import asdict, dataclass, replace
from datetime import datetime
from pathlib import Path
from tempfile import TemporaryDirectory

from .assembly import assemble_provenance
from .external import safe_output, write_json
from .external_data import ExternalStore, opaque, pinned_file
from .iteration8 import CONFIGS, digest, read
from .replay import retrieve_trace
from .store import Message

VERSION = "iteration8-external-v2"
SPLIT_SEED = "iteration8-external-v1"
POLICIES = {name: value for name, value in CONFIGS.items() if name.startswith("bm25-")}


@dataclass(frozen=True)
class Query:
    question: Message
    scope: int
    gold: frozenset
    status: str


@dataclass
class Dialogue:
    dataset: str
    participant: str
    identity: str
    messages: list
    sessions: dict
    queries: list


def rows(path):
    with path.open(encoding="utf-8-sig") as source:
        for line in source:
            yield json.loads(line)


def normalize(text):
    return " ".join(text.casefold().split())


def mark_repetitions(dialogue):
    seen = set()
    for index in sorted(range(len(dialogue.queries)), key=lambda i: dialogue.queries[i].scope):
        case = dialogue.queries[index]
        if case.status != "eligible":
            continue
        text = normalize(case.question.text)
        if text in seen:
            dialogue.queries[index] = replace(case, status="duplicate_question_in_dialogue")
        seen.add(text)


def rumba_rows(path):
    return rumba_dialogues_from_records(rows(path))


def rumba_dialogues_from_records(records):
    grouped = {}
    chronology = {}
    for row in records:
        key = row["conversation_idx"]
        participant = opaque(SPLIT_SEED, "rumba", row["user_id"])
        dialogue_id = opaque(SPLIT_SEED, "rumba", key)
        source = row["conversation"]
        if key not in grouped:
            grouped[key] = (
                participant,
                source,
                Dialogue("rumba", participant, dialogue_id, [], {}, []),
            )
        owner, saved, dialogue = grouped[key]
        if owner != participant or saved != source:
            raise ValueError(f"RUMBA source changes within dialogue {dialogue_id}.")
        if key not in chronology:
            timestamps = []
            for session in sorted(
                source, key=lambda row: datetime.fromisoformat(row["session_datetime"])
            ):
                session_id = opaque(dialogue_id, str(session["session_idx"]))
                for index, turn in enumerate(session["conversation"]):
                    message = Message(
                        opaque(session_id, index),
                        session_id,
                        session["session_datetime"],
                        turn["role"],
                        turn["message"],
                    )
                    dialogue.messages.append(message)
                    dialogue.sessions[message.id] = session_id
                    timestamps.append(datetime.fromisoformat(message.timestamp))
            if len(dialogue.messages) != len(dialogue.sessions):
                raise ValueError(f"Ambiguous RUMBA session or turn IDs in {dialogue_id}.")
            chronology[key] = timestamps
        cutoff = datetime.fromisoformat(row["question_date"])
        scope = bisect_left(chronology[key], cutoff)
        present = {dialogue.sessions[turn.id] for turn in dialogue.messages[:scope]}
        gold = frozenset(opaque(dialogue_id, str(ref)) for ref in row["evidence"])
        status = "eligible" if gold and gold <= present else "missing_or_outside_history"
        question = Message(
            opaque(dialogue_id, "qa", row["id"]),
            opaque(dialogue_id, "held-out"),
            row["question_date"],
            "user",
            row["question"],
        )
        dialogue.queries.append(Query(question, scope, gold, status))
    dialogues = [dialogue for _, _, dialogue in grouped.values()]
    for dialogue in dialogues:
        mark_repetitions(dialogue)
    return dialogues


def lufy_rows(turns, qa):
    dialogues = {}
    original_ids = defaultdict(lambda: defaultdict(list))
    for index, row in enumerate(rows(turns)):
        participant = opaque(SPLIT_SEED, "lufy", row["user_name"])
        key = participant, row["conversation_id"]
        identity = opaque(*key)
        dialogue = dialogues.setdefault(key, Dialogue("lufy", participant, identity, [], {}, []))
        if row["role"] == "system":
            continue
        # Keep release order within the linked conversation. A missing date stays null-like.
        turn = Message(
            opaque(identity, index),
            identity,
            row["conversation_date"] or "",
            row["role"],
            row["content"],
        )
        dialogue.messages.append(turn)
        dialogue.sessions[turn.id] = identity
        original_ids[key][str(row["turn_id"])].append(turn.id)
    for index, row in enumerate(rows(qa)):
        key = opaque(SPLIT_SEED, "lufy", row["user_name"]), row["conversation_id"]
        dialogue = dialogues[key]
        references = [original_ids[key][str(ref)] for ref in row["evidence_turn_ids"]]
        gold = frozenset(ids[0] for ids in references if len(ids) == 1)
        status = (
            "eligible"
            if references and all(len(ids) == 1 for ids in references)
            else "missing_or_ambiguous_turn"
        )
        question = Message(
            opaque(dialogue.identity, "qa", index),
            opaque(dialogue.identity, "held-out"),
            row["conversation_date"] or "",
            "user",
            row["question"],
        )
        dialogue.queries.append(Query(question, len(dialogue.messages), gold, status))
    return list(dialogues.values())


def partition(dialogues):
    parents = {dialogue.participant: dialogue.participant for dialogue in dialogues}
    seen = {}

    def root(identity):
        while parents[identity] != identity:
            identity = parents[identity]
        return identity

    for dialogue in dialogues:
        sessions = defaultdict(list)
        for turn in dialogue.messages:
            text = normalize(turn.text)
            sessions[dialogue.sessions[turn.id]].append(text)
        material = {"\n".join(texts) for texts in sessions.values()}
        material.update(text for texts in sessions.values() for text in texts if len(text) >= 160)
        for text in material:
            if text:
                prior = seen.setdefault(opaque(text), dialogue.participant)
                first, second = sorted((root(prior), root(dialogue.participant)))
                parents[second] = first
    return {
        dialogue.identity: (
            root(dialogue.participant),
            "A"
            if int(opaque(SPLIT_SEED, "split", root(dialogue.participant)), 16) % 2 == 0
            else "B",
        )
        for dialogue in dialogues
    }


def plan(output, dialogues, pins):
    splits = partition(dialogues)
    assignments = {}
    seen_questions = set()
    for dialogue in dialogues:
        component, population = splits[dialogue.identity]
        questions = {}
        for case in dialogue.queries:
            identity = case.question.id
            if identity in seen_questions:
                raise ValueError(f"Duplicate question identity {identity}.")
            seen_questions.add(identity)
            questions[identity] = case.status
        assignments[dialogue.identity] = {
            "source": dialogue.dataset,
            "participant": dialogue.participant,
            "component": component,
            "set": population,
            "questions": questions,
        }
    value = {
        "version": VERSION,
        "split_seed": SPLIT_SEED,
        "pins": pins,
        "policies": {name: asdict(config) for name, config in POLICIES.items()},
        "assignments": assignments,
        "nolima": {"source": "nolima", "set": "B", "status": "reserved_document_track"},
    }
    path = output / "external-plan.json"
    if path.exists() and read(path) != value:
        raise ValueError("External population assignments changed. Use a new output directory.")
    if not path.exists():
        write_json(path, value, pretty=True)
    return value, digest(path)


def evaluate(output, dialogue, plan_digest):
    path = output / "external" / dialogue.dataset / f"{dialogue.identity}.json"
    if path.exists():
        return
    cases = sorted(
        (case for case in dialogue.queries if case.status == "eligible"),
        key=lambda case: case.scope,
    )
    checkpoints = {}
    with TemporaryDirectory(dir=output) as temp:
        store = ExternalStore(Path(temp) / "external.sqlite3")
        cursor = 0
        for case in cases:
            if case.scope > cursor:
                store.ingest(dialogue.messages[cursor : case.scope])
                cursor = case.scope
            question = case.question
            case_rows = {}
            for name, config in POLICIES.items():
                bundles = []
                trace, whole = retrieve_trace(store, question, config, bundle_capture=bundles)
                paired = assemble_provenance(
                    question, bundles, config.max_context_chars, baseline=whole
                )
                metrics = {}
                for assembler, result in (("whole-bundle", whole), ("provenance-v1", paired)):
                    ids = {turn.id for turn in result.evidence}
                    support = (
                        {dialogue.sessions[key] for key in ids}
                        if dialogue.dataset == "rumba"
                        else ids
                    )
                    metrics[assembler] = {
                        "gold": len(case.gold),
                        "hit": len(support & case.gold),
                        "chars": result.characters,
                        "bytes": result.utf8_bytes,
                        "sources": len(ids),
                        "omitted": len(result.omitted_ids),
                    }
                case_rows[name] = {"assembly": metrics, "timings_ms": trace["timings_ms"]}
            checkpoints[question.id] = case_rows
    write_json(path, {"plan_sha256": plan_digest, "questions": checkpoints})


def coverage(output, plan_data, plan_digest):
    registrations = defaultdict(lambda: defaultdict(Counter))
    participants = defaultdict(set)
    components = defaultdict(set)
    completed_participants = defaultdict(set)
    completed_components = defaultdict(set)
    for key, row in plan_data["assignments"].items():
        population, dataset = row["set"], row["source"]
        counts = registrations[population][dataset]
        participants[population, dataset].add(row["participant"])
        components[population, dataset].add(row["component"])
        eligible = {
            identity for identity, status in row["questions"].items() if status == "eligible"
        }
        counts.update(
            planned_conversations=1,
            released_questions=len(row["questions"]),
            eligible_questions=len(eligible),
        )
        path = output / "external" / dataset / f"{key}.json"
        if not path.exists():
            continue
        if population != "A":
            raise ValueError("Reserved external questions were evaluated before a freeze.")
        saved = read(path)
        if saved["plan_sha256"] != plan_digest or set(saved["questions"]) != eligible:
            raise ValueError(f"External checkpoint is stale or incomplete: {path}")
        if eligible:
            completed_participants[population, dataset].add(row["participant"])
            completed_components[population, dataset].add(row["component"])
            counts.update(completed_conversations=1, completed_questions=len(eligible))
        for records in saved["questions"].values():
            if set(records) != POLICIES.keys():
                raise ValueError(f"Missing frozen external policy in {path}.")
            for name, record in records.items():
                for assembler in ("whole-bundle", "provenance-v1"):
                    metrics = record["assembly"][assembler]
                    counts.update({f"{name}/{assembler}/{k}": v for k, v in metrics.items()})
    for population, datasets in registrations.items():
        for dataset, counts in datasets.items():
            key = population, dataset
            counts.update(
                planned_participants=len(participants[key]),
                planned_components=len(components[key]),
                completed_participants=len(completed_participants[key]),
                completed_components=len(completed_components[key]),
            )
    result = {"plan_sha256": plan_digest, "populations": registrations}
    write_json(output / "external-coverage.json", result, pretty=True)
    print(json.dumps(result, indent=2))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("plan", "baseline-a", "coverage"))
    parser.add_argument(
        "--output", default=Path("outputs/iteration8/checkpoint1/conversational"), type=Path
    )
    args = parser.parse_args()
    output = safe_output(args.output)
    rumba, rumba_pin = pinned_file("rumba", "rumba-en.jsonl")
    turns, turns_pin = pinned_file("lufy", "turns.jsonl")
    qa, qa_pin = pinned_file("lufy", "qa.jsonl")
    dialogues = rumba_rows(rumba) + lufy_rows(turns, qa)
    plan_data, plan_digest = plan(output, dialogues, [rumba_pin, turns_pin, qa_pin])
    if args.mode == "baseline-a":
        for dialogue in dialogues:
            if plan_data["assignments"][dialogue.identity]["set"] == "A":
                evaluate(output, dialogue, plan_digest)
    coverage(output, plan_data, plan_digest)


if __name__ == "__main__":
    main()
