"""Offline evidence on whether relatedness distinguishes memory necessity."""

import argparse
import re
from collections import Counter, defaultdict
from pathlib import Path

from .external import write_json
from .iteration8 import digest, read
from .iteration8_checkpoint3 import case_path, histories
from .iteration9 import fixed
from .iteration9_scoring import PATHS, bucket
from .iteration10 import load_inputs, require
from .iteration10_experiment import peak, roster
from .iteration10_experiment_report import quantiles
from .iteration11 import score_archive
from .iteration12_profile import profile_case
from .iteration12_report import accumulate, results
from .iteration12_trace import OUT as PRIOR
from .iteration13_losses import OUT
from .memory import search_terms

REFERENCE_NAMES = ("control", "compress", "corrected")
MEMORY_CUE = re.compile(
    r"\b(earlier|previous(?:ly)?|last time|before|remember|as discussed)\b", re.I
)
REFERENCE_CUE = re.compile(r"\b(it|its|they|them|their|this|that|these|those|there|we|our)\b", re.I)


def pins():
    decision = read(PRIOR / "freeze.json")
    summary = read(PRIOR / "summary.json")
    require(
        summary["freeze"] == digest(PRIOR / "freeze.json") and summary["acceptance"]["passes"],
        "Iteration 12 freeze differs",
    )
    return decision, {
        name: digest(PRIOR / name)
        for name in ("freeze.json", "protocol.json", "summary.json", "no-memory.json", "fresh.json")
    }


def archive(track, key, variant, decision):
    p = case_path(PRIOR / "cases", track, key, variant)
    row = read(p)
    require(
        (row["protocol"], row["family"], row["variant"]) == (decision["protocol"], key, variant),
        "Frozen case receipt differs",
    )
    return row


def question_signals(question):
    terms = search_terms(question)
    words = re.findall(r"\w+", question.lower())
    return terms, (
        len(terms),
        words[0]
        if words and words[0] in {"who", "what", "when", "where", "why", "how", "which"}
        else "other",
        bool(MEMORY_CUE.search(question)),
        bool(REFERENCE_CUE.search(question)),
    )


def vote_signature(channels, calibration):
    atoms = set().union(*(channels[path] for path in PATHS))
    return tuple(
        sorted(
            tuple(
                calibration[path][bucket(path, channels[path][seq])]
                if seq in channels[path]
                else -1.0
                for path in PATHS
            )
            for seq in atoms
        )
    )


def cell_summary(rows, field):
    cells = defaultdict(Counter)
    for r in rows:
        cells[r["signatures"][field]][r["strict"]] += 1
    return {
        "cases": len(rows),
        "distinct_signatures": len(cells),
        "mixed_signatures": sum(len(c) == 2 for c in cells.values()),
        "strict_in_mixed": sum(c[True] for c in cells.values() if len(c) == 2),
        "positive_in_mixed": sum(c[False] for c in cells.values() if len(c) == 2),
        "strict_in_strict_only_cells": sum(c[True] for c in cells.values() if len(c) == 1),
    }


def similarity(a, b):
    union = a | b
    return len(a & b) / len(union) if union else 1.0


def wording_pairs(rows):
    chosen = {}
    for fold in ("dev", "validation"):
        cohort = [r for r in rows if r["fold"] == fold]
        negatives = [r for r in cohort if r["strict"]]
        positives = [r for r in cohort if not r["strict"]]
        for name, subset in (
            ("ordinary", positives),
            ("indirect", [r for r in positives if r["expansion_dependent"]]),
        ):
            pairs = [(a, b) for a in negatives for b in subset if a["history"] == b["history"]]
            if pairs:
                a, b = max(pairs, key=lambda p: similarity(set(p[0]["terms"]), set(p[1]["terms"])))
                chosen[f"{fold}/{name}"] = {
                    "similarity": similarity(set(a["terms"]), set(b["terms"])),
                    "strict": [a["family"], a["variant"]],
                    "positive": [b["family"], b["variant"]],
                    "terms": [a["terms"], b["terms"]],
                    "history": a["history"],
                }
    return chosen


def collect(lookup, data, catalogue, protocol, calibration, decision):
    rows = []
    for key, variant, _, question, _ in histories("synthetic", lookup, data, catalogue):
        row = lookup[key, variant]
        archived = archive("synthetic", key, variant, decision)
        terms, cues = question_signals(question.text)
        channels = score_archive("synthetic", key, variant, protocol)
        state = archived["preparing"]["rescue"]
        primary = archived["preparing"]["compress"]["seeds"]
        packed = archived["packed"][decision["selected"]]
        base = (row["history"],)
        rows.append(
            row
            | {
                "terms": terms,
                "signatures": {
                    "query_shape": base + cues,
                    "calibrated_votes": base + vote_signature(channels, calibration),
                    "admission_and_expansion": base
                    + (primary, state["seeds"], state["pre"]["sources"], state["graph"]),
                    "delivery_shape": base
                    + (
                        primary,
                        state["seeds"],
                        state["pre"]["sources"],
                        state["graph"],
                        packed["sources"],
                    ),
                },
            }
        )
    require(len(rows) == len(lookup), "Short-history inventory differs")
    return rows


def describe(rows):
    groups = {n: cell_summary(rows, n) for n in rows[0]["signatures"]}
    groups["cohorts"] = {
        name: {
            "cases": len(group),
            "any_anchor": sum(r["signals"]["any_anchor"] for r in group),
            "memory_cue": sum(r["signatures"]["query_shape"][-2] for r in group),
            "reference_cue": sum(r["signatures"]["query_shape"][-1] for r in group),
        }
        for name, group in (
            ("strict", [r for r in rows if r["strict"]]),
            ("required", [r for r in rows if not r["strict"]]),
            ("weak_lexical", [r for r in rows if r["weak_lexical_support"]]),
            ("expansion_dependent", [r for r in rows if r["expansion_dependent"]]),
        )
    }
    return groups


def transfer(dev, validation, name):
    strict = {r["signatures"][name] for r in dev if r["strict"]}
    positive = {r["signatures"][name] for r in dev if not r["strict"]}
    pure = strict - positive
    return {
        "strict_on_development_strict_only_signature": sum(
            r["strict"] and r["signatures"][name] in pure for r in validation
        ),
        "positive_on_development_strict_only_signature": sum(
            not r["strict"] and r["signatures"][name] in pure for r in validation
        ),
    }


def evidence(data, catalogue, protocol, calibration, decision, source_pins):
    old = read(PRIOR / "no-memory.json")
    lookup = {
        fold: {(r["family"], r["variant"]): r for r in old["cases"] if r["fold"] == fold}
        for fold in ("dev", "validation")
    }
    dev = collect(lookup["dev"], data, catalogue, protocol, calibration, decision)
    development = describe(dev)
    protocol13 = {
        "source_pins": source_pins,
        "auditor_sha256": digest(Path(__file__)),
        "development": development,
        "operational_gate": None,
        "reason": "Diagnostic only. Signature cells and wording pairs are evaluator comparisons.",
    }
    fixed(OUT / "freeze.json", protocol13)
    print(
        "Recorded grouped development diagnostic and retained reference configuration", flush=True
    )
    validation = collect(lookup["validation"], data, catalogue, protocol, calibration, decision)
    rows = dev + validation
    require(len(rows) == 669, "Missing short cases")
    groups = {"dev": development, "validation": describe(validation), "all": describe(rows)}
    anchors = {
        a: {
            n: cell_summary([r for r in rows if r["signals"]["any_anchor"] == a], n)
            for n in rows[0]["signatures"]
        }
        for a in (0, 1)
    }
    write_json(
        OUT / "diagnostic.json",
        {
            "source_pins": source_pins,
            "folds": groups,
            "anchors": anchors,
            "transfer": {n: transfer(dev, validation, n) for n in rows[0]["signatures"]},
            "pairs": wording_pairs(rows),
            "baseline": old["volumes"],
        },
        pretty=True,
    )
    print("Short-history diagnostic complete:", groups["all"], flush=True)


def references(previous, decision, source_pins):
    freeze = read(OUT / "freeze.json")
    require(
        freeze["source_pins"] == source_pins
        and freeze["operational_gate"] is None
        and freeze["auditor_sha256"] == digest(Path(__file__)),
        "Diagnostic freeze differs",
    )
    totals = defaultdict(lambda: defaultdict(Counter))
    seen = set()
    for fold in ("dev", "validation"):
        for (key, variant), unit in roster(previous, fold).items():
            row = archive(unit["track"], key, variant, decision)
            require(row["fold"] == fold and (key, variant) not in seen, "Fold mismatch")
            seen.add((key, variant))
            record = results(row, decision["selected"])
            record = {n: record[n] for n in REFERENCE_NAMES}
            query = (
                "strict_no_memory"
                if row["strict"]
                else "growth"
                if variant.startswith("growth-")
                else "crowding"
                if variant.startswith(("similar-", "unrelated-"))
                else "evidence_required"
                if row["groups"]
                else "other_no_evidence"
            )
            for category in ("all", fold, row["corpus"], query):
                accumulate(row, record, totals[category])
    require(len(seen) == 6090, "Incomplete reference inventory")
    for n in REFERENCE_NAMES:
        require(
            dict(totals["all"][n]) == read(PRIOR / "summary.json")["totals"]["all"][n],
            "Reference totals differ",
        )
    inherited = read(PRIOR / "fresh.json")
    perf = {
        n: quantiles([r["policies"][n]["full_path_ms"] for r in inherited["cases"]])
        for n in REFERENCE_NAMES
    }
    write_json(
        OUT / "references.json",
        {
            "pins": source_pins,
            "cases": len(seen),
            "totals": totals,
            "inherited_preparation_ms": perf,
            "inherited_peak_bytes": inherited["peak_working_set_bytes"],
        },
        pretty=True,
    )
    print("Verified all", len(seen), "reference cases", flush=True)


def fresh(data, catalogue, calibration, decision):
    diagnostic = read(OUT / "diagnostic.json")
    wanted = {
        tuple(case[which])
        for case in diagnostic["pairs"].values()
        for which in ("strict", "positive")
    }
    rows = []
    for key, variant, *hist in histories("synthetic", wanted, data, catalogue):
        rows.append(
            profile_case(
                key, variant, hist, calibration, decision["selected"], decision["protocol"]
            )
        )
    require(len(rows) == len(wanted), "Incomplete fresh reference sample")
    write_json(OUT / "fresh.json", {"cases": rows, "peak_working_set_bytes": peak()}, pretty=True)
    print("Fresh reference parity", len(rows) * len(REFERENCE_NAMES), flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("phase", choices=("diagnostic", "references", "fresh"))
    mode = parser.parse_args().phase
    decision, source_pins = pins()
    previous, data, catalogue, protocol, selection = load_inputs()
    calibration = selection["calibration"]["individual"]
    OUT.mkdir(parents=True, exist_ok=True)
    if mode == "diagnostic":
        evidence(data, catalogue, protocol, calibration, decision, source_pins)
    elif mode == "references":
        references(previous, decision, source_pins)
    else:
        fresh(data, catalogue, calibration, decision)


if __name__ == "__main__":
    main()
