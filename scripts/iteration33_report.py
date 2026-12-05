"""Summarize frozen receipts and export original conversations for link review."""

import argparse
from collections import Counter, defaultdict
from math import ceil
from statistics import median

from iteration33 import FOLDS, OUT, VERIFIED, h

from llm_memory_lab.external import write_json
from llm_memory_lab.iteration8 import digest, read
from llm_memory_lab.iteration8_checkpoint3 import histories
from llm_memory_lab.iteration10 import load_inputs, require

SUPPORT = VERIFIED.with_name("residual-support.json")
AUDIT = OUT / "human-audit.json"


def receipts():
    protocol = OUT / "protocol.json"
    pin = digest(protocol)
    plan = read(protocol)
    result = []
    for fold, scopes in plan["cases"].items():
        require(read(OUT / f"{fold}.json")["protocol"] == pin, f"Incomplete {fold}")
        for scope, tracks in scopes.items():
            for track, keys in tracks.items():
                for key, variant in keys:
                    path = OUT / fold / scope / f"{key}.{variant}.json"
                    row = read(path)
                    require(
                        (row["family"], row["variant"], row["protocol"]) == (key, variant, pin),
                        f"Receipt mismatch for {path}",
                    )
                    result.append((track, row))
    require(
        len(result) == len({(r["family"], r["variant"]) for _, r in result}) == 170,
        "Unexpected panel size",
    )
    return pin, result


def audit_key(row, edge):
    return h(row["family"], row["variant"], str(edge["older"]), str(edge["newer"]))


def original_witnesses(pin, rows):
    selected = defaultdict(set)
    by_case = {}
    for track, row in rows:
        if not row["edges"]:
            continue
        key = row["family"], row["variant"]
        selected[track].add(key)
        by_case[key] = row
    _, data, catalogue, _, _ = load_inputs()
    review = []
    for track, keys in selected.items():
        for key, variant, messages, *_ in histories(track, keys, data, catalogue):
            row = by_case[key, variant]
            applied = {tuple(pair) for pair in row["applied"]}
            for edge in row["edges"]:
                positions = edge["evidence"]
                neighborhood = sorted(
                    {
                        i
                        for position in positions
                        for i in range(max(1, position - 1), min(len(messages), position + 1) + 1)
                        if messages[i - 1].conversation_id == messages[position - 1].conversation_id
                    }
                )
                review.append(
                    {
                        "audit_id": audit_key(row, edge),
                        "fold": row["fold"],
                        "scope": row["scope"],
                        "family": key,
                        "edge": positions[:2],
                        "witnesses": positions,
                        "applied": tuple(positions[:2]) in applied,
                        "turns": [
                            {
                                "seq": i,
                                "id": m.id,
                                "episode": m.conversation_id,
                                "role": m.role,
                                "text": m.text,
                                "reply_to": m.reply_to,
                            }
                            for i in neighborhood
                            for m in (messages[i - 1],)
                        ],
                    }
                )
    require(len(review) == sum(len(row["edges"]) for _, row in rows), "Incomplete link export")
    write_json(
        OUT / "original-witnesses.json",
        {"protocol": pin, "rows": sorted(review, key=lambda row: row["audit_id"])},
        pretty=True,
    )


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


def group(rows, judgments, residual):
    statuses = Counter()
    verdicts = Counter()
    registered = Counter()
    counts = Counter()
    missed = Counter()
    operations = Counter()
    ticks = []
    for row in rows:
        counts.update(
            cases=1,
            change_cases=bool(row["states"]),
            baseline=len(row["baseline"]["hits"]),
            automatic=len(row["automatic"]["hits"]),
            verified=len((row["verified"] or {}).get("hits", [])),
            gains=len(row["delta"]["gained"]),
            losses=len(row["delta"]["lost"]),
            verified_gains=len((row["verified_delta"] or {}).get("gained", [])),
            verified_losses=len((row["verified_delta"] or {}).get("lost", [])),
            both_before=row["states_before"] == 2,
            both_automatic=row["states_automatic"] == 2,
            both_verified=row["states_verified"] == 2,
            state_cases_recovered=row["states_automatic"] == 2 and row["states_before"] < 2,
            state_cases_regressed=row["states_before"] == 2 and row["states_automatic"] < 2,
            confirmed=len(row["edges"]),
            applied=len(row["applied"]),
            support_instances=row["support_tracked"] + (row["family"] in residual),
            support_gained=len(row["support_gained"]),
            support_lost=len(row["support_lost"]),
            irrelevant_added=len(row["irrelevant_introduced"]),
            added=len(row["added"]),
            removed=len(row["removed"]),
            broken=len(row["delta"]["new_broken"]),
            registered_exact_missed=len(row["registered_pairs_missed"]),
            registered_episode_pairs_total=row["registered_episode_pairs_total"],
            registered_episode_pairs_found=row["registered_episode_pairs_found"],
        )
        if (other := residual.get(row["family"])) is not None:
            counts.update(
                support_gained=other in row["added"], support_lost=other in row["removed"]
            )
        for tick in row["updates"]:
            operations.update(tick["work"])
            statuses[tick["status"]] += 1
            ticks.append(tick)
        for _, seq in row["registered_pairs_missed"]:
            missed[row["updates"][seq - 1]["status"]] += 1
        for edge in row["edges"]:
            registered[edge["registered_assessment"]] += 1
            verdicts[judgments.get(audit_key(row, edge), {}).get("verdict", "unreviewed")] += 1
    return {
        "counts": counts,
        "registered_edges": registered,
        "edge_review": verdicts,
        "missed_exact_at_newer_turn": missed,
        "statuses": statuses,
        "work_totals": operations,
        "work_per_update": {
            key: distribution([x["work"].get(key, 0) for x in ticks]) for key in sorted(operations)
        },
        "update_ms": distribution([x["update_ms"] for x in ticks]),
        "link_ms": distribution([x["link_ms"] for x in ticks]),
        "link_ms_searching": distribution([x["link_ms"] for x in ticks if x["work"]]),
        "archived_retrieval_ms": distribution([x["archived_retrieval_ms"] for x in rows]),
        "link_retrieval_ms": distribution([x["link_retrieval_ms"] for x in rows]),
        "link_retrieval_ms_applied": distribution(
            [x["link_retrieval_ms"] for x in rows if x["applied"]]
        ),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=("witnesses", "summary"))
    stage = parser.parse_args().stage
    pin, rows = receipts()
    if stage == "witnesses":
        original_witnesses(pin, rows)
        return
    review = {}
    if AUDIT.exists():
        audit = read(AUDIT)
        require(
            audit["original_witnesses"] == digest(OUT / "original-witnesses.json"),
            "Link review witness pin differs",
        )
        review = audit["judgments"]
    support = read(SUPPORT)
    require(support["replay_sha256"] == digest(VERIFIED), "Support review pin differs")
    residual = {x["family"]: x["support_seq"] for x in support["rows"]}
    groups = defaultdict(list)
    for _, row in rows:
        for key in (
            "all",
            row["scope"],
            row["fold"],
            f"{row['scope']}/{row['fold']}",
            f"{row['scope']}/{row['corpus']}",
        ):
            groups[key].append(row)
    growth = read(OUT / "growth.json")
    require(growth["protocol"] == pin, "Growth protocol mismatch")
    write_json(
        OUT / "summary.json",
        {
            "protocol": pin,
            "audit": digest(AUDIT) if AUDIT.exists() else None,
            "cohorts": {
                key: group(group_rows, review, residual) for key, group_rows in groups.items()
            },
            "runs": {fold: read(OUT / f"{fold}.json") for fold in FOLDS},
            "growth": growth["rows"],
        },
        pretty=True,
    )


if __name__ == "__main__":
    main()
