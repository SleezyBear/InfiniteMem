"""Measure delivered evidence from an expanded pool with frozen selector policies."""

import argparse
import json
import shutil
import sqlite3
from collections import defaultdict
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory

from llm_memory_lab.store import Message
from research.context_interaction.tokens import TokenMemory
from research.context_repair.tools.token_cache import CachedCapacity
from research.context_selection.data import digest, read, write
from research.context_selection.train import Cache

from .data import OUT
from .evaluate_evidence_state import ARMS, baseline_policy, compare, input_paths, summarize
from .fixture_eval import arm_meter, frame_bank
from .fixtures import load_fixture
from .live_episode_selector import repair_episode
from .retention import AttributedRetentionView, repack_with_attribution
from .selector import Model
from .semantic_features import SemanticFeatures
from .semantic_selector import select_case as semantic_select
from .source_binding_discovery import BoundHistory
from .unified import Heads, apply_case


def proposals(index, question, routed, semantic, variant):
    direct = index.discover(question, semantic.vector(question), routed)
    if variant == "speaker-separation":
        anchors = index.cover_facets(question, semantic.vector(question), routed, semantic.matrix)
        split = index.separate_speaker_from_content(question, routed, semantic.matrix)
        added = tuple(dict.fromkeys([*anchors[:32], *split, *anchors]))[:64] if split else anchors
    else:
        added = direct[variant]
    return index.with_replies([*routed, *added])


def evaluate(paths, previous, capacity, weights, variant):
    cases, fixtures, semantics, tokens, pooled = paths
    semantic = SemanticFeatures(semantics)
    fixtures = load_fixture(fixtures)
    heads, attributed, unbound = weights
    refs = defaultdict(list)
    for row in previous:
        refs[row["id"]].append(row)
    indexes = {}
    with TemporaryDirectory(dir=OUT) as root:
        token_cache, pool_cache = Path(root) / "tokens.sqlite3", Path(root) / "pool.sqlite3"
        shutil.copyfile(tokens, token_cache)
        shutil.copyfile(pooled, pool_cache)
        with (
            closing(sqlite3.connect(token_cache)) as token_db,
            closing(sqlite3.connect(pool_cache)) as pool_db,
        ):
            packets = TokenMemory(token_db)
            cache = Cache(pool_db, packets)
            for n, case in enumerate(read(cases), 1):
                identity, question = case["case_id"], case["question"]["text"]
                yield from refs[identity]
                originals = tuple(Message(**row) for row in case["history"])
                if originals not in indexes:
                    vectors = semantic.matrix([m.text for m in originals])
                    indexes[originals] = BoundHistory(originals, vectors)
                    if len(indexes) > 10:
                        indexes.pop(next(iter(indexes)))
                fixture = fixtures[identity]
                extended = proposals(indexes[originals], question, fixture["pool"], semantic,
                                     variant)
                frame, bank, _ = frame_bank(case, fixture | {"pool": extended}, cache, packets)
                sessions = defaultdict(list)
                for original in originals:
                    sessions[original.conversation_id].append(original.id)
                view = AttributedRetentionView(frame, semantic, sessions, originals,
                                              first_person=True)
                for arm, key in ARMS.items():
                    stock = fixture[key]
                    count, limit = arm_meter(frame, capacity, arm)
                    prepared, policy = baseline_policy(
                        frame, bank, stock, count, limit, semantic, heads, arm,
                    )
                    baseline, _ = apply_case(prepared, heads, semantic, count, limit, **policy)
                    incumbent, _ = repack_with_attribution(
                        view, prepared, baseline, heads, semantic, count, limit, attributed,
                        unbound, policy,
                    )
                    chosen, meta = repair_episode(frame, originals, semantic, prepared.stock,
                                                  incumbent, count, limit)
                    comparator = semantic_select(frame, semantic, stock, count, limit)
                    yield compare(case, arm, "expanded-semantic", frame, comparator, stock, count,
                                  limit, capacity)
                    yield compare(case, arm, "expanded-episode", frame, chosen, stock, count,
                                  limit, capacity) | meta
                if n % 10 == 0:
                    print(cases.stem, n, flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--reference", type=Path, required=True)
    parser.add_argument("--board", required=True)
    parser.add_argument("--variant", choices=("conditioned", "speaker-separation"), required=True)
    parser.add_argument("--attributed", type=Path, required=True)
    parser.add_argument("--unbound", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error("Choose a new output file")
    reference = read(args.reference)
    if args.board == "realtalk-exposed":
        if reference.get("passed") is not False:
            parser.error("Expected a completed exposed failure receipt")
        paths = tuple(args.reference.with_suffix(ext) for ext in (
            ".cases.json", ".fixtures.jsonl", ".semantic.npz", ".tokens.sqlite3", ".pooled.sqlite3",
        ))
        previous = reference["records"]
    else:
        paths = input_paths(OUT, args.board)
        previous = reference["boards"][args.board]["records"]
    weights = Heads.load(), Model.load(args.attributed), Model.load(args.unbound)
    records = list(evaluate(paths, previous, CachedCapacity(), weights, args.variant))
    summary = summarize(records)
    inputs = (*paths, args.reference, args.attributed, args.unbound, Path(__file__))
    write(args.output, {
        "board": args.board, "variant": args.variant, "summary": summary, "records": records,
        "inputs": {str(p): digest(p) for p in inputs},
        "answering_calls": 0,
    })
    print(json.dumps({key: value for key, value in summary.items() if ":expanded-" in key}))


if __name__ == "__main__":
    main()
