"""Separate anchor choice and relationship following on original Set A histories."""

import argparse
import tracemalloc
from collections import Counter, defaultdict
from pathlib import Path
from time import perf_counter

from iteration19 import existing_links
from iteration19_links import BUDGET, Link, focus, requested_link, suggestions

from llm_memory_lab.assembly import assemble_provenance, available_sources
from llm_memory_lab.external import write_json
from llm_memory_lab.iteration8 import digest, read
from llm_memory_lab.iteration8_checkpoint3 import histories
from llm_memory_lab.iteration8_runner import BatchEncoder, CachedModelBatches, open_store
from llm_memory_lab.iteration8_thresholds import enumerate_candidates, expand
from llm_memory_lab.iteration9 import fixed
from llm_memory_lab.iteration9_scoring import original_channels
from llm_memory_lab.iteration10 import I9, load_inputs, require
from llm_memory_lab.iteration10_experiment import peak, roster
from llm_memory_lab.iteration10_experiment_report import quantiles
from llm_memory_lab.iteration11_rules import compression_boundaries, original_admission
from llm_memory_lab.iteration12 import char_measure
from llm_memory_lab.memory import Bundle, RetrievalConfig, Source, expand_dialogue
from llm_memory_lab.store import Message

OUT = Path("outputs/iteration20")
FIXTURES = Path("tests/fixtures")
ANNOTATIONS = FIXTURES / "iteration20_links.json"
REUSED = FIXTURES / "iteration19_set_a_links.json"
PROBES = FIXTURES / "iteration20_probes.json"


def top_anchor(order, scores):
    if not order:
        return None, "empty", []
    tier = [n for n in order if scores[n] == scores[order[0]]]
    return (tier[0], "unique", tier) if len(tier) == 1 else (None, "tied", tier)


def closure(selected, parents):
    pending = list(selected)
    while pending:
        for parent in parents.get(pending.pop(), ()):
            if parent not in selected:
                selected.add(parent)
                pending.append(parent)
    return selected


def restrict_pack(question, view, roots, parents):
    # Reconstruct complete components with the original messages, and use the frozen budget.
    components = []
    seen = set()
    for root in roots:
        if root in seen:
            continue
        component = closure({root}, parents)
        overlapping = [group for group in components if not group.isdisjoint(component)]
        if overlapping:
            position = components.index(overlapping[0])
            for group in overlapping:
                components.remove(group)
                component.update(group)
            components.insert(position, component)
        else:
            components.append(component)
        seen.update(component)
    chosen = {}
    for component in components:
        proposed = chosen | {key: view[key] for key in component}
        measure = char_measure(question, proposed)
        if measure(proposed) <= BUDGET:
            chosen = proposed
    bundles = [Bundle(s, (), ()) for s in chosen.values()]
    packed = assemble_provenance(question, bundles, BUDGET)
    return [m.id for m in packed.evidence], packed.characters


def follow(db, question, anchor, method, view, sequence, messages, links, role=None):
    if anchor is None:
        return [], [], restrict_pack(question, view, (), {})
    targets = set()
    if method in {"reply", "other"}:
        stored = existing_links(db, anchor, sequence, messages)
        if method == "reply":
            targets = {link.target for link in stored if link.kind == "reply"}
        else:
            targets = {link.target for link in stored if link.kind == "provisional"}
            targets.update(
                link.source.message.id
                for link in expand_dialogue(db, view[anchor], RetrievalConfig()).expansions
                if link.reason.startswith("adjacency")
            )
    if method == "manual_all":
        targets = {
            link.target for link in links if link.anchor == anchor and link.kind != "distinct"
        }
    if method in {"manual_typed", "manual_role"}:
        wanted = role if method == "manual_role" else requested_link(question)
        _, targets = suggestions(wanted, links, typed=True, anchor=anchor)
    roots = [anchor, *sorted(targets - {anchor}, key=sequence.__getitem__)]
    parents = {m.id: {m.reply_to} for m in messages if m.reply_to in view}
    if method.startswith("manual"):
        for link in links:
            if link.kind == "antecedent":
                parents.setdefault(link.anchor, set()).add(link.target)
    scope = closure(set(roots), parents)
    return sorted(targets), sorted(scope), restrict_pack(question, view, roots, parents)


def stats_for_pack(ids, group_sets, known, irrelevant, requirements, probe):
    ids = set(ids)
    return {
        "hits": [i for i, group in enumerate(group_sets) if ids & group],
        "relevant_sources": len(known & ids),
        "explicit_irrelevant": len(irrelevant & ids),
        "unknown": len(ids - known - irrelevant),
        "broken": sorted((a, b) for a, b in requirements if a in ids and b not in ids),
        "enabled": bool(ids),
        "strict_activation": bool(ids) and probe["status"] == "no_memory",
    }


def judge(result, comparison, probe, indexing, links):
    target, scope, (ids, chars) = result
    marked = set(target)
    convert = lambda n: indexing[n].message.id  # noqa: E731
    groups = [{convert(n) for n in group} for group in probe["groups"]]
    anchors = {convert(n) for n in probe["anchors"]}
    known = anchors | set().union(*groups)
    known.update(convert(n) for n in probe.get("support", ()))
    negative = {convert(n) for n in probe.get("irrelevant", ())}
    negative.update(
        link.target
        for link in links
        if link.anchor in anchors and link.kind == "distinct" and link.target not in known
    )
    if probe["status"] == "no_memory":
        negative = {source.message.id for source in indexing.values()}
    deps = [(convert(a), convert(b)) for a, b in probe.get("dependencies", ())]
    packed = stats_for_pack(ids, groups, known, negative, deps, probe)
    baseline = stats_for_pack(comparison, groups, known, negative, deps, probe)
    hit = set(packed["hits"])
    before = set(baseline["hits"])
    return packed | {
        "source_ids": ids,
        "chars": chars,
        "targets": target,
        "unrestricted_hits": [i for i, group in enumerate(groups) if group & set(scope)],
        "explicit_irrelevant_targets": len(marked & negative),
        "unjudged_targets": len(marked - known - negative),
        "competing_targets": len(marked & {convert(n) for n in probe.get("competitors", ())}),
        "separate_occurrence_targets": len(
            {
                link.target
                for link in links
                if link.anchor in anchors and link.kind == "distinct" and link.target in marked
            }
        ),
        "gained": sorted(hit - before),
        "lost": sorted(before - hit),
        "new_broken": sorted(set(packed["broken"]) - set(baseline["broken"])),
        "support_delivered": len(set(ids) & {convert(n) for n in probe.get("support", ())}),
    }


def anchor_record(chosen, mode, top, order, scores, view_by_sequence, probe, links):
    accepted = set(probe["anchors"])
    competitors = set(probe.get("competitors", ()))
    seq = next((n for n, source in view_by_sequence.items() if source.message.id == chosen), None)
    best = max((scores[n] for n in accepted if n in scores), default=None)
    ids = {source.message.id: n for n, source in view_by_sequence.items()}
    distinct = {
        ids[link.target]
        for link in links
        if link.kind == "distinct" and ids[link.anchor] in accepted
    }
    return {
        "state": mode,
        "chosen": seq,
        "accepted_in_candidates": sorted(accepted & set(order)),
        "accepted_scored": sorted(accepted & scores.keys()),
        "best_accepted_rank": min(
            (i for i, n in enumerate(order, 1) if n in accepted), default=None
        ),
        "competitor_outscores_accepted": best is not None
        and any(scores.get(n, float("-inf")) > best for n in competitors),
        "choice_is_competitor": seq in competitors,
        "choice_is_distinct": seq in distinct,
        "distinct_outscores_accepted": best is not None
        and any(scores.get(n, float("-inf")) > best for n in distinct),
        "highest_tied_tier": top,
        "correct": seq in accepted if probe["status"] == "answerable" else None,
    }


def diagnostic(db, store, question, probe, messages, manual, calibration):
    start = perf_counter()
    candidates = enumerate_candidates(store, db, question)
    channels = original_channels(
        {n: getattr(candidates, n) for n in ("bm25", "anchors", "semantic")}
    )
    scores, control = original_admission(channels, calibration)
    seeds = control[: compression_boundaries(channels, scores, control)["compression"]]
    bundles, _ = expand(db, seeds, True, {})
    stock = assemble_provenance(
        question, bundles, BUDGET, measure=char_measure(question, available_sources(bundles))
    )
    base_ms = (perf_counter() - start) * 1000
    indexing = {i: Source(i, m) for i, m in enumerate(messages, 1)}
    view = {source.message.id: source for source in indexing.values()}
    sequence = {key: source.sequence for key, source in view.items()}
    cursor = perf_counter()
    chosen, state, tier = top_anchor(seeds, scores)
    score_id = indexing[chosen].message.id if chosen else None
    lexical_id = focus(question, bundles)
    anchor_ms = (perf_counter() - cursor) * 1000
    auto = {
        "fused": (score_id, state, tier),
        "lexical": (lexical_id, "unique" if lexical_id else "unresolved", []),
    }
    oracle = indexing[probe["primary"]].message.id if probe["primary"] else None
    methods = ("alone", "reply", "other", "manual_all", "manual_typed")
    prepared = {}
    for name, anchor in (("oracle", oracle), *((k, v[0]) for k, v in auto.items())):
        if name == "oracle" and oracle is None:
            continue
        for method in (*methods, "manual_role") if name == "oracle" else methods:
            cursor = perf_counter()
            args = (db, question, anchor, method, view, sequence, messages, manual)
            result = follow(*args, role=probe["kind"] if method == "manual_role" else None)
            elapsed = (perf_counter() - cursor) * 1000
            prepared[f"{name}/{method}"] = (result, elapsed)
    mem = {}
    if probe.get("profile"):
        for name, anchor in (("oracle", oracle), ("fused", score_id)):
            for method in ("alone", "other", "manual_typed"):
                tracemalloc.start()
                try:
                    follow(db, question, anchor, method, view, sequence, messages, manual)
                    mem[f"{name}/{method}"] = tracemalloc.get_traced_memory()[1]
                finally:
                    tracemalloc.stop()
    # The evaluator sees probe targets only after all automatic selections and packs are fixed.
    stock_ids = [m.id for m in stock.evidence]
    out = {
        k: judge(result, stock_ids, probe, indexing, manual) | {"milliseconds": elapsed}
        for k, (result, elapsed) in prepared.items()
    }
    out["Compression"] = judge(
        ([], stock_ids, (stock_ids, stock.characters)), stock_ids, probe, indexing, manual
    )
    return {
        "probe": probe["id"],
        "kind": probe["kind"],
        "status": probe["status"],
        "groups": len(probe["groups"]),
        "anchors": {
            k: anchor_record(*vals, seeds, scores, indexing, probe, manual)
            for k, vals in auto.items()
        },
        "outcomes": out,
        "baseline_ms": base_ms,
        "anchor_ms": anchor_ms,
        "python_bytes": mem,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("fold", choices=("dev", "validation"))
    args = parser.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / f"{args.fold}.json"
    pin = fixed(
        OUT / "protocol.json",
        {
            "inputs": {
                p.name: digest(p)
                for p in (
                    ANNOTATIONS,
                    REUSED,
                    PROBES,
                    I9 / "selection.json",
                    Path("src/llm_memory_lab/minilm.json"),
                    Path(__file__),
                    Path(__file__).with_name("iteration19.py"),
                    Path(__file__).with_name("iteration19_links.py"),
                )
            },
            "budget": BUDGET,
            "scope": "Original Set A histories, reviewed links and new probes",
        },
    )
    if args.fold == "validation":
        require(read(OUT / "dev.json")["protocol"] == pin, "Development protocol differs")
    if path.exists():
        require(read(path)["protocol"] == pin, "Saved fold differs")
        return
    started = perf_counter()
    previous, data, catalogue, _, selection = load_inputs()
    calibration = selection["calibration"]["individual"]
    source_roster = roster(previous, args.fold)
    rows_by_track = defaultdict(dict)
    for item in read(REUSED) + read(ANNOTATIONS):
        if item["fold"] == args.fold:
            key = item["family"], item["variant"]
            require(source_roster[key]["track"] == item["track"], "History outside Set A fold")
            rows_by_track[item["track"]][key] = item
    probes = defaultdict(list)
    for probe in read(PROBES):
        if probe["fold"] == args.fold:
            probes[probe["family"]].append(probe)
    keys = {key[0] for indices in rows_by_track.values() for key in indices}
    require(keys == probes.keys(), "Incomplete probe coverage")
    encoder = BatchEncoder(CachedModelBatches(), capacity=96)
    rows, seen = [], set()
    for track, items in rows_by_track.items():
        for f, v, messages, _, _ in histories(track, set(items), data, catalogue):
            manual = [
                Link(messages[a - 1].id, messages[b - 1].id, kind)
                for a, b, kind, _ in items[f, v]["links"]
            ]
            with open_store(OUT, encoder, len(messages)) as store:
                store.ingest(messages)
                with store.snapshot() as db:
                    for probe in probes[f]:
                        if probe["status"] == "missing":
                            require(
                                all(
                                    probe["absent_term"] not in m.text.casefold() for m in messages
                                ),
                                "Missing-reference probe has a matching source",
                            )
                        question = Message(
                            f"i20-{probe['id']}", "i20-query", "", "user", probe["text"]
                        )
                        report = diagnostic(
                            db, store, question, probe, messages, manual, calibration
                        )
                        rows.append({"family": f, "history_count": len(messages)} | report)
            seen.add(f)
            print(args.fold, f, len(rows), flush=True)
    require(seen == keys and len(rows) == sum(map(len, probes.values())), "Probe replay incomplete")
    write_json(
        path,
        {
            "protocol": pin,
            "rows": rows,
            "peak_working_set_bytes": peak(),
            "elapsed_seconds": perf_counter() - started,
            "timings": {k: quantiles([r[k] for r in rows]) for k in ("baseline_ms", "anchor_ms")},
            "scope": dict(Counter(r["status"] for r in rows)),
        },
        pretty=True,
    )


if __name__ == "__main__":
    main()
