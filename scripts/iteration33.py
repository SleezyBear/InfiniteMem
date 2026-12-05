"""Run one frozen offline search-and-corroboration comparison on Set A."""

import argparse
from collections import defaultdict
from hashlib import sha256
from pathlib import Path
from time import perf_counter

import psutil
from iteration22_perf import compression, parity
from iteration31_links import CAP, enhanced
from iteration33_links import ConnectionReplay

from llm_memory_lab.assembly import assemble_provenance, available_sources
from llm_memory_lab.external import write_json
from llm_memory_lab.iteration8 import digest, read
from llm_memory_lab.iteration8_checkpoint3 import histories
from llm_memory_lab.iteration8_runner import BatchEncoder, CachedModelBatches, open_store
from llm_memory_lab.iteration8_thresholds import enumerate_candidates
from llm_memory_lab.iteration9 import fixed, read_control
from llm_memory_lab.iteration9_scoring import original_channels
from llm_memory_lab.iteration10 import load_inputs, require
from llm_memory_lab.iteration10_experiment import peak
from llm_memory_lab.iteration12 import char_measure, judge_pack, paired
from llm_memory_lab.iteration13 import archive, pins
from llm_memory_lab.store import Message

OUT = Path("outputs/iteration33")
PRIOR_PANEL = Path("outputs/iteration31/links-protocol.json")
VERIFIED = Path("outputs/iteration32/replay.json")
MODEL = Path("src/llm_memory_lab/minilm.json")
REVIEWS = (
    Path("tests/fixtures/iteration19_set_a_links.json"),
    Path("tests/fixtures/iteration20_links.json"),
)
FOLDS = ("dev", "validation")
GROWTH = ("growth-250", "growth-2500", "growth-25000")
PROCESS = psutil.Process()


def h(*parts):
    return sha256("/".join(("iteration33", *parts)).encode()).hexdigest()


def cases(previous):
    reused = read(PRIOR_PANEL)["roster"]
    cases = {fold: {"reused": defaultdict(list), "fresh": defaultdict(list)} for fold in FOLDS}
    units = previous["units"]
    clusters = {units[key]["cluster"] for group in reused.values() for key, _ in group}
    for track, group in reused.items():
        for key, variant in group:
            cases[units[key]["fold"]]["reused"][track].append((key, variant))
    for fold, quotas in (("dev", (4, 4)), ("validation", (3, 2))):
        for corpus, quota in zip(("rumba", "lufy"), quotas, strict=True):
            candidates = sorted(
                (
                    key
                    for key, row in units.items()
                    if row["stratum"] == corpus
                    and row["fold"] == fold
                    and row["cases"]
                    and row["cluster"] not in clusters
                ),
                key=h,
            )
            dest = cases[fold]["fresh"]["conversational"]
            stop = len(dest) + quota
            for key in candidates:
                cluster = units[key]["cluster"]
                if cluster in clusters:
                    continue
                variant = min(units[key]["cases"], key=lambda v: h(key, v))
                dest.append((key, variant))
                clusters.add(cluster)
                if len(dest) == stop:
                    break
            require(len(dest) == stop, f"Incomplete fresh {corpus} {fold} cohort")
    return cases


def protocol(previous):
    refs = (
        Path(__file__),
        Path(__file__).with_name("iteration33_links.py"),
        Path(__file__).with_name("iteration31_links.py"),
        PRIOR_PANEL,
        VERIFIED,
        MODEL,
        *REVIEWS,
    )
    plan = {
        "pins": {p.as_posix(): digest(p) for p in refs},
        "budget": CAP,
        "cases": cases(previous),
        "growth": {"pump-calibration": GROWTH},
        "success": [
            "At least one paired group gain in internal validation or fresh independent families.",
            "Zero paired group losses or newly broken evaluated dependencies.",
            "Independently reviewed confirmed links must include genuine same-experience links "
            "and no confirmed links known to cross unrelated experiences.",
            "Report observed update cost and whether it respects the existing RAM limits. "
            "The project does not specify an update-latency number.",
        ],
    }
    return plan, fixed(OUT / "protocol.json", plan)


def write_case(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    fixed(path, data)


def apply_links(question, bundles, pool, baseline, messages, edges):
    eligible = [
        edge
        for edge in edges
        if all(messages[edge[key] - 1].id in pool for key in ("older", "newer"))
    ]
    if not eligible:
        return baseline, []
    modified, order, applied = enhanced(
        bundles,
        pool,
        messages,
        [(x["older"], x["newer"], "cross_conversation", x["literals"]) for x in eligible],
    )
    require(available_sources(modified) == pool, "Eligible links may not alter the source pool")
    result = assemble_provenance(
        question,
        modified,
        CAP,
        measure=char_measure(question, pool),
        fallback_priority=order,
    )
    return result, [(a, b) for a, b, *_ in applied]


def replay_updates(store, messages, encoder):
    runner = ConnectionReplay(encoder)
    edges = []
    ticks = []
    for number, message in enumerate(messages, 1):
        start = perf_counter()
        with store._write() as db:
            store._append(db, message)
            edge, status, work, link_ms = runner.update(db, number, message)
        update_ms = (perf_counter() - start) * 1000
        if edge:
            edges.append(edge)
        ticks.append(
            {
                "seq": number,
                "status": status,
                "work": dict(work),
                "link_ms": link_ms,
                "update_ms": update_ms,
            }
        )
    return edges, ticks


def review_pairs(messages, supplied, reviewed):
    expected = {(a, b): kind for a, b, kind, _ in (supplied or {}).get("proposed", [])}
    known_distinct = {tuple(sorted((a, b))) for a, b, kind, _ in reviewed if kind == "distinct"}
    exact_right = expected.keys() - known_distinct
    episode_pairs = {
        (messages[a - 1].conversation_id, messages[b - 1].conversation_id) for a, b in exact_right
    }
    return exact_right, episode_pairs, known_distinct


def evaluate(
    messages, question, labels, supplied, reviewed, baseline_record, channels, calibration, encoder
):
    with open_store(OUT, encoder, len(messages)) as store:
        edges, ticks = replay_updates(store, messages, encoder)
        with store.snapshot() as db:
            store.derived.verify(db)
            start = perf_counter()
            bundles, pool, _ = compression(db, question, channels, calibration)
            baseline = parity(bundles, pool, baseline_record, question, labels)
            baseline_ms = (perf_counter() - start) * 1000
    start = perf_counter()
    actual, applied = apply_links(question, bundles, pool, baseline, messages, edges)
    link_retrieval_ms = (perf_counter() - start) * 1000
    before, after = [judge_pack(item, labels) for item in (baseline, actual)]
    if supplied:
        require(before == supplied["before"], "Iteration 32 reference changed")
    old_ids, new_ids = [{m.id for m in item.evidence} for item in (baseline, actual)]
    expected, episode_pairs, negatives = review_pairs(messages, supplied, reviewed)
    final_sequences = {m.id: i for i, m in enumerate(messages, 1)}
    supporting = {
        messages[b - 1].id
        for a, b, kind, _ in reviewed
        if kind in {"explains", "antecedent", "reason", "support"}
        and (
            messages[a - 1].id in old_ids | new_ids
            and labels.sessions is None
            and labels.hits({messages[a - 1].id})
        )
    }
    supporting |= {
        messages[seq - 1].id for _, seq, _ in (supplied or {}).get("source_support_review", [])
    }
    supporting.update(parent for child, parent in labels.dependencies if child in old_ids | new_ids)
    states = set((supplied or {}).get("states", []))
    for edge in edges:
        a, b = edge["older"], edge["newer"]
        if (a, b) in negatives:
            edge["registered_assessment"] = "distinct"
        elif (a, b) in expected:
            edge["registered_assessment"] = "exact"
        elif (messages[a - 1].conversation_id, messages[b - 1].conversation_id) in episode_pairs:
            edge["registered_assessment"] = "same_episodes_only"
        else:
            edge["registered_assessment"] = "unjudged"
    predicted = {(edge["older"], edge["newer"]) for edge in edges}
    reached = {
        (messages[a - 1].conversation_id, messages[b - 1].conversation_id) for a, b in predicted
    }
    return {
        "history": len(messages),
        "edges": edges,
        "applied": applied,
        "updates": ticks,
        "baseline": before,
        "automatic": after,
        "delta": paired(before, after),
        "verified": (supplied or {}).get("after"),
        "verified_delta": (supplied or {}).get("delta"),
        "registered_pairs_missed": sorted(expected - predicted),
        "registered_episode_pairs_found": len(episode_pairs & reached),
        "registered_episode_pairs_total": len(episode_pairs),
        "states": len(states),
        "states_before": len(states & old_ids),
        "states_automatic": len(states & new_ids),
        "states_verified": len((supplied or {}).get("states_after", [])),
        "support_tracked": len(supporting),
        "support_gained": sorted(supporting & (new_ids - old_ids)),
        "support_lost": sorted(supporting & (old_ids - new_ids)),
        "irrelevant_introduced": sorted(labels.irrelevant & (new_ids - old_ids)),
        "added": sorted(final_sequences[key] for key in new_ids - old_ids),
        "removed": sorted(final_sequences[key] for key in old_ids - new_ids),
        "archived_retrieval_ms": baseline_ms,
        "link_retrieval_ms": link_retrieval_ms,
        "process_rss_bytes": PROCESS.memory_info().rss,
        "process_peak_bytes": peak(),
    }


def run_fold(fold, plan, signature, data, catalogue, prior, selection, encoder):
    frozen, _ = pins()
    supplied = {(row["family"], row["variant"]): row for row in read(VERIFIED)["rows"]}
    reviewed = defaultdict(list)
    for path in REVIEWS:
        for row in read(path):
            reviewed[row["family"], row["variant"]].extend(row["links"])
    seed = selection["calibration"]["individual"]
    for scope, tracks in plan["cases"][fold].items():
        for track, pairs in tracks.items():
            pending = set()
            for key, variant in pairs:
                path = OUT / fold / scope / f"{key}.{variant}.json"
                if not path.exists():
                    pending.add((key, variant))
                else:
                    require(read(path)["protocol"] == signature, "Nonmatching resume receipt")
            completed = set()
            for key, variant, messages, question, labels in histories(
                track, pending, data, catalogue
            ):
                _, trace = read_control(track, key, variant, prior["prior_criteria"])
                case = evaluate(
                    messages,
                    question,
                    labels,
                    supplied.get((key, variant)),
                    reviewed[key, variant],
                    archive(track, key, variant, frozen),
                    original_channels(trace),
                    seed,
                    encoder,
                )
                case |= {
                    "family": key,
                    "variant": variant,
                    "protocol": signature,
                    "fold": fold,
                    "corpus": archive(track, key, variant, frozen)["corpus"],
                    "scope": scope,
                }
                write_case(OUT / fold / scope / f"{key}.{variant}.json", case)
                completed.add((key, variant))
                if len(completed) % 10 == 0:
                    print(f"{fold}/{scope}/{track}: {len(completed)}/{len(pending)}", flush=True)
                require(peak() <= 500_000_000, "Observed process peak exceeded the RAM ceiling")
            require(completed == pending, "Incomplete Set A coverage")
    write_case(
        OUT / f"{fold}.json",
        {
            "protocol": signature,
            "cache_hits": encoder.hits,
            "cache_misses": encoder.misses,
            "run_peak_bytes": peak(),
        },
    )
    print(f"{fold} complete", flush=True)


def growth_case(messages, question, labels, calibration, encoder):
    """Stress one warmed update at each size without replaying irrelevant setup updates."""
    earlier = (
        Message(
            "i33-old-1",
            "i33-old",
            "",
            "user",
            "The committee picked the Northgate Robotics Expo for our display.",
        ),
        Message(
            "i33-old-2",
            "i33-old",
            "",
            "user",
            "The display opens at 11:30 am. I will be there to operate it.",
        ),
    )
    updates = (
        Message(
            "i33-new-1",
            "i33-new",
            "",
            "user",
            "We're preparing our display for the Northgate Robotics Expo.",
        ),
        Message(
            "i33-new-2",
            "i33-new",
            "",
            "user",
            "The display still opens at 11:30 am. I'll demonstrate the equipment.",
        ),
    )
    with open_store(OUT, encoder, len(messages) + len(earlier) + len(updates)) as store:
        start = perf_counter()
        store.ingest([*earlier, *messages])
        initial_ms = (perf_counter() - start) * 1000
        runner = ConnectionReplay(encoder)
        for i, source in enumerate((*earlier, *messages), 1):
            runner.register(i, source)
        retrieval_ms = []
        with store.snapshot() as db:
            for _ in range(3):
                start = perf_counter()
                channels = enumerate_candidates(store, db, question)
                bundles, pool, _ = compression(
                    db,
                    question,
                    original_channels(
                        {name: getattr(channels, name) for name in ("bm25", "anchors", "semantic")}
                    ),
                    calibration,
                )
                result = assemble_provenance(
                    question, bundles, CAP, measure=char_measure(question, pool)
                )
                retrieval_ms.append((perf_counter() - start) * 1000)
        ticks = []
        for i, message in enumerate(updates, len(messages) + len(earlier) + 1):
            start = perf_counter()
            with store._write() as db:
                store._append(db, message)
                edge, status, work, link_ms = runner.update(db, i, message)
            ticks.append(
                {
                    "update_ms": (perf_counter() - start) * 1000,
                    "status": status,
                    "link_ms": link_ms,
                    "work": dict(work),
                    "edge": edge,
                }
            )
    return {
        "history": len(messages),
        "setup_ms": initial_ms,
        "ticks": ticks,
        "warm_retrieval_ms": retrieval_ms,
        "packing": judge_pack(result, labels),
        "process_peak_bytes": peak(),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=(*FOLDS, "growth", "prepare"))
    args = parser.parse_args()
    OUT.mkdir(exist_ok=True)
    previous, data, catalogue, prior, selection = load_inputs()
    plan, signature = protocol(previous)
    if args.stage == "prepare":
        print(signature)
        return
    start = perf_counter()
    model = CachedModelBatches()
    encoder = BatchEncoder(model, capacity=512)
    print(
        f"Verified local CPU embedder loaded in {(perf_counter() - start) * 1000:.1f} ms",
        flush=True,
    )
    if args.stage in FOLDS:
        run_fold(args.stage, plan, signature, data, catalogue, prior, selection, encoder)
    else:
        wanted = {("pump-calibration", variant) for variant in GROWTH}
        results = {}
        for _, variant, messages, question, labels in histories(
            "synthetic", wanted, data, catalogue
        ):
            results[variant] = growth_case(
                messages,
                question,
                labels,
                selection["calibration"]["individual"],
                encoder,
            )
            print(variant, results[variant]["history"], "sources", flush=True)
            require(peak() <= 500_000_000, "Observed process peak exceeded the RAM ceiling")
        require(results.keys() == set(GROWTH), "Incomplete growth results")
        write_json(OUT / "growth.json", {"protocol": signature, "rows": results}, pretty=True)


if __name__ == "__main__":
    main()
