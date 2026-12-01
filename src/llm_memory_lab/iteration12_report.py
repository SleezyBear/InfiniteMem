"""Aggregate Iteration 12 receipts and apply the frozen acceptance gates."""

from collections import Counter, defaultdict
from statistics import median

from .external import write_json
from .iteration8 import digest, opaque, read
from .iteration10 import TRACKS, require
from .iteration10_experiment import peak
from .iteration10_experiment_report import quantiles
from .iteration11 import OUT as PRIOR
from .iteration12 import paired, specification
from .iteration12_trace import OUT

NAMES = ("control", "compress", "rescue", "corrected-no-rescue", "corrected")


def results(row, selected):
    packs = row["packed"]
    scopes = row["preparing"]
    pre_name = {"corrected-no-rescue": "compress", "corrected": "rescue"}
    packed_name = {"corrected": selected}
    return {
        name: (scopes[pre_name.get(name, name)], packed)
        for name in NAMES
        for packed in [
            row["control_packed"] if name == "control" else packs[packed_name.get(name, name)]
        ]
    }


def accumulate(row, sample, totals):
    base, baseline_packed = sample["compress"]
    changes = {}
    for name, (state, packed) in sample.items():
        pre = state["pre"]
        pre_delta, pack_delta = paired(base["pre"], pre), paired(baseline_packed, packed)
        result = totals[name]
        result.update(
            cases=1,
            groups=row["groups"],
            positive=int(bool(row["groups"])),
            direct=state["seeds"],
            expanded=pre["sources"],
            graph=state["graph"],
            packed=packed["sources"],
            packed_chars=packed["chars"],
            packed_irrelevant=packed["irrelevant"],
            pre_hits=len(pre["hits"]),
            packed_hits=len(packed["hits"]),
            pre_complete=int(bool(row["groups"]) and len(pre["hits"]) == row["groups"]),
            packed_complete=int(bool(row["groups"]) and len(packed["hits"]) == row["groups"]),
            nonempty_discovery=int(row["strict"]),
            nonempty_admission=int(row["strict"] and state["seeds"] > 0),
            nonempty_packed=int(row["strict"] and packed["sources"] > 0),
        )
        for stage, delta in (("pre", pre_delta), ("packed", pack_delta)):
            for field, values in delta.items():
                result[f"{stage}_{field}"] += len(values)
        if any(pre_delta.values()) or any(pack_delta.values()):
            changes[name] = {"pre": pre_delta, "packed": pack_delta}
    return changes


def performance(rows):
    timings = {}
    for history in (250, 2500, 25000):
        subset = [r for r in rows if r["history"] == history]
        timings[history] = {
            k: quantiles([r[k] for r in subset])
            for k in ("preparation_ms", "discovery_ms", "semantic_candidates")
        }
        timings[history]["semantic_scoring_ms"] = quantiles(
            [r["channels_ms"]["semantic"] for r in subset]
        )
        timings[history]["policies"] = {
            name: {
                k: quantiles([r["policies"][name][k] for r in subset])
                for k in ("admission_ms", "expansion_ms", "assembly_ms", "full_path_ms")
            }
            for name in ("control", "compress", "corrected")
        }
    return timings


def acceptance(totals, large, samples, fresh_peak, config, recovered):
    direct = 1 - large["corrected"]["direct"] / large["control"]["direct"]
    expanded = 1 - large["corrected"]["expanded"] / large["control"]["expanded"]
    ratio = median(
        r["policies"]["corrected"]["full_path_ms"] / r["policies"]["control"]["full_path_ms"]
        for r in samples
    )
    return {
        "direct_reduction": direct,
        "expanded_reduction": expanded,
        "median_full_path_ratio": ratio,
        "within_target": fresh_peak <= config["engine_target_bytes"],
        "within_ceiling": fresh_peak <= config["engine_ceiling_bytes"],
        "original_misses_recovered_prepacking": recovered,
        "passes": not any(
            totals["corrected"][k]
            for k in ("pre_lost", "pre_new_broken", "packed_lost", "packed_new_broken")
        )
        and min(direct, expanded) >= config["minimum_reduction_each_at_25000"]
        and ratio <= config["maximum_median_fresh_path_ratio"]
        and fresh_peak <= config["engine_ceiling_bytes"]
        and recovered == config["previously_rescuable_groups"],
    }


def main():
    freeze = read(OUT / "freeze.json")
    spec = specification()
    require(digest(OUT / "protocol.json") == freeze["protocol"], "Protocol pin mismatch")
    require(
        read(OUT / "protocol.json") == spec | {"rules": list(spec["rules"])},
        "Current implementation differs from frozen protocol",
    )
    fresh = read(OUT / "fresh.json")
    require(fresh["freeze"] == digest(OUT / "freeze.json"), "Fresh replay pin mismatch")
    original = {
        r["id"]: r["diagnosed_misses"]
        for r in read(PRIOR / "evidence-changes.json")
        if r.get("diagnosed_misses")
    }
    totals = defaultdict(lambda: defaultdict(Counter))
    exceptions = []
    historical = []
    seen = set()
    case_bytes = rebuilt = 0
    for track in TRACKS:
        for path in sorted((OUT / "cases" / track).glob("*.json")):
            row = read(path)
            identity = (row["family"], row["variant"])
            require(
                row["protocol"] == freeze["protocol"] and identity not in seen,
                "Case inventory differs",
            )
            seen.add(identity)
            case_bytes += path.stat().st_size
            rebuilt += row["rescue_changed"]
            sample = results(row, freeze["selected"])
            changes = accumulate(row, sample, totals["all"])
            groups = [row["fold"], row["corpus"]]
            if row["strict"]:
                groups.append("strict")
            if row["variant"] == "growth-25000":
                groups.append(f"{row['fold']}/25000")
            for group in groups:
                accumulate(row, sample, totals[group])
            case_id = opaque(*identity)
            case = {k: row[k] for k in ("family", "variant", "fold", "corpus")}
            if changes:
                exceptions.append(case | {"changes": changes})
            if case_id in original:
                groups = set(map(int, original[case_id]))
                historical.append(
                    case
                    | {
                        "groups": sorted(groups),
                        "recovered": {
                            n: {
                                "pre": sorted(groups & set(v[0]["pre"]["hits"])),
                                "packed": sorted(groups & set(v[1]["hits"])),
                            }
                            for n, v in sample.items()
                        },
                    }
                )
    require(
        len(seen) == 6090 and len(historical) == 6, "Incomplete case or original-miss inventory"
    )
    require(
        totals["dev"]["compress"]["cases"] == 4253
        and totals["validation"]["compress"]["cases"] == 1837,
        "Fold inventory differs",
    )
    runs = {f: read(OUT / f"run-{f}.json") for f in ("dev", "validation")}
    require(
        all(
            r["protocol"] == freeze["protocol"] and r["cases"] == totals[f]["compress"]["cases"]
            for f, r in runs.items()
        ),
        "Replay receipt mismatch",
    )
    recovered = sum(len(r["recovered"]["corrected"]["pre"]) for r in historical)
    gate = acceptance(
        totals["all"],
        totals["validation/25000"],
        fresh["cases"],
        fresh["peak_working_set_bytes"],
        spec["acceptance"],
        recovered,
    )
    write_json(OUT / "evidence-changes.json", exceptions, pretty=True)
    summary = {
        "freeze": fresh["freeze"],
        "selected": freeze["selected"],
        "totals": totals,
        "historical": historical,
        "acceptance": gate,
        "fresh_profiles": len(fresh["cases"]),
        "fresh_peak_bytes": fresh["peak_working_set_bytes"],
        "report_peak_bytes": peak(),
        "replay": runs,
        "replayed_changed_admissions": rebuilt,
        "cases_bytes": case_bytes,
        "performance": performance(fresh["cases"]),
    }
    write_json(OUT / "summary.json", summary, pretty=True)
    print("Verified full Set A inventory and acceptance", gate, flush=True)


if __name__ == "__main__":
    main()
