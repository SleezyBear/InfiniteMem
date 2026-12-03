"""Compare existing and hand-reviewed relationships on frozen Set A candidates."""

import argparse
import tracemalloc
from collections import Counter, defaultdict
from pathlib import Path
from time import perf_counter, perf_counter_ns

from iteration19_links import BUDGET, Link, broken, focus, prioritize, requested_link, suggestions

from llm_memory_lab.assembly import assemble_provenance, available_sources
from llm_memory_lab.external import write_json
from llm_memory_lab.iteration8 import digest, read
from llm_memory_lab.iteration8_checkpoint3 import histories
from llm_memory_lab.iteration8_runner import open_store
from llm_memory_lab.iteration8_threshold_eval import Labels
from llm_memory_lab.iteration8_thresholds import expand
from llm_memory_lab.iteration9 import fixed
from llm_memory_lab.iteration10 import I9, load_inputs, require
from llm_memory_lab.iteration10_experiment import peak, roster
from llm_memory_lab.iteration10_experiment_report import quantiles
from llm_memory_lab.iteration11 import score_archive
from llm_memory_lab.iteration11_rules import compression_boundaries, original_admission
from llm_memory_lab.iteration12 import char_measure, judge_pack, paired
from llm_memory_lab.iteration13 import archive, pins
from llm_memory_lab.memory import assemble
from llm_memory_lab.store import Message

OUT = Path("outputs/iteration19")
FIXTURES = Path("tests/fixtures")
FILES = {
    name: FIXTURES / f"iteration19_{name}.{ext}"
    for name, ext in (
        ("set_a_links", "json"),
        ("histories", "json"),
        ("probes", "json"),
        ("handover", "txt"),
    )
}
COHORT = Path("outputs/iteration18/cohort.json")
STRICT = Path("outputs/iteration12/no-memory.json")


def existing_links(db, identity, sequences, messages):
    if identity is None:
        return []
    sequence = sequences[identity]
    edges = db.execute(
        "SELECT older FROM memory_edges WHERE newer=? "
        "UNION SELECT newer FROM memory_edges WHERE older=?",
        (sequence, sequence),
    )
    links = [Link(identity, messages[other - 1].id, "provisional") for (other,) in edges]
    parent = messages[sequence - 1].reply_to
    if parent in sequences:
        links.append(Link(identity, parent, "reply"))
    links.extend(Link(identity, m.id, "reply") for m in messages if m.reply_to == identity)
    return links


def measure_methods(prepare, profile):
    start = perf_counter_ns()
    outcome = prepare()
    elapsed = (perf_counter_ns() - start) / 1e6
    allocation = None
    if profile:
        tracemalloc.start()
        try:
            prepare()
            allocation = tracemalloc.get_traced_memory()[1]
        finally:
            tracemalloc.stop()
    return (*outcome, elapsed, allocation)


def prepare(messages, question, seeds, manual, profile=False):
    sequences = {m.id: i for i, m in enumerate(messages, 1)}
    required = {(link.anchor, link.target) for link in manual or [] if link.kind == "explains"}
    with open_store(OUT, None, len(messages)) as store:
        store.ingest(messages)
        with store.snapshot() as db:
            bundles, _ = expand(db, seeds, True, {})
            sources = available_sources(bundles)
            measure = char_measure(question, sources)

            def unchanged():
                first = assemble(question, bundles, BUDGET, measure=measure)
                baseline = assemble_provenance(
                    question, bundles, BUDGET, baseline=first, measure=measure
                )
                return first, baseline, {bundle.seed.message.id for bundle in bundles}, False

            first, baseline, seed_ids, guard, elapsed, allocation = measure_methods(
                unchanged, profile
            )

            def compare(typed):
                wanted = requested_link(question)
                anchor = focus(question, bundles) if wanted else None
                links = manual if typed else existing_links(db, anchor, sequences, messages)
                anchor, targets = suggestions(wanted, links, typed=typed, anchor=anchor)
                packed, guard = prioritize(
                    question,
                    bundles,
                    first,
                    baseline,
                    measure,
                    anchor,
                    targets,
                    required if typed else set(),
                )
                return packed, anchor, targets, guard

            outcomes = {"A": (baseline, None, set(), guard, elapsed, allocation)}
            outcomes["B"] = measure_methods(lambda: compare(False), profile)
            if manual is not None:
                outcomes["C"] = measure_methods(lambda: compare(True), profile)
    return sources, seed_ids, outcomes, required


def report_case(messages, prepared, labels, manual, strict, support=()):
    sources, seed_ids, outcomes, required = prepared
    history = {m.id: m for m in messages}
    baseline = judge_pack(outcomes["A"][0], labels)
    baseline_ids = {m.id for m in outcomes["A"][0].evidence}
    packed_support = set(support) | {parent for _, parent in labels.dependencies}
    distinct = {(link.anchor, link.target) for link in manual or [] if link.kind == "distinct"}

    def hits(ids):
        return labels.hits(labels.support(history[key] for key in ids))

    pool_hits = hits(sources)
    positive = {key for key in sources if hits([key])}
    explicit_negative = labels.irrelevant - positive
    result = {}
    for name, (pack, anchor, targets, guard, elapsed, allocation) in outcomes.items():
        ids = {m.id for m in pack.evidence}
        require(ids <= sources.keys(), "Prepared an out-of-pool source")
        require(all(m == history[m.id] for m in pack.evidence), "Original message changed")
        inside, outside = targets & sources.keys(), targets - sources.keys()
        marked = seed_ids | inside
        judged = judge_pack(pack, labels)
        delta = paired(baseline, judged)
        new_broken = broken(ids, required) - broken(baseline_ids, required)
        outside_hits = hits(outside) - pool_hits
        result[name] = {
            "assembly": judged,
            "anchor": anchor,
            "link_targets": sorted(inside),
            "outside_pool_targets": sorted(outside),
            "outside_pool_new_groups": sorted(outside_hits),
            "packed_source_ids": sorted(ids),
            "paired_vs_A": delta,
            "newly_broken_manual_support": sorted(new_broken),
            "milliseconds": elapsed,
            "python_peak_allocation_bytes": allocation,
            "counts": {
                "cases": 1,
                "pool_groups": len(pool_hits),
                "seed_or_link_groups": len(hits(marked)),
                "seed_or_link_positive_sources": len(positive & marked),
                "seed_or_link_explicit_irrelevant": len(explicit_negative & marked),
                "linked_positive_sources": len(positive & inside),
                "linked_explicit_irrelevant": len(explicit_negative & inside),
                "linked_unlabelled": len(inside - positive - explicit_negative),
                "linked_known_support": len(inside & packed_support),
                "distinct_link_errors": sum((anchor, target) in distinct for target in targets),
                "packed_groups": len(judged["hits"]),
                "complete_positive_cases": int(
                    bool(labels.groups) and len(judged["hits"]) == len(labels.groups)
                ),
                "groups_gained": len(delta["gained"]),
                "groups_lost": len(delta["lost"]),
                "positive_sources_gained": len((ids - baseline_ids) & positive),
                "positive_sources_lost": len((baseline_ids - ids) & positive),
                "known_support_newly_packed": len((ids - baseline_ids) & packed_support),
                "known_support_no_longer_packed": len((baseline_ids - ids) & packed_support),
                "broken_dependencies": len(judged["broken_dependencies"]),
                "new_broken_dependencies": len(delta["new_broken"]),
                "new_broken_manual_support": len(new_broken),
                "packed_explicit_irrelevant": judged["irrelevant"],
                "packed_explicit_irrelevant_chars": sum(
                    len(history[key].text) for key in labels.irrelevant & ids
                ),
                "packed_chars": pack.characters,
                "packed_sources": len(ids),
                "strict": int(strict),
                "strict_active": int(strict and bool(ids)),
                "strict_context_chars": pack.characters if strict else 0,
                "outside_pool_new_groups": len(outside_hits),
                "missing_pool_groups": len(labels.groups) - len(pool_hits),
                "guard_fallbacks": int(guard),
            },
        }
    return result


def mock_run(row, probe, *, profile=True):
    messages = [
        Message(
            item["id"],
            item["episode"],
            "",
            item["role"],
            item["text"] if "text" in item else FILES["handover"].read_text().rstrip(),
            reply_to=item.get("reply_to"),
        )
        for item in row["messages"]
    ]
    question = Message("question", "query", "", "user", probe["question"], reply_to=probe["reply"])
    sequences = {m.id: i for i, m in enumerate(messages, 1)}
    links = [Link(a, b, kind) for a, b, kind, _ in row["links"]]
    prepared = prepare(messages, question, [sequences[k] for k in row["seeds"]], links, profile)
    labels = Labels(
        probe["groups"],
        frozenset(probe["irrelevant"]),
        dependencies=tuple(map(tuple, probe["dependencies"])),
    )
    return {
        "id": row["id"],
        "kind": probe["kind"],
        "outcomes": report_case(
            messages, prepared, labels, links, probe["strict"], probe["support"]
        ),
    }


def real_case(track, key, variant, data_row, archived, score_protocol, calibration, annotation):
    messages, question, labels = data_row
    channels = score_archive(track, key, variant, score_protocol)
    scores, admitted = original_admission(channels, calibration)
    end = compression_boundaries(channels, scores, admitted)["compression"]
    expected = archived["preparing"]["compress"]
    require(end == expected["seeds"], "Compression admitted count differs")
    manual = (
        [Link(messages[a - 1].id, messages[b - 1].id, kind) for a, b, kind, _ in annotation]
        if annotation is not None
        else None
    )
    prepared = prepare(messages, question, admitted[:end], manual, annotation is not None)
    require(len(prepared[0]) == expected["pre"]["sources"], "Compression pool count differs")
    hits = labels.hits(labels.support(s.message for s in prepared[0].values()))
    require(sorted(hits) == expected["pre"]["hits"], "Compression pool coverage differs")
    outcomes = report_case(messages, prepared, labels, manual, archived["strict"])
    require(outcomes["A"]["assembly"] == archived["packed"]["compress"], "Compression pack differs")
    return {
        "family": key,
        "variant": variant,
        "corpus": archived["corpus"],
        "kind": requested_link(question) or "unresolved",
        "strict": archived["strict"],
        "outcomes": outcomes,
    }


def summarize(rows, dimensions):
    totals, times, allocations = defaultdict(dict), defaultdict(list), defaultdict(list)
    for row in rows:
        for name, item in row["outcomes"].items():
            for facet in ("all", *(f"{k}/{row[k]}" for k in dimensions)):
                totals[facet].setdefault(name, Counter()).update(item["counts"])
            times[name].append(item["milliseconds"])
            if item["python_peak_allocation_bytes"] is not None:
                allocations[name].append(item["python_peak_allocation_bytes"])
    return {
        "totals": dict(totals),
        "timed_pass_milliseconds": {name: quantiles(values) for name, values in times.items()},
        "max_python_peak_allocation_bytes": {k: max(v) for k, v in allocations.items()},
    }


def run(fold, signature, frozen):
    started = perf_counter()
    previous, data, catalogue, protocol, selection = load_inputs()
    calibration = selection["calibration"]["individual"]
    roster_by_id = roster(previous, fold)
    scoped = {
        (family, variant): track for track, family, variant, _, _ in read(COHORT)["items"][fold]
    }
    for row in read(STRICT)["cases"]:
        if row["fold"] == fold and row["strict"]:
            key = row["family"], row["variant"]
            scoped[key] = roster_by_id[key]["track"]
    annotations = {
        (row["family"], row["variant"]): row["links"]
        for row in read(FILES["set_a_links"])
        if row["fold"] == fold
    }
    require(
        len(annotations) == 3 and annotations.keys() <= scoped.keys(), "Annotation scope differs"
    )
    targets = defaultdict(set)
    for key, track in scoped.items():
        require(roster_by_id[key]["track"] == track, "Set A fold or track differs")
        targets[track].add(key)
    rows = []
    for track, cases in targets.items():
        found = set()
        for family, variant, *history in histories(track, cases, data, catalogue):
            key = family, variant
            row = archive(track, *key, frozen)
            rows.append(
                real_case(track, *key, history, row, protocol, calibration, annotations.get(key))
            )
            found.add(key)
        require(found == cases, f"Incomplete Set A {track} scope")
        print(fold, track, len(rows), flush=True)
    probes = {row["id"]: row for row in read(FILES["probes"])}
    fixtures = [
        mock_run(row, probes[row["id"]]) for row in read(FILES["histories"]) if row["fold"] == fold
    ]
    manual = [row for row in rows if "C" in row["outcomes"]]
    report = {
        "protocol": signature,
        "archive_parity_cases": len(rows),
        "set_a_ab": summarize(
            [
                {**row, "outcomes": {k: v for k, v in row["outcomes"].items() if k != "C"}}
                for row in rows
            ],
            ("corpus", "kind", "strict"),
        ),
        "set_a_annotated_abc": summarize(manual, ("corpus", "kind")),
        "controlled_abc": summarize(fixtures, ("kind",)),
        "set_a_rows": rows,
        "controlled_rows": fixtures,
        "offline_peak_working_set_bytes": peak(),
        "wall_seconds": perf_counter() - started,
    }
    write_json(OUT / f"run-{fold}.json", report, pretty=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("fold", choices=("dev", "validation"))
    args = parser.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    frozen, ancestors = pins()
    here = Path(__file__).parent
    signature = fixed(
        OUT / "protocol.json",
        {
            "implementation": {
                name: digest(here / name)
                for name in ("iteration19.py", "iteration19_links.py", "iteration17_priority.py")
            },
            "fixtures": {key: digest(path) for key, path in FILES.items()},
            "ancestors": ancestors
            | {"iteration18_cohort": digest(COHORT), "calibration": digest(I9 / "selection.json")},
            "conditions": {
                "A": "Archived Compression",
                "B": "Existing reply and provisional links",
                "C": "Hand-reviewed, typed links",
            },
            "scope": "Set A Iteration 18 archived overflow cohort and all strict no-memory cases",
            "fixture_scope": "Fixed fixture seed lists and original Compression packing rules",
            "budget": BUDGET,
        },
    )
    if args.fold == "validation":
        require(read(OUT / "run-dev.json")["protocol"] == signature, "Development protocol differs")
    path = OUT / f"run-{args.fold}.json"
    if path.exists():
        require(read(path)["protocol"] == signature, "Archived run differs")
        return
    run(args.fold, signature, frozen)


if __name__ == "__main__":
    main()
