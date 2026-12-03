"""Evaluate anchor ranking on immutable Compression pools from original Set A questions."""

import argparse
import tracemalloc
from collections import Counter, defaultdict
from itertools import groupby
from pathlib import Path
from time import perf_counter, perf_counter_ns

from llm_memory_lab.assembly import available_sources
from llm_memory_lab.external import write_json
from llm_memory_lab.iteration8 import digest, read
from llm_memory_lab.iteration8_checkpoint3 import histories
from llm_memory_lab.iteration8_runner import open_store
from llm_memory_lab.iteration8_thresholds import expand
from llm_memory_lab.iteration9 import fixed, read_control
from llm_memory_lab.iteration9_scoring import PATHS, bucket, original_channels
from llm_memory_lab.iteration10 import I9, load_inputs, require
from llm_memory_lab.iteration10_experiment import peak, roster
from llm_memory_lab.iteration10_experiment_report import quantiles
from llm_memory_lab.iteration11_rules import compression_boundaries, original_admission
from llm_memory_lab.iteration13 import archive, pins

OUT = Path("outputs/iteration21")
NATURAL = OUT / "natural-scope.json"
REVIEW = Path("tests/fixtures/iteration21_annotations.json")
STRICT = Path("outputs/iteration12/no-memory.json")
METHODS = ("fused", "fused_raw_semantic", "fused_raw_bm25", "raw_semantic", "fixed_links")


def top_tier(pool, values):
    measured = [i for i in pool if i in values]
    if not measured:
        return tuple(pool)
    best = max(values[i] for i in measured)
    return tuple(i for i in measured if values[i] == best)


def rank_method(method, seeds, scores, channels, links):
    fused = top_tier(seeds, scores)
    if method == "fused":
        return fused
    if method == "fused_raw_semantic":
        return top_tier(fused, channels["semantic"])
    if method == "fused_raw_bm25":
        return top_tier(fused, channels["bm25"])
    if method == "raw_semantic":
        return top_tier(seeds, channels["semantic"])
    return top_tier(
        fused,
        {
            i: max(channels["semantic"][j] for j in links[i] if j in channels["semantic"])
            for i in fused
            if any(j in channels["semantic"] for j in links[i])
        },
    )


def collision_data(seeds, scores, channels, calibration):
    def signature(i):
        return tuple(
            calibration[path][bucket(path, channels[path][i])] if i in channels[path] else None
            for path in PATHS
        )

    bands = [list(tier) for _, tier in groupby(seeds, scores.__getitem__)]
    tied = [band for band in bands if len(band) > 1]

    def pair_count(n):
        return n * (n - 1) // 2

    signature_pairs = sum(
        pair_count(count) for band in tied for count in Counter(signature(i) for i in band).values()
    )
    pairs = sum(pair_count(len(band)) for band in tied)
    top = bands[0] if bands else []
    core = [channels["semantic"][i] for i in top if i in channels["semantic"]]
    return {
        "top_tied": len(top) > 1,
        "top_size": len(top),
        "any_ties": bool(tied),
        "tied_seeds": sum(map(len, tied)),
        "seeds": len(seeds),
        "exact_fused_tie_pairs": pairs,
        "same_calibrated_vote_pairs": signature_pairs,
        "different_calibrated_vote_pairs": pairs - signature_pairs,
        "top_tie_with_distinct_raw_cosine": len(top) > 1 and len(set(core)) > 1,
        "top_tie_with_distinct_raw_bm25": len(top) > 1
        and len({channels["bm25"][i] for i in top if i in channels["bm25"]}) > 1,
        "top_tie_semantic_only": len(top) > 1
        and all(
            i in channels["semantic"] and i not in channels["bm25"] and i not in channels["anchors"]
            for i in top
        ),
        "top_cosine_span": max(core) - min(core) if core else None,
    }


def best_judged(indices, values):
    return max((values[i] for i in indices if i in values), default=None)


def manual_comparison(manual, seeds, channels, scores, calibration):
    roots = set(manual["anchors"]) | set(manual["direct"])
    distractors = set(manual["separate"]) | set(manual["other"])
    scored_roots = roots & set(seeds)
    scored_distractors = distractors & set(seeds)
    score_rows = {
        str(i): {
            "fused": scores.get(i),
            "raw": {p: channels[p][i] for p in PATHS if i in channels[p]},
            "calibrated": {
                p: calibration[p][bucket(p, channels[p][i])] for p in PATHS if i in channels[p]
            },
            "is_seed": i in seeds,
        }
        for i in roots | distractors
    }

    def compare(a, b, values):
        left, right = best_judged(a, values), best_judged(b, values)
        if left is None or right is None:
            return "unmeasurable"
        return "ahead" if left > right else "behind" if left < right else "tie"

    return {
        "useful_scored": len(roots & scores.keys()),
        "useful_admitted": len(scored_roots),
        "valid_starts_admitted": len(set(manual["anchors"]) & set(seeds)),
        "multiple_useful_admitted": len(scored_roots) > 1,
        "best_useful_vs_distractor": {
            key: compare(scored_roots, scored_distractors, values)
            for key, values in (
                ("fused", scores),
                ("raw_cosine", channels["semantic"]),
                ("raw_bm25", channels["bm25"]),
            )
        },
        "candidate_scores": score_rows,
    }


def judge(tier, links, seen_gold, strict, manual):
    top = set(tier)
    expanded = top | {j for i in top for j in links[i]}
    gold_top = set().union(*(seen_gold[i] for i in top))
    gold_reached = set().union(*(seen_gold[i] for i in expanded))
    out = {
        "top": list(tier),
        "gold_top": sorted(gold_top),
        "gold_reached": sorted(gold_reached),
        "top_gold_sources": sum(bool(seen_gold[i]) for i in top),
        "selected_multiple": len(top) > 1,
        "uncertain_by_rank": len(top) != 1,
        "strict_false_candidates": len(top) if strict else 0,
        "strict_false_activation": bool(strict and top),
    }
    if manual is None:
        return out
    anchors = top & set(manual["anchors"])
    direct = top & set(manual["direct"])
    separate = top & set(manual["separate"])
    wrong = separate | (top & set(manual["other"]))
    unknown = top - anchors - direct - wrong
    out["review"] = {
        "anchors": len(anchors),
        "direct": len(direct),
        "useful": len(anchors | direct),
        "incorrect": len(wrong),
        "separate_experience": len(separate),
        "unjudged": len(unknown),
        "has_useful": bool(anchors or direct),
        "has_direct": bool(direct),
        "multiple_useful": len(anchors | direct) > 1,
        "multiple_anchors": len(anchors) > 1,
        "mixed_or_unjudged": bool(unknown or (wrong and (anchors or direct))),
        "ambiguous_ranked": bool(top) and manual["status"] == "ambiguous",
        "ambiguous_singled_out": len(top) == 1 and manual["status"] == "ambiguous",
        "all_ranked_judged_useful": bool(top) and not unknown and not wrong,
    }
    return out


def profile_method(method, args):
    start = perf_counter_ns()
    top = rank_method(method, *args)
    return top, (perf_counter_ns() - start) / 1e6


def evaluate(track, key, variant, history, previous, protocol, calibration, manual, profile):
    messages, _, labels = history
    _, trace = read_control(track, key, variant, protocol["prior_criteria"])
    channels = original_channels(trace)
    scores, admitted = original_admission(channels, calibration)
    seeds = admitted[: compression_boundaries(channels, scores, admitted)["compression"]]
    inventory = previous["preparing"]["compress"]
    require(len(seeds) == inventory["seeds"], "Compression seed count differs")
    with open_store(OUT, None, len(messages)) as store:
        store.ingest(messages)
        with store.snapshot() as db:
            bundles, _ = expand(db, seeds, True, {})
    pool = available_sources(bundles)
    links = {
        bundle.seed.sequence: {edge.source.sequence for edge in bundle.expansions}
        for bundle in bundles
    }
    require(len(pool) == inventory["pre"]["sources"], "Compression expansion size differs")
    require(list(links) == seeds, "Compression seed identity or order changed")
    args = seeds, scores, channels, links
    ranked = {m: profile_method(m, args) for m in METHODS}
    memory = {}
    if profile:
        for name in METHODS:
            tracemalloc.start()
            try:
                rank_method(name, *args)
                memory[name] = tracemalloc.get_traced_memory()[1]
            finally:
                tracemalloc.stop()
    seen_gold = {s.sequence: labels.hits(labels.support([s.message])) for s in pool.values()}
    all_hits = set().union(*seen_gold.values())
    require(sorted(all_hits) == inventory["pre"]["hits"], "Expanded evidence parity differs")
    if manual is not None:
        annotated = {n for name in ("anchors", "direct", "separate", "other") for n in manual[name]}
        require(all(1 <= n <= len(messages) for n in annotated), "Reviewed turn outside history")
        require(
            all(messages[int(n) - 1].id == mid for n, mid in manual["identity"].items()),
            "Reviewed source identity differs",
        )
    assessed = {
        name: judge(top, links, seen_gold, previous["strict"], manual) | {"milliseconds": elapsed}
        for name, (top, elapsed) in ranked.items()
    }
    fused = assessed["fused"]
    for result in assessed.values():
        for k in ("gold_top", "gold_reached"):
            base, recorded = set(fused[k]), set(result[k])
            result[f"{k}_gained"] = sorted(recorded - base)
            result[f"{k}_lost"] = sorted(base - recorded)
    return {
        "family": key,
        "variant": variant,
        "corpus": previous["corpus"],
        "strict": previous["strict"],
        "history": len(messages),
        "evidence_unit": "sessions" if labels.sessions is not None else "turns",
        "available_groups": sorted(all_hits),
        "groups": len(labels.groups),
        "methods": assessed,
        "collisions": collision_data(seeds, scores, channels, calibration),
        "review": manual_comparison(manual, seeds, channels, scores, calibration)
        if manual
        else None,
        "review_status": manual["status"] if manual else None,
        "profile_bytes": memory,
    }


def run(fold, signature, frozen):
    started = perf_counter()
    previous, data, catalogue, protocol, selection = load_inputs()
    calibration = selection["calibration"]["individual"]
    planned = roster(previous, fold)
    natural = {(f, v): (t, c) for f, v, split, c, t in read(NATURAL) if split == fold}
    require(
        natural.keys() == {key for key, unit in planned.items() if unit["track"] != "synthetic"},
        "Natural population scope differs",
    )
    scope = natural | {
        (r["family"], r["variant"]): ("synthetic", "synthetic")
        for r in read(STRICT)["cases"]
        if r["fold"] == fold and r["strict"]
    }
    manual = {(r["family"], r["variant"]): r for r in read(REVIEW) if r["fold"] == fold}
    require(len(manual) >= 12 and manual.keys() <= natural.keys(), "Review roster differs")
    tracks = defaultdict(set)
    for key, (track, _) in scope.items():
        require(planned[key]["track"] == track, "Incorrect track")
        tracks[track].add(key)
    cases = []
    for track, keys in tracks.items():
        seen = set()
        for f, v, *history in histories(track, keys, data, catalogue):
            key = f, v
            ref = archive(track, f, v, frozen)
            require(ref["fold"] == fold and ref["corpus"] == scope[key][1], "Case scope differs")
            row = evaluate(
                track, f, v, history, ref, protocol, calibration, manual.get(key), key in manual
            )
            cases.append(row)
            seen.add(key)
        require(seen == keys, "Incomplete history retrieval")
        print(fold, track, len(seen), flush=True)
    write_json(
        OUT / f"{fold}.json",
        {
            "protocol": signature,
            "rows": cases,
            "count": len(cases),
            "peak_working_set_bytes": peak(),
            "elapsed_seconds": perf_counter() - started,
            "timing_median_p95_max": {
                name: quantiles([r["methods"][name]["milliseconds"] for r in cases])
                for name in METHODS
            },
        },
        pretty=True,
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("fold", choices=("dev", "validation"))
    args = parser.parse_args()
    frozen, ancestry = pins()
    signature = fixed(
        OUT / "protocol.json",
        {
            "inputs": {
                path.name: digest(path)
                for path in (NATURAL, REVIEW, STRICT, Path(__file__), I9 / "selection.json")
            },
            "archive": ancestry,
            "methods": METHODS,
            "scope": "All original natural Set A cases; registered strict no-memory controls",
            "retrieval": "Fixed Compression seeds and their original fixed one-step expansion",
        },
    )
    path = OUT / f"{args.fold}.json"
    if args.fold == "validation":
        require(read(OUT / "dev.json")["protocol"] == signature, "Development protocol changed")
    if path.exists():
        require(read(path)["protocol"] == signature, "Fold protocol changed")
        return
    run(args.fold, signature, frozen)


if __name__ == "__main__":
    main()
