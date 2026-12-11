"""Fit or replay a structured evidence selector on exposed genuine-Compression fixtures."""

import argparse
import json
import shutil
import sqlite3
from collections import defaultdict
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory

from llm_memory_lab.store import Message
from research.context_evidence_set.data import PRIOR
from research.context_interaction.tokens import TokenMemory
from research.context_repair.data import OUT as REPAIR
from research.context_repair.runtime import source_map
from research.context_repair.tools.compact_tokenizer import CompactCapacity
from research.context_selection.data import digest, write
from research.context_selection.train import Cache
from research.context_selector.data import witnesses

from .archive import replay
from .data import OUT
from .discovery import HistoryIndex
from .evaluate import score
from .evidence_state import EvidenceState, matched_contexts, select, train
from .fixture_eval import arm_meter, frame_bank
from .fixtures import load_fixture
from .marginal import MarginalView, add_discovered, restore
from .marginal import fit as fit_marginal
from .marginal import select as select_marginal
from .retention import (
    AnchoredRetentionView,
    AttributedRetentionView,
    RetentionView,
    postcheck,
    repack_with_attribution,
)
from .retention import fit as fit_retention
from .retention import select as select_retaining
from .selector import Model
from .semantic_features import SemanticFeatures
from .semantic_selector import select_case as semantic_select
from .unified import Heads, apply_case, prepare, preservation_policy

BOARDS = {
    "locomo-development": ("locomo-development-collective", "locomo-semantic-dev", "locomo"),
    "locomo-exposed": ("locomo-independent", "locomo-semantic", "locomo-independent"),
    "personamem-development": ("personamem-development", "personamem-semantic", "personamem"),
    "personamem-exposed": ("personamem-independent", "personamem-semantic", "personamem"),
    "halumem-early": ("halumem-development-early-unique", "halumem-semantic", "halumem"),
    "previous": ("previous", "semantic-test", "previous"),
    "fresh": ("fresh", "semantic-test", "fresh"),
    "crowded": ("crowded-cases", "semantic-test", "general"),
    "verified-fit": ("fit", "takeover-fit-semantic", "general"),
    "compatible-fit": ("takeover-compatible-fit", "takeover-fit-semantic", "general"),
}
FIT_BOARDS = ("locomo-development", "personamem-development", "halumem-early")
ALLOWED_FIT = (*FIT_BOARDS, "verified-fit", "compatible-fit")
ARMS = {"characters": "base", "matched-tokens": "full"}
VIEWS = {
    "structured": EvidenceState,
    "retention": RetentionView,
    "anchored": AnchoredRetentionView,
    "anchored-postcheck": AnchoredRetentionView,
    "attributed": AttributedRetentionView,
    "attributed-postcheck": AttributedRetentionView,
    "attributed-repack": AttributedRetentionView,
    "personal": AttributedRetentionView,
    "personal-postcheck": AttributedRetentionView,
    "personal-repack": AttributedRetentionView,
    "marginal": MarginalView,
    "balanced-marginal": MarginalView,
    "augment-personal": MarginalView,
    "native": EvidenceState,
    "diverse": EvidenceState,
}
FITS = {
    "structured": train, "retention": fit_retention, "anchored": fit_retention,
    "attributed": fit_retention, "personal": fit_retention, "marginal": fit_marginal,
}


def input_paths(root, board):
    cases, semantic, caches = BOARDS[board]
    fixture = {
        "locomo-development": "locomo-development",
        "verified-fit": "takeover-verified-fit",
    }.get(board, cases)
    diag = root / "diagnostics"
    return (
        root / f"{cases}.json",
        root / "fixtures" / f"{fixture}.jsonl",
        diag / f"{semantic}.npz",
        diag / f"{caches}-tokens.sqlite3",
        diag / f"{caches}-pooled.sqlite3",
    )


def baseline_policy(
    frame, bank, stock, count, limit, semantic, heads, arm, source_sessions=None, diversify=False,
):
    prepared = prepare(
        frame, bank, stock, count, limit, semantic, heads,
        candidate_limit=128, source_sessions=source_sessions, diversify=diversify,
    )
    return prepared, preservation_policy(prepared, matched_tokens=arm == "matched-tokens")


def baseline(frame, bank, stock, count, limit, semantic, heads, arm):
    prepared, policy = baseline_policy(frame, bank, stock, count, limit, semantic, heads, arm)
    return apply_case(prepared, heads, semantic, count, limit, **policy)


def inventory(case):
    sessions = defaultdict(list)
    for original in case["history"]:
        sessions[original["conversation_id"]].append(original["id"])
    return sessions


def state_for(case, frame, semantic, method):
    factory = VIEWS[method]
    if factory is AnchoredRetentionView:
        return factory(frame, semantic, inventory(case))
    if factory is AttributedRetentionView:
        return factory(
            frame, semantic, inventory(case), (Message(**m) for m in case["history"]),
            first_person=method in {"personal", "personal-postcheck", "personal-repack"},
        )
    return factory(frame, semantic)


def compare(case, arm, policy, frame, selected, stock, count, limit, capacity):
    result = score(
        case,
        {
            "stock": stock,
            "selected": [frame.history[i].id for i in sorted(selected)],
            "pool": [m.id for m in frame.history],
        },
    )
    measured = count(selected)
    if arm == "matched-tokens":
        exact = capacity.exact(frame.question, source_map(frame), result["selected"])
        if measured != exact:
            raise ValueError(f"Segmented count {measured} differs from exact count {exact}")
    if measured > limit:
        raise ValueError(f"{policy} exceeded the capacity for {case['case_id']} ({arm})")
    return {
        "id": case["case_id"],
        "arm": arm,
        "policy": policy,
        "cost": measured,
        "capabilities": case.get("tags", []),
        **result,
    }


def apply_candidate(
    state, prepared, policy, stock, unified, heads, semantic, count, cap, candidate, method,
    removal_model,
):
    if method in {"native", "diverse"}:
        return apply_case(prepared, heads, semantic, count, cap, **policy)
    if method in {"anchored-postcheck", "attributed-postcheck", "personal-postcheck"}:
        return postcheck(
            state, prepared, unified, heads, semantic, count, cap, candidate.network, policy,
        )
    if method in {"attributed-repack", "personal-repack"}:
        return repack_with_attribution(
            state, prepared, unified, heads, semantic, count, cap, candidate, removal_model,
            policy,
        )
    if method in {"retention", "anchored", "attributed", "personal"}:
        return select_retaining(
            state, prepared, heads, semantic, count, cap, candidate.network, policy
        )
    if method in {"marginal", "balanced-marginal"}:
        selected, meta = select_marginal(
            state, prepared, unified, count, cap, candidate.network, removal_model.network
        )
        if method == "balanced-marginal":
            selected, restored = restore(
                state, prepared.stock, selected, count, cap, candidate.network,
            )
            meta["restored_stock_originals"] = restored
        return selected, meta
    return select(state, stock, unified, count, cap, candidate.network)


def replay_archive(capacity, heads, candidate, method, removal_model):
    semantic = SemanticFeatures(OUT / "diagnostics" / "archive-semantic.npz")
    for case, frame, bank, base, full in replay(set()):
        state = state_for(case, frame, semantic, method)
        for arm, stock_ids in zip(ARMS, (base, full), strict=True):
            stock = frozenset(frame.ids[m] for m in stock_ids)
            count, cap = arm_meter(frame, capacity, arm)
            prepared, policy = baseline_policy(frame, bank, stock_ids, count, cap, semantic, heads,
                                               arm)
            unified, _ = apply_case(prepared, heads, semantic, count, cap, **policy)
            if method in {"native", "diverse"}:
                prepared, policy = baseline_policy(
                    frame, bank, stock_ids, count, cap, semantic, heads, arm, inventory(case),
                    diversify=method == "diverse",
                )
            chosen, meta = apply_candidate(
                state, prepared, policy, stock, unified, heads, semantic, count, cap, candidate,
                method, removal_model,
            )
            arms = {
                "stock": stock,
                "semantic": semantic_select(frame, semantic, stock_ids, count, cap),
                "unified": unified,
                method: chosen,
            }
            for policy, ids in arms.items():
                result = compare(case, arm, policy, frame, ids, stock_ids, count, cap, capacity)
                yield result | (meta if policy == method else {})


def process_board(
    paths, capacity, *, heads=None, candidate=None, expansion=None, limit=None,
    method="structured", reference_records=None, removal_model=None, proposal_heads=None,
):
    cases_path, fixture_path, semantic_path, token_path, pool_path = paths
    cases = json.loads(cases_path.read_text(encoding="utf-8-sig"))
    if limit is not None:
        cases = cases[:limit]
    fixtures = load_fixture(fixture_path)
    if len({c["case_id"] for c in cases}) != len(cases):
        raise ValueError(f"Evaluation identifiers are duplicated in {cases_path}")
    if not all(c["case_id"] in fixtures for c in cases):
        raise ValueError(f"Missing genuine stock fixture for {cases_path}")
    semantic = SemanticFeatures(semantic_path)
    with TemporaryDirectory(dir=OUT) as temp:
        tokens = Path(temp) / "tokens.sqlite3"
        pooled = Path(temp) / "pooled.sqlite3"
        shutil.copyfile(token_path, tokens)
        shutil.copyfile(pool_path, pooled)
        with closing(sqlite3.connect(tokens)) as tdb, closing(sqlite3.connect(pooled)) as pdb:
            packets = TokenMemory(tdb)
            cache = Cache(pdb, packets)
            previous_history, discovery = None, None
            for number, case in enumerate(cases, 1):
                fixture = fixtures[case["case_id"]]
                routed_frame, routed_bank, _ = frame_bank(case, fixture, cache, packets)
                frame, bank = routed_frame, routed_bank
                if expansion:
                    history = tuple(Message(**m) for m in case["history"])
                    if history != previous_history:
                        vectors = semantic.matrix([m.text for m in history])
                        discovery = HistoryIndex(history, vectors)
                        previous_history = history
                    text = case["question"]["text"]
                    extras = discovery.discover(
                        text, semantic.vector(text), fixture["pool"]
                    )[expansion]
                    larger = fixture | {"pool": discovery.with_replies([*fixture["pool"], *extras])}
                    frame, bank, _ = frame_bank(case, larger, cache, packets)
                groups = [
                    frozenset(frame.ids[m] for m in group)
                    for group in witnesses(case) if group and group <= frame.ids.keys()
                ]
                state = state_for(case, frame, semantic, method)
                for arm, key in ARMS.items():
                    stock_ids = fixture[key]
                    stock = frozenset(frame.ids[m] for m in stock_ids)
                    count, cap = arm_meter(frame, capacity, arm)
                    if heads is None:
                        if method == "marginal":
                            competitors = frozenset(
                                frame.ids[m] for m in case.get("distractors", ()) if m in frame.ids
                            )
                            yield state.training_rows(stock, groups, count, cap, competitors)
                        elif method in {"retention", "anchored", "attributed", "personal"}:
                            rows = state.training_rows(stock, groups, count, cap)
                            has_stock_witness = any(group <= stock for group in groups)
                            if proposal_heads is not None and has_stock_witness:
                                proposal, policy = baseline_policy(
                                    frame, bank, stock_ids, count, cap, semantic, proposal_heads,
                                    arm, source_sessions=inventory(case),
                                )
                                observed = set()
                                for settings in (policy, policy | {"old_protect": False}):
                                    delivered, _ = apply_case(
                                        proposal, proposal_heads, semantic, count, cap, **settings,
                                    )
                                    if delivered in observed:
                                        continue
                                    observed.add(delivered)
                                    rows.extend(
                                        state.delivered_rows(stock, delivered, groups, count, cap)
                                    )
                            yield rows
                        else:
                            yield matched_contexts(state, stock, groups, count, cap)
                        continue
                    reference_count, _ = arm_meter(routed_frame, capacity, arm)
                    if reference_records is None:
                        reference, _ = baseline(
                            routed_frame, routed_bank, stock_ids, reference_count, cap,
                            semantic, heads, arm,
                        )
                        delivered = {
                            "stock": frozenset(routed_frame.ids[m] for m in stock_ids),
                            "semantic": semantic_select(
                                routed_frame, semantic, stock_ids, reference_count, cap
                            ),
                            "unified": reference,
                        }
                        reference_ids = [routed_frame.history[i].id for i in reference]
                        for name, selection in delivered.items():
                            yield compare(
                                case, arm, name, routed_frame, selection, stock_ids,
                                reference_count, cap, capacity,
                            )
                    else:
                        key = case["case_id"], arm
                        for name in ("stock", "semantic", "unified"):
                            row = reference_records[(*key, name)]
                            if row["stock"] != stock_ids or row["pool"] != fixture["pool"]:
                                raise ValueError(f"Historical reference disagrees with {key}")
                            yield row
                        reference_ids = reference_records[(*key, "unified")]["selected"]
                    prepared = policy = None
                    if method not in {"structured", "augment-personal"}:
                        prepared, policy = baseline_policy(
                            frame, bank, stock_ids, count, cap, semantic, heads, arm,
                            source_sessions=inventory(case) if method in {"native", "diverse"}
                            else None,
                            diversify=method == "diverse",
                        )
                    if method == "augment-personal":
                        saved = reference_records[(case["case_id"], arm, "personal-repack")]
                        incumbent = frozenset(frame.ids[m] for m in saved["selected"])
                        novel = frozenset(frame.ids[m] for m in frame.ids.keys()
                                          - routed_frame.ids.keys())
                        result, meta = add_discovered(
                            state, incumbent, novel, count, cap, candidate.network,
                        )
                    else:
                        incumbent = frozenset(frame.ids[m] for m in reference_ids)
                        result, meta = apply_candidate(
                            state, prepared, policy, stock, incumbent, heads, semantic, count, cap,
                            candidate, method, removal_model,
                        )
                    yield compare(
                        case, arm, method, frame, result, stock_ids, count, cap, capacity
                    ) | meta
                if number % 10 == 0:
                    print(cases_path.stem, number, "of", len(cases), flush=True)


def fit_rows(name, paths, capacity, args, pins, code, proposal_heads=None):
    prepared = args.output.with_suffix(f".{name}.features.json")
    manifest = {
        "inputs": {str(p): pins[str(p)] for p in paths},
        "code": code,
        "method": args.method,
        "expansion": args.expand,
        "limit": args.limit,
        "on_policy": args.on_policy,
    }
    if prepared.exists():
        data = json.loads(prepared.read_text(encoding="utf-8"))
        if data["manifest"] != manifest or data["rows"] != sum(map(len, data["batches"])):
            raise ValueError(f"Preparation manifest or row counts differ at {prepared}")
        print("Reused verified features", prepared.name, flush=True)
        yield from data["batches"]
        return
    batches = [
        [[row.tolist(), bool(label)] for row, label in entries]
        for entries in process_board(
            paths, capacity, expansion=args.expand, limit=args.limit, method=args.method,
            proposal_heads=proposal_heads,
        )
    ]
    write(prepared, {"manifest": manifest, "rows": sum(map(len, batches)), "batches": batches})
    yield from batches


def summarize(records):
    tallies = defaultdict(lambda: defaultdict(int))
    reference = {
        (row["id"], row["arm"]): row for row in records if row["policy"] == "unified"
    }
    for row in records:
        totals = tallies[f"{row['arm']}:{row['policy']}"]
        for field in ("before_complete", "complete", "gains", "losses", "candidate_has_witness"):
            totals[field] += int(row[field])
        incumbent = reference[(row["id"], row["arm"])]
        totals["recoveries_vs_unified"] += int(row["complete"] and not incumbent["complete"])
        totals["losses_vs_unified"] += int(incumbent["complete"] and not row["complete"])
        totals["new_reply_omissions"] += len(row["new_reply_omissions"])
        totals["known_competitor_originals_added"] += len(row["known_competitor_added"])
        totals["cases"] += 1
    return tallies


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--model", type=Path)
    parser.add_argument(
        "--board", nargs="+", choices=(*BOARDS, "archive"), default=list(FIT_BOARDS)
    )
    parser.add_argument("--expand", choices=("semantic", "direct", "conditioned", "grounded"))
    parser.add_argument("--reference", type=Path)
    parser.add_argument("--verified-fit-fixture", type=Path)
    parser.add_argument("--method", choices=tuple(VIEWS), default="structured")
    parser.add_argument("--removal-model", type=Path)
    parser.add_argument("--on-policy", action="store_true")
    parser.add_argument("--limit", type=int)
    args = parser.parse_args()
    if args.output.exists() or args.output.with_suffix(".npz").exists():
        parser.error("Choose a new output path to preserve existing results")
    fitted_policies = {
        "anchored-postcheck", "attributed-postcheck", "balanced-marginal", "attributed-repack",
        "personal-postcheck", "personal-repack",
        "augment-personal",
    }
    if args.method in fitted_policies and args.model is None:
        parser.error("This policy requires fitted weights")
    if args.method == "augment-personal" and (args.expand is None or args.reference is None):
        parser.error("Discovery augmentation requires an expanded pool and a routed replay")
    inputs = {name: input_paths(OUT, name) for name in args.board if name != "archive"}
    if args.verified_fit_fixture is not None:
        if "verified-fit" not in inputs:
            parser.error("A verified fit fixture applies to the verified-fit board only")
        cases, _, semantic, token, pooled = inputs["verified-fit"]
        inputs["verified-fit"] = (cases, args.verified_fit_fixture, semantic, token, pooled)
    pins = {
        str(p): digest(p) if p.is_file() else "new-semantic-cache"
        for paths in inputs.values()
        for p in paths
    }
    for paths in inputs.values():
        if any(not p.is_file() for p in (*paths[:2], *paths[3:])):
            parser.error("An exposed case, verified stock fixture, or source cache is missing")
    code = {
        str(path): digest(path)
        for path in (
            Path(__file__),
            Path(__file__).with_name("evidence_state.py"),
            Path(__file__).with_name("retention.py"),
            Path(__file__).with_name("marginal.py"),
            Path(__file__).with_name("discovery.py"),
            Path(__file__).with_name("unified.py"),
            Path(__file__).with_name("attribution.py"),
        )
    }
    capacity = CompactCapacity()
    if args.model is None and args.method in FITS:
        if set(args.board) - set(ALLOWED_FIT):
            parser.error("Fit only on the registered development boards")
        retention_methods = {"retention", "anchored", "attributed", "personal"}
        if args.on_policy and args.method not in retention_methods:
            parser.error("On-policy removals are a training input for retention models")
        proposal_heads = Heads.load() if args.on_policy else None
        if proposal_heads is not None:
            for path in (
                OUT / "unified-witness.npz", OUT / "unified-complete.npz",
                OUT / "unified-remove.npz", OUT / "unified-stock.npz",
                OUT / "general-witness-verifier.npz", OUT / "stock-complete-verifier.npz",
                OUT / "stock-complete-topical-verifier.npz",
                OUT / "stock-complete-live-verifier.npz",
            ):
                code[str(path)] = digest(path)
        network, fit = FITS[args.method](
            rows for name, paths in inputs.items()
            for rows in fit_rows(name, paths, capacity, args, pins, code, proposal_heads)
        )
        weights = args.output.with_suffix(".npz")
        Model(network).save(weights)
        write(args.output, {
            "inputs": pins, "fit": fit, "weights_sha256": digest(weights),
            "method": args.method, "expansion": args.expand, "on_policy": args.on_policy,
            "answering_calls": 0, "code": code,
        })
        print(json.dumps(fit))
        return
    if any(name in FIT_BOARDS for name in args.board):
        print("Fitting populations are exposed and may overlap this replay.", flush=True)
    removal_model = None
    if args.method in {"marginal", "balanced-marginal", "attributed-repack", "personal-repack"}:
        if args.removal_model is None:
            parser.error("The marginal selector requires the paired removal model")
        pins[str(args.removal_model)] = digest(args.removal_model)
        removal_model = Model.load(args.removal_model)
    candidate = Model.load(args.model) if args.model is not None else None
    registered = json.loads((OUT / "unified-final-receipt.json").read_text(encoding="utf-8"))
    for name, expected in registered["models"].items():
        artifact = OUT / f"unified-{name}.npz"
        if digest(artifact) != expected:
            raise ValueError(f"Unified comparison model differs from its receipt at {artifact}")
        pins[str(artifact)] = expected
    if "archive" in args.board:
        for artifact in (
            REPAIR / "archive-results.json", PRIOR / "regression-pooled.sqlite3",
            PRIOR / "tokens.sqlite3", OUT / "diagnostics" / "archive-semantic.npz",
        ):
            pins[str(artifact)] = digest(artifact)
    heads = Heads.load()
    if args.expand and args.reference is None:
        parser.error("Expansion comparisons require the fixed routed reference receipt")
    reference = None
    if args.reference is not None:
        pins[str(args.reference)] = digest(args.reference)
        reference = json.loads(args.reference.read_text(encoding="utf-8"))["boards"]
    result = {}
    for name in args.board:
        if name == "archive":
            records = list(replay_archive(capacity, heads, candidate, args.method, removal_model))
        else:
            reference_records = None if reference is None else {
                (row["id"], row["arm"], row["policy"]): row
                for row in reference[name]["records"]
            }
            records = list(process_board(
                inputs[name], capacity, heads=heads, candidate=candidate,
                expansion=args.expand, limit=args.limit,
                method=args.method, reference_records=reference_records,
                removal_model=removal_model,
            ))
        tallies = summarize(records)
        result[name] = {"summary": tallies, "records": records}
        print(name, json.dumps(tallies), flush=True)
    write(args.output, {
        "inputs": pins,
        "code": code,
        "model_sha256": digest(args.model) if args.model is not None else None,
        "method": args.method,
        "expansion": args.expand,
        "boards": result,
        "answering_calls": 0,
    })


if __name__ == "__main__":
    main()
