"""Context-only validation, independent source tests, and the exposed regression panel."""

import argparse
import sqlite3
from collections import Counter, defaultdict
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np

from llm_memory_lab.iteration8_runner import open_store
from llm_memory_lab.iteration8_thresholds import fts_rows
from llm_memory_lab.memory import broad_expression, literal_fts, search_terms, surface_anchors
from llm_memory_lab.semantic import MiniLM
from llm_memory_lab.store import Message
from research.context_selection.data import digest, read, write
from research.context_selection.live import stock
from research.context_selection.train import Cache

from .construct import choose
from .data import OUT
from .live import Engine, routes
from .model import Model, set_features
from .train import anchors, combined, frame_for, grounded_subsets


def ground(case, ids):
    selected = set(ids)
    if "alternatives" in case:
        return any(set(group) <= selected for group in case["alternatives"])
    if not case["groups"]:
        return None
    dep = case.get("dependencies", {})
    return all(
        any(i in selected and set(dep.get(i, ())) <= selected for i in group)
        for group in case["groups"]
    )


def native_breaks(history, selected):
    ids = set(selected)
    return {
        (m["id"], m.get("reply_to"))
        for m in history
        if m["id"] in ids
        and m.get("reply_to")
        and m["reply_to"] not in ids
        and any(s["id"] == m["reply_to"] for s in history)
    }


def paired(case, baseline, arms, proposals, detail):
    before = ground(case, baseline)
    original_breaks = native_breaks(case["history"], baseline)
    exact = {m["id"]: m for m in case["history"]}
    needed = {k for group in case["groups"] for k in group}
    known = case.get("known_required_stock", ())
    offenders = set(case["distractors"])
    result = {}
    for name, arm in arms.items():
        after = ground(case, arm["ids"])
        selected = set(arm["ids"])
        result[name] = arm | {
            "complete": after,
            "gained": before is False and after is True,
            "lost": before is True and after is False,
            "known_required_lost": sorted(set(known) - selected),
            "new_reply_breaks": sorted(native_breaks(case["history"], selected) - original_breaks),
            "contrast_added": sorted((offenders & selected) - set(baseline)),
            "confirmed_missing_recovered": sorted(set(case.get("omitted", ())) & selected),
        }
    used = set(baseline) | needed | {k for a in arms.values() for k in a["ids"]}
    return {
        "case_id": case["case_id"],
        "family": case["family"],
        "cohort": case["cohort"],
        "tags": case["tags"],
        "question": case["question"],
        "groups": case["groups"],
        "dependencies": case.get("dependencies", {}),
        "stock": baseline,
        "stock_complete": before,
        "arms": result,
        "proposal_has_witness": any(ground(case, proposed) for proposed in proposals),
        "required_originals_were_proposed": sorted(needed & {k for p in proposals for k in p}),
        "stock_or_proposed_originals": [m for k, m in exact.items() if k in used],
        "trace": detail,
        "review": case.get("review"),
    }


def compression_for(case, frame, calibration):
    # The external source texts are short. The cached normalized MiniLM
    # vectors match the one-span cosine channel, with the same FTS and packer.
    question = frame.question
    with open_store(OUT, None, len(frame.history)) as store:
        store.ingest(frame.history)
        with store.snapshot() as db:
            broad = [
                (n, score)
                for n, _, score in fts_rows(
                    db, broad_expression(search_terms(question.text)), ranked=True
                )
            ]
            max_score = -broad[0][1] if broad else 1
            bm25 = {n: -s / max_score for n, s in broad}
            surface = {}
            for kind in surface_anchors(question.text):
                found = list(fts_rows(db, literal_fts(kind), ranked=False))
                if len(found) == 1:
                    surface[found[0][0]] = 1.0
            channels = {
                "bm25": bm25,
                "anchors": surface,
                "semantic": {i: float(v) for i, v in enumerate(frame.dense, 1)},
            }
            return stock(db, question, channels, calibration)


def coarse_frame(case, frame, model, baseline, cache):
    # Mirror the live projected frontier using the same per-source int8 scale.
    norm = np.maximum(np.abs(frame.vec).max(axis=1) / 127, 1e-9)
    quantized = np.rint(frame.vec / norm[:, None]).astype(np.int8)
    signals = (quantized.astype("f") @ frame.qv.T) * norm[:, None]
    seq = np.arange(len(frame.history), dtype=np.int32)
    lexical = dict(enumerate(frame.lex.tolist()))
    cost = {i: len(m.text) + 160 for i, m in enumerate(frame.history)}
    retained = routes(seq, signals, cost, lexical, model.frontier_budgets * 6000)
    retained.update(frame.ids[key] for key in baseline)
    for i in sorted(retained):
        if (
            i
            and len(frame.history[i].text.split()) <= 5
            and frame.history[i - 1].conversation_id == frame.history[i].conversation_id
        ):
            retained.add(i - 1)
    retained = frame.closure(retained)
    return frame_for(
        case | {"history": [m for i, m in enumerate(case["history"]) if i in retained]}, cache
    )


def live_comparison(frame, encoder, model, calibration):
    with TemporaryDirectory(dir=OUT) as work:
        engine = Engine(Path(work) / "test.sqlite3", encoder)
        engine.extend(frame.history)
        baseline = engine.compression(frame.question, calibration)
        arms, proposals, trace = engine.query(frame.question, model, baseline)
        standalone, standalone_proposals, standalone_trace = engine.query(frame.question, model)
    return baseline, arms, proposals, trace, standalone, standalone_proposals, standalone_trace


def validation(rows, cache, model, calibration, *, contrast_eval, live_encoder=None):
    summaries = []
    pairs = Counter()
    for i, case in enumerate(rows):
        f = frame_for(case, cache)
        baseline = compression_for(case, f, calibration)
        if live_encoder is not None:
            approximate_baseline = baseline
            live = live_comparison(f, live_encoder, model, calibration)
            baseline, live_arms, live_proposals, live_trace, standalone, sp, st = live
        variants, proposals, trace = choose(f, model, baseline)
        plain, pp, plain_detail = choose(f, model, baseline, residual=False)
        variants["no_residual"] = plain["guarded"]
        coarse = coarse_frame(case, f, model, baseline, cache)
        cd, cp, _ = choose(coarse, model, baseline)
        variants["compact_frontier"] = cd["guarded"]
        trace["compact_frontier_witness"] = any(ground(case, p) for p in cp)
        trace["compact_frontier_size"] = len(coarse.history)
        trace["proposal_without_residual_has_witness"] = any(ground(case, p) for p in pp)
        trace["proposal_count_without_residual"] = plain_detail["proposal_count"]
        if live_encoder is not None:
            variants["live_guarded"] = live_arms["guarded"]
            variants["live_standalone"] = standalone["guarded"]
            trace["live_guarded_witness"] = any(ground(case, p) for p in live_proposals)
            trace["live_standalone_witness"] = any(ground(case, p) for p in sp)
            trace["live_guarded_screen"] = live_trace["screened"]
            trace["live_standalone_screen"] = st["screened"]
            trace["compression_cached_matches_live"] = approximate_baseline == baseline
        summaries.append(paired(case, baseline, variants, proposals, trace))
        if contrast_eval:
            donor = rows[(i + 1) % len(rows)]
            cf = frame_for(combined(case, donor), cache)
            requirements = anchors(case, cf)
            foreign = {j for g in anchors(donor, cf) for j in g}
            contrasts = list(grounded_subsets(case, requirements, foreign, cf))
            scores = np.stack(
                [model.evidence.predict(cf.unary(j))[:, 0] for j in range(len(cf.ph))]
            )
            positive = []
            judgements = []
            for ids, target, kind in contrasts:
                value = float(model.coverage.logits(set_features(cf, ids, scores, model))[0])
                judgements.append((value, target, kind))
                if target:
                    positive.append(value)
            for value, target, kind in judgements:
                if not target and positive:
                    pairs[(kind, int(np.median(positive) > value))] += 1
    return summaries, {
        k: {"correct": pairs[k, 1], "total": pairs[k, 1] + pairs[k, 0]}
        for k in sorted({p[0] for p in pairs})
    }


def regressions(cache, model):
    from iteration22_perf import compression
    from iteration45_run import frozen
    from iteration63_capacity import archive_scope
    from iteration64_replay import find_history

    from llm_memory_lab.iteration9 import read_control
    from llm_memory_lab.iteration9_scoring import original_channels

    parent = OUT.parent
    reviewed = read(parent / "iteration65/results.json")
    roster = {r["id"]: r for r in reviewed["cases"]}
    diagnoses = {
        r["id"]: r
        for r in read(parent / "iteration59/case-diagnostics.json")["cases"]
        if r["id"] in roster
    }
    targets = {r["case"]: r for r in read(parent / "iteration63/capacity-ledger.json")["cases"]}
    scope = archive_scope(read(parent / "iteration60/trace-ledger.json"))
    *_, criteria, calibration = scope
    original, _, _, _ = frozen()
    output = []
    for item in original:
        cid = item["id"]
        if cid not in roster:
            continue
        record = roster[cid]
        report = diagnoses[cid]
        compatible, reason = find_history(scope, item)
        if compatible is None:
            raise ValueError(f"Previously reconstructed case is missing: {reason}")
        meta, _, turns, _ = compatible
        baseline = record["original_stock"]
        known = (set(baseline) & set(item["arms"]["necessary"])) | set(
            report["compression"]["support_ids"]
        )
        if report["temporal_review"]:
            known.update(set(report["temporal_review"]["original_ids"]) & set(baseline))
        omitted = set(targets.get(cid, {}).get("missing_needed_or_support_ids", ()))
        confirmed = record["diagnosis"] == "confirmed"
        witness = (known | omitted) if omitted else known if not confirmed else set()
        sample = {
            "case_id": cid,
            "family": report["family"],
            "cohort": report["dataset"],
            "question": item["question"],
            "history": turns,
            "groups": [[k] for k in sorted(witness)],
            "distractors": [],
            "tags": ["confirmed" if confirmed else "sufficient"],
            "known_required_stock": sorted(known),
            "omitted": sorted(omitted),
            "review": record["ordinal"],
        }
        proof, trace = read_control(meta["track"], meta["family"], meta["variant"], criteria)
        if proof["trace_sha256"] != record["score_sha256"]:
            raise ValueError("Regression discovery provenance differs")
        with open_store(OUT, None, len(turns)) as store:
            store.ingest([Message(**m) for m in turns])
            with store.snapshot() as db:
                _, pool, _ = compression(
                    db, Message(**item["question"]), original_channels(trace), calibration
                )
        if len(pool) != record["candidate_count"] or not set(baseline) <= pool.keys():
            raise ValueError("Regression source candidate inventory differs")
        full = frame_for(sample, cache)
        arms, proposals, detail = choose(full, model, baseline)
        # Fixed pool isolates context construction from the new discovery path.
        fixed = sample | {"history": [m for m in turns if m["id"] in pool]}
        f = frame_for(fixed, cache)
        old_pool, pp, _ = choose(f, model, baseline)
        arms["fixed_pool_guarded"] = old_pool["guarded"]
        coarse = coarse_frame(sample, full, model, baseline, cache)
        cd, cp, _ = choose(coarse, model, baseline)
        arms["compact_frontier"] = cd["guarded"]
        detail["compact_frontier_witness"] = any(ground(sample, p) for p in cp)
        detail["compact_frontier_size"] = len(coarse.history)
        detail["fixed_pool_proposal_has_witness"] = any(ground(sample, p) for p in pp)
        detail["compression_pool_size"] = len(pool)
        output.append(paired(sample, baseline, arms, proposals, detail))
        if len(output) % 10 == 0:
            print(f"Regression {len(output)}/{len(roster)}", flush=True)
    return output


def summary(rows):
    out = defaultdict(Counter)
    for row in rows:
        for name, arm in row["arms"].items():
            for group in ["all", row["cohort"], *row["tags"]]:
                o = out[f"{name}/{group}"]
                o["cases"] += 1
                o["stock_complete"] += row["stock_complete"] is True
                o["prototype_complete"] += arm["complete"] is True
                o["unscored"] += row["stock_complete"] is None
                o["gained"] += arm["gained"]
                o["lost"] += arm["lost"]
                o["known_required_lost"] += len(arm["known_required_lost"])
                o["contrast_added"] += len(arm["contrast_added"])
                o["new_reply_breaks"] += len(arm["new_reply_breaks"])
                o["changed"] += row["stock"] != arm["ids"]
                proposal_flags = {
                    "fixed_pool_guarded": "fixed_pool_proposal_has_witness",
                    "compact_frontier": "compact_frontier_witness",
                    "no_residual": "proposal_without_residual_has_witness",
                    "live_guarded": "live_guarded_witness",
                    "live_standalone": "live_standalone_witness",
                }
                o["proposal_has_witness"] += row["trace"].get(
                    proposal_flags.get(name), row["proposal_has_witness"]
                )
    return dict(out)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("phase", choices=("validation", "test", "regression"))
    parser.add_argument("--model", choices=("curve-60", "curve-180", "full-no-foreign", "full"))
    args = parser.parse_args()
    source = read(OUT / "supervision.json")
    proof = read(OUT / "training.json")
    if proof["data_sha256"] != digest(OUT / "supervision.json"):
        raise ValueError("Frozen supervision differs")
    calibration_path = OUT.parent / "iteration9/selection.json"
    calibration = read(calibration_path)["calibration"]["individual"]
    encoder = MiniLM()
    if encoder.signature != proof["encoder"]:
        raise ValueError("Encoder does not match training")
    freeze = OUT / "holdout-freeze.json"
    names = [args.model or "full"] if args.phase != "validation" else list(proof["models"])
    if args.phase == "test":
        decision = {
            "arc": names[0],
            "model": proof["models"][names[0]]["artifact_sha256"],
            "encoder": encoder.signature,
            "compression_calibration": digest(calibration_path),
            "supervision": proof["data_sha256"],
            "policy": "guarded",
            "assessment": "source-conjunct completeness and stock preservation",
            "code": {p.name: digest(p) for p in Path(__file__).parent.glob("*.py")},
        }
        if freeze.exists() and read(freeze) != decision:
            raise ValueError("Held-out evaluation already pinned")
        write(freeze, decision)
    with closing(sqlite3.connect(OUT / "embeddings.sqlite3")) as db:
        cache = Cache(db, encoder)
        for name in names:
            path = OUT / f"{name}.npz"
            if digest(path) != proof["models"][name]["artifact_sha256"]:
                raise ValueError("Weights differ from trained artifact")
            model = Model.load(path)
            if args.phase == "regression":
                results, pair = regressions(cache, model), {}
            else:
                rows = (
                    [r for r in source if r["split"] == "validation"]
                    if args.phase == "validation"
                    else [r for r in source if r["split"] in ("test", "control")]
                )
                results, pair = validation(
                    rows,
                    cache,
                    model,
                    calibration,
                    contrast_eval=args.phase == "validation",
                    live_encoder=encoder if args.phase == "test" else None,
                )
            joined = summary(results)
            write(
                OUT / f"{name}-{args.phase}.json",
                {"summary": joined, "contrasts": pair, "cases": results},
            )
            print(name, joined["guarded/all"], pair, flush=True)


if __name__ == "__main__":
    main()
