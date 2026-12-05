"""Train and replay a shallow tree on the fixed Iteration 41 development data."""

import argparse
import hashlib
import json
import tracemalloc
from collections import Counter, defaultdict
from math import ceil
from pathlib import Path
from statistics import median
from time import perf_counter_ns

import psutil
from iteration42_tree import (
    CLASSES,
    FEATURES,
    HARM_COST,
    MAX_DEPTH,
    MIN_LEAF,
    choose,
    class_name,
    fit,
    predict,
    vector,
)

from llm_memory_lab.iteration8 import digest, read
from llm_memory_lab.iteration9 import fixed
from llm_memory_lab.iteration10 import require
from llm_memory_lab.memory import Source, _serialize
from llm_memory_lab.store import Message

ROOT = Path("outputs")
DATA = ROOT / "iteration41/completed"
OUT = ROOT / "iteration42"
CAP = 6000
CURVE = ("25", "50", "75", "100")
INPUTS = (
    "case-targets.jsonl",
    "originals.jsonl",
    "contexts.jsonl",
    "runtime-features.jsonl",
    "all-decisions.jsonl",
    "training-targets.jsonl",
    "calibration-targets.jsonl",
    "learning-curve-components.json",
)


def jsonl(path):
    with path.open(encoding="utf-8") as file:
        return [json.loads(line) for line in file]


def input_pins():
    manifest = read(DATA / "hashes.json")
    actual = {name: digest(DATA / name) for name in INPUTS}
    require(all(manifest[name] == pin for name, pin in actual.items()), "Frozen input hash changed")
    prior = {
        "pilot_cards": ROOT / "iteration41/review-cards.json",
        "pilot_38_sources": ROOT / "iteration38/review-source.json",
        "reviewed_updates": ROOT / "iteration41/expanded/update-semantic-review.json",
        "update_roster": ROOT / "iteration32/replay.json",
    }
    return actual | {path.as_posix(): digest(path) for path in prior.values()}


def protocol():
    return {
        "inputs": input_pins(),
        "runner": digest(Path(__file__)),
        "ranker": digest(Path(__file__).with_name("iteration42_tree.py")),
        "population": "frozen Iteration 41 training and calibration only",
        "cap": CAP,
        "curve": CURVE,
        "features": FEATURES,
        "classes": CLASSES,
        "tree": {"criterion": "weighted Gini", "max_depth": MAX_DEPTH, "minimum_leaf": MIN_LEAF},
        "weights": "equal mass per class, per component within class, and per row within each",
        "keep_label": "neutral in training; explicit zero utility in operational ranking",
        "score": f"weighted beneficial leaf share minus {HARM_COST} times harmful leaf share",
        "operational_policy": "score every saved operational alternative, including unreviewed",
        "tie_rule": "Keep at zero. Preserve recorded enumeration order among positive ties.",
        "model_selection": "No threshold or parameter tuning; report all frozen curve points",
        "reference_arms": ["compression", "ranker", "operational_oracle", "reviewer_oracle"],
    }


def load_data():
    cases = {r["case_id"]: r for r in jsonl(DATA / "case-targets.jsonl")}
    originals = {r["case_id"]: r for r in jsonl(DATA / "originals.jsonl")}
    contexts = {r["pair_id"]: r for r in jsonl(DATA / "contexts.jsonl")}
    features = {r["pair_id"]: r for r in jsonl(DATA / "runtime-features.jsonl")}
    decisions = {r["pair_id"]: r for r in jsonl(DATA / "all-decisions.jsonl")}
    labelled = {p: jsonl(DATA / f"{p}-targets.jsonl") for p in ("training", "calibration")}
    require(contexts.keys() == features.keys() == decisions.keys(), "Pair join changed")
    require(originals.keys() == cases.keys(), "Question join changed")
    expected = {"training": (315, 71, 735), "calibration": (185, 17, 593)}
    families = {}
    for p, (questions, components, pairs) in expected.items():
        partition = [row for row in cases.values() if row["partition"] == p]
        families[p] = {row["component"] for row in partition}
        require(
            (len(partition), len(families[p]), len(labelled[p])) == (questions, components, pairs),
            "Frozen fold counts differ",
        )
        for row in labelled[p]:
            require(
                row["partition"] == p
                and row["definitive"]
                and row == decisions[row["pair_id"]]
                and cases[row["case_id"]]["partition"] == p
                and class_name(row["verdict"]) in CLASSES,
                "Ineligible learning label",
            )
    require(not families["training"] & families["calibration"], "Family folds overlap")
    curve = read(DATA / "learning-curve-components.json")
    previous = set()
    for k in CURVE:
        selected = set(curve[k])
        require(previous < selected <= families["training"], "Curve components are invalid")
        previous = selected
    require(
        previous == {cases[r["case_id"]]["component"] for r in labelled["training"]},
        "Full curve must use all definitively labelled training components",
    )
    return cases, originals, contexts, features, decisions, labelled, curve


def reference_annotations():
    pilot = read(ROOT / "iteration41/review-cards.json")["cases"]
    indexed = {row["id"]: row for row in pilot if row["baseline"] is not None}
    prior = {row["id"]: row for row in read(ROOT / "iteration38/review-source.json")["cases"]}
    groups = {
        row["id"]: [
            {row["turns"][str(i)]["id"] for i in group} for group in prior[row["family"]]["groups"]
        ]
        for row in indexed.values()
        if row["family"] in prior
    }
    updates = read(ROOT / "iteration41/expanded/update-semantic-review.json")
    historical = {
        (row["family"], row["variant"]): row["states"]
        for row in read(ROOT / "iteration32/replay.json")["rows"]
        if row["states"]
    }
    return indexed, groups, updates, historical


class Evidence:
    def __init__(self, case, history, baseline, refs):
        self.question = Message(**history["question"])
        self.original = {
            m["id"]: Source(i, Message(**m)) for i, m in enumerate(history["history"], 1)
        }
        self.base = tuple(baseline)
        _, pilot_groups, updates, historical = refs
        self.groups = [set(g) for g in case.get("native_registered_groups", [])]
        self.groups = pilot_groups.get(case["case_id"], self.groups)
        self.sessions = case.get("session_groups")
        self.witnesses = [set(w) for w in case.get("reviewed_sufficient_alternatives", [])]
        self.edges = set(map(tuple, case.get("reviewed_dependencies", [])))
        self.edges.update(
            (key, source.message.reply_to)
            for key, source in self.original.items()
            if source.message.reply_to in self.original
        )
        self.roles = {
            kind: {key for key, label in case["source_labels"].items() if label["label"] == kind}
            for kind in ("essential_support", "useful_background", "irrelevant", "misleading")
        }
        self.update = updates.get(case["case_id"])
        self.old_new = historical.get((case.get("family"), case.get("variant")))
        # Only latest states explicitly deemed essential enter the exact-current metric.
        self.latest = (
            self.update["original_ids"][1]
            if (self.update and self.update["roles"][1] == "E")
            else None
        )
        self.before = self.measure(self.base)

    def measure(self, keys):
        ids = set(keys)
        require(
            len(ids) == len(keys) and ids <= self.original.keys(),
            "Original message identity differs",
        )
        evidence, text = _serialize(self.question, {k: self.original[k] for k in ids})
        require(
            [m.id for m in evidence] == list(keys) and len(text) <= CAP,
            "Selected context order or capacity differs",
        )
        represented = {self.sessions[k] for k in ids} if self.sessions is not None else ids
        hits = {i for i, group in enumerate(self.groups) if group & represented}
        return {
            "hits": hits,
            "complete": len(hits) == len(self.groups) if self.groups else None,
            "reviewed_sufficient": any(w <= ids for w in self.witnesses)
            if self.witnesses
            else None,
            "broken": {
                (child, parent)
                for child, parent in self.edges
                if child in ids and parent not in ids
            },
            "latest": self.latest in ids if self.latest is not None else None,
            "both_states": set(self.old_new) <= ids if self.old_new else None,
            "chars": len(text),
            "context_sha256": hashlib.sha256(text.encode("utf-8")).hexdigest(),
        } | {kind: ids & tagged for kind, tagged in self.roles.items()}

    def compare(self, keys):
        after = self.measure(keys)
        before = self.before
        delta = {}
        for key in ("hits", "essential_support", "useful_background", "irrelevant", "misleading"):
            delta[f"{key}_gained"] = len(after[key] - before[key])
            delta[f"{key}_lost"] = len(before[key] - after[key])
        for key in ("complete", "reviewed_sufficient", "latest", "both_states"):
            delta[f"{key}_gained"] = before[key] is False and after[key] is True
            delta[f"{key}_lost"] = before[key] is True and after[key] is False
        delta["new_broken_dependencies"] = len(after["broken"] - before["broken"])
        delta["registered_hits"] = len(after["hits"])
        delta["registered_total"] = len(self.groups)
        for key in (
            "complete",
            "reviewed_sufficient",
            "latest",
            "both_states",
            "chars",
            "context_sha256",
        ):
            delta[key] = after[key]
        delta["explicit_irrelevant"] = len(after["irrelevant"])
        delta["required_group_ids_gained"] = sorted(after["hits"] - before["hits"])
        delta["required_group_ids_lost"] = sorted(before["hits"] - after["hits"])
        delta["dependency_ids_broken"] = sorted(after["broken"] - before["broken"])
        return delta


def safe_gain(delta):
    return not any(
        delta[key]
        for key in (
            "hits_lost",
            "essential_support_lost",
            "useful_background_lost",
            "new_broken_dependencies",
        )
    )


def oracle(rows, evidence, contexts):
    best, rank = None, None
    for row in rows:
        if not (row["definitive"] and row["verdict"] == "beneficial"):
            continue
        pair = row["pair_id"]
        delta = evidence.compare(contexts[pair]["after_ids"])
        if not safe_gain(delta):
            continue
        score = (
            delta["hits_gained"],
            delta["essential_support_gained"],
            delta["useful_background_gained"],
            delta["irrelevant_lost"],
        )
        if rank is None or score > rank:
            best, rank = pair, score
    return best


def case_panel(cases, originals, contexts, features, decisions):
    refs = reference_annotations()
    by_case = defaultdict(list)
    for row in decisions.values():
        by_case[row["case_id"]].append(row)
    result = []
    for key, case in cases.items():
        if case["partition"] != "calibration":
            continue
        rows = by_case[key]
        require(case["archived_compression"], "Calibration case lacks Compression ancestry")
        options = [
            features[r["pair_id"]]
            for r in rows
            if r["operational_candidate"]
            and contexts[r["pair_id"]]["before_ids"] != contexts[r["pair_id"]]["after_ids"]
        ]
        if rows:
            base = contexts[rows[0]["pair_id"]]["before_ids"]
            require(
                all(contexts[r["pair_id"]]["before_ids"] == base for r in rows),
                "A question has inconsistent candidate baselines",
            )
        else:
            require(key in refs[0], "Missing archived Compression context")
            card = refs[0][key]
            base = [card["turns"][str(i)]["id"] for i in card["baseline"]["turns"]]
        evidence = Evidence(case, originals[key], base, refs)
        require(
            all(features[r["pair_id"]]["before_chars"] == evidence.before["chars"] for r in rows),
            "Baseline length does not match frozen feature receipt",
        )
        operational = oracle((r for r in rows if r["operational_candidate"]), evidence, contexts)
        reviewer = oracle(
            (r for r in rows if any(name.startswith("reviewer") for name in r["origins"])),
            evidence,
            contexts,
        )
        result.append((key, case, evidence, options, operational, reviewer))
    require(len(result) == 185, "Calibration question scope changed")
    return result


def distribution(values):
    return {
        "median": median(values),
        "p95": sorted(values)[ceil(0.95 * len(values)) - 1],
        "maximum": max(values),
    }


def prediction_stats(model, labels, features):
    matrix = {a: Counter({p: 0 for p in CLASSES}) for a in CLASSES}
    for row in labels:
        a = class_name(row["verdict"])
        values = predict(model, vector(features[row["pair_id"]]))
        p = CLASSES[max(range(len(CLASSES)), key=values.__getitem__)]
        matrix[a][p] += 1
    f1 = {}
    for label in CLASSES:
        true = matrix[label][label]
        denominator = sum(matrix[label].values()) + sum(r[label] for r in matrix.values())
        f1[label] = 2 * true / denominator if denominator else 0
    return {
        "n": len(labels),
        "matrix": matrix,
        "f1": f1,
        "macro_f1": sum(f1.values()) / len(CLASSES),
        "accuracy": sum(matrix[cl][cl] for cl in CLASSES) / len(labels) if labels else None,
    }


def summarize(rows, arm):
    results = [row["arms"][arm] for row in rows]
    fields = (
        "hits",
        "complete",
        "reviewed_sufficient",
        "essential_support",
        "useful_background",
        "irrelevant",
        "misleading",
        "latest",
        "both_states",
    )
    return {
        "n": len(rows),
        "options": sum(row["operational_options"] for row in rows),
        "case_decisions": dict(Counter(x["verdict"] for x in results)),
        "incorrect_keep_known_gain_available": sum(
            x["verdict"] == "keep" and row["arms"]["operational_oracle"]["verdict"] == "beneficial"
            for x, row in zip(results, rows, strict=True)
        )
        if arm == "ranker"
        else None,
        "incorrect_change_known_harm": sum(x["verdict"] == "harmful" for x in results),
        "registered_hits": sum(x["registered_hits"] for x in results),
        "registered_total": sum(x["registered_total"] for x in results),
        "complete_questions": sum(x["complete"] is True for x in results),
        "complete_question_denominator": sum(x["complete"] is not None for x in results),
        "latest_present": sum(x["latest"] is True for x in results),
        "latest_denominator": sum(x["latest"] is not None for x in results),
        "both_states_present": sum(x["both_states"] is True for x in results),
        "both_states_denominator": sum(x["both_states"] is not None for x in results),
        "new_broken_dependencies": sum(x["new_broken_dependencies"] for x in results),
        "explicit_irrelevant": sum(x["explicit_irrelevant"] for x in results),
        "chars": distribution([x["chars"] for x in results]),
        "context_chars_total": sum(x["chars"] for x in results),
        "paired": {
            f"{key}_{direction}": sum(x[f"{key}_{direction}"] for x in results)
            for key in fields
            for direction in ("gained", "lost")
        },
    }


def evaluate(model, panel, contexts, features, decisions):
    rows, timings = [], []
    for key, case, evidence, options, operational, reviewer in panel:
        start = perf_counter_ns()
        selected, score = choose(model, options)
        timings.append((perf_counter_ns() - start) / 1e6)
        arms = {}
        for arm, pair in zip(
            ("compression", "ranker", "operational_oracle", "reviewer_oracle"),
            (None, selected, operational, reviewer),
            strict=True,
        ):
            chosen = contexts[pair]["after_ids"] if pair is not None else evidence.base
            delta = evidence.compare(chosen)
            require(
                pair is None or features[pair]["after_chars"] == delta["chars"],
                "Chosen serialized context differs from the frozen proposal",
            )
            verdict = (
                decisions[pair]["verdict"]
                if pair and decisions[pair]["definitive"]
                else ("unreviewed" if pair else "keep")
            )
            arms[arm] = {"pair_id": pair, "verdict": verdict, "source_ids": list(chosen)} | delta
        rows.append(
            {
                "case_id": key,
                "corpus": case["corpus"],
                "family": case["component"],
                "capacity": case["capacity"]["status"],
                "operational_options": len(options),
                "ranker_score": score,
                "arms": arms,
            }
        )
    tracemalloc.start()
    try:
        for _, _, _, options, _, _ in panel:
            choose(model, options)
        _, peak = tracemalloc.get_traced_memory()
    finally:
        tracemalloc.stop()
    cohorts = {
        "all": rows,
        "synthetic": [r for r in rows if r["corpus"] == "synthetic"],
        "conversational": [r for r in rows if r["corpus"] != "synthetic"],
    }
    results = {
        name: {arm: summarize(data, arm) for arm in data[0]["arms"]}
        for name, data in cohorts.items()
    }
    return (
        rows,
        results,
        {"selection_ms": distribution(timings), "incremental_python_peak_bytes": peak},
    )


def run(expected, frozen_pin):
    require(
        json.loads(json.dumps(protocol())) == expected,
        "Implementation or dataset differs from the freeze",
    )
    cases, originals, contexts, features, decisions, labelled, curve = load_data()
    panel = case_panel(cases, originals, contexts, features, decisions)
    op_calibration = [r for r in labelled["calibration"] if r["operational_candidate"]]
    reviewer_calibration = [r for r in labelled["calibration"] if not r["operational_candidate"]]
    observed = defaultdict(set)
    for row in op_calibration:
        observed[vector(features[row["pair_id"]])].add(class_name(row["verdict"]))
    process = psutil.Process()
    pinned = {}
    for fraction in CURVE:
        members = set(curve[fraction])
        rows = [r for r in labelled["training"] if cases[r["case_id"]]["component"] in members]
        samples = [
            (
                vector(features[r["pair_id"]]),
                class_name(r["verdict"]),
                cases[r["case_id"]]["component"],
            )
            for r in rows
        ]
        start = perf_counter_ns()
        tree = fit(samples)
        fit_ms = (perf_counter_ns() - start) / 1e6
        model_file = OUT / f"model-{fraction}.json"
        model_pin = fixed(
            model_file,
            {
                "protocol": frozen_pin,
                "subset": fraction,
                "features": FEATURES,
                "class_order": CLASSES,
                "members": curve[fraction],
                "tree": tree,
            },
        )
        measured, summary, resource = evaluate(tree, panel, contexts, features, decisions)
        path = OUT / f"evaluation-{fraction}.json"
        memory = process.memory_info()
        receipt = fixed(
            path,
            {
                "model_sha256": model_pin,
                "training_families": len(members),
                "training_comparisons": len(rows),
                "training_labels": Counter(class_name(r["verdict"]) for r in rows),
                "training_reviewer_only": sum(not r["operational_candidate"] for r in rows),
                "prediction": {
                    "all": prediction_stats(tree, labelled["calibration"], features),
                    "operational": prediction_stats(tree, op_calibration, features),
                    "reviewer_only": prediction_stats(tree, reviewer_calibration, features),
                },
                "calibration": summary,
                "resource": resource
                | {
                    "training_ms": fit_ms,
                    "model_bytes": model_file.stat().st_size,
                    "experiment_rss_bytes": memory.rss,
                    "experiment_peak_rss_bytes": getattr(memory, "peak_wset", memory.rss),
                },
                "rows": measured,
            },
        )
        pinned[fraction] = {"model": model_pin, "evaluation": receipt}
        print(
            f"25–100 curve: finished {fraction}% ({len(rows)} definitive training choices).",
            flush=True,
        )
    fixed(
        OUT / "complete.json",
        {
            "protocol": frozen_pin,
            "curve": pinned,
            "cases": len(panel),
            "identical_feature_vectors_with_conflicting_classes": sum(
                len(labels) > 1 for labels in observed.values()
            ),
        },
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=("freeze", "run"))
    args = parser.parse_args()
    OUT.mkdir(exist_ok=True)
    path = OUT / "protocol.json"
    if args.stage == "freeze":
        print(fixed(path, protocol()))
    else:
        expected = read(path)
        # Normalize the tuple/list representation before comparison.
        require(
            not (OUT / "complete.json").exists(), "The frozen four-model experiment is complete"
        )
        run(expected, digest(path))


if __name__ == "__main__":
    main()
