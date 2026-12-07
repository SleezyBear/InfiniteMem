"""Measure delivered originals at matched capacity, keeping final data unopened."""

import argparse
from collections import Counter
from functools import cache
from json import JSONDecodeError
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter, sleep

from llm_memory_lab.store import Message
from research.context_evidence_set.data import OUT as DIRECT
from research.context_evidence_set.data import PRIOR
from research.context_evidence_set.evaluate import CALIBRATION
from research.context_interaction.evaluate import crowded_replay
from research.context_repair.data import OUT as REPAIR
from research.context_repair.runtime import Runtime, sessions, source_map
from research.context_repair.tools.compact_tokenizer import CompactCapacity
from research.context_selection.data import digest, read, write
from research.context_selection.engine import CAP
from research.context_selection.profile import resource
from research.context_selection_phase2.construct import build
from research.context_selector.audit import load_constructor
from research.context_selector.data import witnesses

from .archive import replay
from .data import OUT
from .selector import Edits, Model, exchange
from .train import CONTRAST_MODEL, MODEL

PANELS = (
    "archive",
    "development",
    "previous",
    "crowded",
    "fresh-omissions",
    "other-fresh",
    "structured",
    "held-out",
    "held-out-mixed",
)


def save_progress(path, value):
    for delay in (0.03, 0.06, 0.12, 0.24, 0.48):
        try:
            write(path, value)
            return
        except PermissionError as error:
            if getattr(error, "winerror", None) not in {5, 32}:
                raise
            sleep(delay)
    write(path, value)


def resume_progress(path):
    rows = read(path) if path.exists() else []
    staged = path.with_suffix(".tmp")
    if not staged.exists():
        return rows
    try:
        tail = read(staged)
    except JSONDecodeError:
        return rows
    if (
        isinstance(tail, list)
        and len(tail) == len(rows) + 1
        and tail[:-1] == rows
        and tail[-1]["id"] not in {r["id"] for r in rows}
    ):
        save_progress(path, tail)
        return tail
    return rows


def launch(
    frame,
    bank,
    base,
    full,
    model,
    capacity,
    constructor=None,
    transition=None,
    contextual=None,
    compact=None,
    compact_focus=False,
    multi_add=False,
):
    pool = source_map(frame)
    meter = capacity.meter(frame.question, pool)
    predictions = {}
    begin = perf_counter()
    edit = Edits(frame, bank) if bank is not None else None
    units = (
        tuple(build(frame, constructor, base)[0])
        if edit
        and constructor is not None
        and (model.network.last.shape[1] == 4 or compact is not None)
        else ()
    )
    for name, old in (("characters", base), ("matched-tokens", full)):
        if name == "characters":
            cost, limit = frame.price, CAP
        else:

            @cache
            def cost(group):
                return meter.count(frame.history[i].id for i in group)

            limit = capacity.limit
        active = (
            Edits(frame, bank, measure=cost, limit=limit)
            if edit
            and ((transition and transition[-1] is not None) or contextual or compact)
            and name == "matched-tokens"
            else edit
        )
        chosen, moves = (
            exchange(active, model, old, count=cost, limit=limit, constructor_units=units)
            if active and transition is None and contextual is None and compact is None
            else (set(), [])
        )
        if active and transition:
            from .transition import choose_transition

            verifier, original, student = transition
            chosen, moves = choose_transition(
                active, model, verifier, old, units, cost, limit, original, student
            )
        assessed = 0
        if active and contextual:
            from .contextual_live import choose_contextual, choose_packages

            student, reader, head, native = contextual
            if native:
                chosen, moves, assessed = choose_packages(
                    active, model, student, reader, head, old, cost, limit, units
                )
            else:
                chosen, moves, assessed = choose_contextual(
                    active, model, student, reader, head, old, cost, limit
                )
        if active and compact:
            from .compact import select

            chosen, moves, assessed = select(
                active,
                compact,
                old,
                cost,
                limit,
                units,
                focused=compact_focus,
                multi=multi_add,
            )
        selected = [frame.history[i].id for i in sorted(chosen)]
        current = capacity.exact(frame.question, pool, selected)
        if current != meter.count(selected) or current > capacity.limit:
            raise ValueError("Prompt capacity check failed")
        predictions[name] = {
            "stock": old,
            "selected": selected,
            "moves": [
                {
                    "source": frame.history[i].id,
                    "added": [frame.history[j].id for j in added],
                    "removed": [frame.history[j].id for j in removed],
                }
                for i, added, removed in moves
            ],
            "characters": frame.price(chosen),
            "tokens": current,
            "contextual_assessments": assessed,
            "pool": [m.id for m in frame.history],
        }
    return predictions, (perf_counter() - begin) * 1000


def score(case, outcome):
    old, new = set(outcome["stock"]), set(outcome["selected"])
    approved = witnesses(case)
    known = set().union(*approved)
    known_support = set(case.get("known_support", ()))
    for parents in case.get("dependencies", {}).values():
        known_support.update(parents)
    source = {m["id"]: m for m in case["history"]}

    def missing_links(ids):
        return {
            i for i in ids if source[i]["reply_to"] in source and source[i]["reply_to"] not in ids
        }

    stock_complete, final_complete = [any(w <= group for w in approved) for group in (old, new)]
    return outcome | {
        "before_complete": stock_complete,
        "complete": final_complete,
        "gains": final_complete and not stock_complete,
        "losses": stock_complete and not final_complete,
        "essential_source_gains": sorted((new - old) & known),
        "essential_source_losses": sorted((old - new) & known) if not final_complete else [],
        "support_lost": sorted((old - new) & known_support),
        "known_competitor_added": sorted((new - old) & set(case.get("distractors", ()))),
        "new_reply_omissions": sorted(missing_links(new) - missing_links(old)),
        "candidate_has_witness": any(w <= set(outcome["pool"]) for w in approved),
    }


def evaluate(
    panel,
    allow_final,
    contrast,
    use_transition,
    use_student,
    use_contextual,
    native_contextual,
    use_compact,
    focus,
    multi_add=False,
):
    pins = read(OUT / ("contrast-receipt.json" if contrast else "training-receipt.json"))
    path = CONTRAST_MODEL if contrast else MODEL
    if digest(path) != pins["weights"]:
        raise ValueError("Trained model changed")
    independent = panel in {"held-out", "held-out-mixed"}
    if independent and not allow_final:
        raise ValueError("Independent roster is reserved until the development gates pass")
    capacity = CompactCapacity()
    model = Model.load(path)
    transition = None
    contextual = None
    compact = None
    if use_transition:
        from .distill import STUDENT
        from .transition import PROPOSAL_MODEL, STUDENT_TRANSITION

        receipt = read(OUT / f"{'student-' if use_student else ''}transition-receipt.json")
        stage = STUDENT_TRANSITION if use_student else PROPOSAL_MODEL
        if digest(stage) != receipt["weights"] or receipt["upstream"] != pins["weights"]:
            raise ValueError("Trained transition artifacts differ")
        if use_student and digest(STUDENT) != receipt["student_upstream"]:
            raise ValueError("Distilled source model differs")
        transition = (
            Model.load(stage),
            Model.load(MODEL),
            Model.load(STUDENT) if use_student else None,
        )
        pins = receipt
    if use_compact:
        from .compact import COMPACT_MODEL, FOCUS_MODEL
        from .contextual import NATIVE_MODEL

        stage = FOCUS_MODEL if focus else COMPACT_MODEL
        receipt = read(OUT / ("focused-receipt.json" if focus else "compact-receipt.json"))
        if digest(stage) != receipt["weights"] or digest(NATIVE_MODEL) != receipt["teacher"]:
            raise ValueError("Compact context selection artifact changed")
        compact = Model.load(stage)
        pins = receipt
    if use_contextual:
        from .contextual import MODEL as JOINT
        from .contextual import NATIVE_MODEL, ContextReader
        from .distill import STUDENT

        stage = NATIVE_MODEL if native_contextual else JOINT
        receipt = read(OUT / f"{'native-' if native_contextual else ''}contextual-receipt.json")
        if (
            digest(stage) != receipt["weights"]
            or digest(STUDENT) != read(OUT / "student-receipt.json")["weights"]
        ):
            raise ValueError("Contextual selection artifact changed")
        contextual = (
            Model.load(STUDENT),
            ContextReader(bounded=True),
            Model.load(stage),
            native_contextual,
        )
        pins = receipt
    constructor = load_constructor()
    release = (
        pins["weights"][:12]
        + ("-bounded" if use_contextual else "")
        + ("-multi" if multi_add else "")
    )
    if use_compact:
        from .compact import (
            COMPLETE_MODEL,
            COMPLETE_MODEL_BASE,
            COMPLETE_MODEL_TOPICAL,
            STOCK_MODEL,
            STOCK_MODEL_ARCHIVE,
            STOCK_MODEL_TOPICAL,
            WITNESS_MODEL,
        )

        for label, path in (
            ("-c", COMPLETE_MODEL),
            ("-cb", COMPLETE_MODEL_BASE),
            ("-ct", COMPLETE_MODEL_TOPICAL),
            ("-s", STOCK_MODEL),
            ("-sa", STOCK_MODEL_ARCHIVE),
            ("-st", STOCK_MODEL_TOPICAL),
        ):
            if path.exists():
                release += label + digest(path)[:8]
        if WITNESS_MODEL.exists():
            release += "-w" + digest(WITNESS_MODEL)[:8]
        release += "-sel4b"
    report_file = OUT / f"{panel}-{release}-progress.json"
    records = resume_progress(report_file)
    done = {r["id"] for r in records}
    unsupported = []

    def collect(x, outcomes, stages):
        predictions, elapsed = outcomes
        records.append(
            {
                "id": x["case_id"],
                "family": x["family"],
                "cohort": x["cohort"],
                "question": x["question"]["text"],
                "ordinal": x.get("review"),
                "arms": {k: score(x, v) for k, v in predictions.items()},
                "edit_ms": elapsed,
                "routing": stages,
            }
        )
        save_progress(report_file, records)
        if resource()["peak_working_set_bytes"] > 500_000_000:
            raise RuntimeError("Evaluation exceeded the 500 MB working-set ceiling")
        if len(records) % 8 == 0:
            print(panel, len(records), flush=True)

    if panel == "archive":
        for row, frame, bank, base, full in replay(done):
            collect(
                row,
                launch(
                    frame,
                    bank,
                    base,
                    full,
                    model,
                    capacity,
                    constructor,
                    transition,
                    contextual,
                    compact,
                    focus,
                    multi_add,
                ),
                {},
            )
    else:
        path = {
            "development": OUT / "development.json",
            "fresh-omissions": REPAIR / "fresh.json",
            "previous": PRIOR / "corpus-test.json",
            "other-fresh": DIRECT / "test.json",
            "structured": DIRECT / "structured.json",
            "held-out": OUT / "held-out.json",
            "held-out-mixed": OUT / "held-out-mixed.json",
        }
        cases = crowded_replay() if panel == "crowded" else read(path[panel])
        if panel == "development":
            # Model selection uses the same deterministic stratification for all fits.
            counts = Counter()
            vetted = []
            for c in cases:
                if counts[c["cohort"]] >= 14:
                    continue
                counts[c["cohort"]] += 1
                if any(
                    m["role"] not in {"user", "assistant"}
                    or m["role"] == "assistant"
                    and not m.get("model")
                    or m["role"] == "user"
                    and m.get("model") is not None
                    for m in c["history"]
                ):
                    unsupported.append(
                        {
                            "id": c["case_id"],
                            "cohort": c["cohort"],
                            "reason": "original_roles_outside_live_store_schema",
                        }
                    )
                else:
                    vetted.append(c)
            cases = vetted
        cal = read(CALIBRATION)["calibration"]["individual"]
        for items in sessions(cases, done):
            with (
                TemporaryDirectory(dir=OUT) as root,
                Runtime(Path(root) / "memory.sqlite3") as engine,
            ):
                engine.extend([Message(**m) for m in items[0]["history"]])
                for c in items:
                    q = Message(**c["question"])
                    outcome, timing = engine.request(
                        q,
                        constructor,
                        cal,
                        capacity,
                        lambda f, b, s, t: launch(
                            f,
                            b,
                            s,
                            t,
                            model,
                            capacity,
                            constructor,
                            transition,
                            contextual,
                            compact,
                            focus,
                            multi_add,
                        ),
                    )
                    collect(c, outcome, timing)
    totals = {
        k: {
            name: sum(int(r["arms"][k][name]) for r in records)
            for name in (
                "before_complete",
                "complete",
                "gains",
                "losses",
                "candidate_has_witness",
            )
        }
        | {"cases": len(records)}
        for k in ("characters", "matched-tokens")
    }
    write(
        OUT / f"{panel}-{release}-results.json",
        {
            "weights": pins["weights"],
            "independent": independent,
            "totals": totals,
            "cases": records,
            "unsupported_live_sources": unsupported,
            "answering_calls": 0,
            "process_resource": resource(),
        },
    )
    print(panel, totals, flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("panels", nargs="+", choices=PANELS)
    parser.add_argument("--frozen-final", action="store_true")
    parser.add_argument("--multi-add", action="store_true")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--contrast", action="store_true")
    mode.add_argument("--transition", action="store_true")
    mode.add_argument("--student", action="store_true")
    mode.add_argument("--contextual", action="store_true")
    mode.add_argument("--native-contextual", action="store_true")
    mode.add_argument("--compact", action="store_true")
    mode.add_argument("--focused", action="store_true")
    args = parser.parse_args()
    for p in args.panels:
        evaluate(
            p,
            args.frozen_final,
            args.contrast
            or args.transition
            or args.student
            or args.contextual
            or args.native_contextual
            or args.compact
            or args.focused,
            args.transition or args.student,
            args.student,
            args.contextual or args.native_contextual,
            args.native_contextual,
            args.compact or args.focused,
            args.focused,
            args.multi_add,
        )
