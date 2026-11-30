"""Grouped development, frozen replay, and engine checks for adaptive admission."""

import argparse
from collections import Counter
from pathlib import Path
from time import perf_counter

import psutil

from .assembly import available_sources
from .external import write_json
from .iteration8 import digest, read
from .iteration8_checkpoint3 import COMBINED, case_path, histories, metrics
from .iteration8_runner import BatchEncoder, CachedModelBatches, open_store
from .iteration8_thresholds import enumerate_candidates, expand
from .iteration9 import fixed, read_control
from .iteration9_eval import positions
from .iteration9_scoring import fusion_scores, original_channels
from .iteration10 import (
    CP2,
    CP3,
    I9,
    POLICY,
    TRACKS,
    check_parity,
    diagnosis_signatures,
    load_inputs,
    require,
)
from .iteration10 import (
    OUT as DIAG,
)
from .iteration10_admission import (
    CUTOFF,
    METHOD,
    REPETITION_SHARES,
    WIDTH_RATIOS,
    adaptive_size,
    configurations,
    corrected_scores,
    plateaus,
    ranked,
)

ROOT = Path("outputs/iteration10-experiment")
NAMES = ("control", "A", "B", "C", "independent")
LARGE = "growth-25000"
CRITERIA = {
    "relative_large_direct_reduction": 0.8,
    "relative_large_expanded_reduction": 0.8,
    "new_prepacking_groups_lost": 0,
    "new_dependencies_broken": 0,
    "new_packed_groups_lost": 0,
    "target_engine_peak_bytes": 250_000_000,
    "maximum_engine_peak_bytes": 500_000_000,
}


def code_pins():
    return {
        "evaluator": digest(Path(__file__)),
        "rules": digest(Path(__file__).with_name("iteration10_admission.py")),
        "cases": digest(CP2 / "protocol.json"),
        "selection": digest(I9 / "selection.json"),
        "diagnosis": digest(DIAG / "summary.json"),
    }


def roster(previous, fold, track=None):
    return {
        (key, variant): unit
        for key, unit in previous["units"].items()
        if unit["fold"] == fold and (track is None or unit["track"] == track)
        for variant in unit["cases"]
    }


def diag_receipt(track, key, variant, pins):
    row = read(case_path(DIAG / "cases", track, key, variant))
    accepted = pins if track == "synthetic" else pins[:1]
    require(
        row["signature"] in accepted and (row["family"], row["variant"]) == (key, variant),
        "Inconsistent diagnosis receipt",
    )
    return row


def volume_match(histogram, target, reference):
    total = 0
    options = [(0, max(histogram, default=reference) + 1)]
    for score, count in sorted(histogram.items(), reverse=True):
        total += count
        options.append((total, score))
    return min(options, key=lambda p: (abs(p[0] - target), abs(p[1] - reference), -p[1]))


def develop(previous, protocol, selection):
    start = perf_counter()
    ROOT.mkdir(parents=True, exist_ok=True)
    require(not (ROOT / "run-validation.json").exists(), "Validation already opened")
    calibration = selection["calibration"]["individual"]
    pins = diagnosis_signatures(digest(I9 / "protocol.json"), digest(I9 / "selection.json"))
    grid = {(ratio, repeat): Counter() for ratio in WIDTH_RATIOS for repeat in REPETITION_SHARES}
    histogram = Counter()
    corrected_count = frozen_count = 0
    fold = roster(previous, "dev")
    for index, ((key, variant), unit) in enumerate(fold.items(), 1):
        track = unit["track"]
        _, trace = read_control(track, key, variant, protocol["prior_criteria"])
        channels = original_channels(trace)
        scores = fusion_scores(channels, calibration, METHOD)
        histogram.update(scores.values())
        corrected = corrected_scores(channels, calibration, scores)
        corrected_count += sum(value >= CUTOFF for value in corrected.values())
        diag = diag_receipt(track, key, variant, pins)
        actual = diag["stage"]["direct"]
        frozen_count += actual
        order = ranked(scores)
        require(
            sum(scores[seq] >= CUTOFF for seq in order) == actual,
            "Development archive admission parity failed",
        )
        observations = list(plateaus(channels, scores, order))
        by_count = {p[0]: p for p in diag["curve"]}
        for (ratio, repeat), result in grid.items():
            size = (
                adaptive_size(scores, order, observations, ratio, repeat)
                if observations
                else actual
            )
            _, expanded, hits, broken, _ = by_count[size]
            changed = size != actual
            result.update(
                triggered=int(changed),
                direct=size,
                expanded=expanded,
                triggered_incomplete=int(changed and hits != diag["groups"]),
                triggered_broken=int(changed and bool(broken)),
                large_direct=size if variant == LARGE else 0,
                large_expanded=expanded if variant == LARGE else 0,
                direct_saved=actual - size,
            )
        if index % 500 == 0:
            print(f"Development score analysis {index}/{len(fold)}", flush=True)
    eligible = [
        (ratio, repeat)
        for (ratio, repeat), values in grid.items()
        if not values["triggered_incomplete"] and not values["triggered_broken"]
    ]
    require(eligible, "No conservative development plateau parameters")
    ratio, repeat = min(
        eligible,
        key=lambda params: (
            grid[params]["large_expanded"],
            grid[params]["expanded"],
            -params[0],
            -params[1],
        ),
    )
    matched_count, matched_cutoff = volume_match(histogram, corrected_count, CUTOFF)
    result = {
        "input_pins": code_pins(),
        "width_ratio": ratio,
        "repetition_share": repeat,
        "base_cutoff": CUTOFF,
        "fusion_scale_control": {
            "cutoff_frozen_scores": matched_cutoff,
            "matched_development_seeds": matched_count,
            "B_development_seeds": corrected_count,
            "control_development_seeds": frozen_count,
        },
        "selection_rule": (
            "Require full groups and dependencies on every triggered development case. "
            "Minimize pooled large expanded volume then overall expanded volume, "
            "then prefer higher width ratio and repetition share."
        ),
        "acceptance": CRITERIA,
        "packed_gate": (
            "Every group retained in a control pack is considered feasible at the budget."
        ),
        "development_cases": len(fold),
        "grid": {f"{r:g}/{s:g}": dict(v) for (r, s), v in grid.items()},
    }
    fixed(ROOT / "freeze.json", result)
    print(
        "Frozen",
        ratio,
        repeat,
        result["fusion_scale_control"],
        f"after {perf_counter() - start:.1f}s",
        flush=True,
    )


def frozen_protocol():
    freeze = read(ROOT / "freeze.json")
    require(freeze["input_pins"] == code_pins(), "Experiment source or frozen inputs changed")
    return freeze, digest(ROOT / "freeze.json")


def measured(db, question, labels, ids, cache, irrelevant, *, witnesses=False):
    start = perf_counter()
    bundles, capped = expand(db, ids, True, cache)
    expansion_ms = (perf_counter() - start) * 1000
    structural = {edge.source.sequence for seed in ids for edge in cache[seed].expansions} - set(
        ids
    )
    adjacency = {
        edge.source.sequence
        for seed in ids
        for edge in cache[seed].expansions
        if edge.reason.startswith("adjacency_")
    } - set(ids)
    sources = {src.sequence: src for src in available_sources(bundles).values()}
    start = perf_counter()
    outcome, _ = metrics(question, bundles, sources, labels)[0](witnesses=witnesses)
    return outcome | {
        "seeds": len(ids),
        "structural": len(structural),
        "adjacency": len(adjacency),
        "graph": len(sources) - len(ids) - len(structural),
        "direct_irrelevant": sum(seq in irrelevant for seq in ids),
        "expansion_ms": expansion_ms,
        "packing_and_measurement_ms": (perf_counter() - start) * 1000,
        "graph_capped": capped,
    }


def independent_reference(track, key, variant, old, trace, irrelevant):
    archive = trace["policies"][COMBINED]
    unfiltered = read(case_path(CP3 / "principal", track, key, variant))["unfiltered"]
    require(
        all(
            unfiltered[s]["hits"] == old["policies"][COMBINED][s]["hits"]
            for s in ("unrestricted", "packed")
        ),
        "Independent reference lost ancestry",
    )
    ids = {int(seq) for seq in archive["admission"]}
    graph = {edge[1] for edge in archive["links"] if edge[2] == "possible_continuation"} - ids
    structural = {edge[1] for edge in archive["links"] if edge[2] != "possible_continuation"} - ids
    adjacency = {edge[1] for edge in archive["links"] if edge[2].startswith("adjacency_")} - ids
    require(
        len(ids | graph | structural) == unfiltered["unrestricted"]["sources"],
        "Independent reference expansion differs",
    )
    return unfiltered | {
        "seeds": len(ids),
        "structural": len(structural),
        "adjacency": len(adjacency),
        "graph": len(graph - structural),
        "direct_irrelevant": len(ids & irrelevant),
    }


def compare_case(
    track, key, variant, messages, question, labels, unit, freeze, protocol, selection, pins, fold
):
    start = perf_counter()
    old, trace = read_control(track, key, variant, protocol["prior_criteria"])
    require(
        (old["family"], old["variant"], old["history"], old["groups"])
        == (key, variant, len(messages), len(labels.groups)),
        "Archive scope differs",
    )
    archived = read(case_path(I9 / "principal", track, key, variant))
    require(
        (archived["plan"], archived["family"], archived["variant"], archived["history"])
        == (digest(I9 / "selection.json"), key, variant, len(messages)),
        "Frozen control scope differs",
    )
    channels = original_channels(trace)
    calibration = selection["calibration"]["individual"]
    membership, irrelevant = positions(messages, labels)
    diag = diag_receipt(track, key, variant, pins)
    cases, frozen_scores = configurations(
        channels, calibration, freeze["width_ratio"], freeze["repetition_share"]
    )
    result = {"independent": independent_reference(track, key, variant, old, trace, irrelevant)}
    del trace, channels
    if fold == "dev":
        cutoff = freeze["fusion_scale_control"]["cutoff_frozen_scores"]
        cases["scalar-matched"] = [
            seq for seq in ranked(frozen_scores) if frozen_scores[seq] >= cutoff
        ]
    scalar_seed_delta = (
        len(set(cases["B"]) ^ set(cases["scalar-matched"])) if fold == "dev" else None
    )
    prep = perf_counter()
    with open_store(ROOT, None, len(messages)) as store:
        store.ingest(messages)
        preparation_ms = (perf_counter() - prep) * 1000
        with store.snapshot() as db:
            structural, identical = {}, {}
            for name, ids in cases.items():
                signature = tuple(ids)
                if signature not in identical:
                    identical[signature] = measured(
                        db,
                        question,
                        labels,
                        ids,
                        structural,
                        irrelevant,
                        witnesses=variant == "similar-500",
                    )
                result[name] = identical[signature]
    control = result["control"]
    check_parity(
        control,
        archived["results"][POLICY],
        cases["control"],
        {g for seq in cases["control"] for g in membership.get(seq, ())},
    )
    predicted = next(p for p in diag["curve"] if p[0] == len(cases["A"]))
    require(
        (predicted[1:4])
        == [
            result["A"]["unrestricted"]["sources"],
            len(result["A"]["unrestricted"]["hits"]),
            len(result["A"]["unrestricted"]["broken_dependencies"]),
        ],
        "Trace simulation did not reproduce adaptive engine evaluation",
    )
    return {
        "family": key,
        "variant": variant,
        "fold": fold,
        "corpus": unit["stratum"] if track == "conversational" else track,
        "cluster": unit["cluster"],
        "groups": len(labels.groups),
        "history": len(messages),
        "strict": archived["strict"],
        "previous_witnesses": archived["previous_witnesses"],
        "results": result,
        "oracle": diag["minimum_complete"],
        "oracle_packed": diag["packing"].get(str(diag["minimum_complete"][0]))
        if diag["minimum_complete"]
        else None,
        "B_vs_matched_seed_symdiff": scalar_seed_delta,
        "preparation_ms": preparation_ms,
        "archived_preparation": old["preparation"],
        "wall_ms": (perf_counter() - start) * 1000,
    }


def peak():
    info = psutil.Process().memory_info()
    return getattr(info, "peak_wset", info.rss)


def replay(previous, data, catalogue, protocol, selection, fold):
    freeze, pin = frozen_protocol()
    ROOT.mkdir(parents=True, exist_ok=True)
    if fold == "validation":
        require(
            read(ROOT / "run-dev.json")["freeze"] == pin
            and read(ROOT / "run-dev.json")["cases"] == len(roster(previous, "dev")),
            "Development replay must finish before internal validation",
        )
    pins = diagnosis_signatures(digest(I9 / "protocol.json"), digest(I9 / "selection.json"))
    total = 0
    start = perf_counter()
    tracks = Counter()
    for track in TRACKS:
        expected = roster(previous, fold, track)
        pending = {}
        for (key, variant), unit in expected.items():
            path = case_path(ROOT / "cases", track, key, variant)
            if path.is_file():
                row = read(path)
                require(
                    (row["freeze"], row["family"], row["variant"], row["fold"])
                    == (pin, key, variant, fold),
                    "Incompatible resume receipt",
                )
                continue
            pending[key, variant] = unit
        if pending:
            for key, variant, messages, question, labels in histories(
                track, pending, data, catalogue
            ):
                row = compare_case(
                    track,
                    key,
                    variant,
                    messages,
                    question,
                    labels,
                    pending.pop((key, variant)),
                    freeze,
                    protocol,
                    selection,
                    pins,
                    fold,
                )
                write_json(case_path(ROOT / "cases", track, key, variant), row | {"freeze": pin})
                total += 1
                if total % 100 == 0:
                    print(f"{fold}: {total} new parity-checked engine cases", flush=True)
        require(not pending, "Partial fold inventory")
        tracks[track] = len(expected)
    result = {
        "freeze": pin,
        "cases": sum(tracks.values()),
        "new": total,
        "by_track": dict(tracks),
        "wall_seconds": perf_counter() - start,
        "peak_working_set_bytes": peak(),
    }
    write_json(ROOT / f"run-{fold}.json", result, pretty=True)
    print(fold, result, flush=True)


def fresh_profile(previous, data, catalogue, selection):
    freeze, pin = frozen_protocol()
    candidate_keys = {}
    for (key, variant), unit in roster(previous, "dev").items():
        if variant == LARGE:
            candidate_keys.setdefault("dev", []).append(key)
    for (key, variant), unit in roster(previous, "validation").items():
        if variant == LARGE:
            candidate_keys.setdefault("validation", []).append(key)

    def volume(key):
        path = case_path(ROOT / "cases", "synthetic", key, LARGE)
        return read(path)["results"]["control"]["seeds"]

    matched = {max(keys, key=volume) for keys in candidate_keys.values()}
    wanted = {(key, f"growth-{size}") for key in matched for size in (250, 2500, 25000)}
    outcomes = []
    for key, variant, messages, question, labels in histories("synthetic", wanted, data, catalogue):
        archived = read(case_path(ROOT / "cases", "synthetic", key, variant))
        start = perf_counter()
        encoder = BatchEncoder(CachedModelBatches(), capacity=96)
        with open_store(ROOT, encoder, len(messages)) as store:
            store.ingest(messages)
            preparation_ms = (perf_counter() - start) * 1000
            with store.snapshot() as db:
                start = perf_counter()
                candidates = enumerate_candidates(store, db, question)
                discovery_ms = (perf_counter() - start) * 1000
                channels = original_channels(
                    {
                        "bm25": candidates.bm25,
                        "anchors": candidates.anchors,
                        "semantic": candidates.semantic,
                    }
                )
                start = perf_counter()
                cases, _ = configurations(
                    channels,
                    selection["calibration"]["individual"],
                    freeze["width_ratio"],
                    freeze["repetition_share"],
                )
                scoring_ms = (perf_counter() - start) * 1000
                index_bytes = (
                    db.execute("PRAGMA page_count").fetchone()[0]
                    * db.execute("PRAGMA page_size").fetchone()[0]
                )
                _, irrelevant = positions(messages, labels)
                outcomes_for_case = {}
                for name, ids in cases.items():
                    result = measured(db, question, labels, ids, {}, irrelevant)
                    reference = archived["results"][name]
                    outcomes_for_case[name] = {
                        "parity": result["seeds"] == reference["seeds"]
                        and all(
                            result[stage] == reference[stage]
                            for stage in ("unrestricted", "packed")
                        ),
                        "seeds": result["seeds"],
                        "expanded": result["unrestricted"]["sources"],
                        "expansion_ms": result["expansion_ms"],
                        "packing_and_measurement_ms": result["packing_and_measurement_ms"],
                        "peak_working_set_bytes": peak(),
                    }
        del encoder
        outcomes.append(
            {
                "family": key,
                "variant": variant,
                "history": len(messages),
                "preparation_ms": preparation_ms,
                "discovery_ms": discovery_ms,
                "scoring_ms": scoring_ms,
                "sqlite_logical_bytes": index_bytes,
                "policies": outcomes_for_case,
            }
        )
        print(
            "Fresh engine",
            variant,
            "parity",
            all(r["parity"] for r in outcomes_for_case.values()),
            flush=True,
        )
    require(len(outcomes) == len(wanted) == 6, "Missing fresh profiles")
    result = {"freeze": pin, "cases": outcomes, "peak_working_set_bytes": peak()}
    write_json(ROOT / "fresh-profile.json", result, pretty=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("develop", "dev", "validation", "profile"))
    args = parser.parse_args()
    previous, data, catalogue, protocol, selection = load_inputs()
    if args.mode == "develop":
        develop(previous, protocol, selection)
    elif args.mode == "profile":
        fresh_profile(previous, data, catalogue, selection)
    else:
        replay(previous, data, catalogue, protocol, selection, args.mode)


if __name__ == "__main__":
    main()
