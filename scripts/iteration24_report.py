"""Apply the frozen pilot guard and summarize measured Iteration 24 requests."""

import argparse
from collections import Counter

from iteration24 import POLICIES
from iteration24_cohort import OUT

from llm_memory_lab.external import write_json
from llm_memory_lab.iteration8 import digest, read
from llm_memory_lab.iteration9 import fixed
from llm_memory_lab.iteration10 import require
from llm_memory_lab.iteration10_experiment_report import quantiles

FIELDS = ("gate_ms", "inference_ms", "additional_ms", "complete_ms", "request_peak_sampled_bytes")
KEYS = ("family", "variant")


def ident(spec):
    return tuple(spec[key] for key in KEYS)


def load(stage, sig):
    loaded = {}
    for policy in POLICIES:
        data = read(OUT / stage / f"{policy}.json")
        require(data["complete"] and data["protocol"] == sig, "Policy execution scope differs")
        loaded[policy] = data
    pools = {ident(r): r["pool"] for r in loaded["A"]["rows"]}
    require(
        all({ident(r): r["pool"] for r in x["rows"]} == pools for x in loaded.values()),
        "Policy pools differ",
    )
    return loaded


def distribution(rows):
    return {field: quantiles([row[field] for row in rows]) for field in FIELDS}


def pilot_summary(data):
    rows = {}
    for name, report in data.items():
        cases = {}
        for case in report["rows"]:
            cases[case["category"]] = {
                "pool": case["pool"],
                "history": case["history"],
                "corpus": case["corpus"],
                "first": case["first"],
                "warm": distribution(case["warm"]),
                "exchanges": case["warm"][0]["exchanges"],
                "scored_sources": case["warm"][0]["scored_sources"],
                "outcomes": case["outcomes"],
                "warm_peak_bytes": max(x["request_peak_sampled_bytes"] for x in case["warm"]),
            }
        rows[name] = {
            "cases": cases,
            "warm": distribution([r for c in report["rows"] for r in c["warm"]]),
            "model_load": report["model_load"],
            "embedder_load": report["embedder_load"],
            "high_water_bytes": report["process_peak_bytes"],
        }
    return rows


def guard(sig, summary, activation):
    guards = read(OUT / "protocol.json")["pilot_guard"]
    dense = summary["D"]["cases"]["dense"]
    peak = max(row["high_water_bytes"] for row in summary.values())
    active_ms = None
    direct_peak = summary["D"]["high_water_bytes"]
    if activation:
        active_ms = activation["D"]["cases"]["direct-active"]["warm"]["additional_ms"][0]
        peak = max(peak, *(row["high_water_bytes"] for row in activation.values()))
        direct_peak = max(direct_peak, activation["D"]["high_water_bytes"])
    slowest = max(dense["warm"]["additional_ms"][0], active_ms or 0)
    slower = slowest > guards["dense_median_extra_ms"]
    unsafe = peak > guards["hard_peak_bytes"]
    return {
        "protocol": sig,
        "criteria": guards,
        "proceed": not (slower or unsafe),
        "dense_direct_median_extra_ms": dense["warm"]["additional_ms"][0],
        "active_direct_median_extra_ms": active_ms,
        "hard_ceiling_exceeded": unsafe,
        "latency_gate_exceeded": slower,
        "direct_target_met": direct_peak <= guards["target_peak_bytes"],
    }


def compare(data):
    original = {ident(x): x for x in data["A"]["rows"]}
    full = {ident(x): x for x in data["B"]["rows"]}
    outputs = {}
    for name, result in data.items():
        counts, times, cases = Counter(), [], []
        for row in result["rows"]:
            key = ident(row)
            base = original[key]
            reference = full[key]
            metric = row["outcomes"]
            delta = metric["paired"]
            prior = base["outcomes"]
            costs = row["first"]
            gains, losses = set(delta["gained"]), set(delta["lost"])
            missed = set(reference["outcomes"]["paired"]["gained"]) - gains
            called = costs["consulted"]
            counts.update(
                questions=1,
                consulted=called,
                exchanges=costs["exchanges"],
                scored_source_occurrences=costs["scored_sources"],
                allowed_swaps=costs["allowed_swaps"],
                performed_swaps=costs["performed_swaps"],
                groups=len(metric["metrics"]["hits"]),
                gains=len(gains),
                losses=len(losses),
                necessary_turns_gained=metric["necessary_turns_gained"],
                necessary_turns_lost=metric["necessary_turns_lost"],
                support_gained=metric["support_gained"],
                support_lost=metric["support_lost"],
                newly_broken=len(delta["new_broken"]),
                strict=row["strict"],
                strict_activated=row["strict"] and bool(metric["metrics"]["sources"]),
                strict_consulted=row["strict"] and called,
                irrelevant=metric["metrics"]["irrelevant"],
                irrelevant_chars=metric["irrelevant_chars"],
                called_no_group_gain=called and not gains,
                called_no_tracked_benefit=called
                and not (
                    gains
                    or metric["support_gained"]
                    or metric["necessary_turns_gained"]
                    or metric["irrelevant_chars"] < prior["irrelevant_chars"]
                ),
                available_omission_questions=bool(row["available_groups_omitted"]),
                available_omission_unconsulted=not called and bool(row["available_groups_omitted"]),
                full_recovery_groups_missed_unconsulted=len(missed) if not called else 0,
                full_recovery_questions_missed_unconsulted=not called and bool(missed),
                full_recovery_groups_missed_after_consult=len(missed) if called else 0,
            )
            times.append(
                costs
                | {"paired_complete_delta_ms": costs["complete_ms"] - base["first"]["complete_ms"]}
            )
            if gains or losses or (not called and missed):
                cases.append(
                    {
                        "family": key[0],
                        "variant": key[1],
                        "corpus": row["corpus"],
                        "gained": sorted(gains),
                        "lost": sorted(losses),
                        "full_gains_missed": sorted(missed),
                        "consulted": called,
                    }
                )
        queried = [q for q in times if q["consulted"]]
        load = result["model_load"]
        outputs[name] = {
            "counts": counts,
            "case_changes": cases,
            "requests": distribution(times),
            "consulted_requests": distribution(queried) if queried else None,
            "paired_complete_delta_ms_median_p95_max": quantiles(
                [r["paired_complete_delta_ms"] for r in times]
            ),
            "exchange_count_per_consult_median_p95_max": quantiles(
                [r["exchanges"] for r in queried]
            )
            if queried
            else None,
            "load_if_needed_extra_ms_median_p95_max": quantiles(
                [r["additional_ms"] + (load["ms"] if r["consulted"] and load else 0) for r in times]
            ),
            "model_load": load,
            "high_water_bytes": result["process_peak_bytes"],
        }
    return outputs


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=("pilot", "all"))
    args = parser.parse_args()
    sig = digest(OUT / "protocol.json")
    data = load("pilot", sig)
    summary = pilot_summary(data)
    scout = read(OUT / "activation-roster.json")
    activation = (
        pilot_summary(load("activation", digest(OUT / "activation-protocol.json")))
        if scout["case"]
        else None
    )
    gate = guard(sig, summary, activation)
    fixed(OUT / "pilot-assessment.json", gate)
    result = {
        "protocol": sig,
        "pilot_guard": gate,
        "pilot": summary,
        "direct_activation_scout": scout,
        "direct_activation_pilot": activation,
    }
    if args.stage == "all":
        require(gate["proceed"], "Larger experiment blocked by pilot")
        dev, val = load("dev", sig), load("validation", sig)
        distinct = ({r["family"] for r in table["A"]["rows"]} for table in (data, dev, val))
        a, b, c = distinct
        require(not (a & b or a & c or b & c), "Pilot/development/validation families overlap")
        result.update(development=compare(dev), validation=compare(val))
    write_json(OUT / "summary.json", result, pretty=True)
    print(gate, flush=True)


if __name__ == "__main__":
    main()
