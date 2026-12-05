"""Verify Iteration 45 receipts and produce paired metrics after offline grading."""

import argparse
from collections import Counter, defaultdict
from pathlib import Path
from statistics import median

from iteration29_run import read, save, sha
from iteration45_run import OUT, ROOT, RUN, frozen, percentile, schedule


def distribution(values):
    values = [x for x in values if x is not None]
    if not values:
        return {"n": 0}
    return {
        "n": len(values),
        "median": median(values),
        "p95": percentile(values, 0.95),
        "max": max(values),
    }


def retrieval(rubric):
    summary = {}
    groups = defaultdict(list)
    for row in rubric:
        dimensions = ("all", row["dataset"], f"{row['dataset']}/{row['kind']}", row["novelty"])
        for stratum in dimensions:
            groups[stratum].append(row)
        size = row.get("history")
        if size is not None:
            bands = ((250, "1_to_250"), (2500, "251_to_2500"), (25000, "2501_to_25000"))
            band = next((name for bound, name in bands if size <= bound), "over_25000")
            groups[f"history_{band}"].append(row)
    for stratum, rows in sorted(groups.items()):
        metrics = {}
        for arm in rows[0]["metrics"]:
            values = [r["metrics"][arm] for r in rows]
            metrics[arm] = {
                "groups_delivered": sum(len(v["delivered_groups"]) for v in values),
                "complete_label_recall_cases": sum(
                    len(v["delivered_groups"]) == r["label_total"] and r["label_total"] > 0
                    for v, r in zip(values, rows, strict=True)
                ),
                "gain_vs_compression": sum(len(v["gain_vs_compression"]) for v in values),
                "loss_vs_compression": sum(len(v["loss_vs_compression"]) for v in values),
                "broken_dependencies": sum(len(v["broken_dependencies"]) for v in values),
                "verified_background_delivered": sum(len(v["background_ids"]) for v in values),
                "verified_support_delivered": sum(len(v["support_ids"]) for v in values),
                "explicitly_irrelevant_delivered": sum(len(v["irrelevant_ids"]) for v in values),
                "verified_current_state_delivered": sum(
                    v.get("current_state_delivered") is True for v in values
                ),
                "verified_superseded_state_delivered": sum(
                    v.get("superseded_state_delivered") is True for v in values
                ),
                "chars": distribution(v["chars"] for v in values),
            }
        summary[stratum] = {
            "questions": len(rows),
            "families": len({r["cluster"] for r in rows}),
            "label_groups": sum(r["label_total"] for r in rows),
            "groups_in_storage": sum(len(r["storage_groups"]) for r in rows),
            "groups_found": {
                arm: sum(len(r["found_groups"][arm]) for r in rows)
                for arm in ("production", "compression")
            },
            "registered_groups_found_but_omitted": {
                arm: sum(
                    len(set(r["found_groups"][arm]) - set(r["metrics"][arm]["delivered_groups"]))
                    for r in rows
                )
                for arm in ("production", "compression")
            },
            "reference_methods": dict(Counter(r["reference_method"] for r in rows)),
            "fit_diagnoses": dict(Counter(r["diagnosis"] for r in rows)),
            "reviewed_background_pairs": sum(r["background_evaluated"] for r in rows),
            "metrics": metrics,
            "resources": {
                field: distribution(r["timing"].get(field) for r in rows)
                for field in (
                    "production_ms",
                    "production_ingest_ms",
                    "compression_ms",
                    "shared_history_ingest_ms",
                    "preparation_process_peak_bytes",
                )
            },
        }
    return summary


def answering_results(cases, rubric, protocol_pin, grades_file):
    run = read(RUN / "run.json")
    verification = read(RUN / "verification.json")
    if verification["protocol"] != protocol_pin or run["protocol"] != protocol_pin:
        raise ValueError("The frozen protocol does not match the answering run.")
    for filename, field in (
        ("blinded-answers.json", "ballot_sha256"),
        ("answer-map.json", "answer_map_sha256"),
    ):
        if sha((RUN / filename).read_bytes()) != verification[field]:
            raise ValueError(f"Saved grading artifact changed: {filename}.")
    _, groups = schedule(cases, run["model"]["instance"])
    receipts = {}
    for key, expected in verification["receipt_sha256"].items():
        data = (RUN / f"{key}.json").read_bytes()
        if sha(data) != expected:
            raise ValueError("A saved answer receipt changed.")
        receipts[key] = read(RUN / f"{key}.json")
    all_complete = {case for case, pairs in groups.items() if all(k in receipts for _, k in pairs)}
    if all_complete != set(verification["complete_cases"]):
        raise ValueError("Complete question inventory differs.")
    summary = {
        "status": verification["status"],
        "completed_questions": len(all_complete),
        "verified_responses": len(receipts),
        "actual_new_api_latency_ms": distribution(
            r["remote_ms"] for r in receipts.values() if "reuse" not in r
        ),
        "arms": {},
    }
    for arm in cases[0]["arms"]:
        keys = [
            key
            for pairs in groups.values()
            for name, key in pairs
            if arm == name and key in receipts
        ]
        summary["arms"][arm] = {
            "answered": len(keys),
            "input_tokens": distribution(receipts[key]["stats"]["input_tokens"] for key in keys),
            "output_tokens": distribution(
                receipts[key]["stats"]["total_output_tokens"] for key in keys
            ),
            "api_ms_including_reused_observations": distribution(
                receipts[key]["remote_ms"] for key in keys
            ),
        }
        if arm in {"production", "compression"}:
            local = {row["id"]: row["timing"].get(f"{arm}_ms") for row in rubric}
            summary["arms"][arm]["serial_ms_indexed_history"] = distribution(
                receipts[key]["remote_ms"] + local[case]
                for case, pairs in groups.items()
                for name, key in pairs
                if name == arm
                and local[case] is not None
                and key in receipts
                and "reuse" not in receipts[key]
            )
    if grades_file is None:
        return summary | {"answer_quality": "offline grading pending"}
    ballots = read(RUN / "answer-map.json")
    grades = read(grades_file)
    if not set(grades) <= set(ballots):
        raise ValueError("Grades contain cards outside the blinded ballot.")
    mapped = defaultdict(dict)
    for card, grade in grades.items():
        row = ballots[card]
        for arm in row["arms"]:
            mapped[row["case"]][arm] = grade
    paired = defaultdict(Counter)
    quality = defaultdict(lambda: defaultdict(Counter))
    for row in rubric:
        case_id = row["id"]
        if case_id not in all_complete or set(mapped[case_id]) != set(cases[0]["arms"]):
            continue
        arms = mapped[case_id]
        for arm, grade in arms.items():
            for dim in ("all", row["dataset"], row["novelty"], f"{row['dataset']}/{row['kind']}"):
                for field in (
                    "correctness",
                    "completeness",
                    "grounding",
                    "outdated",
                    "abstention",
                    "explanation",
                    "background",
                    "unnecessary_history",
                    "failure_cause",
                ):
                    value = grade.get(field, "uncertain")
                    for label in value if isinstance(value, list) else [value]:
                        quality[f"{dim}/{arm}"][field][label] += 1
        for before, after in (
            ("no_memory", "compression"),
            ("production", "compression"),
            ("compression", "necessary"),
            ("necessary", "background"),
        ):
            if after == "background" and not row["background_evaluated"]:
                continue
            if after == "necessary" and not row["reference_qualification"]:
                stratum = "unreviewed_release_reference"
            else:
                stratum = "qualified_comparison"
            a, b = (arms[k].get("correctness", "uncertain") for k in (before, after))
            for dim in (row["dataset"], row["novelty"], f"{row['dataset']}/{row['kind']}", "all"):
                counts = paired[f"{dim}/{stratum}/{before}_to_{after}"]
                outcome = (
                    "uncertain"
                    if "uncertain" in (a, b)
                    else "gain"
                    if a != "correct" and b == "correct"
                    else "loss"
                    if a == "correct" and b != "correct"
                    else "unchanged"
                )
                counts[outcome] += 1
    return summary | {
        "graded_cards": len(grades),
        "paired_correctness": dict(paired),
        "graded_quality": dict(quality),
    }


def archived_resources():
    path = ROOT / "outputs/iteration12/fresh.json"
    prior = read(path)
    freeze = ROOT / "outputs/iteration12/freeze.json"
    if prior["freeze"] != sha(freeze.read_bytes()):
        raise ValueError("Archived Set A resource receipts do not match the Compression freeze.")
    by_size = defaultdict(list)
    for row in prior["cases"]:
        by_size[row["history"]].append(row)
    return {
        "source": path.relative_to(ROOT).as_posix(),
        "preparation_process_peak_bytes": prior["peak_working_set_bytes"],
        "by_history_size": {
            size: {
                "indexed_retrieval_ms": distribution(
                    r["policies"]["compress"]["full_path_ms"] - r["preparation_ms"] for r in rows
                ),
                "preparation_ms": distribution(r["preparation_ms"] for r in rows),
                "full_path_ms": distribution(
                    r["policies"]["compress"]["full_path_ms"] for r in rows
                ),
            }
            for size, rows in by_size.items()
        },
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--grades", type=Path)
    args = parser.parse_args()
    cases, rubric, _, pin = frozen()
    summary = {
        "protocol": pin,
        "retrieval": retrieval(rubric),
        "archived_compression_resource_reference": archived_resources(),
    }
    if (RUN / "verification.json").exists():
        summary["answering"] = answering_results(cases, rubric, pin, args.grades)
    save(OUT / "summary.json", summary)
    print(f"Verified and summarized {len(cases)} frozen questions.")


if __name__ == "__main__":
    main()
