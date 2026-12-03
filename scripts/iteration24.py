"""Run the Iteration 24 four-policy experiment with fresh, serial CPU scores."""

import argparse
from collections import defaultdict
from contextlib import contextmanager
from pathlib import Path
from threading import Event, Thread
from time import perf_counter

import psutil
from iteration22_cross import MANIFEST, CrossEncoder
from iteration22_perf import BUDGET, check_ram, exchanges, passages, rss, timed
from iteration23 import local_order, logits_for, priority
from iteration24_cohort import I22, OUT
from iteration24_direct import bands, corroborated_exchanges, direct_pairs, select_groups

from llm_memory_lab.assembly import assemble_provenance, available_sources
from llm_memory_lab.external import write_json
from llm_memory_lab.external_data import pinned_file
from llm_memory_lab.iteration8 import digest, read
from llm_memory_lab.iteration8_checkpoint3 import histories
from llm_memory_lab.iteration8_existing import dialogue_batches
from llm_memory_lab.iteration8_runner import BatchEncoder, CachedModelBatches, open_store
from llm_memory_lab.iteration8_threshold_eval import Labels
from llm_memory_lab.iteration8_thresholds import enumerate_candidates, expand
from llm_memory_lab.iteration9 import fixed, read_control
from llm_memory_lab.iteration9_scoring import original_channels
from llm_memory_lab.iteration10 import I9, load_inputs, require
from llm_memory_lab.iteration10_experiment import peak
from llm_memory_lab.iteration11_rules import compression_boundaries, original_admission
from llm_memory_lab.iteration12 import char_measure, judge_pack, paired
from llm_memory_lab.iteration13 import archive, pins
from llm_memory_lab.memory import assemble

POLICIES = ("A", "B", "C", "D")


def original_inputs(specs, data, catalogue):
    tracks = defaultdict(dict)
    for spec in specs:
        tracks[spec["track"]][spec["family"], spec["variant"]] = spec
    for track, pending in tracks.items():
        if track != "conversational":
            for f, v, messages, q, labels in histories(track, set(pending), data, catalogue):
                yield pending[f, v], messages, q, labels, [len(messages)]
            continue
        pins_conv = [
            pinned_file("rumba", "rumba-en.jsonl"),
            pinned_file("lufy", "turns.jsonl"),
            pinned_file("lufy", "qa.jsonl"),
        ]
        require([sha for _, sha in pins_conv] == data["conversation"]["pins"], "Source pins differ")
        families = {f for f, _ in pending}
        for dialogue in dialogue_batches(*(f for f, _ in pins_conv), families):
            scopes = []
            for case in sorted(dialogue.queries, key=lambda c: c.scope):
                if case.status != "eligible":
                    continue
                if case.scope and (not scopes or scopes[-1] != case.scope):
                    scopes.append(case.scope)
                key = dialogue.identity, case.question.id
                if key not in pending:
                    continue
                labels = Labels(
                    [[k] for k in sorted(case.gold)],
                    sessions=dialogue.sessions if dialogue.dataset == "rumba" else None,
                )
                yield (
                    pending[key],
                    dialogue.messages[: case.scope],
                    case.question,
                    labels,
                    scopes[:],
                )


@contextmanager
def sampled_rss():
    process = psutil.Process()
    maximum = [process.memory_info().rss]
    stop = Event()

    def sample():
        while not stop.wait(0.005):
            maximum[0] = max(maximum[0], process.memory_info().rss)

    monitor = Thread(target=sample, daemon=True)
    monitor.start()
    try:
        yield maximum
    finally:
        stop.set()
        monitor.join()
        maximum[0] = max(maximum[0], process.memory_info().rss)


def sync_ingest(store, messages, boundaries):
    cursor = 0
    for end in boundaries:
        store.ingest(messages[cursor:end])
        check_ram()
        cursor = end
    require(cursor == len(messages), "Historical message scope differs")


def original_pool(db, channels, calibration):
    weights, ordered = original_admission(channels, calibration)
    seeds = ordered[: compression_boundaries(channels, weights, ordered)["compression"]]
    bundles, _ = expand(db, seeds, True, {})
    return bundles, available_sources(bundles), seeds, weights


def criteria(
    question, policy, bundles, sources, decisions, first, baseline, measure, channels, weights
):
    if policy == "A" or (policy in ("C", "D") and not first.omitted_ids):
        return [], [], []
    groups = exchanges(bundles, sources)
    if policy == "B":
        return groups, [], []
    fused = {key: weights[s.sequence] for key, s in sources.items() if s.sequence in weights}
    tier = bands(decisions, fused, measure)
    pairs = []
    if policy == "D" and tier:
        original = {m.id for m in baseline.evidence}
        raw = [
            {
                key: channels[name][source.sequence]
                for key, source in sources.items()
                if source.sequence in channels[name]
            }
            for name in ("bm25", "semantic")
        ]
        pairs = direct_pairs(decisions, tier, original, question, sources, raw, measure)
    return select_groups(groups, decisions, tier, pairs, policy), tier, pairs


def complete_request(
    store, db, question, policy, model, embedder, calibration, archived_seeds, archived_ids
):
    start = perf_counter()
    embedder.cache.clear()
    scores = enumerate_candidates(store, db, question)
    channels = original_channels(
        {name: getattr(scores, name) for name in ("bm25", "anchors", "semantic")}
    )
    bundles, sources, seeds, weights = original_pool(db, channels, calibration)
    require(seeds == archived_seeds and sources.keys() == archived_ids, "Live pool differs")
    measure = char_measure(question, sources)
    first = assemble(question, bundles, BUDGET, measure=measure)
    decisions = []
    baseline = assemble_provenance(
        question,
        bundles,
        BUDGET,
        baseline=first,
        measure=measure,
        decisions=decisions if policy in ("C", "D") else None,
    )
    base_ms = (perf_counter() - start) * 1000
    gate_started = perf_counter()
    assessed, tier, pairs = criteria(
        question, policy, bundles, sources, decisions, first, baseline, measure, channels, weights
    )
    gate_ms = (perf_counter() - gate_started) * 1000
    inference_ms, post_ms, swaps = 0.0, 0.0, []
    peak_after_scoring = None
    result = baseline
    if assessed:
        require(model is not None, "Cross-encoder is absent")
        start_model = perf_counter()
        text = passages(sources, assessed)
        scored, _ = model.score(question.text, text, batch=1, check=check_ram)
        inference_ms = (perf_counter() - start_model) * 1000
        peak_after_scoring = peak()
        post_start = perf_counter()
        strengths = logits_for(
            [
                {"members": keys, "score": row["score"]}
                for keys, row in zip(assessed, scored, strict=True)
            ]
        )
        if policy == "B" and first.omitted_ids:
            ranked = sorted(
                priority(bundles), key=lambda r: (-strengths[r[1]], sources[r[1]].sequence)
            )
            result = assemble_provenance(
                question,
                bundles,
                BUDGET,
                baseline=first,
                measure=measure,
                fallback_priority=ranked,
            )
        elif policy == "C":
            ranked = local_order(decisions, [set(left + right) for left, right in tier], strengths)
            result = assemble_provenance(
                question,
                bundles,
                BUDGET,
                baseline=first,
                measure=measure,
                fallback_priority=ranked,
            )
        elif policy == "D":
            incumbent = {m.id for m in baseline.evidence}
            keep, swaps = corroborated_exchanges(decisions, pairs, strengths, incumbent, measure)
            if swaps:
                result = assemble_provenance(
                    question,
                    bundles,
                    BUDGET,
                    baseline=first,
                    measure=measure,
                    retained=keep,
                )
                require(
                    {m.id for m in result.evidence} == keep, "Direct swap changed other sources"
                )
        post_ms = (perf_counter() - post_start) * 1000
    request_ms = (perf_counter() - start) * 1000
    check_ram()
    require(
        all(m.id in sources and sources[m.id].message == m for m in result.evidence),
        "Output changed original source text",
    )
    return (
        baseline,
        result,
        {
            "baseline_path_ms": base_ms,
            "gate_ms": gate_ms,
            "inference_ms": inference_ms,
            "post_score_ms": post_ms,
            "additional_ms": gate_ms + inference_ms + post_ms,
            "complete_ms": request_ms,
            "consulted": bool(assessed),
            "exchanges": len(assessed),
            "scored_sources": len({key for group in assessed for key in group}),
            "allowed_swaps": len(pairs),
            "performed_swaps": len(swaps),
            "process_high_water_bytes": peak(),
            "peak_after_scoring_bytes": peak_after_scoring,
        },
    )


def effect(original, candidate, labels):
    before, after = judge_pack(original, labels), judge_pack(candidate, labels)
    old = {m.id for m in original.evidence}
    new = {m.id for m in candidate.evidence}
    necessary = set().union(*labels.groups) if labels.sessions is None else set()
    return {
        "metrics": after,
        "paired": paired(before, after),
        "irrelevant_chars": sum(
            len(m.text) for m in candidate.evidence if m.id in labels.irrelevant
        ),
        "support_gained": len((new - old) & {p for _, p in labels.dependencies}),
        "support_lost": len((old - new) & {p for _, p in labels.dependencies}),
        "necessary_turns_gained": len((new - old) & necessary),
        "necessary_turns_lost": len((old - new) & necessary),
    }


def run(stage, policy, signature, folder, specs, frozen):
    _, data, catalogue, protocol, selection = load_inputs()
    calibration = selection["calibration"]["individual"]
    embedder, embedding_load = timed(lambda: BatchEncoder(CachedModelBatches(), capacity=96))
    check_ram()
    cross_load = None
    model = None
    if policy != "A":
        before = rss()
        model, load = timed(CrossEncoder)
        cross_load = load | {"rss_before_bytes": before}
        check_ram()
    rows = []
    path = folder / f"{policy}.json"
    for spec, messages, question, labels, boundaries in original_inputs(specs, data, catalogue):
        family, variant = spec["family"], spec["variant"]
        track = spec["track"]
        ref = archive(track, family, variant, frozen)
        _, trace = read_control(track, family, variant, protocol["prior_criteria"])
        old_channels = original_channels(trace)
        with open_store(OUT, embedder, len(messages)) as store:
            _, indexing = timed(lambda: sync_ingest(store, messages, boundaries))
            with store.snapshot() as db:
                _, expected_sources, expected_seeds, _ = original_pool(
                    db, old_channels, calibration
                )
                require(len(expected_sources) == spec["pool"], "Archived candidate count differs")
                samples = []
                for _ in range(4 if stage == "pilot" else 1):
                    with sampled_rss() as observed:
                        base, outcome, cost = complete_request(
                            store,
                            db,
                            question,
                            policy,
                            model,
                            embedder,
                            calibration,
                            expected_seeds,
                            expected_sources.keys(),
                        )
                    require(
                        judge_pack(base, labels) == ref["packed"]["compress"],
                        "Live Compression delivery differs from the archive",
                    )
                    samples.append(cost | {"request_peak_sampled_bytes": observed[0]})
            scored = effect(base, outcome, labels)
        rows.append(
            spec
            | {
                "first": samples[0],
                "warm": samples[1:],
                "indexed": indexing,
                "outcomes": scored,
                "available_groups_omitted": sorted(
                    set(ref["preparing"]["compress"]["pre"]["hits"])
                    - set(ref["packed"]["compress"]["hits"])
                ),
            }
        )
        check_ram()
        write_json(
            path,
            {
                "protocol": signature,
                "policy": policy,
                "stage": stage,
                "rows": rows,
                "embedder_load": embedding_load,
                "model_load": cross_load,
                "process_peak_bytes": peak(),
                "complete": len(rows) == len(specs),
            },
            pretty=True,
        )
        print(
            stage,
            policy,
            spec["category"],
            len(rows),
            cost["exchanges"],
            round(cost["additional_ms"], 1),
            flush=True,
        )
    require(len(rows) == len(specs), "Original evaluation scope incomplete")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=("pilot", "dev", "validation"))
    parser.add_argument("policy", choices=POLICIES)
    args = parser.parse_args()
    frozen, ancestry = pins()
    here = Path(__file__).parent
    signature = fixed(
        OUT / "protocol.json",
        {
            "inputs": {
                p.name: digest(p)
                for p in (
                    OUT / "roster.json",
                    MANIFEST,
                    I9 / "selection.json",
                    Path(__file__),
                    here / "iteration24_direct.py",
                    here / "iteration22_cross.py",
                    here / "iteration22_perf.py",
                    here / "iteration23.py",
                    I22 / "protocol.json",
                )
            },
            "archive": ancestry,
            "batch": 1,
            "cold_separate": True,
            "pilot_guard": {
                "dense_median_extra_ms": 1000,
                "hard_peak_bytes": 500_000_000,
                "target_peak_bytes": 250_000_000,
            },
            "implementation": "Offline same-band order and confirmed one-component replacements",
        },
    )
    if args.stage != "pilot":
        gate = read(OUT / "pilot-assessment.json")
        require(gate["protocol"] == signature and gate["proceed"], "Pilot feasibility gate failed")
        if args.stage == "validation":
            require(
                all(read(OUT / "dev" / f"{name}.json")["complete"] for name in POLICIES),
                "Complete development first",
            )
    folder = OUT / args.stage
    folder.mkdir(exist_ok=True)
    path = folder / f"{args.policy}.json"
    if path.exists():
        saved = read(path)
        require(saved["protocol"] == signature, "Existing policy protocol differs")
        if saved["complete"]:
            return
    plan = read(OUT / "roster.json")
    specs = plan["pilot"] if args.stage == "pilot" else plan["relevance"][args.stage]
    run(args.stage, args.policy, signature, folder, specs, frozen)


if __name__ == "__main__":
    main()
