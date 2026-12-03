"""Frozen matched-pair feasibility test of marginal conversational evidence."""

import argparse
from collections import Counter
from dataclasses import asdict
from math import ceil
from pathlib import Path
from statistics import median
from time import perf_counter

from iteration22_cross import MANIFEST, CrossEncoder
from iteration22_perf import check_ram, timed
from iteration24 import original_inputs
from iteration24_cohort import spec
from iteration27 import RequestScorer
from iteration28_cases import CONTROLLED, NATURAL

from llm_memory_lab.assembly import Source
from llm_memory_lab.external import write_json
from llm_memory_lab.iteration8 import digest, read
from llm_memory_lab.iteration8_runner import BatchEncoder, CachedModelBatches
from llm_memory_lab.iteration9 import fixed
from llm_memory_lab.iteration10 import load_inputs, require
from llm_memory_lab.iteration10_experiment import peak
from llm_memory_lab.iteration13 import pins
from llm_memory_lab.store import Message

OUT = Path("outputs/iteration28")
PROTOCOL = OUT / "protocol.json"
FOLDS = ("dev", "validation")
POSITIVE = {"direct", "joint", "support", "outdated"}
EXPECTED = POSITIVE | {
    "answer-in-background",
    "redundant",
    "insufficient",
    "wrong-experience",
    "no-memory",
    "uncertain",
}
METHODS = ("individual", "exchange", "contribution")


def neighborhood(messages, i):
    selected = {i}
    focus = messages[i - 1]
    for j, message in enumerate(messages, 1):
        if message.id == focus.reply_to or message.reply_to == focus.id:
            selected.add(j)
        if abs(j - i) == 1 and message.conversation_id == focus.conversation_id:
            selected.add(j)
    return sorted(selected)


def case(
    identity,
    fold,
    origin,
    question,
    messages,
    background,
    candidate,
    negative,
    kind,
    review,
    exchanges,
):
    require(len({background, candidate, negative}) == 3, "Overlapping prompt roles")
    inputs = {
        "A": [candidate],
        "A-negative": [negative],
        "B": [background],
        "C": sorted([background, candidate]),
        "D": sorted([background, negative]),
        "exchange": exchanges[0],
        "exchange-negative": exchanges[1],
    }
    ids = {i for group in inputs.values() for i in group}
    return {
        "id": identity,
        "fold": fold,
        "origin": origin,
        "question": asdict(question),
        "kind": kind,
        "review": review,
        "turns": {str(i): asdict(messages[i - 1]) for i in sorted(ids)},
        "inputs": {name: [messages[i - 1].id for i in group] for name, group in inputs.items()},
    }


def prepare():
    require(not PROTOCOL.exists(), "Existing frozen protocol")
    _, data, catalogue, _, _ = load_inputs()
    frozen, frozen_inputs = pins()
    root = OUT.parent
    old = {r["family"] for r in read(root / "iteration22/cohort.json")}
    p24 = read(root / "iteration24/roster.json")
    old.update(r["family"] for r in p24["pilot"] + sum(p24["relevance"].values(), []))
    old.update(
        r["family"] for r in sum(read(root / "iteration27/protocol.json")["roster"].values(), [])
    )
    scope = {
        (f, v, fold)
        for f, v, fold, _, track in read(root / "iteration21/natural-scope.json")
        if track == "convomem"
    }
    requested = {}
    specs = []
    for fold, rows in NATURAL.items():
        for f, *values in rows:
            require(f not in old and (f, f, fold) in scope, "Natural family is not fresh Set A")
            require(f not in requested, "Repeated family")
            requested[f] = values
            specs.append(spec("convomem", (f, f), frozen))
    cases = []
    for row, messages, question, labels, _ in original_inputs(specs, data, catalogue):
        f = row["family"]
        b, c, d, kind, review = requested[f]
        require(bool(labels.hits({messages[c - 1].id})), "Candidate lacks source evidence pin")
        require(not labels.hits({messages[d - 1].id}), "Verified negative overlaps source evidence")
        cases.append(
            case(
                f,
                row["fold"],
                "Set A",
                question,
                messages,
                b,
                c,
                d,
                kind,
                review,
                (neighborhood(messages, c), neighborhood(messages, d)),
            )
        )
    require({r["id"] for r in cases} == requested.keys(), "Natural input coverage differs")
    for fold, rows in CONTROLLED.items():
        for n, (kind, question, background, target, negative, review) in enumerate(rows):
            f = f"controlled-{fold}-{n}"
            msgs = [
                Message(f"{f}-{i}", f, f"2025-01-01T12:0{i}:00Z", "user", text)
                for i, text in enumerate((background, target, negative), 1)
            ]
            q = Message(f"{f}-q", f, "2025-01-01T13:00:00Z", "user", question)
            connected = [1, 2] if kind in {"joint", "support", "outdated", "redundant"} else [2]
            cases.append(
                case(f, fold, "controlled", q, msgs, 1, 2, 3, kind, review, (connected, [3]))
            )
    for fold in FOLDS:
        rows = [r for r in cases if r["fold"] == fold]
        counts = Counter(r["kind"] for r in rows)
        require(len(rows) == 19 and counts.keys() == EXPECTED, "Required case roles missing")
        require(
            sum(counts[k] for k in POSITIVE) >= 10 and counts["support"] >= 2,
            "Insufficient positive-negative or supporting comparisons",
        )
        require(counts["no-memory"] == 2, "Strict no-memory coverage differs")
    cases.sort(key=lambda r: (FOLDS.index(r["fold"]), r["id"]))
    code = [
        Path(__file__),
        MANIFEST,
        *(
            Path(__file__).with_name(name)
            for name in (
                "iteration28_cases.py",
                "iteration22_cross.py",
                "iteration27.py",
            )
        ),
    ]
    protocol = {
        "cases": cases,
        "scripts": {p.as_posix(): digest(p) for p in code},
        "inputs": frozen_inputs,
        "batch": 1,
        "peak_target": 250_000_000,
        "peak_ceiling": 500_000_000,
        "p95_max_ms": 1000,
        "review": "Set A source labels cross-checked with full turns; authored controls reviewed "
        "against their explicit facts and counterfactual rationale before inference.",
        "calibration": "For each method maximize development balanced accuracy, then sensitivity, "
        "then choose the lowest cutoff. Apply once to validation. A score exactly "
        "at the cutoff is treated as no contribution.",
        "success": {
            "minimum_true_positive_rate": 0.9,
            "maximum_false_positive_rate": 0.1,
            "minimum_balanced_accuracy_advantage": 0.1,
            "minimum_matched_accuracy_advantage": 0.1,
            "support_losses_allowed": 0,
            "strict_false_positives_allowed": 0,
        },
    }
    fixed(PROTOCOL, protocol)
    print("Frozen", {f: dict(Counter(r["kind"] for r in cases if r["fold"] == f)) for f in FOLDS})


def distribution(values):
    items = sorted(values)
    return {
        "n": len(items),
        "median": median(items),
        "p95": items[ceil(len(items) * 0.95) - 1],
        "max": items[-1],
    }


def score_case(model, row):
    sources = {m["id"]: Source(int(i), Message(**m)) for i, m in row["turns"].items()}
    start = perf_counter()
    scorer = RequestScorer(model, Message(**row["question"]), sources)
    prompts = {}
    for name, group in row["inputs"].items():
        key = tuple(group)
        if key not in prompts:
            prompts[key] = scorer.score(key)
    measures = {name: prompts[tuple(group)] for name, group in row["inputs"].items()}
    return {
        "id": row["id"],
        "fold": row["fold"],
        "origin": row["origin"],
        "kind": row["kind"],
        "prompts": measures,
        "calls": len(prompts),
        "unique_calls": list(prompts.values()),
        "question_ms": (perf_counter() - start) * 1000,
    }


def score_pair(row, method):
    p = {k: v["score"] for k, v in row["prompts"].items()}
    if method == "individual":
        return p["A"], p["A-negative"]
    if method == "exchange":
        return p["exchange"], p["exchange-negative"]
    return p["C"] - p["B"], p["D"] - p["B"]


def classification(rows, method, cutoff):
    counts = Counter()
    details = {}
    for row in rows:
        first, negative = score_pair(row, method)
        kind = row["kind"]
        results = details.setdefault(kind, Counter())
        positive = kind in POSITIVE
        trial = (
            ("tp" if first > cutoff else "fn") if positive else ("fp" if first > cutoff else "tn")
        )
        for target in (counts, results):
            target[
                ("uncertain_positive" if first > cutoff else "uncertain_negative")
                if kind == "uncertain"
                else trial
            ] += 1
            target["distractor_fp" if negative > cutoff else "distractor_tn"] += 1
            if positive:
                target[
                    "wins" if first > negative else "ties" if first == negative else "losses"
                ] += 1
    tpr = counts["tp"] / (counts["tp"] + counts["fn"])
    fpr = (counts["fp"] + counts["distractor_fp"]) / (
        counts["fp"] + counts["tn"] + counts["distractor_fp"] + counts["distractor_tn"]
    )
    return {
        "cutoff": cutoff,
        "counts": dict(counts),
        "by_kind": details,
        "tpr": tpr,
        "fpr": fpr,
        "balanced_accuracy": (tpr + 1 - fpr) / 2,
        "matched_accuracy": (counts["wins"] + counts["ties"] / 2)
        / (counts["wins"] + counts["ties"] + counts["losses"]),
    }


def summarize(rows, protocol):
    folds = {f: [r for r in rows if r["fold"] == f] for f in FOLDS}
    output = {}
    for method in METHODS:
        values = sorted({v for r in folds["dev"] for v in score_pair(r, method)})
        cutoffs = [values[0] - 1, *values]
        scores = [classification(folds["dev"], method, c) for c in cutoffs]
        best = max(scores, key=lambda s: (s["balanced_accuracy"], s["tpr"], -s["cutoff"]))
        output[method] = {
            "dev": best,
            "validation": classification(folds["validation"], method, best["cutoff"]),
        }
    output["raw_delta"] = {f: classification(rr, "contribution", 0.0) for f, rr in folds.items()}
    v = output["contribution"]["validation"]
    limit = protocol["success"]
    comparators = [output[m]["validation"] for m in METHODS[:-1]]
    loss = v["by_kind"]["support"]["fn"]
    strict = v["by_kind"]["no-memory"].get("fp", 0) + v["by_kind"]["no-memory"].get(
        "distractor_fp", 0
    )
    performance = {
        "validation_question_ms": distribution(r["question_ms"] for r in folds["validation"]),
        "assessment_ms": distribution(c["assessment_ms"] for r in rows for c in r["unique_calls"]),
        "inference_ms": distribution(c["inference_ms"] for r in rows for c in r["unique_calls"]),
        "tokens": distribution(c["tokens"] for r in rows for c in r["unique_calls"]),
        "clips": sum(bool(c["clipped"]) for r in rows for c in r["unique_calls"]),
        "calls": sum(r["calls"] for r in rows),
        "peak_bytes": peak(),
    }
    checks = {
        "sensitivity": v["tpr"] >= limit["minimum_true_positive_rate"],
        "false_positives": v["fpr"] <= limit["maximum_false_positive_rate"],
        "balanced_accuracy": v["balanced_accuracy"]
        - max(x["balanced_accuracy"] for x in comparators)
        >= limit["minimum_balanced_accuracy_advantage"],
        "matched_accuracy": v["matched_accuracy"] - max(x["matched_accuracy"] for x in comparators)
        >= limit["minimum_matched_accuracy_advantage"],
        "support": loss <= limit["support_losses_allowed"],
        "strict_no_memory": strict <= limit["strict_false_positives_allowed"],
        "latency": performance["validation_question_ms"]["p95"] <= protocol["p95_max_ms"],
        "ram": performance["peak_bytes"] <= protocol["peak_ceiling"],
    }
    return {
        "judgments": output,
        "performance": performance,
        "checks": checks,
        "passes": all(checks.values()),
    }


def run():
    path = OUT / "results.json"
    require(not path.exists(), "Existing results")
    protocol = read(PROTOCOL)
    for name, sha in protocol["scripts"].items():
        require(digest(Path(name)) == sha, f"Frozen file differs: {name}")
    holder, embedder = timed(lambda: BatchEncoder(CachedModelBatches(), capacity=96))
    require(holder.encoder.providers == ["CPUExecutionProvider"], "Unexpected embedding provider")
    check_ram()
    model, loading = timed(CrossEncoder)
    check_ram()
    rows = [score_case(model, row) for row in protocol["cases"]]
    result = summarize(rows, protocol)
    write_json(
        path,
        {
            "protocol": digest(PROTOCOL),
            "embedding_load": embedder,
            "model_load": loading,
            "rows": rows,
            "summary": result,
        },
        pretty=True,
    )
    print(result["checks"], result["performance"])


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("stage", choices=("prepare", "run"))
    stage = cli.parse_args().stage
    OUT.mkdir(parents=True, exist_ok=True)
    if stage == "prepare":
        prepare()
    else:
        run()


if __name__ == "__main__":
    main()
