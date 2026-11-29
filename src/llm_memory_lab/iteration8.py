"""Iteration 8 population registration, frozen replay, and coverage reporting."""

import argparse
import json
from collections import Counter
from dataclasses import asdict
from datetime import UTC, datetime, timedelta
from hashlib import file_digest
from itertools import product
from pathlib import Path
from tempfile import TemporaryDirectory

from .assembly import assemble_provenance, available_sources
from .breadth import BREADTH_CONFIGS
from .external import prepare, safe_output, write_json
from .external_data import opaque
from .memory import COMBINED_POLICY, PROTECTED_POLICY, RetrievalConfig, Source, _serialize
from .replay import retrieve_trace, score_evidence
from .semantic import MiniLM
from .store import Message

SCENARIOS = Path("tests/fixtures/iteration8/scenarios.jsonl")
VERSION = "iteration8-starter-v1"
GROWTH = (250, 2500, 25000)
DISTRACTORS = (10, 50, 100, 500)
CONFIGS = {
    "bm25-2": RetrievalConfig(),
    "bm25-4": BREADTH_CONFIGS["bm25-4"],
    "bm25-6": BREADTH_CONFIGS["bm25-6"],
    "graph-4": BREADTH_CONFIGS["graph-4"],
    "combined-2": RetrievalConfig(policy=COMBINED_POLICY),
    "protected-combined-2": RetrievalConfig(policy=PROTECTED_POLICY),
    "additive-2+2": BREADTH_CONFIGS["additive-2"],
}
MINIMUM = {
    "synthetic_families": 1500,
    "strict_no_memory": 300,
    "crowding_families": 300,
    "external_questions": 500,
    "external_source_families": 3,
    "nested_growth": 100,
    "at_25000": 50,
}


def digest(path):
    with path.open("rb") as src:
        return file_digest(src, "sha256").hexdigest()


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def instances(row):
    yield "base"
    yield from (f"paraphrase-{i}" for i in range(len(row.get("paraphrases", []))))
    if row.get("growth"):
        yield from (f"growth-{size}" for size in GROWTH)
    if row.get("similar"):
        yield from (f"similar-{size}" for size in DISTRACTORS)


def materialize(row, instance):
    def identity(position):
        return opaque(VERSION, row["id"], position)

    def message(position, text, conversation, role="user", reply_to=None):
        timestamp = datetime(2032, 1, 1, tzinfo=UTC) + timedelta(seconds=position)
        return Message(
            identity(position),
            opaque(VERSION, row["id"], conversation),
            timestamp.isoformat(),
            role,
            text,
            "synthetic-assistant" if role == "assistant" else None,
            reply_to,
        )

    replies = dict(row.get("replies", []))
    history = []
    for i, entry in enumerate(row["turns"]):
        role, text = ("user", entry) if isinstance(entry, str) else entry
        history.append(
            message(i, text, "dialogue", role, identity(replies[i]) if i in replies else None)
        )
    irrelevant = [identity(i) for i in row.get("irrelevant", [])]
    optional = {identity(i) for i in row.get("optional", [])}
    question_text = row["question"]
    if instance.startswith("paraphrase-"):
        question_text = row["paraphrases"][int(instance.split("-")[1])]
    elif instance != "base":
        kind, size = instance.split("-")
        count = int(size) - len(history) if kind == "growth" else int(size)
        start = len(history)
        for i in range(count):
            # Repeated occurrences deliberately share text and retain separate provenance.
            text = row[kind][i % len(row[kind])]
            history.append(message(start + i, text, f"side-{i // 8}"))
            irrelevant.append(history[-1].id)
    # All variants use the same question time. Archived source ages remain comparable.
    question = message(100_000, question_text, "question")
    groups = [
        {"id": str(i), "any_of": [identity(j) for j in members]}
        for i, members in enumerate(row["groups"])
    ]
    dependencies = {identity(child): identity(parent) for child, parent in replies.items()}
    return history, question, groups, irrelevant, optional, dependencies


def gold_cost(history, question, groups, dependencies):
    sources = {turn.id: Source(i, turn) for i, turn in enumerate(history)}

    def cost(options):
        required = set(options)
        for identity in options:
            while identity in dependencies:
                identity = dependencies[identity]
                required.add(identity)
        return len(_serialize(question, {key: sources[key] for key in required})[1])

    return min(cost(support) for support in product(*(g["any_of"] for g in groups)))


def load_scenarios():
    rows = [json.loads(line) for line in SCENARIOS.read_text(encoding="utf-8").splitlines()]
    if len({row["id"] for row in rows}) != len(rows):
        raise ValueError("Duplicate scenario families.")
    seen = {}
    for row in rows:
        if row["p"] not in {"A", "B"} or not row["id"].replace("-", "").isalnum():
            raise ValueError(f"Invalid scenario identity {row['id']}.")
        if not row["question"].strip() or ("strict" in row["tags"]) != (not row["groups"]):
            raise ValueError(f"Invalid question or strict no-memory label in {row['id']}.")
        assigned = [position for group in row["groups"] for position in group]
        assigned.extend(row.get("irrelevant", []) + row.get("optional", []))
        if (
            any(not group for group in row["groups"])
            or len(set(assigned)) != len(assigned)
            or any(not 0 <= i < len(row["turns"]) for i in assigned)
        ):
            raise ValueError(f"Invalid or overlapping annotation in {row['id']}.")
        links = row.get("replies", [])
        if len(dict(links)) != len(links) or any(
            not 0 <= parent < child < len(row["turns"]) for child, parent in links
        ):
            raise ValueError(f"Invalid reply dependency in {row['id']}.")
        if ("crowding" in row["tags"]) != bool(row.get("similar")) or (
            "crowding" in row["tags"] and not row["groups"]
        ):
            raise ValueError(f"Missing or invalid matched crowding variants in {row['id']}.")
        if ("growth" in row["tags"]) != bool(row.get("growth")):
            raise ValueError(f"Missing nested growth in {row['id']}.")
        text_items = [turn if isinstance(turn, str) else turn[1] for turn in row["turns"]]
        text_items += [row["question"], *row.get("paraphrases", [])]
        text_items += row.get("similar", []) + row.get("growth", [])
        for item in text_items:
            key = " ".join(item.casefold().split())
            if not key or seen.setdefault(key, row["p"]) != row["p"]:
                raise ValueError(f"Empty text or shared text across populations in {row['id']}.")
    return rows


def register(output, rows):
    plan = {
        "version": VERSION,
        "scenario_sha256": digest(SCENARIOS),
        "baseline_policies": {name: asdict(config) for name, config in CONFIGS.items()},
        "minimum": MINIMUM,
        "families": {
            row["id"]: {
                "set": row["p"],
                "tags": row["tags"],
                "instances": list(instances(row)),
                "required_groups": len(row["groups"]),
                "gold_characters": gold_cost(*gold_args(materialize(row, "base"))),
            }
            for row in rows
        },
    }
    path = output / "synthetic-plan.json"
    if path.exists() and read(path) != plan:
        raise ValueError("Use a new output path for a changed population or fixed baseline.")
    if not path.exists():
        write_json(path, plan, pretty=True)
    return plan


def gold_args(materialized):
    history, question, groups, _, _, dependencies = materialized
    return history, question, groups, dependencies


def baseline(store, question, config, groups, irrelevant, optional, dependencies):
    bundles = []
    trace, whole = retrieve_trace(store, question, config, bundle_capture=bundles)
    paired = assemble_provenance(question, bundles, config.max_context_chars, baseline=whole)
    stage_ids = {
        "candidate": {c["id"] for path in trace["candidate_paths"] for c in path["candidates"]},
        "seed": set(trace["selected_ids"]),
        "prepack": available_sources(bundles).keys(),
    }
    stage_hits = {
        name: [group["id"] for group in groups if not ids.isdisjoint(group["any_of"])]
        for name, ids in stage_ids.items()
    }
    results = {}
    for name, assembly in (("whole-bundle", whole), ("provenance-v1", paired)):
        quality = score_evidence(assembly.evidence, groups, irrelevant)
        included = {turn.id for turn in assembly.evidence}
        quality["optional_included"] = sorted(included & optional)
        quality["unlabelled_included"] = sorted(set(quality["unlabelled_included"]) - optional)
        quality["missing_dependencies"] = sorted(
            (child, parent)
            for child, parent in dependencies.items()
            if child in included and parent not in included
        )
        results[name] = {
            "quality": quality,
            "sources": len(included),
            "chars": assembly.characters,
            "bytes": assembly.utf8_bytes,
            "omitted": assembly.omitted_ids,
        }
    trace.pop("context_json")
    return {"trace": trace, "recovered_groups_by_stage": stage_hits, "assembly": results}


def result_path(output, row, instance):
    return output / "synthetic" / row["id"] / f"{instance}.json"


def run_a(output, rows, plan, max_growth):
    encoder = MiniLM()
    for row in rows:
        if row["p"] != "A":
            continue
        for instance in instances(row):
            if instance.startswith("growth-") and int(instance.split("-")[1]) > max_growth:
                continue
            path = result_path(output, row, instance)
            if path.exists():
                verify_result(path, plan)
                continue
            history, question, groups, irrelevant, optional, dependencies = materialize(
                row, instance
            )
            with TemporaryDirectory(dir=output) as temp:
                store, ingestion = prepare(
                    Path(temp) / "history.sqlite3",
                    history,
                    tuple(config.policy for config in CONFIGS.values()),
                    encoder,
                )
                results = {
                    name: baseline(
                        store, question, config, groups, irrelevant, optional, dependencies
                    )
                    for name, config in CONFIGS.items()
                }
            write_json(
                path,
                {
                    "scenario_sha256": plan["scenario_sha256"],
                    "family": row["id"],
                    "instance": instance,
                    "turns": len(history),
                    "gold_characters": gold_cost(history, question, groups, dependencies),
                    "ingestion": ingestion,
                    "policies": results,
                },
            )


def verify_result(path, plan):
    record = read(path)
    if (
        record["scenario_sha256"] != plan["scenario_sha256"]
        or record["family"] != path.parent.name
        or record["instance"] != path.stem
        or set(record["policies"]) != CONFIGS.keys()
        or (path.stem.startswith("growth-") and record["turns"] != int(path.stem.split("-")[1]))
    ):
        raise ValueError(f"Checkpoint identity or baseline differs for {path}.")
    for name, result in record["policies"].items():
        if result["trace"]["configuration"] != plan["baseline_policies"][name] or (
            result["assembly"].keys() != {"whole-bundle", "provenance-v1"}
        ):
            raise ValueError(f"Incomplete or incompatible baseline in {path}.")


def report(output, rows, plan):
    populations = {}
    external_report = output / "conversational" / "external-coverage.json"
    external = {}
    if external_report.exists():
        saved = read(external_report)
        if saved["plan_sha256"] != digest(external_report.with_name("external-plan.json")):
            raise ValueError("External coverage does not match the plan.")
        external = saved["populations"]
    for name in ("A", "B"):
        counts = Counter(dict.fromkeys(MINIMUM, 0))
        completed_external = [
            data["completed_questions"]
            for data in external.get(name, {}).values()
            if data.get("completed_questions")
        ]
        counts["external_questions"] = sum(completed_external)
        counts["external_source_families"] = len(completed_external)
        authored = [row for row in rows if row["p"] == name]
        raw = 0
        stress = Counter()
        for row in authored:
            completed = set()
            for instance in instances(row):
                path = result_path(output, row, instance)
                if path.exists():
                    if name == "B":
                        raise ValueError("Independent validation results appeared before a freeze.")
                    verify_result(path, plan)
                    completed.add(instance)
            raw += len(completed)
            if "base" not in completed:
                continue
            counts["synthetic_families"] += 1
            counts["strict_no_memory"] += int("strict" in row["tags"])
            counts["crowding_families"] += int(
                bool(row.get("similar")) and {f"similar-{n}" for n in DISTRACTORS} <= completed
            )
            counts["nested_growth"] += int({f"growth-{n}" for n in GROWTH} <= completed)
            counts["at_25000"] += int("growth-25000" in completed)
            stress.update(row["tags"])
        want = sum(len(list(instances(row))) for row in authored)
        populations[name] = {
            "authored_families": len(authored),
            "planned_instances": want,
            "evaluated_instances": raw,
            "completed": dict(counts),
            "missing": {key: max(0, needed - counts[key]) for key, needed in MINIMUM.items()},
            "evaluated_base_families_by_stress": dict(stress),
        }
    summary = {"checkpoint": 1, "minimum": MINIMUM, "populations": populations}
    write_json(output / "coverage.json", summary, pretty=True)
    print(json.dumps(summary, indent=2))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("plan", "baseline-a", "coverage"))
    parser.add_argument("--output", type=Path, default=Path("outputs/iteration8/checkpoint1"))
    parser.add_argument("--max-growth", choices=(0, *GROWTH), type=int, default=GROWTH[-1])
    args = parser.parse_args()
    output = safe_output(args.output)
    rows = load_scenarios()
    plan = register(output, rows)
    if args.mode == "baseline-a":
        run_a(output, rows, plan, args.max_growth)
    report(output, rows, plan)


if __name__ == "__main__":
    main()
