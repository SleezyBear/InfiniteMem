"""Test capacity-neutral exchanges that keep the Compression originals still delivered."""

import argparse
import json
import shutil
import sqlite3
from collections import Counter
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np

from llm_memory_lab.store import Message
from research.context_interaction.model import Network
from research.context_interaction.tokens import TokenMemory
from research.context_repair.tools.compact_tokenizer import CompactCapacity
from research.context_selection.data import digest, read, write
from research.context_selection.train import Cache
from research.context_selector.data import witnesses

from .data import OUT
from .discovery import HistoryIndex
from .evaluate_evidence_state import ARMS, compare, input_paths, summarize
from .fixture_eval import arm_meter, frame_bank
from .fixtures import load_fixture
from .marginal import MarginalView
from .selector import Model
from .semantic_features import SemanticFeatures


def exchange(view, incumbent, candidates, stock, count, limit, model, *, max_edits=3):
    """Score incoming and outgoing contributions against the same retained context."""
    selected = frozenset(incumbent)
    fixed = stock & selected
    seen = {selected}
    edits = 0
    for _ in range(max_edits):
        incoming = view.proposal_order(candidates - selected, selected)[:24]
        if not incoming:
            break
        units = {i: view.frame.closure((i,)) for i in incoming}
        best, strength = None, 0.0
        for outgoing, retained in view.replacements(selected).items():
            if len(selected - retained) != 1 or not fixed <= retained:
                continue
            remaining = [i for i in incoming if outgoing not in units[i]
                         and count(retained | units[i]) <= limit]
            if not remaining:
                continue
            rows = np.stack([view.additions(i, retained) for i in (outgoing, *remaining)])
            logits = model.forward(rows)[0][:, 0]
            if logits[0] >= 0:
                continue
            for i, gain in zip(remaining, logits[1:], strict=True):
                trial = retained | units[i]
                certainty = min(float(gain), float(-logits[0]))
                if trial not in seen and certainty > strength:
                    best, strength = trial, certainty
        if best is None:
            break
        selected = best
        seen.add(best)
        edits += 1
        fixed |= selected & stock
    return selected, {"novel_exchanges": edits}


def transitions(view, selected, candidates, stock, count, limit, supervision=()):
    offered = view.proposal_order(candidates - selected, selected)[:16]
    offered.extend(sorted(set().union(*supervision) - selected - set(offered)))
    units = {i: view.frame.closure((i,)) for i in offered}
    for outgoing, retained in view.replacements(selected).items():
        if len(selected - retained) != 1 or outgoing in stock:
            continue
        eligible = [(i, retained | units[i]) for i in offered if outgoing not in units[i]
                    and count(retained | units[i]) <= limit]
        if not eligible:
            continue
        loss = view.additions(outgoing, retained)
        for incoming, trial in eligible:
            gain = view.additions(incoming, retained)
            yield trial, np.concatenate((gain - loss, gain, loss))


def fitting_rows(view, case, incumbent, candidates, stock, count, limit):
    groups = [
        frozenset(view.frame.ids[i] for i in group) for group in witnesses(case)
        if group <= view.frame.ids.keys()
    ]
    if not groups:
        return []

    def progress(selected):
        return max(len(selected & group) / len(group) for group in groups)

    baseline = progress(incumbent)
    rows = []
    for trial, features in transitions(view, incumbent, candidates, stock, count, limit, groups):
        after = progress(trial)
        if after != baseline or baseline == 1.0:
            rows.append((features, after > baseline))
    return rows


def train(batches):
    matrix, targets, sample_weights, pairs = [], [], [], []
    for batch in batches:
        if not batch:
            continue
        count = Counter(improved for _, improved in batch)
        good = [len(matrix) + i for i, (_, flag) in enumerate(batch) if flag]
        bad = [len(matrix) + i for i, (_, flag) in enumerate(batch) if not flag]
        pairs.extend((i, j) for i in good[:12] for j in bad[:12])
        for features, improved in batch:
            matrix.append(features)
            targets.append(improved)
            sample_weights.append(1 / count[improved])
    data = np.asarray(matrix, dtype="f")
    labels = np.asarray(targets, dtype="f")[:, None]
    weights = np.asarray(sample_weights, dtype="f")
    if not pairs:
        raise ValueError("The exact transition search produced no within-case comparison pairs")
    model = Network.create(data, 1, 302, hidden=24)
    model.fit(data, labels, 160, weights, match=pairs)
    return model, {"samples": len(data), "positive": int(sum(targets)), "pairs": len(pairs)}


def learned_exchange(view, selected, candidates, stock, count, limit, model, *, max_edits=3):
    seen = {selected}
    for _ in range(max_edits):
        options = [(trial, row) for trial, row in transitions(
            view, selected, candidates, stock, count, limit,
        ) if trial not in seen]
        if not options:
            break
        logits = model.forward(np.stack([r for _, r in options]))[0][:, 0]
        best = int(np.argmax(logits))
        if logits[best] <= 0:
            break
        selected = options[best][0]
        seen.add(selected)
    return selected, {"novel_exchanges": len(seen) - 1}


def prepared_transitions(board, paths, records, provenance, capacity, args):
    features = args.output.with_suffix(f".{board}.features.npz")
    ledger = features.with_suffix(".json")
    pins = {str(p): digest(p) if p.exists() else "unbuilt" for p in (*paths, provenance)}
    pins[str(Path(__file__))] = digest(Path(__file__))
    if ledger.exists():
        if read(ledger) != {"inputs": pins, "features_sha256": digest(features)}:
            raise ValueError(f"Transition preparation differs from its ledger at {ledger}")
    else:
        groups = list(replay(paths, records, capacity, None))
        counts = np.asarray([len(group) for group in groups], dtype="i")
        rows = [row for group in groups for row in group]
        matrix = np.asarray([features for features, _ in rows], dtype="f")
        labels = np.asarray([label for _, label in rows], dtype="?")
        if features.exists():
            raise ValueError(f"Incomplete transition materialization at {features}; use a new path")
        temporary = features.with_suffix(".next.npz")
        np.savez_compressed(temporary, matrix=matrix, labels=labels, counts=counts)
        temporary.replace(features)
        write(ledger, {"inputs": pins, "features_sha256": digest(features)})
    with np.load(features, allow_pickle=False) as cached:
        matrix, labels, counts = (cached[name] for name in ("matrix", "labels", "counts"))
    if len(matrix) != len(labels) or int(counts.sum()) != len(matrix):
        raise ValueError(f"Transition preparation has inconsistent lengths at {features}")
    offset = 0
    for size in counts:
        endpoint = offset + int(size)
        yield list(zip(matrix[offset:endpoint], labels[offset:endpoint], strict=True))
        offset = endpoint


def replay(paths, previous, capacity, model, *, paired=False):
    cases_path, fixtures_path, semantic_path, tokens, pooled = paths
    cases, fixtures = read(cases_path), load_fixture(fixtures_path)
    semantic = SemanticFeatures(semantic_path)
    reference = {(r["id"], r["arm"], r["policy"]): r for r in previous}
    discovery, last_history = None, None
    with TemporaryDirectory(dir=OUT) as root:
        token_copy, pool_copy = Path(root) / "tokens.sqlite3", Path(root) / "pool.sqlite3"
        shutil.copyfile(tokens, token_copy)
        shutil.copyfile(pooled, pool_copy)
        with (
            closing(sqlite3.connect(token_copy)) as tdb,
            closing(sqlite3.connect(pool_copy)) as pdb,
        ):
            packets = TokenMemory(tdb)
            cache = Cache(pdb, packets)
            for number, case in enumerate(cases, 1):
                identity = case["case_id"]
                fixture = fixtures[identity]
                arms = {arm: reference[(identity, arm, "personal-repack")] for arm in ARMS}
                if model is not None:
                    for arm in ARMS:
                        for name in ("stock", "semantic", "unified", "personal-repack"):
                            yield reference[(identity, arm, name)]
                has_addition = any(
                    set(arms[arm]["selected"]) - set(fixture[key]) for arm, key in ARMS.items()
                )
                if not has_addition:
                    if model is not None:
                        for incumbent in arms.values():
                            yield incumbent | {"policy": "novel-exchange", "novel_exchanges": 0}
                    continue
                history = tuple(Message(**row) for row in case["history"])
                if last_history != history:
                    vectors = semantic.matrix([row.text for row in history])
                    discovery = HistoryIndex(history, vectors)
                    last_history = history
                question = case["question"]["text"]
                extra = discovery.discover(question, semantic.vector(question), fixture["pool"])
                extended = discovery.with_replies([*fixture["pool"], *extra["conditioned"]])
                frame, _, _ = frame_bank(case, fixture | {"pool": extended}, cache, packets)
                view = MarginalView(frame, semantic)
                for arm, key in ARMS.items():
                    count, limit = arm_meter(frame, capacity, arm)
                    stock = frozenset(frame.ids[m] for m in fixture[key])
                    incumbent = frozenset(frame.ids[m] for m in arms[arm]["selected"])
                    candidates = set(range(len(frame.history)))
                    if model is None:
                        yield fitting_rows(view, case, incumbent, candidates, stock, count, limit)
                        continue
                    apply = learned_exchange if paired else exchange
                    chosen, meta = apply(view, incumbent, candidates, stock, count, limit, model)
                    yield compare(
                        case, arm, "novel-exchange", frame, chosen, fixture[key], count, limit,
                        capacity,
                    ) | meta
                if number % 10 == 0:
                    print(cases_path.stem, number, "of", len(cases), flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--reference", type=Path, required=True)
    parser.add_argument("--model", type=Path)
    parser.add_argument("--paired", action="store_true")
    parser.add_argument("--exposed-realtalk", type=Path)
    parser.add_argument("--board", nargs="+", required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error("Choose a new output path")
    reference, capacity = read(args.reference), CompactCapacity()
    inputs = [
        (b, input_paths(OUT, b), reference["boards"][b]["records"], args.reference)
        for b in args.board
    ]
    if args.exposed_realtalk is not None:
        exposed = read(args.exposed_realtalk)
        if exposed.get("passed") is not False or len(exposed.get("records", ())) != 960:
            parser.error("REALTALK exposure requires a complete failed independent receipt")
        paths = tuple(args.exposed_realtalk.with_suffix(suffix) for suffix in (
            ".cases.json", ".fixtures.jsonl", ".semantic.npz", ".tokens.sqlite3", ".pooled.sqlite3",
        ))
        inputs.append(("realtalk-exposed", paths, exposed["records"], args.exposed_realtalk))
    if args.model is None:
        fitted, stats = train(
            rows for board, paths, records, receipt in inputs for rows in prepared_transitions(
                board, paths, records, receipt, capacity, args,
            )
        )
        weights = args.output.with_suffix(".npz")
        Model(fitted).save(weights)
        write(args.output, {
            "fit": stats, "weight_sha256": digest(weights), "boards": [b for b, *_ in inputs],
            "reference_sha256": digest(args.reference), "answering_calls": 0,
        })
        print(stats, flush=True)
        return
    model = Model.load(args.model)
    results = {}
    for board, paths, previous, _ in inputs:
        records = list(replay(
            paths, previous, capacity, model.network, paired=args.paired,
        ))
        totals = summarize(records)
        results[board] = {"records": records, "summary": totals}
        print(board, json.dumps({k: v for k, v in totals.items() if k.endswith("novel-exchange")}),
              flush=True)
    write(args.output, {
        "method": "novel-exchange", "model_sha256": digest(args.model),
        "reference_sha256": digest(args.reference), "boards": results, "answering_calls": 0,
    })


if __name__ == "__main__":
    main()
