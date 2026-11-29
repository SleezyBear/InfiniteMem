"""Selection, paired reporting, and live trace parity for offline Set A."""

from collections import Counter, defaultdict
from time import perf_counter, process_time

import psutil

from .assembly import available_sources
from .external import write_json
from .iteration8 import digest, read
from .iteration8_checkpoint3 import (
    RULES,
    case_path,
    histories,
    metrics,
    read_case,
    trace_pipeline,
)
from .iteration8_evidence_filter import Rule, observe, retain
from .iteration8_runner import BatchEncoder, CachedModelBatches, open_store
from .iteration8_threshold_eval import telemetry
from .iteration8_threshold_report import Aggregate, interval
from .iteration8_thresholds import PATHS, enumerate_candidates, expand, merge, path_admissions


def planned(prior, protocol, pilot=False):
    for key, unit in prior["units"].items():
        variants = protocol["pilot"].get(key, ()) if pilot else unit["cases"]
        for variant in variants:
            yield key, variant, unit


def receipts(output, mode, protocol, plan, prior):
    for key, variant, unit in planned(prior, protocol, mode == "probe"):
        track = unit["track"]
        corpus = unit["stratum"] if track == "conversational" else track
        path = case_path(output / mode, track, key, variant)
        if not path.exists():
            raise ValueError(f"Incomplete {mode} receipt inventory: {path}")
        row = read(path)
        if (row["plan"], row["family"], row["variant"]) != (plan, key, variant):
            raise ValueError(f"Incompatible receipt: {path}")
        yield row, unit, corpus


def changes(row, candidate):
    initial, target = row["unfiltered"], row[candidate] if isinstance(candidate, str) else candidate
    a, b = initial["unrestricted"], target["unrestricted"]
    c, d = initial["packed"], target["packed"]
    prepack_lost = sorted(set(a["hits"]) - set(b["hits"]))
    packed_lost = sorted(set(c["hits"]) - set(d["hits"]))
    packed_recovered = sorted(set(d["hits"]) - set(c["hits"]))
    new_dep = set(map(tuple, b["broken_dependencies"])) - set(map(tuple, a["broken_dependencies"]))
    packed_dep = set(map(tuple, d["broken_dependencies"])) - set(
        map(tuple, c["broken_dependencies"])
    )
    witnessed = {
        int(i)
        for i, why in row["initial_losses"].items()
        if why == "packing_with_irrelevance_witness"
    }
    groups = row["groups"]
    values = {
        "cases": 1,
        "groups": groups,
        "evidence_cases": int(bool(groups)),
        "initial_full": int(bool(groups) and len(c["hits"]) == groups),
        "packed_full": int(bool(groups) and len(d["hits"]) == groups),
        "prepack_full": int(bool(groups) and len(b["hits"]) == groups),
        "initial_prepack": len(a["hits"]),
        "initial_packed": len(c["hits"]),
        "prepack": len(b["hits"]),
        "packed": len(d["hits"]),
        "prepack_lost": len(prepack_lost),
        "packed_lost": len(packed_lost),
        "packed_recovered": len(packed_recovered),
        "initial_witness": len(witnessed),
        "restored_witness": len(witnessed & set(packed_recovered)),
        "remaining_witness": len(target["witness"]),
        "new_witness": len(set(target["witness"]) - witnessed),
        "prepack_newly_broken_dependencies": len(new_dep),
        "packed_newly_broken_dependencies": len(packed_dep),
        "strict": int(row["strict"]),
        "strict_initial_active": int(row["strict"] and bool(c["sources"])),
        "strict_active": int(row["strict"] and bool(d["sources"])),
        "empty_with_gold": int(bool(groups) and not b["sources"]),
        "initial_saturated": int(bool(c["omitted"])),
        "saturated": int(bool(d["omitted"])),
        "unavoidable_overflow": int((row["gold_capacity_chars"] or 0) > 6000),
        "delta_hits": len(d["hits"]) - len(c["hits"]),
        "delta_packed_chars": d["chars"] - c["chars"],
        "delta_activation": int(bool(d["sources"])) - int(bool(c["sources"])),
    }
    for mode, start, end in (("prepack", a, b), ("packed", c, d)):
        for key in ("chars", "sources", "bytes"):
            values[f"{mode}_{key}"] = end[key]
            values[f"initial_{mode}_{key}"] = start[key]
            values[f"removed_{mode}_{key}"] = start[key] - end[key]
        for tag in (
            "necessary",
            "irrelevant",
            "optional",
            "unlabelled",
            "annotated_session_member",
        ):
            before = start["classes"].get(tag, (0, 0))
            after = end["classes"].get(tag, (0, 0))
            for index, kind in enumerate(("sources", "chars")):
                values[f"initial_{mode}_{tag}_{kind}"] = before[index]
                values[f"{mode}_{tag}_{kind}"] = after[index]
                values[f"removed_{mode}_{tag}_{kind}"] = before[index] - after[index]
    return values, {
        "prepack_lost": prepack_lost,
        "packed_lost": packed_lost,
        "packed_recovered": packed_recovered,
        "prepack_broken": sorted(new_dep),
        "packed_broken": sorted(packed_dep),
    }


def select(output, protocol, plan, prior):
    totals = defaultdict(Counter)
    strata = defaultdict(Counter)
    histograms = defaultdict(Counter)
    case_count = 0
    for row, unit, corpus in receipts(output, "probe", protocol, plan, prior):
        if unit["fold"] != "dev" or row["rules"].keys() != {r.name for r in RULES}:
            raise ValueError("Invalid development-probe inventory.")
        case_count += 1
        for name, bins in row["observations"].items():
            histograms[f"{corpus} / {name}"].update(bins)
        for name, comparison in row["rules"].items():
            values, _ = changes(row, comparison)
            totals[name, corpus].update(values)
            strata[name, corpus, unit["stratum"]].update(values)

    def ordering(rule):
        synthetic = totals[rule.name, "synthetic"]
        others = [totals[rule.name, corpus] for corpus in ("lufy", "rumba", "convomem")]
        return (
            synthetic["prepack_lost"],
            synthetic["prepack_newly_broken_dependencies"],
            sum(t["prepack_lost"] for t in others),
            synthetic["packed_lost"] + sum(t["packed_lost"] for t in others),
            -synthetic["restored_witness"],
            -synthetic["removed_prepack_irrelevant_chars"],
            rule.name,
        )

    nontrivial = [
        rule for rule in RULES if totals[rule.name, "synthetic"]["removed_prepack_sources"]
    ]
    winner = min(nontrivial, key=ordering)
    selection = {
        "plan": plan,
        "pilot_cases": case_count,
        "rule": winner.name,
        "parameters": [winner.feature, winner.cutoff, winner.replies],
        "rank": list(ordering(winner)),
        "alternatives": {r.name: list(ordering(r)) for r in RULES},
    }
    from .iteration8_checkpoint2 import fixed

    fixed(output / "selection.json", selection)
    write_json(
        output / "probe-report.json",
        {
            "selection": selection,
            "metrics": {" / ".join(k): v for k, v in totals.items()},
            "strata": {" / ".join(k): v for k, v in strata.items()},
            "score_histograms": histograms,
        },
    )
    print(selection)


def grouped_stats(output, protocol, plan, prior, data):
    choice = read(output / "selection.json")
    selection_pin = digest(output / "selection.json")
    aggregate = defaultdict(Aggregate)
    clusters = defaultdict(lambda: defaultdict(lambda: [0, 0]))
    pairs = defaultdict(dict)
    fixed = defaultdict(Aggregate)
    by_family = defaultdict(Counter)
    identities = []
    crowding = Counter()
    convomem = {row["key"]: row for row in data["convomem"]["assignments"]["A"]}
    for mode, sig, outcome in (
        ("opportunity", plan, "oracle"),
        ("principal", selection_pin, "filtered"),
    ):
        for row, unit, corpus in receipts(output, mode, protocol, sig, prior):
            key, variant = row["family"], row["variant"]
            values, detail = changes(row, outcome)
            if mode == "principal":
                values.update(
                    initial_nonseed=row["initial_nonseed"], filtered_nonseed=row["filtered_nonseed"]
                )
                for phase in ("feature_cost", "filter_cost", "assembly", "elapsed"):
                    for measure, duration in row[phase].items():
                        values[f"{phase}/{measure}"] = duration
                for name, states in row["comparison"].items():
                    state = states["provenance-v1"]
                    hits = (
                        state["hit_count"]
                        if "hit_count" in state
                        else row["groups"] - len(state["missing"])
                    )
                    fixed[corpus, name].add(
                        {"hits": hits, "chars": state["chars"], "sources": state["sources"]}
                    )
                if any(detail.values()):
                    identities.append(
                        {
                            "corpus": corpus,
                            "family": key,
                            "variant": variant,
                            "annotation_ids": row["affected_annotation"],
                            **detail,
                        }
                    )
            facets = [
                "all",
                unit["fold"],
                "archetype=" + unit["stratum"],
                f"required={row['groups']}",
            ]
            if row["strict"]:
                facets += ["strict"]
            if unit["track"] == "conversational":
                facets += [
                    f"conversation={key}",
                    "participant=" + data["conversation"]["assignments"][key]["participant"],
                ]
            elif corpus == "convomem":
                facets += [
                    "participant=" + convomem[key]["persona"],
                    *(f"conversation={x}" for x in convomem[key]["conversations"]),
                ]
            for facet in facets:
                aggregate[mode, corpus, facet].add(values)
            cluster = unit["cluster"]
            if unit["stratum"].startswith(("fixed-node-weighted-route", "logical-packing-rules")):
                cluster = unit["stratum"]
            for sample in ("all", unit["fold"], "strict" if row["strict"] else ""):
                if not sample:
                    continue
                for measure in (
                    "delta_hits",
                    "delta_packed_chars",
                    "removed_packed_irrelevant_chars",
                    "delta_activation",
                ):
                    point = clusters[mode, corpus, sample, measure][cluster]
                    point[0] += values[measure]
                    point[1] += 1
            if corpus == "synthetic":
                pairs[mode, key][variant] = (values, unit["cluster"])
                by_family[mode, key].update(
                    {
                        name: values[name]
                        for name in (
                            "cases",
                            "groups",
                            "initial_prepack",
                            "prepack",
                            "initial_packed",
                            "packed",
                            "initial_witness",
                            "restored_witness",
                            "prepack_lost",
                            "packed_lost",
                            "packed_recovered",
                            "strict",
                            "strict_active",
                            "delta_packed_chars",
                        )
                    }
                )
            if mode == "opportunity" and row.get("crowding"):
                label = "lost" if values["initial_witness"] else "control"
                crowding[f"{label}/cases"] += 1
                for item in row["crowding"]["occupants"]:
                    crowding[f"{label}/occupants"] += 1
                    crowding[f"{label}/source_chars"] += item["chars"]
                    crowding[f"{label}/introduced_by_expansion"] += not bool(item["paths"])
                    for path in item["paths"]:
                        crowding[f"{label}/{path}"] += 1
    matched = defaultdict(Aggregate)
    matched_ci = defaultdict(lambda: defaultdict(lambda: [0, 0]))
    for (mode, _), variants in pairs.items():
        for variant, (condition, cluster) in variants.items():
            if not variant.startswith(("similar-", "unrelated-", "growth-")):
                continue
            control = "growth-250" if variant.startswith("growth-") else "base"
            if variant == control or control not in variants:
                continue
            before = variants[control][0]
            measures = {
                f"delta_{k}": condition[k] - before[k]
                for k in (
                    "packed",
                    "initial_packed",
                    "prepack_chars",
                    "packed_chars",
                    "packed_irrelevant_chars",
                    "prepack_sources",
                )
            }
            measures.update(
                affected=int(condition["packed"] < before["packed"]),
                initial_affected=int(condition["initial_packed"] < before["initial_packed"]),
                former_witness=int(bool(condition["initial_witness"])),
                restored_all=int(
                    bool(condition["initial_witness"])
                    and condition["initial_witness"] == condition["restored_witness"]
                ),
                remaining_witness=condition["remaining_witness"],
                new_witness=condition["new_witness"],
            )
            matched[mode, variant].add(measures)
            for metric, change in measures.items():
                point = matched_ci[mode, variant, metric][cluster]
                point[0] += change
                point[1] += 1
    result = {
        "case_complete": True,
        "selection": choice,
        "metrics": {" / ".join(k): a.describe() for k, a in aggregate.items()},
        "paired": {" / ".join(k): interval(v) for k, v in clusters.items()},
        "matched": {" / ".join(k): v.describe() for k, v in matched.items()},
        "matched_intervals": {" / ".join(k): interval(v) for k, v in matched_ci.items()},
        "baseline": {" / ".join(k): a.describe() for k, a in fixed.items()},
        "by_family": {" / ".join(k): v for k, v in by_family.items()},
        "crowding_occupants": crowding,
        "critical_case_identities": len(identities),
    }
    write_json(output / "report.json", result)
    write_json(output / "losses-and-recoveries.json", identities)
    for key in ("synthetic", "rumba", "lufy", "convomem"):
        for mode in ("opportunity", "principal"):
            totals = result["metrics"][f"{mode} / {key} / all"]["totals"]
            print(
                mode,
                key,
                {
                    f: totals[f]
                    for f in (
                        "cases",
                        "initial_prepack",
                        "prepack",
                        "initial_packed",
                        "packed",
                        "prepack_lost",
                        "packed_lost",
                        "packed_recovered",
                        "strict_active",
                    )
                },
            )


def live_parity(output, prior, data, catalogue):
    from .iteration8_checkpoint2 import ROOT as CHECKPOINT2

    criteria = read(CHECKPOINT2 / "criteria.json")["criteria"]
    rule = Rule(*read(output / "selection.json")["parameters"])
    calibration = [
        ("pump-calibration", v)
        for v in ("growth-250", "growth-2500", "growth-25000", "similar-500")
    ]
    pairs = {"synthetic": set(calibration)}
    for track in ("conversational", "convomem"):
        selected = {}
        for key, unit in prior["units"].items():
            if unit["track"] == track:
                corpus = unit["stratum"] if track == "conversational" else track
                selected.setdefault(corpus, (key, unit["cases"][0]))
        pairs[track] = set(selected.values())
    encoder = BatchEncoder(CachedModelBatches(), capacity=128)
    process = psutil.Process()
    output_rows = []

    def phase(start, cpu):
        mem = process.memory_info()
        return telemetry(start, cpu) | {
            "rss": mem.rss,
            "process_peak": getattr(mem, "peak_wset", mem.rss),
            "private": getattr(mem, "private", None),
        }

    for track, pair in pairs.items():
        for key, variant, messages, question, labels in histories(track, pair, data, catalogue):
            saved = read(case_path(output / "principal", track, key, variant))
            start, cpu = perf_counter(), process_time()
            snapshots = {"before_prepare": phase(start, cpu)}
            with open_store(output, encoder, len(messages)) as store:
                store.ingest(messages)
                snapshots["prepared"] = phase(start, cpu)
                with store.snapshot() as db:
                    start, cpu = perf_counter(), process_time()
                    candidates = enumerate_candidates(store, db, question)
                    snapshots["candidate_enumeration"] = phase(start, cpu)
                    start, cpu = perf_counter(), process_time()
                    admitted = merge(
                        {p: path_admissions(p, criteria[p], candidates) for p in PATHS}
                    )
                    snapshots["admission_merge"] = phase(start, cpu)
                    start, cpu = perf_counter(), process_time()
                    bundles, _ = expand(db, admitted, True, {})
                    snapshots["expansion"] = phase(start, cpu)
                    start, cpu = perf_counter(), process_time()
                    sources = {
                        source.sequence: source for source in available_sources(bundles).values()
                    }
                    incoming = Counter(
                        e.source.sequence for bundle in bundles for e in bundle.expansions
                    )
                    snapshots["deduplication"] = phase(start, cpu)
                    start, cpu = perf_counter(), process_time()
                    features = observe(
                        question,
                        sources,
                        admitted,
                        candidates.bm25,
                        candidates.semantic,
                        incoming,
                        rule=rule,
                    )
                    snapshots["features"] = phase(start, cpu)
                    start, cpu = perf_counter(), process_time()
                    chosen = retain(features, rule)
                    snapshots["filter"] = phase(start, cpu)
                    start, cpu = perf_counter(), process_time()
                    evaluate, _ = metrics(question, bundles, sources, labels)
                    snapshots["measurement_preparation"] = phase(start, cpu)
                    start, cpu = perf_counter(), process_time()
                    packing_time = {}
                    observed, packed_ids = evaluate(
                        chosen, witnesses=True, packing_time=packing_time
                    )
                    snapshots["assembly_and_evaluation"] = phase(start, cpu)
                    snapshots["assembly_only"] = packing_time
                    if observed != saved["filtered"] or candidates.censored:
                        raise ValueError(
                            "Operational filtered output differs from trace evaluation."
                        )
            start, cpu = perf_counter(), process_time()
            old, trace = read_case(track, key, variant)
            archived_bundles, archived_sources, archived_admitted, archived_incoming = (
                trace_pipeline(messages, trace)
            )
            if (
                list(admitted.items()) != list(archived_admitted.items())
                or sources != archived_sources
                or [(b.seed.sequence, b.expansions) for b in bundles]
                != [(b.seed.sequence, b.expansions) for b in archived_bundles]
            ):
                raise ValueError("Fresh engine retrieval differs from the archived trace.")
            archived_features = observe(
                question,
                archived_sources,
                archived_admitted,
                trace["bm25"],
                trace["semantic"],
                archived_incoming,
                rule=rule,
            )
            archived_kept = retain(archived_features, rule)
            archived_evaluate, _ = metrics(question, archived_bundles, archived_sources, labels)
            _, archived_packed = archived_evaluate(archived_kept)
            if (chosen, packed_ids) != (archived_kept, archived_packed):
                raise ValueError("Fresh filtered source identities differ from the trace replay.")
            snapshots["trace_parity_audit"] = phase(start, cpu)
            del trace, archived_bundles, archived_sources, archived_admitted
            del archived_features, archived_evaluate, archived_kept, archived_packed
            output_rows.append(
                {
                    "track": track,
                    "family": key,
                    "variant": variant,
                    "history": old["history"],
                    "candidate_path_ms": candidates.milliseconds,
                    "phase": snapshots,
                }
            )
            del bundles, sources, admitted, candidates, features, evaluate
            print(
                f"Fresh filtered parity: {track} {variant} ({old['history']} messages)", flush=True
            )
    write_json(output / "live-parity.json", output_rows)


def profile_checkpoint2(output, data, catalogue):
    """Bracket the old five-policy evaluator and trace writer in a separate process."""
    import gzip
    import json
    from contextlib import ExitStack
    from functools import wraps
    from tempfile import TemporaryFile
    from unittest.mock import patch

    from . import iteration8_checkpoint2 as cp2
    from . import iteration8_threshold_eval as evaluator

    process = psutil.Process()
    encoder = BatchEncoder(CachedModelBatches(), capacity=128)
    criteria = read(cp2.ROOT / "criteria.json")["criteria"]
    target = {("pump-calibration", "growth-25000")}
    checks = []
    start = perf_counter()

    def sample(boundary):
        mem = process.memory_info()
        checks.append(
            {
                "phase": boundary,
                "wall_ms": (perf_counter() - start) * 1000,
                "rss": mem.rss,
                "peak": getattr(mem, "peak_wset", mem.rss),
                "private": getattr(mem, "private", None),
            }
        )

    def profiled(original, name):
        @wraps(original)
        def wrapped(*args, **kwargs):
            sample(name + "/entry")
            value = original(*args, **kwargs)
            sample(name + "/return")
            return value

        return wrapped

    for key, variant, messages, question, labels in histories("synthetic", target, data, catalogue):
        sample("before_preparation")
        with open_store(output, encoder, len(messages)) as store:
            store.ingest(messages)
            sample("after_preparation")
            with ExitStack() as stack:
                for module, names in (
                    (cp2, ("enumerate_candidates", "path_measurements", "evaluate_policies")),
                    (evaluator, ("merge", "expand", "available_sources", "assemble_provenance")),
                ):
                    for name in names:
                        stack.enter_context(
                            patch.object(module, name, profiled(getattr(module, name), name))
                        )
                row, detail = cp2.evaluate_question(store, messages, question, labels, criteria)
            sample("trace_and_metadata_constructed")
        with TemporaryFile(dir=output) as temp:
            with gzip.GzipFile(fileobj=temp, mode="wb", compresslevel=1) as archive:
                from io import TextIOWrapper

                with TextIOWrapper(archive, encoding="utf-8") as file:
                    json.dump(detail, file, ensure_ascii=False, separators=(",", ":"))
            sample("trace_compressed")
        write_json(
            output / "checkpoint2-phase-profile.json",
            {
                "family": key,
                "variant": variant,
                "history": len(messages),
                "phases": checks,
                "cpu_ms": row["cpu_ms"],
            },
        )
        print(f"Checkpoint 2 phase replay peak {max(r['peak'] for r in checks)} bytes", flush=True)


def dispatch(output, mode, protocol, plan, prior, data, catalogue):
    if mode == "select":
        select(output, protocol, plan, prior)
    elif mode == "report":
        grouped_stats(output, protocol, plan, prior, data)
    elif mode == "profile":
        profile_checkpoint2(output, data, catalogue)
    else:
        live_parity(output, prior, data, catalogue)
