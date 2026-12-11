"""Replay a replacement learned head against completed ordinary-feature ablations."""

import argparse
from collections import defaultdict
from contextlib import ExitStack
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import numpy as np

from llm_memory_lab.store import Message
from research.context_repair.tools.count_only_qwen import DEFAULT, CountOnlyCapacity
from research.context_selection.data import digest, read, write

from . import continuation_evidence, live_continuation, retention
from .ablate_live_policy import allow_claims, no_candidates, no_protected
from .bounded_runtime import FastStockRuntime
from .data import OUT
from .evaluate import CALIBRATION, load_constructor
from .evaluate_evidence_state import ARMS, compare, input_paths, summarize
from .fit_routed_completion import completion_features, pack_original
from .fixture_eval import arm_meter
from .live_selector import select_originals
from .selector import Model
from .semantic_features import LiveSemanticFeatures
from .semantic_selector import select_case as semantic_select
from .unified import Heads
from .validate_realtalk import verify


def select_routed(routed, view, incumbent, _adjacent, count, limit, model, removal=None, *,
                  scopes=(), protected=frozenset()):
    candidates = sorted({view.frame.ids[i] for i in routed} - incumbent)
    if not candidates:
        return incumbent
    features = np.stack([completion_features(view, incumbent, i) for i in candidates])
    scores = model.network.forward(features)[0][:, 0]
    best = int(np.argmax(scores))
    if scores[best] <= 0:
        return incumbent
    return pack_original(view, incumbent, candidates[best], protected, count, limit, removal)


def request(engine, question, constructor, calibration, capacity, semantic, heads, models, arm,
            *, routed_pool=False):
    attributed, unbound, delivered = models
    matched = arm == "matched-tokens"

    def choose(frame, bank, characters, tokens):
        stock = tokens if matched else characters
        count, limit = arm_meter(frame, capacity, arm)
        alternate = semantic_select(frame, semantic, stock, count, limit)
        with patch.object(retention, "competing_accounts", no_protected):
            base = select_originals(
                engine, frame, bank, stock, capacity, semantic, heads, matched_tokens=matched,
                attributed=attributed, unbound=unbound, first_person=True,
            )
        return base, alternate

    def finalize(snapshot, state):
        base, alternate = state
        with ExitStack() as disabled:
            for name in ("location_units", "fact_units", "activity_units"):
                disabled.enter_context(patch.object(live_continuation, name, no_candidates))
            disabled.enter_context(patch.object(continuation_evidence, "explicit_support",
                                                no_protected))
            disabled.enter_context(patch.object(continuation_evidence, "competing_accounts",
                                                no_protected))
            disabled.enter_context(patch.object(continuation_evidence, "retains_claims",
                                                allow_claims))
            if routed_pool:
                routed = tuple(base["frame"].ids)

                def choose_routed(*args, **kwargs):
                    return select_routed(routed, *args, **kwargs)

                disabled.enter_context(patch.object(continuation_evidence, "select", choose_routed))
            return live_continuation.apply_continuation(
                engine, base, capacity, semantic, delivered, unbound, matched_tokens=matched,
                snapshot=snapshot, alternative=alternate, attributed=attributed,
            )

    result, _ = engine.request(
        question, constructor, calibration, capacity, choose, matched="token" if matched else False,
        bind_sessions=True, finalize=finalize,
    )
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--board", choices=("locomo-exposed", "personamem-exposed"), required=True)
    parser.add_argument("--freeze", type=Path, required=True)
    parser.add_argument("--fit", type=Path, required=True)
    parser.add_argument("--comparison", type=Path, nargs="+", required=True)
    parser.add_argument("--routed-pool", action="store_true")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        raise FileExistsError(args.output)
    source = input_paths(OUT, args.board)[0]
    checkpoint_dir = args.output.with_suffix(".checkpoints")
    head = args.fit.with_suffix(".npz")
    fit_receipt = read(args.fit)
    if fit_receipt["weight_sha256"] != digest(head):
        raise ValueError("The delivered-context weight file differs from its fit receipt")
    lock = read(args.freeze)
    verify(lock)
    policy = "routed-completion-fit" if args.routed_pool else "delivered-target-fit"
    pins = {str(p): digest(p) for p in
            (source, args.freeze, args.fit, head, Path(__file__),
             Path(__file__).with_name("fit_routed_completion.py"),
             Path("research/context_interaction/model.py"),
             Path("research/context_selection_phase2/model.py"), *args.comparison)}
    old = {}
    for path in args.comparison:
        receipt = read(path)
        if receipt["board"] != args.board:
            raise ValueError("Expected comparisons from the registered exposed board")
        for row in receipt["records"]:
            if row["policy"] not in {"unified", "learned-only"}:
                continue
            key = row["id"], row["arm"], row["policy"]
            if key in old:
                raise ValueError(f"Existing ablations overlap at {key}")
            old[key] = row
    capacity = CountOnlyCapacity(DEFAULT.with_name("qwen-count-only-mapped"))
    constructor, heads = load_constructor(), Heads.load()
    calibration = read(CALIBRATION)["calibration"]["individual"]
    model_paths = (Path(lock["attributed"]), Path(lock["keep"]), head)
    models = [Model.load(path) for path in model_paths]
    cases = read(source)
    pending = defaultdict(list)
    chosen = {}
    for position, case in enumerate(cases, 1):
        path = checkpoint_dir / f"{position:03}.json"
        if path.exists():
            saved = read(path)
            if (saved["pins"] != pins or saved["case"] != case["case_id"]
                    or saved["policy"] != policy):
                raise ValueError(f"Unexpected checkpoint inputs at {path}")
            chosen[case["case_id"]] = saved["records"]
        else:
            pending[tuple(Message(**row) for row in case["history"])].append((case, path))
    for originals, prompts in pending.items():
        with TemporaryDirectory(dir=OUT) as temp:
            database = Path(temp) / "memory.sqlite3"
            with FastStockRuntime(database, token_capacity=capacity) as engine:
                engine.extend(originals)
                semantic = LiveSemanticFeatures(Path(temp) / "semantic.npz", engine.encoder.encoder)
                for case, path in prompts:
                    identity = case["case_id"]
                    question = Message(**case["question"])
                    rows = []
                    for arm in ARMS:
                        delivered = request(
                            engine, question, constructor, calibration, capacity, semantic, heads,
                            models, arm, routed_pool=args.routed_pool,
                        )
                        frame, stock = delivered["frame"], delivered["stock"]
                        if stock != old[identity, arm, "learned-only"]["stock"]:
                            raise ValueError(f"Compression changed for {identity} at {arm}")
                        count, limit = arm_meter(frame, capacity, arm)
                        selected = frozenset(frame.ids[i] for i in delivered["selected"])
                        rows.append(compare(case, arm, policy, frame, selected,
                                            stock, count, limit, capacity))
                    chosen[identity] = rows
                    write(path, {"pins": pins, "case": identity, "policy": policy,
                                 "records": rows})
                    if len(chosen) % 5 == 0:
                        print(args.board, f"{len(chosen)}/{len(cases)}", flush=True)
    records = [*old.values(), *(r for c in cases for r in chosen[c["case_id"]])]
    stats = summarize(records)
    changes = {
        arm: {
            "new_complete": sum(r["complete"] and not old[r["id"], arm, "learned-only"]["complete"]
                                for r in records if r["policy"] == policy
                                and r["arm"] == arm),
            "lost_complete": sum(not r["complete"] and old[r["id"], arm, "learned-only"]["complete"]
                                 for r in records if r["policy"] == policy
                                 and r["arm"] == arm),
        } for arm in ARMS
    }
    write(args.output, {"pins": pins, "summary": stats, "versus_original_head": changes,
                        "records": records, "answering_calls": 0})
    print(args.board, changes, flush=True)


if __name__ == "__main__":
    main()
