"""Run source-only context comparisons on frozen authorized and separate test inputs."""

import argparse
import sqlite3
from collections import Counter, defaultdict
from contextlib import closing
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory

from llm_memory_lab.semantic import MiniLM
from llm_memory_lab.store import Message

from .data import OUT, archive, authored, digest, read, topical, write
from .engine import RELATIONS, Model, select
from .live import Engine, safe_name
from .train import Cache, frame_for


def source_metrics(item, selected):
    ids = set(selected)
    alternatives = item["sets"]
    source_map = {m["id"]: m for m in item["history"]}
    if not ids <= source_map.keys():
        raise ValueError("Output refers to unavailable original")
    witness = any(group <= ids for group in alternatives) if alternatives else None
    required = set().union(*alternatives) if alternatives else set()
    bad = {i for i, role in item["source_labels"].items() if role["label"] == "misleading"}
    essential_support = {
        i for i, role in item["source_labels"].items() if role["label"] == "essential_support"
    }
    broken = [
        (i, source_map[i].get("reply_to"))
        for i in ids
        if source_map[i].get("reply_to") in source_map.keys() - ids
    ]
    return {
        "witness": witness,
        "found_witness_members": sorted(ids & required),
        "missing_witness_members": sorted(required - ids),
        "contrast_sources_delivered": sorted(ids & bad),
        "labeled_support_delivered": sorted(ids & essential_support),
        "native_breaks": sorted(broken),
    }


def paired_row(item, base, arms):
    before = source_metrics(item, base)
    results = {}
    for name, (selection, payload, trace) in arms.items():
        after = source_metrics(item, selection)
        possible = trace.get("offered", ())
        results[name] = after | {
            "selected": selection,
            "chars": len(payload),
            "recovered_witness": before["witness"] is False and after["witness"] is True,
            "lost_witness": before["witness"] is True and after["witness"] is False,
            "lost_known_support": sorted(
                set(before["labeled_support_delivered"]) - set(after["labeled_support_delivered"])
            ),
            "new_native_breaks": sorted(
                set(map(tuple, after["native_breaks"])) - set(map(tuple, before["native_breaks"]))
            ),
            "new_contrast_sources": sorted(
                set(after["contrast_sources_delivered"]) - set(before["contrast_sources_delivered"])
            ),
            "feasible_set_was_proposed": any(
                group <= set(ids) for group in item["sets"] for ids in possible
            ),
            "trace": {k: v for k, v in trace.items() if k != "offered"},
            "candidate_context": payload,
        }
    used = set(base) | set().union(*(set(row["selected"]) for row in results.values()))
    used.update(set().union(*item["sets"]) if item["sets"] else ())
    return {
        "case": item["case_id"],
        "corpus": item["corpus"],
        "component": item["component"],
        "question": item["question"],
        "tags": item.get("tags", ()),
        "source_review": item.get("source_review"),
        "insufficient": item.get("insufficient", False),
        "source_originals": [row for row in item["history"] if row["id"] in used],
        "verified_witnesses": [sorted(x) for x in item["sets"]],
        "stock": before | {"selected": base},
        "arms": results,
    }


def calibration_comparison(items, cache, model):
    rows = []
    for item in items:
        if not item["sets"] or not item["decisions"]:
            continue
        context = item["decisions"][0]["before_ids"]
        frame = frame_for(item, cache)
        if not frame.fits({frame.ids[k] for k in context}):
            continue
        selected = select(frame, model, context)
        protected = select(frame, model, context, retain=True)
        rows.append(paired_row(item, context, {"companion": selected, "protected": protected}))
    return rows


def historical_panel(cache, model):
    # Exact archived Compression controls. This panel is exposed by design.
    from iteration45_run import frozen
    from iteration63_capacity import archive_scope
    from iteration64_replay import find_history

    from llm_memory_lab.iteration8 import read as read_pinned

    checked = read(OUT.parent / "iteration65/results.json")
    by_id = {r["id"]: r for r in checked["cases"]}
    cases, _, _, _ = frozen()
    diagnoses = {
        r["id"]: r
        for r in read(OUT.parent / "iteration59/case-diagnostics.json")["cases"]
        if r["id"] in by_id
    }
    cap = {r["case"]: r for r in read(OUT.parent / "iteration63/capacity-ledger.json")["cases"]}
    scope = archive_scope(read_pinned(OUT.parent / "iteration60/trace-ledger.json"))
    queries = []
    for case in cases:
        if case["id"] not in by_id:
            continue
        receipt = by_id[case["id"]]
        report = diagnoses[case["id"]]
        info, _ = find_history(scope, case)
        if not info:
            raise ValueError("Earlier known exact archive no longer available")
        _, _, turns, _ = info
        wanted = cap.get(case["id"], {}).get("missing_needed_or_support_ids", ())
        base = receipt["original_stock"]
        # Exposed complete original set is a preservation witness, and archived
        # necessary/support annotations provide a smaller scoring witness.
        existing = (set(base) & set(case["arms"]["necessary"])) | set(
            report["compression"]["support_ids"]
        )
        if report["temporal_review"]:
            existing |= set(report["temporal_review"]["original_ids"]) & set(base)
        missing = set(wanted)
        witnesses = []
        if missing:
            witnesses = [missing | existing]
        elif existing and receipt["diagnosis"] != "confirmed":
            witnesses = [existing]
        item = {
            "case_id": case["id"],
            "component": report["family"],
            "corpus": report["dataset"],
            "question": case["question"],
            "history": turns,
            "sets": witnesses,
            "tags": ["confirmed" if receipt["diagnosis"] == "confirmed" else "sufficient"],
            "source_labels": {
                k: {"label": "essential_support"} for k in report["compression"]["support_ids"]
            },
            "source_review": {
                "audit": receipt["ordinal"],
                "archived_omitted_originals": sorted(missing),
                "witness_scope": "reviewed originals subset where recorded",
            },
        }
        # Compare against Compression's frozen candidate pool to avoid confounding selection
        # with discovery. Reuse frozen channels and exactly the archived source IDs.
        from iteration22_perf import compression

        from llm_memory_lab.iteration8_runner import open_store
        from llm_memory_lab.iteration9 import read_control
        from llm_memory_lab.iteration9_scoring import original_channels

        meta, _, _, _ = info
        *_, criteria, calibration = scope
        _, trace = read_control(meta["track"], meta["family"], meta["variant"], criteria)
        with open_store(OUT, None, len(turns)) as store:
            store.ingest([Message(**m) for m in turns])
            with store.snapshot() as db:
                _, pool, _ = compression(
                    db,
                    Message(**item["question"]),
                    original_channels(trace),
                    calibration,
                )
        if set(base) - pool.keys() or len(pool) != receipt["candidate_count"]:
            raise ValueError("Preserved Compression pool differs")
        full_history = item["history"]
        item["history"] = [m for m in full_history if m["id"] in pool]
        frame = frame_for(item, cache)
        arms = {
            "companion": select(frame, model, base),
            "standalone": select(frame, model),
            "protected": select(frame, model, base, retain=True),
        }
        item["history"] = full_history
        queries.append(paired_row(item, base, arms))
        if len(queries) % 10 == 0:
            print(f"Archive {len(queries)}/{len(by_id)}", flush=True)
    return queries


def new_panel(model, encoder, calibration):
    cases = [i for i in authored() if i["partition"] == "test"] + topical()
    exposed, _ = archive()
    seen_exchanges = {tuple(m["text"] for m in i["history"]) for i in exposed}
    if any(tuple(m["text"] for m in i["history"]) in seen_exchanges for i in cases):
        raise ValueError("Held-out history overlaps a released development prefix")
    del exposed, seen_exchanges
    manifest = [
        {
            "case": r["case_id"],
            "family": r["component"],
            "corpus": r["corpus"],
            "tags": r["tags"],
            "question_sha256": sha256(r["question"]["text"].encode()).hexdigest(),
            "witnesses": [sorted(group) for group in r["sets"]],
        }
        for r in cases
    ]
    write(OUT / "frozen-test-panel.json", manifest)
    results = []
    with TemporaryDirectory(dir=OUT) as work:
        for n, case in enumerate(cases):
            q = Message(**case["question"])
            engine = Engine(Path(work) / f"{n}.sqlite3", encoder)
            engine.extend([Message(**m) for m in case["history"]])
            companion = engine.query(q, model, calibration)
            standalone = engine.query(q, model, calibration, baseline=False)
            no_links = engine.query(
                q,
                model,
                calibration,
                baseline=False,
                stock_incumbent=companion["baseline_ids"],
                use_pairs=False,
            )
            protected = engine.query(
                q,
                model,
                calibration,
                baseline=False,
                stock_incumbent=companion["baseline_ids"],
                retain=True,
            )

            def arm(row):
                return row["ids"], row["payload"], row["trace"] | row["times_ms"]

            edge_audit = []
            if case.get("edges"):
                with closing(sqlite3.connect(":memory:")) as db:
                    frame = frame_for(case, Cache(db, encoder))
                    pairs = [
                        tuple(sorted((frame.ids[a], frame.ids[b]))) for a, b, _ in case["edges"]
                    ]
                    predictions = model.relation.predict(frame.pair_rows(pairs))
                    for (a, b, label), scores in zip(case["edges"], predictions, strict=True):
                        edge_audit.append(
                            {
                                "pair": [a, b],
                                "reviewed": label,
                                "scores": dict(zip(RELATIONS, scores.tolist(), strict=True)),
                                "above_gate": [
                                    r
                                    for r, p in zip(RELATIONS, scores, strict=True)
                                    if p >= model.relation_gate
                                ],
                            }
                        )
            results.append(
                paired_row(
                    case,
                    companion["baseline_ids"],
                    {
                        "companion": arm(companion),
                        "standalone": arm(standalone),
                        "companion_no_links": arm(no_links),
                        "protected": arm(protected),
                    },
                )
                | {"relation_audit": edge_audit}
            )
    return results


def summarize(rows):
    summary = defaultdict(Counter)
    for row in rows:
        for name, arm in row["arms"].items():
            for tag in [row["corpus"], *row["tags"], "all"]:
                x = summary[f"{name}/{tag}"]
                x["n"] += 1
                x["stock_witness"] += row["stock"]["witness"] is True
                x["unjudged_witness"] += row["stock"]["witness"] is None
                x["prototype_witness"] += arm["witness"] is True
                for field in ("recovered_witness", "lost_witness", "feasible_set_was_proposed"):
                    x[field] += bool(arm[field])
                for field in ("lost_known_support", "new_native_breaks", "new_contrast_sources"):
                    x[field] += len(arm[field])
                x["changed"] += arm["selected"] != row["stock"]["selected"]
    return dict(summary)


def main(args):
    model_name = safe_name(args.model)
    model_path = OUT / f"{model_name}.npz"
    training = read(OUT / f"{model_name}-training.json")
    if training["model_sha256"] != digest(model_path):
        raise ValueError("Trained prototype hash changed")
    model = Model.read(model_path)
    encoder = MiniLM()
    if encoder.signature != training["encoder"]:
        raise ValueError("Encoder signature changed")
    calibration = read(OUT.parent / "iteration9/selection.json")["calibration"]["individual"]
    if args.phase == "test":
        if (OUT / "evaluation-freeze.json").exists():
            existing = read(OUT / "evaluation-freeze.json")
            if existing["model_sha256"] != digest(model_path):
                raise ValueError("Final test frozen to a different artifact")
        else:
            write(
                OUT / "evaluation-freeze.json",
                {
                    "model_sha256": digest(model_path),
                    "model": model_name,
                    "scope": "Separate source-reviewed Topical-Chat and authored families",
                    "evaluator_sha256": digest(Path(__file__)),
                    "annotation_sha256": digest(Path(__file__).with_name("data.py")),
                    "runtime_sha256": {
                        p: digest(Path(__file__).with_name(p)) for p in ("engine.py", "live.py")
                    },
                    "serializer_budget": 6000,
                    "model_calls": 0,
                },
            )
        results = new_panel(model, encoder, calibration)
    else:
        with closing(sqlite3.connect(OUT / "embeddings.sqlite3")) as db:
            cache = Cache(db, encoder)
            if args.phase == "calibration":
                items, _ = archive()
                results = calibration_comparison(
                    [i for i in items if i["partition"] == "calibration"], cache, model
                )
            else:
                results = historical_panel(cache, model)
    write(
        OUT / f"{model_name}-{args.phase}.json",
        {
            "training_model": training["model_sha256"],
            "summary": summarize(results),
            "cases": results,
        },
    )
    print(summarize(results).get("companion/all", {}), flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("model")
    parser.add_argument("phase", choices=("calibration", "test", "regression"))
    main(parser.parse_args())
