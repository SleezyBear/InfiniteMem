"""Reduce the experimental Set A receipts without model inference."""

from collections import Counter
from math import ceil
from pathlib import Path
from statistics import mean, median

from llm_memory_lab.external import write_json
from llm_memory_lab.iteration8 import digest, read

OUT = Path("outputs/iteration27")


def distribution(values):
    values = sorted(values)
    if values:
        return [len(values), median(values), values[ceil(len(values) * 0.95) - 1], values[-1]]
    return [0, None, None, None]


def quality(stats):
    values = [r for r in stats if r["pairs"]]
    totals = Counter()
    for row in values:
        totals.update(row)
    macro = mean((r["correct"] + r["ties"] / 2) / r["pairs"] for r in values) if values else None
    return {"questions": len(values), "macro": macro, **totals}


def arm_summary(cases, arm):
    rows = [r["arms"][arm] for r in cases]
    observations = [v for r in rows for v in r["inputs"].values()]
    evidence = [r["evaluation"] for r in rows]
    strict = [max(case["arms"][arm]["scores"].values()) for case in cases if case["strict"]]
    required = [
        max(case["arms"][arm]["scores"].values())
        for case in cases
        if case["labels"]["necessary"] and not case["strict"]
    ]
    return {
        **{k: quality([r[k] for r in evidence]) for k in ("direct", "support", "separate")},
        **{k: sum(len(r["paired"][k]) for r in evidence) for k in ("lost", "gained", "new_broken")},
        **{
            k: sum(r[k] for r in evidence)
            for k in (
                "support_gained",
                "support_lost",
                "required_turn_gained",
                "required_turn_lost",
                "negative_delivered",
                "required_clipped",
                "support_clipped",
            )
        },
        "request_ms": distribution(r["request_ms"] for r in rows),
        "retrieval_ms": distribution(r["retrieval_ms"] for r in rows),
        "request_inference_ms": distribution(r["inference_ms"] for r in rows),
        "assessment_ms": distribution(a["assessment_ms"] for a in observations),
        "messages": distribution(len(a["input"]) for a in observations),
        "tokens": distribution(a["tokens"] for a in observations),
        "clipped_assessments": sum(bool(a["clipped"]) for a in observations),
        "strict_max_scores": strict,
        "evidence_max_scores": distribution(required),
        "prior_context_queries": sum(
            any(a.get("background") for a in r["inputs"].values()) for r in rows
        )
        if arm.endswith("prior")
        else None,
    }


def diagnostics(cases):
    counts = Counter()
    examples = []
    for case in cases:
        direct = case["labels"]["necessary"]
        for row in case["diagnostics"]:
            tests = row["tests"]
            if row["kind"] in ("irrelevant", "wrong-experience") and "direct-only" in tests:
                apex = max(case["arms"]["A"]["scores"][k] for k in direct)
                given = tests["direct-with-candidate"]["score"]
                background = tests["direct-only"]["score"]
                alone = tests["candidate"]["score"]
                counts["negative_with_direct_background"] += 1
                counts["negative_boosted"] += given > alone
                counts["negative_with_background_matches_best_direct_A"] += given >= apex
                examples.append(
                    [
                        case["family"],
                        case["variant"],
                        row["candidate"],
                        alone,
                        background,
                        given,
                        apex,
                    ]
                )
    return {"counts": dict(counts), "examples": examples}


def confidence(cases, arm):
    decisions = []
    for case in cases:
        values = case["arms"][arm]["scores"]
        wanted = set(case["labels"]["necessary"])
        distractors = set(case["labels"]["irrelevant"])
        if wanted and distractors:
            best_required = max(values[key] for key in wanted)
            best_negative = max(values[key] for key in distractors)
            decisions.append(best_required - best_negative)
    return {
        "wins": sum(x > 0 for x in decisions),
        "ties": sum(x == 0 for x in decisions),
        "wrong": sum(x < 0 for x in decisions),
        "largest_wrong_logit_gap": max((-x for x in decisions if x < 0), default=None),
    }


def prior_effect(cases, arm):
    by_question = {r["ledger"]["question_id"]: r for r in cases}
    available = [r for r in cases if r["ledger"]["earlier_question_ids"]]
    exposed = 0
    affected = 0
    wrong_lead = 0
    for case in available:
        bad = set()
        for qid in case["ledger"]["earlier_question_ids"]:
            earlier = by_question[qid]
            bad |= set(earlier["ledger"]["leading"]) & set(earlier["labels"]["irrelevant"])
        if bad:
            wrong_lead += 1
        observations = case["arms"][arm]["inputs"]
        exposed += sum(
            bool(bad.intersection(r.get("background", ()))) for r in observations.values()
        )
        affected += sum(
            bool(bad.intersection(r.get("background", ())))
            and r["score"] != case["arms"]["A"]["scores"][key]
            for key, r in observations.items()
        )
    return {
        "earlier_question_cases": len(available),
        "cases_with_wrong_earlier_lead": wrong_lead,
        "assessments_exposed_to_wrong_earlier_lead": exposed,
        "exposed_assessments_with_score_change_vs_individual": affected,
        "later_case_evidence": [
            {
                "variant": r["variant"],
                "paired": r["arms"][arm]["evaluation"]["paired"],
                "individual_paired": r["arms"]["A"]["evaluation"]["paired"],
            }
            for r in available
        ],
    }


def summarize(saved):
    cases = saved["cases"]
    return {
        "complete": saved["complete"],
        "cases": len(cases),
        "fresh_families": len({r["family"] for r in cases if r["fresh_family"]}),
        "peak_bytes": saved.get("peak_bytes"),
        "model_load": saved["model_load"],
        "embedding_load": saved["embedding_load"],
        "chronological_later_cases": sum(bool(r["ledger"]["earlier_question_ids"]) for r in cases),
        "known_wrong_leader_cases": sum(bool(r["ledger"]["leading_known_negative"]) for r in cases),
        "ledger_bytes": distribution(r["ledger"]["serialized_bytes"] for r in cases),
        "reverse_changed_inputs": sum(r["reverse"]["changed_inputs"] for r in cases),
        "reverse_direct": quality([r["reverse"]["direct"] for r in cases]),
        "diagnostics": diagnostics(cases),
        "confidence": {arm: confidence(cases, arm) for arm in cases[0]["arms"]} if cases else {},
        "prior_effect": {arm: prior_effect(cases, arm) for arm in ("D-prior", "E-prior")},
        "arms": {arm: arm_summary(cases, arm) for arm in cases[0]["arms"]} if cases else {},
    }


def main():
    protocol = digest(OUT / "protocol.json")
    results = {}
    for model in ("minilm", "qnli"):
        for stage in ("pilot", "dev", "validation"):
            path = OUT / f"{model}-{stage}.json"
            if path.exists():
                saved = read(path)
                if saved["protocol"] != protocol:
                    raise ValueError(f"Receipt protocol differs: {path}")
                results[f"{model}-{stage}"] = summarize(saved)
    write_json(OUT / "summary.json", {"protocol": protocol, "results": results}, pretty=True)


if __name__ == "__main__":
    main()
