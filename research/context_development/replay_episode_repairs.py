"""Replay original-turn episode and occurrence repairs against a saved reference."""

import argparse
import json
from pathlib import Path

from llm_memory_lab.store import Message
from research.context_repair.tools.compact_tokenizer import CompactCapacity
from research.context_selection.data import digest, read, write
from research.context_selection_phase2.model import Frame, facets
from research.context_selector.audit import archive_cases

from .bound_episode_repair import FIND_LOCATION, SUBJECT_QUESTION, named_repair
from .data import OUT
from .evaluate_evidence_state import compare, input_paths, summarize
from .event_occurrences import OCCURRENCE, restore_event_records
from .fixture_eval import arm_meter
from .live_episode_selector import repair_episode
from .retention import RetentionView
from .semantic_features import SemanticFeatures
from .source_binding_discovery import BoundHistory


def replay_cases(records, cases, semantic, capacity, *, episode=False, named=False, expand=False):
    for row in records:
        if row["policy"] != "personal-repack":
            yield row
            continue
        case = cases[row["id"]]
        question = Message(**case["question"])
        policy = "episode-repairs" if episode else "event-restoration"
        explicit = named and SUBJECT_QUESTION.search(question.text) and (
            question.text.casefold().startswith("why ") or FIND_LOCATION.search(question.text)
        )
        scoped = explicit or OCCURRENCE.search(question.text) or (
            episode and " speaker" in question.text.casefold()
        )
        if not scoped:
            yield row | {"policy": policy}
            continue
        originals = tuple(Message(**item) for item in case["history"])
        routed = set(row["pool"])
        if explicit and expand:
            index = BoundHistory(originals, semantic.matrix([m.text for m in originals]))
            parts = index.separate_speaker_from_content(question.text, routed, semantic.matrix)
            routed.update(index.with_replies(parts))
        history = [item for item in originals if item.id in routed]
        ph = facets(question.text)
        frame = Frame(
            question, history, semantic.matrix([item.text for item in history]),
            semantic.matrix([question.text, *ph]), ph,
        )
        count, limit = arm_meter(frame, capacity, row["arm"])
        stock = frozenset(frame.ids[i] for i in row["stock"])
        selected = frozenset(frame.ids[i] for i in row["selected"])
        meta = {}
        if episode:
            selected, meta = repair_episode(frame, originals, semantic, stock, selected, count,
                                            limit)
        elif OCCURRENCE.search(question.text):
            view = RetentionView(frame, semantic)
            selected, meta = restore_event_records(view, stock, selected, count, limit)
        if explicit:
            selected, trace = named_repair(frame, originals, semantic, selected, count, limit)
            meta.update(trace)
        yield compare(case, row["arm"], policy, frame, selected, row["stock"], count, limit,
                      capacity) | meta


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--reference", type=Path, required=True)
    parser.add_argument("--board", nargs="+", required=True)
    parser.add_argument("--episode", action="store_true")
    parser.add_argument("--named", action="store_true")
    parser.add_argument("--expand", action="store_true")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error("Choose a new output path")
    if args.expand and not args.named:
        parser.error("Expansion requires named episode evaluation")
    reference, capacity = read(args.reference), CompactCapacity()
    boards = {}
    for board in args.board:
        if board == "realtalk-exposed":
            if reference.get("passed") is not False:
                parser.error("Use only a completed, failed REALTALK receipt")
            file = args.reference.with_suffix(".cases.json")
            semantic_file = args.reference.with_suffix(".semantic.npz")
            prior = reference["records"]
            material = read(file)
        elif board == "archive":
            semantic_file = OUT / "diagnostics" / "semantic-test.npz"
            prior = reference["boards"][board]["records"]
            material = archive_cases()
        else:
            file, _, semantic_file, *_ = input_paths(OUT, board)
            prior = reference["boards"][board]["records"]
            material = read(file)
        cases = {row["case_id"]: row for row in material}
        records = list(replay_cases(prior, cases, SemanticFeatures(semantic_file), capacity,
                                    episode=args.episode, named=args.named, expand=args.expand))
        summary = summarize(records)
        boards[board] = {"records": records, "summary": summary}
        print(board, json.dumps({k: v for k, v in summary.items()
                                 if k.endswith(("episode-repairs", "event-restoration"))}),
              flush=True)
    write(args.output, {
        "boards": boards, "reference_sha256": digest(args.reference), "named": args.named,
        "expanded": args.expand, "answering_calls": 0,
    })


if __name__ == "__main__":
    main()
