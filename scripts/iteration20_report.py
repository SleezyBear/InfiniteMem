"""Summarize saved Iteration 20 diagnostics without accessing source histories."""

from collections import Counter, defaultdict
from pathlib import Path

from llm_memory_lab.external import write_json
from llm_memory_lab.iteration8 import digest, read
from llm_memory_lab.iteration10_experiment_report import quantiles

OUT = Path("outputs/iteration20")
METHODS = ("alone", "reply", "other", "manual_all", "manual_typed", "manual_role")


def compare(row):
    outcomes = row["outcomes"]
    anchors = row["anchors"]
    fused, lexical = (anchors[key]["chosen"] for key in ("fused", "lexical"))
    # An agreement rule abstains when either existing signal lacks a unique choice.
    consensus = fused if fused == lexical else None
    if consensus is None:
        source = outcomes["fused/alone"]
        abstain = dict(
            source,
            hits=[],
            unrestricted_hits=[],
            relevant_sources=0,
            support_delivered=0,
            explicit_irrelevant=0,
            unknown=0,
            broken=[],
            new_broken=[],
            explicit_irrelevant_targets=0,
            competing_targets=0,
            separate_occurrence_targets=0,
            enabled=False,
            strict_activation=False,
            source_ids=[],
            targets=[],
            chars=source["chars"] if not source["enabled"] else None,
            gained=[],
            lost=outcomes["Compression"]["hits"],
        )
        return consensus, abstain
    return consensus, outcomes["fused/manual_typed"]


def reasons(outcomes, group_count):
    def includes(method, group, field="hits"):
        return group in outcomes[method][field]

    for group in range(group_count):
        if includes("fused/manual_typed", group):
            yield "delivered"
        elif includes("oracle/manual_typed", group):
            yield "anchor_selection"
        elif includes("oracle/manual_role", group):
            yield "requested_role_recognition"
        elif includes("oracle/manual_all", group):
            yield "single_role_or_link_type"
        elif any(includes(f"oracle/{method}", group) for method in ("reply", "other")):
            yield "existing_link_outside_the_verified_route"
        elif any(includes(f"oracle/{method}", group, "unrestricted_hits") for method in METHODS):
            yield "budget_packing"
        else:
            yield "no_followable_witness_from_supplied_anchor"


def count_pack(counter, outcome):
    counter.update(
        probes=1,
        hit=len(outcome["hits"]),
        reach=len(outcome["unrestricted_hits"]),
        delivered_sources=len(outcome["source_ids"]),
        known_relevant=outcome["relevant_sources"],
        support=outcome["support_delivered"],
        irrelevant=outcome["explicit_irrelevant"],
        probes_with_irrelevant=bool(outcome["explicit_irrelevant"]),
        unknown=outcome["unknown"],
        explicit_irrelevant_targets=outcome["explicit_irrelevant_targets"],
        separate_targets=outcome["separate_occurrence_targets"],
        competing_targets=outcome["competing_targets"],
        broken=len(outcome["broken"]),
        gated=outcome["enabled"],
        strict_activation=outcome["strict_activation"],
        gained_over_compression=len(outcome["gained"]),
        lost_vs_compression=len(outcome["lost"]),
        new_broken_vs_compression=len(outcome["new_broken"]),
    )
    if outcome["chars"] is not None:
        counter.update(serialized_chars=outcome["chars"])


def summarize(rows):
    total, latency, memory = defaultdict(Counter), defaultdict(list), defaultdict(list)
    anchor_stats, reason, facet = defaultdict(Counter), Counter(), defaultdict(Counter)
    history_sizes = {r["family"]: r["history_count"] for r in rows}
    status = Counter(r["status"] for r in rows)
    for row in rows:
        outcomes = row["outcomes"]
        answerable = row["status"] == "answerable"
        baseline_hits = set(outcomes["Compression"]["hits"])
        count_pack(total["Compression"], outcomes["Compression"])
        consensus, followed = compare(row)
        count_pack(total["consensus/manual_typed"], followed)
        total["consensus/manual_typed"]["complete"] += (
            answerable and len(followed["hits"]) == row["groups"]
        )
        anchor_stats["consensus"][row["status"] + "_picked"] += consensus is not None
        anchor_stats["consensus"]["correct"] += (
            answerable and consensus is not None and row["anchors"]["fused"]["correct"]
        )
        for method, anchor in row["anchors"].items():
            counter = anchor_stats[method]
            counter[row["status"] + "_picked"] += anchor["chosen"] is not None
            counter[row["status"] + "_" + anchor["state"]] += 1
            if answerable:
                counter["correct"] += anchor["correct"]
                counter["admitted"] += bool(anchor["accepted_in_candidates"])
                counter["scored"] += bool(anchor["accepted_scored"])
                counter["outranked_by_probe_competitor"] += anchor["competitor_outscores_accepted"]
                counter["outranked_by_documented_separate"] += anchor["distinct_outscores_accepted"]
                counter["picked_competitor"] += anchor["choice_is_competitor"]
                counter["picked_documented_separate"] += anchor["choice_is_distinct"]
                counter["different_choice_with_direct_evidence"] += (
                    anchor["chosen"] is not None
                    and not anchor["correct"]
                    and bool(outcomes[f"{method}/alone"]["hits"])
                )
        if answerable:
            cause = Counter(reasons(outcomes, row["groups"]))
            reason.update(cause)
            facet[row["kind"]].update(cause)
        total["Compression"]["complete"] += answerable and len(baseline_hits) == row["groups"]
        for key, outcome in outcomes.items():
            if key == "Compression":
                continue
            phase = key.split("/")[0]
            count_pack(total[key], outcome)
            alone = outcomes[f"{phase}/alone"]
            hit, before = set(outcome["hits"]), set(alone["hits"])
            total[key].update(
                complete=answerable and len(hit) == row["groups"],
                gained_over_own_anchor=len(hit - before),
                lost_vs_own_anchor=len(before - hit),
                added_support_vs_own_anchor=max(
                    0, outcome["support_delivered"] - alone["support_delivered"]
                ),
                new_broken_vs_own_anchor=len(
                    set(map(tuple, outcome["broken"])) - set(map(tuple, alone["broken"]))
                ),
                added_irrelevant_probes=outcome["explicit_irrelevant"]
                > alone["explicit_irrelevant"],
            )
            latency[key].append(outcome["milliseconds"])
        for method, value in row["python_bytes"].items():
            memory[method].append(value)
    return {
        "scope": status,
        "histories": len(history_sizes),
        "history_size_range": [min(history_sizes.values()), max(history_sizes.values())],
        "required_groups": sum(row["groups"] for row in rows),
        "anchor_selection": dict(anchor_stats),
        "results": {
            key: (
                {field: count for field, count in value.items() if field != "serialized_chars"}
                if key == "consensus/manual_typed"
                else value
            )
            for key, value in total.items()
        },
        "fused_typed_failure_attribution": reason,
        "by_question_type": dict(facet),
        "milliseconds_median_p95_max": {k: quantiles(v) for k, v in latency.items()},
        "max_python_peak_allocation_bytes": {k: max(v) for k, v in memory.items()},
    }


def main():
    inputs = ["dev.json", "validation.json"]
    runs = [read(OUT / name) for name in inputs]
    rows = [run["rows"] for run in runs]
    pin = digest(OUT / "protocol.json")
    if any(run["protocol"] != pin for run in runs):
        raise ValueError("Fold protocol differs")
    if {r["family"] for r in rows[0]} & {r["family"] for r in rows[1]}:
        raise ValueError("Set A fold histories overlap")
    write_json(
        OUT / "summary.json",
        {
            "protocol": pin,
            "receipt_sha256": {name: digest(OUT / name) for name in inputs},
            "dev": summarize(rows[0]),
            "validation": summarize(rows[1]),
            "pooled": summarize(rows[0] + rows[1]),
        },
        pretty=True,
    )


if __name__ == "__main__":
    main()
