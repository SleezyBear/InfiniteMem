"""Run the frozen Set A Compression priority comparison from archived channels."""

import argparse
import tracemalloc
from bisect import bisect_left
from collections import Counter, defaultdict
from pathlib import Path
from time import perf_counter, perf_counter_ns

from iteration17_priority import interpret, order

from llm_memory_lab.assembly import assemble_provenance, available_sources
from llm_memory_lab.external import write_json
from llm_memory_lab.iteration8 import digest, read
from llm_memory_lab.iteration8_checkpoint3 import case_path, histories
from llm_memory_lab.iteration8_runner import open_store
from llm_memory_lab.iteration8_threshold_eval import source_cost
from llm_memory_lab.iteration8_thresholds import expand
from llm_memory_lab.iteration9 import fixed
from llm_memory_lab.iteration10 import I9, load_inputs, require
from llm_memory_lab.iteration10_experiment import peak, roster
from llm_memory_lab.iteration10_experiment_report import quantiles
from llm_memory_lab.iteration11 import score_archive
from llm_memory_lab.iteration11_rules import compression_boundaries, original_admission
from llm_memory_lab.iteration12 import char_measure, judge_pack, paired
from llm_memory_lab.iteration12_trace import OUT as PRIOR
from llm_memory_lab.iteration13 import archive, pins
from llm_memory_lab.memory import assemble

OUT = Path("outputs/iteration17")
BUDGET = 6000
COUNTS = {"dev": 4253, "validation": 1837}


def specification(previous_pins):
    here = Path(__file__).parent
    return {
        "population": "A",
        "discovery_and_internal_validation": COUNTS,
        "baseline": "frozen Compression",
        "priority": "stable fact-specific promotion within each original fallback phase",
        "arithmetic_flag": "shadow measurement only",
        "budget": BUDGET,
        "comparison": "fixed single rule in both folds, no tuning on internal validation",
        "preservation_gate": {"lost_packed_groups": 0, "new_broken_dependencies": 0},
        "inputs": previous_pins
        | {
            "calibration": digest(I9 / "selection.json"),
            "set_a_assignment": digest(Path("outputs/iteration8/checkpoint2/protocol.json")),
        },
        "implementation": {
            name: digest(here / name) for name in ("iteration17.py", "iteration17_priority.py")
        },
    }


def ranking(decisions, sources, labels):
    """Compare supporting components to fully annotated irrelevant components."""
    positive, negative = [], []
    for i, decision in enumerate(decisions):
        keys = decision["group"]
        support = labels.support(sources[key].message for key in keys)
        if labels.hits(support):
            positive.append(i)
        elif labels.irrelevant.issuperset(keys):
            negative.append(i)
    return {
        "pairs": len(positive) * len(negative),
        "wins": sum(len(negative) - bisect_left(negative, i) for i in positive),
    }


def unpack(row):
    return row["packed"]["compress"], row["preparing"]["compress"]


def overflow(row):
    packed, expanded = unpack(row)
    return packed["sources"] != expanded["pre"]["sources"]


def priority_heap(question, bundles):
    tracemalloc.start()
    try:
        order(question, bundles, interpret(question))
        return tracemalloc.get_traced_memory()[1]
    finally:
        tracemalloc.stop()


def evaluate(track, key, variant, history, row, protocol, calibration, profile):
    messages, question, labels = history
    start = perf_counter_ns()
    request = interpret(question)
    query_ms = (perf_counter_ns() - start) / 1e6
    before, state = unpack(row)
    result = {"intent": request.kind, "arithmetic_flag": request.supplied_arithmetic}
    if not overflow(row):
        return result | {"query_ms": query_ms}
    channels = score_archive(track, key, variant, protocol)
    scores, admitted = original_admission(channels, calibration)
    boundary = compression_boundaries(channels, scores, admitted)["compression"]
    ordered = admitted[:boundary]
    require(len(ordered) == state["seeds"], "Compression seed count differs")
    with open_store(OUT, None, len(messages)) as store:
        store.ingest(messages)
        with store.snapshot() as db:
            bundles, _ = expand(db, ordered, True, {})
    sources = available_sources(bundles)
    measure = char_measure(question, sources)
    first = assemble(question, bundles, BUDGET, measure=measure)
    old, new = [], []
    start = perf_counter_ns()
    baseline = assemble_provenance(
        question, bundles, BUDGET, baseline=first, measure=measure, decisions=old
    )
    baseline_ms = (perf_counter_ns() - start) / 1e6
    priority_ms = 0.0
    if request.kind == "other":
        after, new = baseline, old
        assembly_ms = baseline_ms
    else:
        start = perf_counter_ns()
        roots, priority, responsive = order(question, bundles, request)
        priority_ms = (perf_counter_ns() - start) / 1e6
        if roots == priority:
            after, new = baseline, old
            assembly_ms = baseline_ms
        else:
            start = perf_counter_ns()
            after = assemble_provenance(
                question,
                bundles,
                BUDGET,
                baseline=first,
                measure=measure,
                decisions=new,
                fallback_priority=priority,
            )
            assembly_ms = (perf_counter_ns() - start) / 1e6
        result["responsive_sources"] = len(responsive)
    # The evaluator joins annotations after both label-free assembly decisions.
    require(judge_pack(baseline, labels) == before, "Compression packed evidence differs")
    groups = labels.hits(labels.support(source.message for source in sources.values()))
    require(
        sorted(groups) == state["pre"]["hits"]
        and len(sources) == state["pre"]["sources"]
        and [
            list(pair)
            for pair in labels.dependencies
            if pair[0] in sources and pair[1] not in sources
        ]
        == state["pre"]["broken_dependencies"],
        "Compression expanded evidence differs",
    )
    packed = judge_pack(after, labels)
    original_ids = {m.id for m in baseline.evidence}
    after_ids = {m.id for m in after.evidence}

    def broken_replies(ids):
        return {
            (key, parent)
            for key in ids
            if (parent := sources[key].message.reply_to) in sources and parent not in ids
        }

    def irrelevant_chars(ids):
        return sum(source_cost(sources[key].message)[0] for key in ids & labels.irrelevant)

    old_rank, new_rank = ranking(old, sources, labels), ranking(new, sources, labels)
    require(old_rank["pairs"] == new_rank["pairs"], "Reply component membership differs")
    return result | {
        "packed": packed,
        "changes": paired(before, packed),
        "new_broken_replies": sorted(broken_replies(after_ids) - broken_replies(original_ids)),
        "irrelevant_chars_delta": irrelevant_chars(after_ids) - irrelevant_chars(original_ids),
        "packed_identity_changed": original_ids != after_ids,
        "rank_before": old_rank,
        "rank_after": new_rank,
        "memory_profile_bytes": priority_heap(question, bundles)
        if profile and request.kind != "other"
        else None,
        "timings_ms": {
            "query": query_ms,
            "priority": priority_ms,
            "baseline_fallback": baseline_ms,
            "experiment_fallback": assembly_ms,
        },
    }


def metadata(row, signature, sample):
    return {
        key: row[key]
        for key in ("family", "variant", "fold", "corpus", "history", "strict", "groups")
    } | {
        "protocol": signature,
        "before": unpack(row)[0],
        "overflow": overflow(row),
        "shadow_cohort": sample,
    }


def replay(previous, data, catalogue, protocol, selection, fold, decision, signature):
    if fold == "validation":
        dev = read(OUT / "run-dev.json")
        require(dev["protocol"] == signature and dev["cases"] == COUNTS["dev"], "Finish dev first")
    start = perf_counter()
    population = roster(previous, fold)
    require(len(population) == COUNTS[fold], "Frozen Set A fold differs")
    calibration = selection["calibration"]["individual"]
    shadow = {
        (item["family"], item["variant"])
        for item in read(PRIOR / "no-memory.json")["cases"]
        if item["fold"] == fold
    }
    receipts = {}
    pending = defaultdict(dict)
    profiles = {}
    for identity, unit in population.items():
        track = unit["track"]
        row = archive(track, *identity, decision)
        path = case_path(OUT / "cases", track, *identity)
        meta = metadata(row, signature, identity in shadow)
        if path.exists():
            saved = read(path)
            require(all(saved[k] == v for k, v in meta.items()), "Iteration 17 receipt differs")
            receipts[identity] = saved
        elif meta["overflow"] or identity in shadow:
            pending[track][identity] = row, meta, path
        else:
            receipts[identity] = meta
            write_json(path, meta)
        if fold == "dev" and meta["overflow"]:
            candidate = row["preparing"]["compress"]["pre"]["sources"], identity
            corpus = row["corpus"]
            profiles[corpus] = max(candidate, profiles.get(corpus, candidate))
    selected_profiles = {identity for _, identity in profiles.values()}
    profiled = {
        row["corpus"] for row in receipts.values() if row.get("memory_profile_bytes") is not None
    }
    for track, wanted in pending.items():
        for key, variant, *history in histories(track, set(wanted), data, catalogue):
            identity = key, variant
            row, meta, path = wanted.pop(identity)
            metrics = evaluate(
                track,
                key,
                variant,
                history,
                row,
                protocol,
                calibration,
                fold == "dev" and (identity in selected_profiles or row["corpus"] not in profiled),
            )
            if metrics.get("memory_profile_bytes") is not None:
                profiled.add(row["corpus"])
            receipts[identity] = meta | metrics
            write_json(path, receipts[identity])
            if len(receipts) % 100 == 0:
                print(fold, len(receipts), "of", len(population), flush=True)
        require(not wanted, f"Missing Set A source histories for {track}")
    require(receipts.keys() == population.keys(), "Incomplete Iteration 17 fold")
    report = {
        "protocol": signature,
        "cases": len(receipts),
        "wall_seconds": perf_counter() - start,
        "offline_peak_working_set_bytes": peak(),
        "results": summarize(receipts.values()),
    }
    write_json(OUT / f"run-{fold}.json", report, pretty=True)
    print(fold, report["results"]["totals"]["all"], flush=True)


def question_category(row):
    if row["strict"]:
        return "strict"
    if not row["groups"]:
        return "no_annotated_requirement"
    if row["variant"].startswith("growth-"):
        return "growth"
    if row["variant"].startswith(("similar-", "unrelated-")):
        return "crowding"
    return "other_evidence"


def summarize(rows):
    report = defaultdict(Counter)
    times = defaultdict(list)
    memory = []
    changes = []
    for row in rows:
        before, after = row["before"], row.get("packed", row["before"])
        delta = row.get("changes", {})
        before_rank = row.get("rank_before", {})
        after_rank = row.get("rank_after", {})
        corpus, category = row["corpus"], question_category(row)
        facets = ["all", f"dataset/{corpus}", f"question/{category}", f"{corpus}/{category}"]
        if row["overflow"]:
            facets.append(f"overflow_intent/{row['intent']}")
        for facet in facets:
            report[facet].update(
                cases=1,
                overflow=row["overflow"],
                evidence_groups=row["groups"],
                groups_before=len(before["hits"]),
                groups_after=len(after["hits"]),
                complete_before=bool(row["groups"]) and len(before["hits"]) == row["groups"],
                complete_after=bool(row["groups"]) and len(after["hits"]) == row["groups"],
                gained=len(delta.get("gained", ())),
                lost=len(delta.get("lost", ())),
                new_broken_dependencies=len(delta.get("new_broken", ())),
                new_broken_replies=len(row.get("new_broken_replies", ())),
                sources_before=before["sources"],
                sources_after=after["sources"],
                chars_before=before["chars"],
                chars_after=after["chars"],
                explicit_irrelevant_before=before["irrelevant"],
                explicit_irrelevant_after=after["irrelevant"],
                explicit_irrelevant_chars_delta=row.get("irrelevant_chars_delta", 0),
                active_before=bool(before["sources"]),
                active_after=bool(after["sources"]),
                ranked_pairs=before_rank.get("pairs", 0),
                rank_wins_before=before_rank.get("wins", 0),
                rank_wins_after=after_rank.get("wins", 0),
                changed_packed_source_sets=bool(row.get("packed_identity_changed")),
            )
        if row["shadow_cohort"]:
            signal = "flagged" if row["arithmetic_flag"] else "unflagged"
            report["shadow/strict" if row["strict"] else "shadow/evidence"][signal] += 1
        if timings := row.get("timings_ms"):
            for key, number in timings.items():
                times[key].append(number)
            times["added_fallback"].append(
                timings["query"]
                + timings["priority"]
                + timings["experiment_fallback"]
                - timings["baseline_fallback"]
            )
        identity = {k: row[k] for k in ("corpus", "family", "variant", "history")}
        if row.get("memory_profile_bytes") is not None:
            memory.append(identity | {"priority_python_peak_bytes": row["memory_profile_bytes"]})
        if any(delta.values()) or row.get("new_broken_replies"):
            changes.append(identity | delta | {"new_broken_replies": row["new_broken_replies"]})
    return {
        "totals": report,
        "overflow_timings_ms": {key: quantiles(values) for key, values in times.items()},
        "priority_memory_samples": memory,
        "paired_evidence_changes": changes,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("fold", choices=("dev", "validation"))
    args = parser.parse_args()
    previous, data, catalogue, protocol, selection = load_inputs()
    decision, previous_pins = pins()
    OUT.mkdir(parents=True, exist_ok=True)
    if args.fold == "validation":
        require((OUT / "protocol.json").exists(), "Freeze the development comparison first")
    signature = fixed(OUT / "protocol.json", specification(previous_pins))
    replay(previous, data, catalogue, protocol, selection, args.fold, decision, signature)


if __name__ == "__main__":
    main()
