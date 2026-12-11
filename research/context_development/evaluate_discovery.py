"""Measure discovery recall and exact feasibility on an exposed fixture."""

import argparse
import json
from collections import Counter
from pathlib import Path
from time import perf_counter

from llm_memory_lab.memory import Source, _serialize
from llm_memory_lab.store import Message
from research.context_repair.tools.compact_tokenizer import CompactCapacity
from research.context_selection.data import digest, write
from research.context_selection.engine import CAP, exact_message_cost
from research.context_selector.data import witnesses

from .discovery import HistoryIndex
from .fixtures import load_fixture
from .semantic_features import SemanticFeatures


def reply_closure(group, sources):
    pending = list(group)
    selected = set(group)
    while pending:
        parent = sources[pending.pop()].message.reply_to
        if parent in sources and parent not in selected:
            selected.add(parent)
            pending.append(parent)
    return frozenset(selected)


def evaluate(cases, fixtures, semantic, capacity, limit):
    results = []
    index = None
    for case in cases:
        case_id = case["case_id"]
        fixture = fixtures[case_id]
        originals = tuple(Message(**entry) for entry in case["history"])
        question = Message(**case["question"])
        if index is None or originals != index.messages:
            index = HistoryIndex(originals, semantic.matrix([m.text for m in originals]))
            sources = {m.id: Source(i, m) for i, m in enumerate(originals)}
        available = set(sources)
        groups = [group for group in witnesses(case) if group]
        if not groups:
            raise ValueError(f"Missing registered evidence for {case_id}")
        routed = set(fixture["pool"])
        if routed - available or not (set(fixture["base"]) | set(fixture["full"])) <= routed:
            raise ValueError(f"Fixture and originals disagree for {case_id}")

        began = perf_counter()
        query = getattr(semantic, "query", semantic.vector)
        conditioner = getattr(semantic, "conditioned", None)
        proposals = index.discover(
            question.text, query(question.text), routed, limit=limit, conditioner=conditioner
        )
        discover_ms = (perf_counter() - began) * 1000
        closed = [reply_closure(group, sources) for group in groups if group <= available]
        shell_chars = len(_serialize(question, {})[1])
        measurements = []
        for group in closed:
            characters = shell_chars + sum(
                exact_message_cost(sources[i].message) + 1 for i in group
            ) - bool(group)
            evidence_sources = {i: sources[i] for i in group}
            token_count = capacity.exact(question, evidence_sources, group)
            measurements.append((group, characters, token_count))

        def report(pool):
            inside = [(chars, count) for group, chars, count in measurements if group <= pool]
            return {
                "original_count": len(pool),
                "strict_coverage": any(group <= pool for group in groups),
                "coverage_with_reply_closure": bool(inside),
                "feasible_characters": any(chars <= CAP for chars, _ in inside),
                "feasible_tokens": any(count <= capacity.limit for _, count in inside),
            }

        results.append(
            {
                "id": case_id,
                "stock_complete_characters": any(group <= set(fixture["base"]) for group in groups),
                "stock_complete_tokens": any(group <= set(fixture["full"]) for group in groups),
                "discovery_ms": discover_ms,
                "routed": report(routed),
                "full_history_ceiling": report(available),
                **{name: report(routed | set(ids)) for name, ids in proposals.items()},
            }
        )
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cases", type=Path)
    parser.add_argument("--fixture", type=Path, required=True)
    parser.add_argument("--semantic", type=Path, required=True)
    parser.add_argument("--result", type=Path, required=True)
    parser.add_argument("--limit", type=int, default=64)
    parser.add_argument("--bge", action="store_true")
    args = parser.parse_args()
    if args.result.exists():
        parser.error("Choose a new result path to preserve the existing artifact")
    cases = json.loads(args.cases.read_text(encoding="utf-8-sig"))
    if not cases or len({case["case_id"] for case in cases}) != len(cases):
        parser.error("Cases must be nonempty and have unique identifiers")
    encoder_pin = None
    if args.bge:
        from .bge import ARTIFACTS, REVISION, BgeFeatures

        semantic = BgeFeatures(args.semantic)
        encoder_pin = {"revision": REVISION, "artifacts": ARTIFACTS}
    else:
        semantic = SemanticFeatures(args.semantic)
    result = evaluate(cases, load_fixture(args.fixture), semantic, CompactCapacity(), args.limit)
    if args.bge and not args.semantic.exists():
        semantic.save()
    tallies = {}
    names = ["routed", "full_history_ceiling", "semantic", "direct", "conditioned", "grounded"]
    if args.bge:
        names.append("joint")
    for name in names:
        counts = Counter()
        for row in result:
            counts.update({key: int(value) for key, value in row[name].items()})
        tallies[name] = dict(counts)
    write(
        args.result,
        {
            "inputs": {str(p): digest(p) for p in (args.cases, args.fixture, args.semantic)},
            "cases": len(result),
            "additional_original_limit": args.limit,
            "summary": tallies,
            "records": result,
            "encoder_pin": encoder_pin,
            "answering_calls": 0,
        },
    )
    print(json.dumps(tallies, indent=2))


if __name__ == "__main__":
    main()
