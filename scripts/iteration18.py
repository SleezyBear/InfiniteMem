"""Evaluate subject matching without changing Compression or calling a packer."""

import argparse
import tracemalloc
from collections import Counter, defaultdict
from pathlib import Path
from statistics import median
from time import perf_counter, perf_counter_ns

from iteration17_priority import interpret, order
from iteration18_subject import assess

from llm_memory_lab.assembly import available_sources
from llm_memory_lab.external import write_json
from llm_memory_lab.iteration8 import digest, read
from llm_memory_lab.iteration8_checkpoint3 import histories
from llm_memory_lab.iteration8_runner import open_store
from llm_memory_lab.iteration8_thresholds import expand
from llm_memory_lab.iteration9 import fixed
from llm_memory_lab.iteration10 import I9, load_inputs, require
from llm_memory_lab.iteration10_experiment import peak, roster
from llm_memory_lab.iteration10_experiment_report import quantiles
from llm_memory_lab.iteration11 import score_archive
from llm_memory_lab.iteration11_rules import compression_boundaries, original_admission
from llm_memory_lab.iteration13 import archive, pins
from llm_memory_lab.memory import Bundle, Source
from llm_memory_lab.store import Message

OUT = Path("outputs/iteration18")
PRIOR = Path("outputs/iteration17")
FIXTURE = Path("tests/fixtures/iteration18_subject.json")
METHODS = ("iteration17", "clause", "clause_reply")


def fixture_view(row):
    messages = [
        Message(
            item["id"],
            item.get("episode", row["id"]),
            item.get("timestamp", ""),
            item.get("role", "user"),
            item["text"],
            reply_to=item.get("reply_to"),
        )
        for item in row["messages"]
    ]
    question = Message(
        "question", row["id"], "", "user", row["question"], reply_to=row["question_reply"]
    )
    return question, [Bundle(Source(i, m), (), ()) for i, m in enumerate(messages, 1)]


def methods(question, bundles):
    start = perf_counter_ns()
    _, _, responsive = order(question, bundles, interpret(question))
    elapsed = (perf_counter_ns() - start) / 1e6
    sources = available_sources(bundles)
    yield (
        "iteration17",
        {key: "match" if key in responsive else "unknown" for key in sources},
        responsive,
        elapsed,
    )
    for name in METHODS[1:]:
        start = perf_counter_ns()
        values, supporting = assess(question, sources, replies=name == "clause_reply")
        yield name, values, supporting, (perf_counter_ns() - start) / 1e6


def controlled(row):
    question, bundles = fixture_view(row)
    truth = {item["id"]: item["expected"] for item in row["messages"]}
    anchors = set(row["support"])
    outcomes = {}
    for name, relations, support, ms in methods(question, bundles):
        counts = Counter(
            f"expected_{want}/observed_{relations[key]}"
            for key, want in truth.items()
            if key not in anchors
        )
        counts.update(support_total=len(anchors), support_recognized=len(support & anchors))
        outcomes[name] = {
            "counts": counts,
            "relations": relations,
            "support_recognized": sorted(support & anchors),
            "milliseconds": ms,
        }
    return {"id": row["id"], "kind": row["kind"], "outcomes": outcomes}


def measure_heap(question, bundles):
    sources = available_sources(bundles)
    callable_for = (
        lambda: order(question, bundles, interpret(question)),
        lambda: assess(question, sources, replies=False),
        lambda: assess(question, sources, replies=True),
    )
    result = {}
    for name, run in zip(METHODS, callable_for, strict=True):
        tracemalloc.start()
        try:
            run()
            result[name] = tracemalloc.get_traced_memory()[1]
        finally:
            tracemalloc.stop()
    return result


def set_a_case(track, key, variant, hist, reference, protocol, calibration, profile):
    messages, question, labels = hist
    channels = score_archive(track, key, variant, protocol)
    scores, admitted = original_admission(channels, calibration)
    end = compression_boundaries(channels, scores, admitted)["compression"]
    expected = reference["preparing"]["compress"]
    require(end == expected["seeds"], "Compression seed count changed")
    with open_store(OUT, None, len(messages)) as store:
        store.ingest(messages)
        with store.snapshot() as db:
            bundles, _ = expand(db, admitted[:end], True, {})
    sources = available_sources(bundles)
    found = labels.hits(labels.support(s.message for s in sources.values()))
    require(
        len(sources) == expected["pre"]["sources"] and sorted(found) == expected["pre"]["hits"],
        "Compression pool differs from archived receipt",
    )

    # Annotations describe evidence coverage. They do not adjudicate subject identity.
    positive = {
        identity for identity, s in sources.items() if labels.hits(labels.support([s.message]))
    }
    negatives = labels.irrelevant & sources.keys()
    parents = {
        p
        for identity in positive
        if (p := sources[identity].message.reply_to) in sources and p not in positive
    }
    parents.update(p for c, p in labels.dependencies if c in positive and p in sources)
    outcomes = {}
    for name, relations, support, ms in methods(question, bundles):
        require(relations.keys() == sources.keys(), "Diagnostic changed the comparison inventory")
        marked = {identity for identity, state in relations.items() if state == "match"}
        groups = labels.hits(labels.support(sources[key].message for key in marked))
        outcomes[name] = {
            "milliseconds": ms,
            "matched_groups": sorted(groups),
            "counts": {
                "cases": 1,
                "pool_messages": len(sources),
                "available_groups": len(found),
                "groups_with_match": len(groups),
                "positive_available": len(positive),
                "positive_matched": len(marked & positive),
                "positive_other": sum(relations[k] == "other" for k in positive),
                "positive_unknown": sum(relations[k] == "unknown" for k in positive),
                "explicit_negative_available": len(negatives),
                "explicit_negative_matched": len(negatives & marked),
                "unlabelled_matched": len(marked - positive - negatives),
                "known_support_available": len(parents),
                "known_support_recognized": len(parents & support),
                "unknown_pool": sum(state == "unknown" for state in relations.values()),
                "other_pool": sum(state == "other" for state in relations.values()),
            },
        }
    original = set(outcomes["iteration17"]["matched_groups"])
    for result in outcomes.values():
        matched = set(result["matched_groups"])
        result["counts"].update(
            new_group_matches=len(matched - original), removed_group_matches=len(original - matched)
        )
    return {
        "family": key,
        "variant": variant,
        "corpus": reference["corpus"],
        "intent": interpret(question).kind,
        "outcomes": outcomes,
        "heap_bytes": measure_heap(question, bundles) if profile else None,
    }


def cohort():
    path = OUT / "cohort.json"
    pin = digest(PRIOR / "protocol.json")
    if path.exists():
        saved = read(path)
        require(saved["iteration17"] == pin, "Prior protocol changed")
        return saved
    items = defaultdict(list)
    count = 0
    for track in ("synthetic", "conversational", "convomem"):
        for receipt in sorted((PRIOR / "cases" / track).glob("*.json")):
            row = read(receipt)
            require(row["protocol"] == pin, "Iteration 17 case receipt differs")
            count += 1
            if row["overflow"] and row["intent"] != "other":
                items[row["fold"]].append(
                    [track, row["family"], row["variant"], row["corpus"], row["intent"]]
                )
    require(count == 6090 and sum(map(len, items.values())) == 282, "Archived cohort differs")
    result = {"iteration17": pin, "items": items}
    fixed(path, result)
    return result


def specification(previous_pins):
    here = Path(__file__).parent
    return {
        "question_scope": "All recognized-intent overflow cases from the frozen Iteration 17 Set A",
        "methods": METHODS,
        "baseline": "same Compression sources, unchanged delivery",
        "controlled_fixture": digest(FIXTURE),
        "cohort": digest(OUT / "cohort.json"),
        "implementation": {
            n: digest(here / n)
            for n in ("iteration18.py", "iteration18_subject.py", "iteration17_priority.py")
        },
        "inputs": previous_pins | {"calibration": digest(I9 / "selection.json")},
        "comparison": "same methods in both folds, labels joined by evaluator only",
    }


def summarize(rows, dimensions):
    totals = defaultdict(lambda: defaultdict(Counter))
    times = defaultdict(list)
    elapsed_delta = defaultdict(list)
    for row in rows:
        for name, result in row["outcomes"].items():
            for facet in ["all", *(f"{key}/{row[key]}" for key in dimensions)]:
                totals[facet][name].update(result["counts"])
            times[name].append(result["milliseconds"])
            elapsed_delta[name].append(
                result["milliseconds"] - row["outcomes"]["iteration17"]["milliseconds"]
            )
    return {
        "totals": {facet: dict(methods) for facet, methods in totals.items()},
        "milliseconds_median_p95_max": {name: quantiles(ms) for name, ms in times.items()},
        "paired_median_ms_vs_iteration17": {name: median(ms) for name, ms in elapsed_delta.items()},
    }


def run(args, selected, signature, decision):
    start = perf_counter()
    fold = args.fold
    previous, data, catalogue, protocol, selection = load_inputs()
    calibration = selection["calibration"]["individual"]
    expected = roster(previous, fold)
    targets = defaultdict(dict)
    profiles = {}
    for track, key, variant, corpus, intent in selected:
        require(expected[key, variant]["track"] == track, "Set A fold or track differs")
        row = archive(track, key, variant, decision)
        require(row["fold"] == fold and row["corpus"] == corpus, "Archived case differs")
        targets[track][key, variant] = (row, intent)
        if fold == "dev":
            size = row["preparing"]["compress"]["pre"]["sources"], (key, variant)
            profiles[corpus] = max(size, profiles.get(corpus, size))
    profile_keys = {key for _, key in profiles.values()}
    results = []
    for track, cases in targets.items():
        for key, variant, *hist in histories(track, set(cases), data, catalogue):
            reference, intent = cases.pop((key, variant))
            result = set_a_case(
                track,
                key,
                variant,
                hist,
                reference,
                protocol,
                calibration,
                (key, variant) in profile_keys,
            )
            require(result["intent"] == intent, "Frozen recognized intent differs")
            results.append(result)
        require(not cases, f"Missing source histories for {track}")
        print(fold, track, len(results), flush=True)
    require(len(results) == len(selected), "Incomplete Set A diagnostic")
    fixtures = [controlled(row) for row in read(FIXTURE) if row["fold"] == fold]
    report = {
        "protocol": signature,
        "set_a_cases": len(results),
        "controlled_examples": len(fixtures),
        "set_a": summarize(results, ("corpus", "intent")),
        "controlled": summarize(fixtures, ("kind",)),
        "set_a_rows": results,
        "controlled_rows": fixtures,
        "offline_peak_working_set_bytes": peak(),
        "wall_seconds": perf_counter() - start,
    }
    write_json(OUT / f"run-{fold}.json", report, pretty=True)
    print(fold, "complete", len(results), "Set A cases and", len(fixtures), "controlled cases")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("fold", choices=("dev", "validation"))
    args = parser.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    if args.fold == "validation":
        require((OUT / "run-dev.json").exists(), "Complete development first")
    sets = cohort()["items"]
    decision, previous_pins = pins()
    signature = fixed(OUT / "protocol.json", specification(previous_pins))
    if args.fold == "validation":
        require(read(OUT / "run-dev.json")["protocol"] == signature, "Development protocol differs")
    report = OUT / f"run-{args.fold}.json"
    if report.exists():
        require(read(report)["protocol"] == signature, "Archived fold protocol differs")
        print(args.fold, "already complete")
        return
    run(args, sets[args.fold], signature, decision)


if __name__ == "__main__":
    main()
