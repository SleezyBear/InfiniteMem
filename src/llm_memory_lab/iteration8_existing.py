"""Complete frozen policies on previously registered conversational and document tracks."""

import argparse
import json
from collections import Counter
from itertools import groupby
from pathlib import Path
from time import perf_counter

import psutil

from .external import safe_output, write_json
from .external_data import opaque, pinned_file
from .iteration8 import CONFIGS, digest, read
from .iteration8_continue import PREVIOUS, ROOT, serial_hash
from .iteration8_external import (
    POLICIES,
    SPLIT_SEED,
    lufy_rows,
    rows,
    rumba_dialogues_from_records,
)
from .iteration8_nolima import (
    DocumentStore,
    Specification,
    load_sources,
)
from .iteration8_nolima import materialize as document_history
from .iteration8_runner import (
    BatchEncoder,
    CachedModelBatches,
    Checkpoints,
    config_manifest,
    evaluate,
    open_store,
)
from .semantic import MiniLM


def audit_lexical(path, expected, plan_hash):
    saved = read(path)
    if saved["plan_sha256"] != plan_hash or set(saved["questions"]) != set(expected):
        raise ValueError(f"Prior lexical baseline differs from the registered cases: {path}.")
    for case in saved["questions"].values():
        if case.keys() != POLICIES.keys() or any(
            row["assembly"].keys() != {"whole-bundle", "provenance-v1"} for row in case.values()
        ):
            raise ValueError(f"Prior lexical baseline is incomplete: {path}.")


def dialogue_batches(rumba, turns, qa, pending):
    for dialogue in lufy_rows(turns, qa):
        if dialogue.identity in pending:
            yield dialogue
    seen = set()
    for index, group in groupby(rows(rumba), key=lambda row: row["conversation_idx"]):
        if index in seen:
            raise ValueError("Expected contiguous RUMBA dialogue groups in the pinned release.")
        seen.add(index)
        if opaque(SPLIT_SEED, "rumba", index) in pending:
            yield from rumba_dialogues_from_records(group)


def conversations(output, plan, plan_hash, pop, limit):
    rumba, rumba_pin = pinned_file("rumba", "rumba-en.jsonl")
    turns, turns_pin = pinned_file("lufy", "turns.jsonl")
    qa, qa_pin = pinned_file("lufy", "qa.jsonl")
    if [rumba_pin, turns_pin, qa_pin] != plan["pins"]:
        raise ValueError("Prior external filename pins changed.")
    prior = PREVIOUS / "conversational"
    selected = {key: values for key, values in plan["assignments"].items() if values["set"] == pop}
    ancestry = {}
    if pop == "A":
        for key, meta in selected.items():
            expected = [
                identity for identity, status in meta["questions"].items() if status == "eligible"
            ]
            existing = prior / "external" / meta["source"] / f"{key}.json"
            audit_lexical(existing, expected, plan_hash)
            ancestry[key] = digest(existing)
    amendment = serial_hash(
        {"original": plan_hash, "policies": config_manifest(), "prior_lexical": ancestry}
    )
    done = Checkpoints(output, pop, "conversational", amendment)
    if limit is not None:
        encoder = BatchEncoder(MiniLM(), capacity=192)
        count = 0
        configs = {
            name: config
            for name, config in CONFIGS.items()
            if not (pop == "A" and name in POLICIES)
        }
        pending = {}
        for key, meta in selected.items():
            eligible = [
                identity for identity, status in meta["questions"].items() if status == "eligible"
            ]
            if eligible and not done.completed(key, eligible):
                pending[key] = eligible
        for dialogue in dialogue_batches(rumba, turns, qa, pending):
            if limit and count >= limit:
                break
            expected = pending[dialogue.identity]
            available = {
                case.question.id: case for case in dialogue.queries if case.status == "eligible"
            }
            if available.keys() != set(expected):
                raise ValueError("Current dialogue eligibility differs from the frozen plan.")
            records = {}
            cursor = 0
            with open_store(output, encoder, len(dialogue.messages)) as store:
                for case in sorted(available.values(), key=lambda case: case.scope):
                    if case.scope > cursor:
                        store.ingest(dialogue.messages[cursor : case.scope])
                        cursor = case.scope
                    records[case.question.id] = evaluate(
                        store,
                        case.question,
                        [[key] for key in sorted(case.gold)],
                        session_map=dialogue.sessions if dialogue.dataset == "rumba" else None,
                        configs=configs,
                    )
            done.save(dialogue.identity, expected, {key: records[key] for key in expected})
            count += 1
            if count == 1 or count % 10 == 0:
                print(f"Set {pop} original conversational: {count} groups completed", flush=True)
    result = {}
    for key, meta in selected.items():
        expected = [
            identity for identity, status in meta["questions"].items() if status == "eligible"
        ]
        data = result.setdefault(meta["source"], Counter())
        data.update(registered=len(expected), planned_conversations=1)
        if expected and done.completed(key, expected):
            data.update(completed=len(expected), completed_conversations=1)
    return result


def documents(output, plan, plan_hash, limit):
    done = Checkpoints(output, "B", "nolima", plan_hash)
    cases = plan["instances"]
    if limit is not None:
        releases, backgrounds, pins = load_sources()
        if pins != plan["pins"]:
            raise ValueError("NoLiMa source pins changed.")
        encoder = BatchEncoder(CachedModelBatches(), capacity=128)
        count = 0
        for key, row in sorted(cases.items(), key=lambda item: (item[1]["haystack"], item[0])):
            if done.completed(key, [key]):
                continue
            if limit and count >= limit:
                break
            spec = Specification(**{k: v for k, v in row.items() if k != "family"})
            turns, question, gold = document_history(spec, releases, backgrounds)
            with open_store(output, encoder, len(turns), DocumentStore) as store:
                store.ingest(turns)
                score = evaluate(store, question, [[gold]])
            done.save(key, [key], {key: score})
            count += 1
            if count == 1 or count % 10 == 0:
                print(f"Set B NoLiMa: {count} instances completed", flush=True)
    return {
        "registered_instances": len(cases),
        "completed_instances": sum(done.completed(key, [key]) for key in cases),
        "registered_families": len(plan["underlying_families"]),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("conversations", "nolima", "coverage"))
    parser.add_argument("--set", choices=("A", "B"), default="A")
    parser.add_argument("--limit", type=int, default=0)
    parser.add_argument("--output", type=Path, default=ROOT)
    args = parser.parse_args()
    if args.limit < 0:
        parser.error("The group limit must be nonnegative.")
    started = perf_counter()
    output = safe_output(args.output)
    if args.mode != "nolima":
        path = PREVIOUS / "conversational/external-plan.json"
        frozen, signature = read(path), digest(path)
        populations = ("A", "B") if args.mode == "coverage" else (args.set,)
        for pop in populations:
            result = conversations(
                output, frozen, signature, pop, args.limit if args.mode == "conversations" else None
            )
            write_json(output / f"original-{pop}-coverage.json", result, pretty=True)
            print(json.dumps(result))
    if args.mode != "conversations":
        path = PREVIOUS / "nolima-plan.json"
        result = documents(
            output, read(path), digest(path), args.limit if args.mode == "nolima" else None
        )
        write_json(output / "nolima-coverage.json", result, pretty=True)
        print(json.dumps(result))
    mem = psutil.Process().memory_info()
    print(
        f"Wall time {perf_counter() - started:.1f}s. "
        f"Peak working set {getattr(mem, 'peak_wset', None)} bytes."
    )


if __name__ == "__main__":
    main()
