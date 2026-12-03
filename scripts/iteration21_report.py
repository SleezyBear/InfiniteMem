"""Summarize Iteration 21 ranking receipts without replaying histories."""

from collections import Counter, defaultdict
from pathlib import Path

from llm_memory_lab.external import write_json
from llm_memory_lab.iteration8 import digest, read
from llm_memory_lab.iteration10_experiment_report import quantiles

OUT = Path("outputs/iteration21")
POOLED = Path("tests/fixtures/iteration21_pooled_judgments.json")


def method_count(data, row, out):
    data.update(
        queries=1,
        roots=len(out["top"]),
        cases_with_no_roots=not out["top"],
        cases_with_multiple_roots=out["selected_multiple"],
        uncertain_by_rank=out["uncertain_by_rank"],
        registry_evidence_groups_in_top=len(out["gold_top"]),
        registry_evidence_groups_by_links=len(out["gold_reached"]),
        queries_with_registry_evidence_in_top=bool(out["gold_top"]),
        queries_with_registry_evidence_by_links=bool(out["gold_reached"]),
        registry_top_hits_gained=len(out["gold_top_gained"]),
        registry_top_hits_lost=len(out["gold_top_lost"]),
        registry_followed_hits_gained=len(out["gold_reached_gained"]),
        registry_followed_hits_lost=len(out["gold_reached_lost"]),
        strict_activated=out["strict_false_activation"],
        strict_ranked=out["strict_false_candidates"],
        complete_query_by_links=bool(row["groups"]) and len(out["gold_reached"]) == row["groups"],
        gain_from_links=len(set(out["gold_reached"]) - set(out["gold_top"])),
    )


def manual_count(totals, row, out):
    review = out["review"]
    for label in ("anchors", "direct", "useful", "incorrect", "separate_experience", "unjudged"):
        totals[label] += review[label]
    totals.update(
        queries=1,
        queries_with_anchor=bool(review["anchors"]),
        queries_with_incorrect=bool(review["incorrect"]),
        queries_with_separate=bool(review["separate_experience"]),
        queries_with_unjudged=bool(review["unjudged"]),
        queries_with_direct=review["has_direct"],
        queries_with_multiple_useful=review["multiple_useful"],
        queries_with_multiple_anchors=review["multiple_anchors"],
        queries_with_any_useful=review["has_useful"],
        mixed_or_unjudged=review["mixed_or_unjudged"],
        judged_clean=review["all_ranked_judged_useful"],
        multiple_clean=out["selected_multiple"] and review["all_ranked_judged_useful"],
        ambiguous_single=review["ambiguous_singled_out"],
        ambiguous_any=review["ambiguous_ranked"],
        optional_ranked=row["review_status"] == "optional_memory" and len(out["top"]),
    )


def cohort(rows):
    counts, collisions, manual_scope, comparisons = Counter(), Counter(), Counter(), Counter()
    methods, manual, statuses = defaultdict(Counter), defaultdict(Counter), defaultdict(Counter)
    timing, paired, allocations = defaultdict(list), defaultdict(list), defaultdict(list)
    top_sizes, spans = [], []
    for row in rows:
        c = row["collisions"]
        counts.update(
            cases=1,
            strict=row["strict"],
            registered_groups=row["groups"],
            available_groups=len(row["available_groups"]),
        )
        collisions.update({k: v for k, v in c.items() if k != "top_cosine_span"})
        if c["top_tied"]:
            top_sizes.append(c["top_size"])
            if c["top_cosine_span"] is not None:
                spans.append(c["top_cosine_span"])
        if row["review"] is not None:
            rr = row["review"]
            manual_scope.update(
                queries=1,
                has_admitted_anchor=bool(rr["valid_starts_admitted"]),
                has_admitted_useful=bool(rr["useful_admitted"]),
                multiple_useful_admitted=rr["multiple_useful_admitted"],
            )
            for name, result in rr["best_useful_vs_distractor"].items():
                comparisons[name + "/" + result] += 1
        for name, out in row["methods"].items():
            method_count(methods[name], row, out)
            timing[name].append(out["milliseconds"])
            paired[name].append(out["milliseconds"] - row["methods"]["fused"]["milliseconds"])
            if "review" in out:
                manual_count(manual[name], row, out)
                manual_count(statuses[f"{row['review_status']}/{name}"], row, out)
        for name, allocation in row["profile_bytes"].items():
            allocations[name].append(allocation)
    return {
        "counts": counts,
        "score_collisions": collisions,
        "tied_top_size_median_p95_max": quantiles(top_sizes) if top_sizes else None,
        "raw_cosine_span_within_tied_top_median_p95_max": quantiles(spans) if spans else None,
        "methods": dict(methods),
        "manual_review_scope": manual_scope,
        "best_reviewed_useful_vs_distractor": comparisons,
        "manual": dict(manual),
        "manual_by_status": dict(statuses),
        "ranking_ms_median_p95_max": {k: quantiles(v) for k, v in timing.items()},
        "paired_ranking_delta_ms_median_p95_max": {k: quantiles(v) for k, v in paired.items()},
        "max_python_peak_allocation_bytes": {k: max(v) for k, v in allocations.items()},
    }


def summarize_fold(rows):
    partitions = defaultdict(list)
    for row in rows:
        partitions[row["corpus"]].append(row)
    natural = [r for r in rows if not r["strict"]]
    return {
        "natural": cohort(natural),
        "natural_fused_top_tied": cohort([r for r in natural if r["collisions"]["top_tied"]]),
        "natural_fused_top_unique": cohort([r for r in natural if not r["collisions"]["top_tied"]]),
        "strict_no_memory": cohort([r for r in rows if r["strict"]]),
        "corpora": {name: cohort(items) for name, items in partitions.items()},
    }


def supplemental(rows, labels):
    methods = defaultdict(Counter)
    for row in rows:
        if row["review"] is None:
            continue
        extra = labels.get((row["family"], row["variant"]), {})
        for name, out in row["methods"].items():
            review = out["review"].copy()
            counts = Counter(extra[n] for n in out["top"] if n in extra)
            review["anchors"] += counts["anchors"]
            review["direct"] += counts["direct"]
            review["useful"] = review["anchors"] + review["direct"]
            review["incorrect"] += counts["other"] + counts["separate"]
            review["separate_experience"] += counts["separate"]
            review["unjudged"] -= sum(counts.values()) - counts["unjudged"]
            review.update(
                has_useful=bool(review["useful"]),
                has_direct=bool(review["direct"]),
                multiple_useful=review["useful"] > 1,
                multiple_anchors=review["anchors"] > 1,
                mixed_or_unjudged=bool(
                    review["unjudged"] or (review["incorrect"] and review["useful"])
                ),
                all_ranked_judged_useful=bool(out["top"])
                and not (review["incorrect"] or review["unjudged"]),
            )
            manual_count(methods[name], row, out | {"review": review})
    return dict(methods)


def supplemental_labels():
    source = {
        tuple(row["case"]): {n: identity for n, identity, _ in row["turns"]}
        for row in read(OUT / "pooled-review.json")
    }
    labels = {}
    for row in read(POOLED):
        key = tuple(row["case"])
        identities = {value["sequence"]: value["identity"] for value in row["judgments"]}
        if identities != source[key]:
            raise ValueError("Supplemental judgment identity differs")
        labels[key] = {item["sequence"]: item["label"] for item in row["judgments"]}
    if labels.keys() != source.keys():
        raise ValueError("Supplemental review scope differs")
    return labels


def main():
    files = [OUT / f"{fold}.json" for fold in ("dev", "validation")]
    runs = [read(p) for p in files]
    signature = digest(OUT / "protocol.json")
    if any(run["protocol"] != signature for run in runs):
        raise ValueError("Receipt protocol differs")
    rows = [run["rows"] for run in runs]
    if {r["family"] for r in rows[0]} & {r["family"] for r in rows[1]}:
        raise ValueError("Set A families occur in both folds")
    labels = supplemental_labels()
    write_json(
        OUT / "summary.json",
        {
            "protocol": signature,
            "receipt_sha256": {p.name: digest(p) for p in files},
            "dev": summarize_fold(rows[0]),
            "validation": summarize_fold(rows[1]),
            "pooled": summarize_fold(rows[0] + rows[1]),
            "supplemental_review": {
                "judgment_sha256": digest(POOLED),
                "dev": supplemental(rows[0], labels),
                "validation": supplemental(rows[1], labels),
                "pooled": supplemental(rows[0] + rows[1], labels),
            },
        },
        pretty=True,
    )


if __name__ == "__main__":
    main()
