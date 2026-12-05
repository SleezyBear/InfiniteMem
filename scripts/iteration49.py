"""Resumable Set A experiment for graph traversal and ColBERT selection."""

import argparse
import msvcrt
from collections import defaultdict, deque
from contextlib import contextmanager
from dataclasses import asdict
from importlib.metadata import version
from pathlib import Path
from time import perf_counter

from iteration22_perf import check_ram, compression, parity, peak, timed
from iteration29_run import save, sha
from iteration46_run import Review, delivery, fallback_order
from iteration47 import CAP, read_exact
from iteration47 import freeze as previous_freeze
from iteration47_selection import reply_units
from iteration48_select import pack
from iteration49_graph import (
    METRICS,
    adjacency_control,
    classifiers,
    contexts,
    distances,
    graph_index,
    traverse,
)
from iteration49_vectors import ColBERT, VectorCache, continuity, qualify_colbert, verify_colbert

from llm_memory_lab.assembly import assemble_provenance
from llm_memory_lab.iteration8 import digest, read
from llm_memory_lab.iteration8_checkpoint3 import histories
from llm_memory_lab.iteration8_runner import open_store
from llm_memory_lab.iteration9 import read_control
from llm_memory_lab.iteration9_scoring import original_channels
from llm_memory_lab.iteration10 import load_inputs, require
from llm_memory_lab.iteration10_admission import CUTOFF
from llm_memory_lab.iteration12 import char_measure
from llm_memory_lab.iteration13 import archive, pins
from llm_memory_lab.memory import assemble
from llm_memory_lab.semantic import MiniLM

OUT = Path("outputs/iteration49")
P47 = OUT.parent / "iteration47"
P48 = OUT.parent / "iteration48"
GRID = (1, 2, 3, 4)
PINS = (
    "scripts/iteration49.py",
    "scripts/iteration49_vectors.py",
    "scripts/iteration49_graph.py",
    "outputs/iteration47/protocol.json",
    "outputs/iteration47/summary.json",
    "outputs/iteration48/protocol.json",
    "outputs/iteration48/pilot-complete.json",
    "outputs/iteration32/replay.json",
    "src/llm_memory_lab/minilm.json",
    "src/llm_memory_lab/derived.py",
    "src/llm_memory_lab/memory.py",
    "requirements.lock",
    "requirements-semantic.lock",
)


@contextmanager
def lock():
    with (OUT / "runner.lock").open("a+b") as stream:
        stream.seek(0)
        try:
            msvcrt.locking(stream.fileno(), msvcrt.LK_NBLCK, 1)
        except OSError as error:
            raise ValueError("An Iteration 49 worker already has the runner lock") from error
        try:
            yield
        finally:
            stream.seek(0)
            msvcrt.locking(stream.fileno(), msvcrt.LK_UNLCK, 1)


def freeze(cases):
    prior = read(P48 / "protocol.json")
    completed = read(P48 / "pilot-complete.json")
    require(
        completed["protocol"] == digest(P48 / "protocol.json")
        and completed["case_receipts"].keys() == set(prior["pilot"]),
        "Iteration 48 panel did not close",
    )
    panel = [read_exact(P48 / "cases", key, completed["case_receipts"]) for key in prior["pilot"]]
    strata = {r["id"]: r["stratum"] for r in panel}
    require(strata.keys() <= {r["id"] for r in cases}, "Pilot includes out-of-scope cases")
    plan = {
        "inputs": {p: digest(Path(p)) for p in PINS},
        "model": verify_colbert(),
        "environment": {
            pkg: version(pkg) for pkg in ("onnxruntime", "numpy", "tokenizers", "psutil")
        },
        "panel": strata,
        "permitted": len(cases),
        "cap": CAP,
        "limits": list(GRID),
        "development_choice": "Fewest group/direct/support losses, then most group gains, "
        "then fewer visited nodes. Validation only after the development winner is frozen.",
        "expansion_gate": "At least two message-level required recoveries across two "
        "family-separated validation components, zero group/direct/support losses or added "
        "dependency breaks across the pilot, and ceiling compliance.",
    }
    path = OUT / "protocol.json"
    if path.exists():
        require(read(path) == plan, "Iteration 49 protocol differs")
    else:
        save(path, plan)
    return [r | {"stratum": strata[r["id"]]} for r in cases if r["id"] in strata], digest(path)


def ranked(fused):
    return lambda seq: (-fused.get(seq, 0.0), seq)


def scored_originals(labels, sources, ids):
    return sorted(labels.hits(labels.support(sources[seq].message for seq in ids)))


def witnesses(edges, roots, fused):
    distances_ = dict.fromkeys(roots, (0, 0, 0, 0))
    queue = deque(roots)
    while queue:
        parent = queue.popleft()
        depth, longest, running, missing = distances_[parent]
        for node in edges.get(parent, ()):
            if node in distances_:
                continue
            score = fused.get(node)
            count = running if score is None else running + 1 if score < CUTOFF else 0
            distances_[node] = (depth + 1, max(longest, count), count, missing + (score is None))
            queue.append(node)
    return distances_


def show_changes(reference, selected, labels, sources):
    ids = set(selected["original_ids"]) - set(reference["original_ids"])
    new_hits = set(selected["groups"]) - set(reference["groups"])
    return [
        {"seq": seq, "original": asdict(source.message)}
        for seq, source in sources.items()
        if source.message.id in ids and labels.hits(labels.support([source.message])) & new_hits
    ][:3]


def potential(case, labels, sources, pool, baseline, edges, roots, leading, fused):
    routes = witnesses(edges, roots, fused)
    groups = set(scored_originals(labels, sources, routes))
    missed = groups - set(baseline["groups"])
    pool_groups = set(labels.hits(labels.support(s.message for s in pool.values())))
    evidence_paths = defaultdict(list)
    for seq, steps in routes.items():
        if not missed:
            break
        hits = set(scored_originals(labels, sources, (seq,))) & missed
        for key in hits:
            evidence_paths[key].append((steps[0], steps[1], steps[3], seq))
    return {
        "edges": sum(map(len, edges.values())) // 2,
        "explicit_edges": sum(
            kind == "explicit_reply" for row in edges.values() for kind, _ in row.values()
        )
        // 2,
        "roots": len(roots),
        "leading_roots": len(leading),
        "full_nodes": len(routes),
        "leading_nodes": len(distances(edges, leading)),
        "adjacency_nodes": len(adj := distances(adjacency_control(edges, sources), roots)),
        "full_hits": sorted(groups),
        "full_omitted": sorted(missed),
        "newly_reachable": sorted(groups - pool_groups),
        "leading_hits": scored_originals(labels, sources, distances(edges, leading)),
        "adjacency_hits": scored_originals(labels, sources, adj),
        "shortest_witness": {key: min(options) for key, options in evidence_paths.items()},
        "pool_hits": sorted(pool_groups),
        "annotation_unit": ("session" if labels.sessions is not None else "message"),
    }, set(routes)


def graph_arms(
    question,
    bundles,
    sources,
    pool,
    baseline,
    annotation,
    labels,
    edges,
    roots,
    leading,
    fused,
    channels,
    semantic,
):
    order = ranked(fused)
    rules, thresholds = classifiers(edges, roots, fused, channels, semantic)
    names = [("all-unlimited", roots, "fused", None), ("leading-unlimited", leading, "fused", None)]
    names.extend(
        (f"{metric}/{limit}", roots, metric, limit) for metric in METRICS for limit in GRID
    )
    names.extend((f"leading-fused/{limit}", leading, "fused", limit) for limit in GRID)

    def keep(key):
        return fused.get(key, 0.0) >= CUTOFF or key in channels["anchors"]

    outcomes = {}
    packs = {}
    id_seq = {source.message.id: seq for seq, source in sources.items()}
    reviewed_bad = {
        id_seq[key] for key in annotation["irrelevant"] | annotation["separate"] if key in id_seq
    }
    for name, start, metric, limit in names:

        def run():
            return traverse(edges, start, rules[metric], limit, keep, origin="seed" in metric)

        (visited, chosen, work, seen), measurement = timed(run)
        key = frozenset(chosen)
        if key not in packs:
            gathered, costs = timed(
                lambda: contexts(question, bundles, sources, pool, baseline, chosen, order, CAP)
            )
            packs[key] = ([delivery(x, labels, annotation) for x in gathered], costs)
        (independent, combined), costs = packs[key]
        work.update(
            {
                "visited": len(visited),
                "selected": len(chosen),
                "skipped": len(visited - chosen),
                "reviewed_wrong_nodes": len(visited & reviewed_bad),
                "reachable_hits": scored_originals(labels, sources, visited),
                "selected_hits": scored_originals(labels, sources, chosen),
                "observed_low_arcs": sum(s is False for s in seen.values()),
                "observed_missing_arcs": sum(s is None for s in seen.values()),
            }
        )
        outcomes[name] = {
            "work": work,
            "traversal": measurement,
            "packing": costs,
            "graph_only": independent,
            "alongside": combined,
        }
    pairs = [(a, b) for a, row in edges.items() for b in row if a < b]
    relationship = {"measured_edges": 0, "low_fused_source_high_continuity": 0}
    for a, b in pairs:
        similarity = semantic.score(a, b)
        if similarity is None:
            continue
        relationship["measured_edges"] += 1
        if (
            thresholds["continuity"] is not None
            and similarity >= thresholds["continuity"]
            and any(fused.get(key) is not None and fused[key] < CUTOFF for key in (a, b))
        ):
            relationship["low_fused_source_high_continuity"] += 1
    return outcomes, thresholds, relationship


def colbert_arms(
    question,
    bundles,
    sources,
    pool,
    baseline,
    annotation,
    labels,
    edges,
    roots,
    fused,
    channels,
    cache,
    setting,
):
    keys, update = cache.prepare(sources)
    pool_seq = {s.sequence for s in pool.values()}
    candidate_set = pool_seq | distances(edges, roots).keys()
    scores, query_ms, scoring_ms = cache.score(question.text, keys, candidate_set)

    def order(key):
        return -scores[key], key

    by_id = {key: s.sequence for key, s in pool.items()}
    measure = char_measure(question, pool)
    first = assemble(question, bundles, CAP, measure=measure)

    def stock_with_ties():
        priority = fallback_order(bundles, by_id, fused, scores, "ties")
        return assemble_provenance(
            question,
            bundles,
            CAP,
            baseline=first,
            measure=measure,
            fallback_priority=priority,
        )

    options = [(sources[key].message.id,) for key in sorted(pool_seq, key=order)]
    independent, ind_time = timed(
        lambda: pack(question, bundles, pool, reply_units(pool), options, CAP)
    )
    complementary, com_time = timed(stock_with_ties)
    results = {
        "colbert-independent": delivery(independent, labels, annotation),
        "colbert-complementary": delivery(complementary, labels, annotation),
    }
    times = {"independent": ind_time, "complementary": com_time}
    token_threshold = sorted(scores[seq] for seq in roots)[(len(roots) - 1) // 2] if roots else None

    def strong(node):
        return scores[node] >= token_threshold if token_threshold is not None else None

    def mixed(_, node):
        return True if fused.get(node, 0) >= CUTOFF else strong(node)

    for name, metric, keep in (
        (
            "colbert-graph-selection",
            lambda _, n: fused[n] >= CUTOFF if n in fused else None,
            strong,
        ),
        ("colbert-graph-termination", mixed, lambda n: fused.get(n, 0) >= CUTOFF),
        ("colbert-graph-both", mixed, strong),
    ):

        def graph_call():
            visit, chosen, counters, _ = traverse(edges, roots, metric, setting, keep)
            _, gathered = contexts(
                question,
                bundles,
                sources,
                pool,
                baseline,
                chosen,
                order,
                CAP,
            )
            return gathered, counters | {
                "visited": len(visit),
                "selected": len(chosen),
                "skipped": len(visit - chosen),
                "reachable_hits": scored_originals(labels, sources, visit),
            }

        (packed, work), elapsed = timed(graph_call)
        results[name] = delivery(packed, labels, annotation)
        times[name] = elapsed | {"work": work}
    return {
        "update": update,
        "query_ms": query_ms,
        "score_ms": scoring_ms,
        "scored_nodes": len(candidate_set),
        "pool_nodes": len(pool_seq),
        "results": results,
        "timings": times,
        "peak_bytes": peak(),
    }


def measure(case, history, question, labels, prior, review, inputs, model, stage, setting=None):
    earlier, cal, ancestry = inputs
    track, family, variant = (case[k] for k in ("track", "family", "variant"))
    _, trace = read_control(track, family, variant, earlier["prior_criteria"])
    channels = original_channels(trace)
    reference = archive(track, family, variant, ancestry)
    start = perf_counter()
    with open_store(OUT, None, len(history)) as store:
        store.ingest(history)
        index_ms = (perf_counter() - start) * 1000
        with store.snapshot() as db:
            (bundles, pool, fused), compression_time = timed(
                lambda: compression(db, question, channels, cal)
            )
            (sources, edges), graph_time = timed(lambda: graph_index(db, history))
    baseline, baseline_time = timed(lambda: parity(bundles, pool, reference, question, labels))
    annotation = review.get(case, history, labels)
    base = delivery(baseline, labels, annotation)
    require(
        base == prior["outcomes"]["compression"] and len(pool) == prior["pool_count"],
        f"Compression parity differs: {case['id']}",
    )
    roots = [b.seed.sequence for b in bundles]
    leading = [x for x in roots if fused[x] == fused[roots[0]]] if roots else []
    audit, reachable = potential(case, labels, sources, pool, base, edges, roots, leading, fused)
    outcome = case | {
        "question": question.text,
        "groups": len(labels.groups),
        "compression": base,
        "base_ms": compression_time["ms"] + baseline_time["ms"],
        "index_ms": index_ms,
        "graph_ms": graph_time["ms"],
        "potential": audit,
        "pool_count": len(pool),
    }
    if stage == "graph":
        sim, update = continuity(OUT / "continuity.sqlite3", model, sources, edges, reachable)
        variants, thresholds, signals = graph_arms(
            question,
            bundles,
            sources,
            pool,
            baseline,
            annotation,
            labels,
            edges,
            roots,
            leading,
            fused,
            channels,
            sim,
        )
        check_ram()
        return outcome | {
            "variants": variants,
            "thresholds": thresholds,
            "signals": signals,
            "continuity_update": update,
            "peak_bytes": peak(),
            "examples": {
                name: show_changes(base, row["alongside"], labels, sources)
                for name, row in variants.items()
                if set(row["alongside"]["groups"]) - set(base["groups"])
            },
        }
    cache = VectorCache(OUT / "colbert.sqlite3", model, unit=ColBERT.batch)
    results = colbert_arms(
        question,
        bundles,
        sources,
        pool,
        baseline,
        annotation,
        labels,
        edges,
        roots,
        fused,
        channels,
        cache,
        setting,
    )
    check_ram()
    return (
        outcome
        | results
        | {
            "examples": {
                name: show_changes(base, value, labels, sources)
                for name, value in results["results"].items()
                if set(value["groups"]) - set(base["groups"])
            },
        }
    )


def run(stage, cases, data, catalogue, inputs, previous, model, pin, setting=None):
    directory = OUT / stage
    directory.mkdir(exist_ok=True)
    missing = {}
    for case in cases:
        path = directory / f"{case['id']}.json"
        if path.exists():
            require(read(path)["protocol"] == pin, f"Invalid resume receipt {path}")
        else:
            missing[case["track"], case["family"], case["variant"]] = case
    finished = len(cases) - len(missing)
    review = Review()
    for track in ("convomem", "conversational", "synthetic"):
        pending = {(family, variant) for t, family, variant in missing if t == track}
        if not pending:
            continue
        for family, variant, past, query, labels in histories(track, pending, data, catalogue):
            case = missing.pop((track, family, variant))
            key = case["id"]
            prior = read_exact(P47 / "cases", key, previous["case_receipts"])
            row = measure(case, past, query, labels, prior, review, inputs, model, stage, setting)
            save(directory / f"{key}.json", row | {"protocol": pin})
            finished += 1
            if finished % 5 == 0 or finished == len(cases):
                print(f"Iteration 49 {stage} {finished}/{len(cases)}", flush=True)
    require(not missing and finished == len(cases), "Some Iteration 49 cases were not evaluated")
    payload = {
        "protocol": pin,
        "counts": finished,
        "receipts": {r["id"]: sha((directory / f"{r['id']}.json").read_bytes()) for r in cases},
    }
    marker = OUT / f"{stage}-complete.json"
    if marker.exists():
        require(read(marker) == payload, "Completed stage bytes changed")
    else:
        save(marker, payload)


def graph_choice(plan):
    marker = read(OUT / "graph-complete.json")
    rows = [
        read_exact(OUT / "graph", case, marker["receipts"])
        for case in plan
        if plan[case] == "family_separated_dev"
    ]
    names = next(iter(rows))["variants"]
    score = {}
    for name in names:
        losses = gains = visited = 0
        for row in rows:
            old, new = row["compression"], row["variants"][name]["alongside"]
            losses += sum(len(set(old[k]) - set(new[k])) for k in ("groups", "direct", "support"))
            gains += len(set(new["groups"]) - set(old["groups"]))
            visited += row["variants"][name]["work"]["visited"]
        score[name] = (losses, -gains, visited)
    winner = min(score, key=lambda key: (*score[key], key))
    # ColBERT cases use a consecutive-loss comparison. Use the best tested finite rule.
    finite = min((name for name in score if "/" in name), key=lambda key: (*score[key], key))
    return {
        "development_winner": winner,
        "colbert_comparison": finite,
        "scores": score,
        "streak": int(finite.split("/")[1]),
        "development_cases": len(rows),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=("graph", "colbert"))
    args = parser.parse_args()
    OUT.mkdir(exist_ok=True)
    with lock():
        registry, data, catalogue, earlier, setup = load_inputs()
        cases, *_ = previous_freeze(registry)
        panel, pin = freeze(cases)
        inputs = earlier, setup["calibration"]["individual"], pins()[0]
        previous = read(P47 / "summary.json")
        print(f"Iteration 49 {args.stage} on frozen {len(panel)}-case panel.", flush=True)
        if args.stage == "graph":
            run("graph", panel, data, catalogue, inputs, previous, MiniLM(), pin)
            choice = graph_choice(read(OUT / "protocol.json")["panel"])
            save(OUT / "graph-development-choice.json", choice)
        else:
            require((OUT / "graph-complete.json").exists(), "Run the graph-only phase first")
            choice = read(OUT / "graph-development-choice.json")
            model = ColBERT()
            qual = qualify_colbert(model)
            if not (OUT / "colbert-qualification.json").exists():
                save(OUT / "colbert-qualification.json", qual | {"manifest": model.manifest})
            run("colbert", panel, data, catalogue, inputs, previous, model, pin, choice["streak"])


if __name__ == "__main__":
    main()
