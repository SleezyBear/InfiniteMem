"""Summarize exact paired outcomes from the adaptive admission experiment."""

from collections import Counter, defaultdict
from math import ceil
from statistics import median

from .external import write_json
from .iteration8 import opaque, read
from .iteration8_checkpoint3 import case_path
from .iteration10 import OUT as DIAG
from .iteration10 import TRACKS, require
from .iteration10_experiment import NAMES, ROOT, frozen_protocol

STAGES = ("unrestricted", "packed")
GROWTH = ("growth-250", "growth-2500", "growth-25000")


def quantiles(values):
    values = sorted(values)
    return [median(values), values[ceil(len(values) * 0.95) - 1], values[-1]]


def changes(control, result, field):
    convert = tuple if field == "broken_dependencies" else int
    original = set(map(convert, control[field]))
    experimental = set(map(convert, result[field]))
    return sorted(experimental - original), sorted(original - experimental)


def evidence(rows, archive):
    scope = Counter()
    totals = defaultdict(Counter)
    volumes = defaultdict(lambda: ([], []))
    exceptions = []
    for row in rows:
        groups = row["groups"]
        results = row["results"]
        control = results["control"]
        scope.update(cases=1, positive=int(groups > 0), groups=groups, strict=int(row["strict"]))
        case = {"fold": row["fold"], "corpus": row["corpus"], "variant": row["variant"]}
        case["id"] = opaque(row["family"], row["variant"])
        before = set(range(groups)) - set(control["unrestricted"]["hits"])
        if before and archive:
            track = "conversational" if row["corpus"] in ("rumba", "lufy") else row["corpus"]
            diag = read(case_path(DIAG / "cases", track, row["family"], row["variant"]))
            case["diagnosed_misses"] = {key: diag["exceptions"][str(key)] for key in sorted(before)}
        details = {}
        for name, result in results.items():
            counts = totals[name]
            volumes[name][0].append(result["seeds"])
            volumes[name][1].append(result["unrestricted"]["sources"])
            counts.update(
                cases=1,
                direct=result["seeds"],
                adjacency=result["adjacency"],
                structural=result["structural"],
                graph=result["graph"],
                direct_irrelevant=result["direct_irrelevant"],
                strict_activated=int(row["strict"] and result["seeds"] > 0),
                fewer_admissions=int(result["seeds"] < control["seeds"]),
                more_admissions=int(result["seeds"] > control["seeds"]),
            )
            packed = set(result["packed"]["hits"])
            counts.update(
                original_crowding_recovered=len(set(row["previous_witnesses"]) & packed),
                original_crowding_remaining=len(set(row["previous_witnesses"]) - packed),
            )
            if name != "independent" and row["variant"] == "similar-500":
                counts["similar500_crowding_witnesses"] += len(result["witness"])
            policy_changes = {}
            for stage in STAGES:
                actual = result[stage]
                gained, lost = changes(control[stage], actual, "hits")
                broken, restored = changes(control[stage], actual, "broken_dependencies")
                counts.update(
                    {
                        f"{stage}_{key}": value
                        for key, value in {
                            "groups": len(actual["hits"]),
                            "complete": int(groups > 0 and len(actual["hits"]) == groups),
                            "sources": actual["sources"],
                            "chars": actual["chars"],
                            "bytes": actual["bytes"],
                            "irrelevant": actual["classes"].get("irrelevant", [0, 0])[0],
                            "unlabelled": actual["classes"].get("unlabelled", [0, 0])[0],
                            "lost": len(lost),
                            "gained": len(gained),
                            "broken": len(actual["broken_dependencies"]),
                            "newly_broken": len(broken),
                            "restored": len(restored),
                        }.items()
                    }
                )
                if gained or lost or broken or restored or before:
                    policy_changes[stage] = {
                        "gained": gained,
                        "lost": lost,
                        "newly_broken": broken,
                        "restored": restored,
                        "original_misses_recovered": sorted(before & set(actual["hits"])),
                    }
            if policy_changes:
                details[name] = {"seeds": result["seeds"], **policy_changes}
        if archive and details:
            exceptions.append(case | {"policies": details})
    return {
        "scope": dict(scope),
        "policies": {n: dict(c) for n, c in totals.items()},
        "median_p95_max": {
            name: {"direct": quantiles(direct), "expanded": quantiles(expanded)}
            for name, (direct, expanded) in volumes.items()
        },
    }, exceptions


def growth(rows):
    table = {}
    families = defaultdict(dict)
    for variant in GROWTH:
        cases = [r for r in rows if r["variant"] == variant]
        if not cases:
            continue
        table[variant] = {"families": len(cases), "groups": sum(r["groups"] for r in cases)}
        for name in (*NAMES, "oracle"):
            volumes = []
            for row in cases:
                if name == "oracle":
                    pair = row["oracle"][:2]
                else:
                    result = row["results"][name]
                    pair = [result["seeds"], result["unrestricted"]["sources"]]
                families[row["family"]]["fold"] = row["fold"]
                families[row["family"]].setdefault(variant, {})[name] = pair
                volumes.append(pair)
            table[variant][name] = {
                key: {"total": sum(values), "median_p95_max": quantiles(values)}
                for key, values in zip(
                    ("direct", "expanded"), zip(*volumes, strict=True), strict=True
                )
            }
    return table, dict(families)


def gates(evidence_tables, fold_growth, resources, criteria):
    return {
        name: {
            "folds": {
                fold: assess_fold(evidence_tables[fold]["policies"], volume[GROWTH[-1]], name)
                for fold, volume in fold_growth.items()
            },
            "within_memory_target": (
                resources["peak_working_set_bytes"] <= criteria["target_engine_peak_bytes"]
            ),
            "within_memory_ceiling": (
                resources["peak_working_set_bytes"] <= criteria["maximum_engine_peak_bytes"]
            ),
            "fresh_parity": not resources["fresh_parity_failures"],
        }
        for name in ("A", "B", "C")
    }


def assess_fold(counts, volumes, name):
    return {
        "prepacking_groups_lost": counts[name]["unrestricted_lost"],
        "prepacking_dependencies_newly_broken": counts[name]["unrestricted_newly_broken"],
        "packed_groups_lost": counts[name]["packed_lost"],
        "packed_dependencies_newly_broken": counts[name]["packed_newly_broken"],
        **{
            f"{key}_relative_reduction": 1
            - volumes[name][key]["total"] / volumes["control"][key]["total"]
            for key in ("direct", "expanded")
        },
    }


def main():
    freeze, pin = frozen_protocol()
    runs = {fold: read(ROOT / f"run-{fold}.json") for fold in ("dev", "validation")}
    require(all(run["freeze"] == pin for run in runs.values()), "Run signature differs")
    buckets = defaultdict(list)
    paths = sorted(p for track in TRACKS for p in (ROOT / "cases" / track).glob("*.json"))
    rows = [read(path) for path in paths]
    counts = Counter(r["fold"] for r in rows)
    require(
        len(rows) == 6090
        and all(r["freeze"] == pin for r in rows)
        and len({(r["family"], r["variant"]) for r in rows}) == len(rows)
        and counts == {fold: run["cases"] for fold, run in runs.items()},
        "Case inventory differs",
    )
    for row in rows:
        fold, corpus = row["fold"], row["corpus"]
        for key in ("all", corpus, fold, f"{fold}/{corpus}"):
            buckets[key].append(row)
        if row["variant"].startswith(("similar-", "growth-")):
            buckets[row["variant"]].append(row)
        if row["strict"]:
            buckets["strict"].append(row)
    evidence_tables = {}
    for key, subset in buckets.items():
        evidence_tables[key], exceptions = evidence(subset, key == "all")
        if key == "all":
            write_json(ROOT / "evidence-changes.json", exceptions, pretty=True)
    matched_keys = {r["family"] for r in rows if r["variant"] == GROWTH[-1]}
    matched_rows = [r for r in rows if r["family"] in matched_keys]
    volume, family_volume = growth(matched_rows)
    require(len(family_volume) == 51, "Matched growth population differs")
    write_json(ROOT / "growth-families.json", family_volume, pretty=True)
    profile = read(ROOT / "fresh-profile.json")
    targeted = ROOT / "fresh-triggered.json"
    profiles = [profile, read(targeted)] if targeted.is_file() else [profile]
    require(all(p["freeze"] == pin for p in profiles), "Fresh profile signature differs")
    profile_cases = [case for batch in profiles for case in batch["cases"]]
    resources = {
        "peak_working_set_bytes": max(p["peak_working_set_bytes"] for p in profiles),
        "fresh_cases": len(profile_cases),
        "fresh_trigger_cases": len(profiles[1]["cases"]) if len(profiles) > 1 else 0,
        "fresh_outcomes": sum(len(r["policies"]) for r in profile_cases),
        "fresh_parity_failures": sum(
            not p["parity"] for r in profile_cases for p in r["policies"].values()
        ),
        "case_receipt_bytes": sum(p.stat().st_size for p in paths),
        "graph_preparation_ms_median_p95_max": {
            key: quantiles([r["preparation_ms"] for r in subset]) for key, subset in buckets.items()
        },
        "large_graph_preparation_ms_median_p95_max": quantiles(
            [r["preparation_ms"] for r in rows if r["variant"] == GROWTH[-1]]
        ),
    }
    dev = buckets["dev"]
    scalar = {
        "cases_with_different_B_seed_membership": sum(
            bool(r["B_vs_matched_seed_symdiff"]) for r in dev
        ),
        "summed_seed_symmetric_difference": sum(r["B_vs_matched_seed_symdiff"] for r in dev),
    }
    fold_growth = {fold: growth([r for r in matched_rows if r["fold"] == fold])[0] for fold in runs}
    result = {
        "freeze": pin,
        "criteria": freeze["acceptance"],
        "gates": gates(evidence_tables, fold_growth, resources, freeze["acceptance"]),
        "runs": runs,
        "results": evidence_tables,
        "growth": volume,
        "growth_all_histories": growth(rows)[0],
        "growth_by_fold": fold_growth,
        "development_scalar_control": scalar,
        "oracle": {
            "complete_prefix_cases": sum(bool(r["oracle"]) for r in rows),
            "direct": sum(r["oracle"][0] for r in rows if r["oracle"]),
            "expanded": sum(r["oracle"][1] for r in rows if r["oracle"]),
            "groups": sum(r["groups"] for r in rows if r["oracle"]),
            "packed_groups_at_complete_prefix": sum(
                r["oracle_packed"][1] for r in rows if r["oracle_packed"]
            ),
        },
        "resources": resources,
    }
    write_json(ROOT / "summary.json", result, pretty=True)
    print("Summarized", len(rows), "authenticated Set A case receipts")


if __name__ == "__main__":
    main()
