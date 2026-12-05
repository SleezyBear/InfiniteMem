"""Summarize frozen reference-matching receipts and source-only review."""

from collections import Counter
from math import ceil
from statistics import median

from iteration35 import OUT

from llm_memory_lab.external import write_json
from llm_memory_lab.iteration8 import digest, read
from llm_memory_lab.iteration10 import require


def distribution(values):
    ordered = sorted(values)
    if not ordered:
        return None
    return {
        "n": len(ordered),
        "median": median(ordered),
        "p95": ordered[ceil(len(ordered) * 0.95) - 1],
        "max": ordered[-1],
    }


def report(rows, audit):
    counts, reviews, applied_reviews, statuses, misses = (Counter() for _ in range(5))
    ticks = []
    for row in rows:
        counts.update(
            cases=1,
            groups_baseline=len(row["baseline"]["hits"]),
            groups_automatic=len(row["automatic"]["hits"]),
            groups_verified=len((row["verified"] or {}).get("hits", [])),
            gains=len(row["delta"]["gained"]),
            losses=len(row["delta"]["lost"]),
            new_dependency_breaks=len(row["delta"]["new_broken"]),
            support_tracked=row["support_tracked"],
            support_gains=len(row["support_gains"]),
            support_losses=len(row["support_losses"]),
            irrelevant_gains=len(row["irrelevant_gains"]),
            change_cases=bool(row["states"]),
            both_baseline=row["states_baseline"] == 2,
            both_automatic=row["states_automatic"] == 2,
            both_verified=row["states_verified"] == 2,
            recovered_both=row["states_automatic"] == 2 and row["states_baseline"] < 2,
            lost_both=row["states_baseline"] == 2 and row["states_automatic"] < 2,
            active_changes=bool(row["added"] or row["removed"]),
            added=len(row["added"]),
            removed=len(row["removed"]),
            reference_pairs=row["reference_total"],
            exact_pairs=len(row["exact"]),
            missed_pairs=len(row["missed"]),
            reference_episode_pairs=row["episode_total"],
            reference_episodes_matched=row["episode_matches"],
            historical_errors_repeated=len(row["historical_wrong_hits"]),
            historical_errors_reviewed=row["historical_wrong_total"],
            linked=len(row["edges"]),
            applied=sum(edge["applied"] for edge in row["edges"]),
            carried_identifier=sum(edge["carrier"] is not None for edge in row["edges"]),
            labeled_local_cases=len(row["local"]),
            baseline_local=sum(x["baseline_local_pair"] for x in row["local"]),
            automatic_local=sum(x["explicit_local_pair"] for x in row["local"]),
            baseline_local_and_older=sum(
                x["baseline_local_pair"] and x["baseline_contains_older"] for x in row["local"]
            ),
        )
        for _, seq in row["missed"]:
            misses[row["updates"][seq - 1]["reason"]] += 1
        for edge in row["edges"]:
            verdict = audit.get(edge["id"], {}).get("verdict", "unreviewed")
            reviews[verdict] += 1
            if edge["applied"]:
                applied_reviews[verdict] += 1
        ticks.extend(row["updates"])
        statuses.update(tick["reason"] for tick in row["updates"])
    scanned = [tick for tick in ticks if tick["searched"]]
    return {
        "counts": counts,
        "edge_review": reviews,
        "applied_review": applied_reviews,
        "misses_at_reference_turn": misses,
        "update_statuses": statuses,
        "updates": len(ticks),
        "fts_queries": len(scanned),
        "fts_rows": sum(x["hits"] for x in scanned),
        "fts_rows_per_search": distribution(x["hits"] for x in scanned),
        "update_ms": distribution(x["update_ms"] for x in ticks),
        "added_link_ms": distribution(x["link_ms"] for x in ticks),
        "added_link_search_ms": distribution(x["link_ms"] for x in scanned),
        "archive_retrieval_ms": distribution(x["archive_retrieval_ms"] for x in rows),
        "added_retrieval_ms": distribution(x["link_retrieval_ms"] for x in rows),
        "added_retrieval_applied_ms": distribution(
            x["link_retrieval_ms"] for x in rows if any(edge["applied"] for edge in x["edges"])
        ),
        "peak_bytes": max(x["peak_bytes"] for x in rows),
    }


def main():
    plan_path = OUT / "protocol.json"
    plan, signature = read(plan_path), digest(plan_path)
    require(
        all(digest(OUT.parents[1] / path) == pin for path, pin in plan["pins"].items()),
        "Frozen inputs changed",
    )
    groups = {"all": []}
    for scope, tracks in plan["cases"].items():
        group = groups[scope] = []
        expected = {tuple(pair) for rows in tracks.values() for pair in rows}
        for key, variant in sorted(expected):
            row = read(OUT / scope / f"{key}.{variant}.json")
            require(
                (row["family"], row["variant"], row["protocol"]) == (key, variant, signature),
                "Case receipt differs",
            )
            group.append(row)
        groups["all"].extend(group)
    for scope in ("diagnostic", "fresh"):
        for label in ("dev", "validation"):
            rows = [x for x in groups[scope] if x["fold"] == label]
            if rows:
                groups[f"{scope}/{label}"] = rows
    for corpus in ("rumba", "lufy", "synthetic"):
        rows = [x for x in groups["fresh"] if x["corpus"] == corpus]
        if rows:
            groups[f"fresh/{corpus}"] = rows
    audit_path = OUT / "source-review.json"
    audit = read(audit_path) if audit_path.exists() else {}
    if audit:
        require(audit["protocol"] == signature, "Link audit protocol differs")
        require(
            set(audit["judgments"]) == {e["id"] for x in groups["all"] for e in x["edges"]},
            "Not all emissions have been reviewed",
        )
    growth = read(OUT / "growth.json")
    require(growth["protocol"] == signature, "Growth receipt differs")
    write_json(
        OUT / "summary.json",
        {
            "protocol": signature,
            "source_review": digest(audit_path) if audit else None,
            "cohorts": {
                scope: report(rows, audit.get("judgments", {})) for scope, rows in groups.items()
            },
            "growth": growth["rows"],
        },
        pretty=True,
    )


if __name__ == "__main__":
    main()
