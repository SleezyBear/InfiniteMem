"""Compare CPU cross-encoder scores on the entire frozen Compression pool."""

import argparse
from bisect import bisect_left, bisect_right
from collections import defaultdict
from pathlib import Path
from time import perf_counter

from iteration22_cohort import POOLED, REVIEW
from iteration22_cross import BATCH, MANIFEST, CrossEncoder
from iteration22_perf import (
    BUDGET,
    OUT,
    archived_pool,
    check_ram,
    exchanges,
    passages,
    rss,
    timed,
)

from llm_memory_lab.assembly import assemble_provenance
from llm_memory_lab.external import write_json
from llm_memory_lab.iteration8 import digest, read
from llm_memory_lab.iteration8_checkpoint3 import histories
from llm_memory_lab.iteration9 import fixed
from llm_memory_lab.iteration10 import I9, load_inputs, require
from llm_memory_lab.iteration10_experiment import peak
from llm_memory_lab.iteration12 import char_measure, judge_pack, paired
from llm_memory_lab.iteration13 import archive, pins
from llm_memory_lab.memory import assemble

COHORT = OUT / "cohort.json"
METHODS = ("fused", "raw_cosine", "individual", "exchange", "all_windows")


def labelled(sources, labels, messages, manual):
    if labels.sessions is None:
        necessary = {key for key in sources if labels.hits(labels.support([sources[key].message]))}
    else:
        necessary = set()
    irrelevant = set(labels.irrelevant)
    supporting = {p for _, p in labels.dependencies}
    separate = set()
    if manual:
        for field, target in (
            ("direct", necessary),
            ("anchors", supporting),
            ("separate", separate),
            ("other", irrelevant),
        ):
            target.update(messages[i - 1].id for i in manual[field])
    known = necessary | supporting
    separate = (separate - known) & sources.keys()
    irrelevant = ((irrelevant | separate) - known) & sources.keys()
    return necessary & sources.keys(), supporting & sources.keys(), irrelevant, separate


def separation(values, positives, negatives):
    ranked_negative = sorted(values[n] for n in negatives if n in values)
    measured = [values[p] for p in positives if p in values]
    pairs = len(ranked_negative) * len(measured)
    wins = sum(bisect_left(ranked_negative, value) for value in measured)
    ties = sum(
        bisect_right(ranked_negative, value) - bisect_left(ranked_negative, value)
        for value in measured
    )
    return {"pairs": pairs, "correct": wins, "ties": ties, "reversed": pairs - wins - ties}


def alternative(question, bundles, sources, first, baseline, measure, values):
    if not first.omitted_ids:
        return baseline
    order = [("seed_exchange", bundle.seed.message.id) for bundle in bundles]
    for phase, graph in (("structural", False), ("graph", True)):
        order.extend(
            (phase, link.source.message.id)
            for bundle in bundles
            for link in bundle.expansions
            if bool(link.evidence) == graph
        )
    order.sort(key=lambda row: (-values[row[1]], sources[row[1]].sequence))
    return assemble_provenance(
        question, bundles, BUDGET, baseline=first, measure=measure, fallback_priority=order
    )


def read_manual():
    entries = {(r["family"], r["variant"]): r for r in read(REVIEW)}
    for row in read(POOLED):
        current = entries[tuple(row["case"])]
        for item in row["judgments"]:
            field = item["label"]
            if field != "unjudged":
                current[field].append(item["sequence"])
                current["identity"][str(item["sequence"])] = item["identity"]
    return entries


def score_passes(model, question, bundles, sources):
    ids = tuple(sorted(sources, key=lambda key: sources[key].sequence))
    texts = passages(sources, [(key,) for key in ids])
    groups = exchanges(bundles, sources)
    complete = passages(sources, groups)
    (singles, cut_question), single_time = timed(
        lambda: model.score(question.text, texts, check=check_ram)
    )
    (connected, cut_again), exchange_time = timed(
        lambda: model.score(question.text, complete, check=check_ram)
    )
    require(cut_question == cut_again, "Question window differs by scoring condition")
    singles = dict(zip(ids, singles, strict=True))
    audit_time = None
    clipped = {k for k in ids if singles[k]["tokens"] > singles[k]["kept"]}
    if clipped:
        ordered = [key for key in ids if key in clipped]
        selected = [texts[i] for i, key in enumerate(ids) if key in clipped]
        (audit, _), audit_time = timed(
            lambda: model.score(question.text, selected, window_audit=True, check=check_ram)
        )
        for key, piece in zip(ordered, audit, strict=True):
            singles[key]["best_window"] = max(singles[key]["score"], piece["best_window"])
            singles[key]["extra_windows"] = piece["extra_windows"]
            singles[key]["audit_head"] = piece["score"]
    assigned = {}
    for group, row in zip(groups, connected, strict=True):
        for key in group:
            assigned[key] = max(assigned.get(key, float("-inf")), row["score"])
    require(assigned.keys() == singles.keys() == sources.keys(), "Scoring coverage changed")
    return (
        singles,
        assigned,
        {
            "individual": single_time,
            "exchange": exchange_time,
            "window_audit": audit_time,
            "exchanges": [
                {"members": group} | row for group, row in zip(groups, connected, strict=True)
            ],
            "question_tokens_omitted": cut_question,
        },
    )


def archive_row(model, track, spec, history, reference, protocol, calibration, manual):
    messages, question, labels = history
    bundles, sources, scores, channels, baseline = archived_pool(
        track,
        spec["family"],
        spec["variant"],
        messages,
        question,
        labels,
        reference,
        protocol,
        calibration,
    )
    require(len(sources) == spec["pool"], "Frozen cohort scope differs")
    check_ram()
    individual, connected, resources = score_passes(model, question, bundles, sources)
    fused = {key: scores[s.sequence] for key, s in sources.items() if s.sequence in scores}
    cosine = {
        key: channels["semantic"][s.sequence]
        for key, s in sources.items()
        if s.sequence in channels["semantic"]
    }
    values = {
        "fused": fused,
        "raw_cosine": cosine,
        "individual": {key: row["score"] for key, row in individual.items()},
        "exchange": connected,
        "all_windows": {key: row["best_window"] for key, row in individual.items()},
    }
    measure = char_measure(question, sources)
    first = assemble(question, bundles, BUDGET, measure=measure)
    outputs = {
        kind: alternative(question, bundles, sources, first, baseline, measure, values[kind])
        for kind in ("individual", "exchange", "all_windows")
    }

    # Relevance labels and manually reviewed turns are used only below.
    if manual:
        require(
            all(messages[int(i) - 1].id == mid for i, mid in manual["identity"].items()),
            "Manual source identity differs",
        )
    necessary, support, irrelevant, separate = labelled(sources, labels, messages, manual)
    strict = reference["strict"]
    if strict:
        irrelevant = set(sources)
    usable = necessary | support
    registry = {key: labels.hits(labels.support([s.message])) for key, s in sources.items()}
    paired_stats = {}
    for kind, known in values.items():
        high = max(known.values(), default=None)
        top = {k for k, v in known.items() if v == high}
        common = necessary & fused.keys() & cosine.keys()
        all_neg = irrelevant & fused.keys() & cosine.keys()
        paired_stats[kind] = {
            "necessary_vs_irrelevant_common": separation(known, common, all_neg),
            "necessary_vs_separate_common": separation(known, common, separate & all_neg),
            "support_vs_irrelevant_common": separation(
                known, support & fused.keys() & cosine.keys(), all_neg
            ),
            "top": sorted(top),
            "top_necessary": len(top & necessary),
            "top_support": len(top & support),
            "top_irrelevant": len(top & irrelevant),
            "top_separate": len(top & separate),
            "top_unknown": len(top - usable - irrelevant),
            "top_registry_groups": sorted(set().union(*(registry[k] for k in top))),
            "max_score": high,
        }
    baseline_eval = judge_pack(baseline, labels)
    baseids = {m.id for m in baseline.evidence}
    packed = {}
    for kind, output in outputs.items():
        hit = judge_pack(output, labels)
        ids = {m.id for m in output.evidence}
        require(
            ids <= sources.keys() and all(m == sources[m.id].message for m in output.evidence),
            "Packing changed source inventory or original text",
        )
        packed[kind] = {
            "metrics": hit,
            "paired": paired(baseline_eval, hit),
            "necessary_gained": len((ids - baseids) & necessary),
            "necessary_lost": len((baseids - ids) & necessary),
            "support_gained": len((ids - baseids) & support),
            "support_lost": len((baseids - ids) & support),
            "known_irrelevant": len(ids & irrelevant),
            "irrelevant_text_chars": sum(
                len(sources[key].message.text) for key in ids & irrelevant
            ),
        }
    return spec | {
        "strict": strict,
        "scope_has_required": bool(labels.groups),
        "registry_pool": sorted(set().union(*registry.values())),
        "known_dependencies": [[c, p] for c, p in labels.dependencies if c in sources],
        "necessary": sorted(necessary),
        "support": sorted(support),
        "irrelevant": sorted(irrelevant),
        "separate": sorted(separate),
        "window": individual,
        "scores": values,
        "registry": registry_serializable(registry),
        "scores_evaluation": paired_stats,
        "resources": resources,
        "compression_packed": baseline_eval
        | {
            "known_irrelevant": len(baseids & irrelevant),
            "irrelevant_text_chars": sum(
                len(sources[key].message.text) for key in baseids & irrelevant
            ),
        },
        "assemblies": packed,
        "split_gold_unit": "session" if labels.sessions else "turn",
    }


def registry_serializable(registry):
    return {key: sorted(groups) for key, groups in registry.items()}


def run(fold, model, planned, signature, frozen, load):
    previous, data, catalogue, protocol, select = load_inputs()
    calibration = select["calibration"]["individual"]
    manual = read_manual()
    tracks = defaultdict(dict)
    for row in planned:
        tracks[row["track"]][row["family"], row["variant"]] = row
    started = perf_counter()
    receipts = OUT / fold
    receipts.mkdir(exist_ok=True)
    collected = []
    for track, keys in tracks.items():
        pending = {}
        for key, entry in keys.items():
            file = receipts / f"{key[0]}-{key[1]}.json"
            if file.exists():
                row = read(file)
                require(row["protocol"] == signature, "Case protocol differs")
                collected.append(row)
            else:
                pending[key] = (entry, file)
        for f, v, *history in histories(track, set(pending), data, catalogue):
            spec, file = pending.pop((f, v))
            ref = archive(track, f, v, frozen)
            row = archive_row(
                model, track, spec, history, ref, protocol, calibration, manual.get((f, v))
            )
            row["protocol"] = signature
            write_json(file, row)
            collected.append(row)
            if len(collected) % 10 == 0:
                print(fold, len(collected), "completed", flush=True)
        require(not pending, "Missing original Set A histories")
    require(len(collected) == len(planned), "Incomplete fold")
    ceilings = [
        val["process_peak_bytes"]
        for row in collected
        for val in row["resources"].values()
        if isinstance(val, dict) and "process_peak_bytes" in val
    ]
    write_json(
        OUT / f"{fold}.json",
        {
            "protocol": signature,
            "cases": len(collected),
            "elapsed_seconds": perf_counter() - started,
            "peak_bytes": max([peak(), *ceilings]),
            "model_load": load,
            "batch": BATCH,
        },
        pretty=True,
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("fold", choices=("dev", "validation"))
    args = parser.parse_args()
    pilot = read(OUT / "pilot.json")
    require(pilot.get("complete"), "Complete performance pilot first")
    frozen, ancestry = pins()
    here = Path(__file__).parent
    expected = fixed(
        OUT / "protocol.json",
        {
            "artifacts": {
                path.name: digest(path)
                for path in [
                    COHORT,
                    OUT / "growth.json",
                    OUT / "pilot.json",
                    MANIFEST,
                    REVIEW,
                    POOLED,
                    I9 / "selection.json",
                    Path(__file__),
                    here / "iteration22_cross.py",
                    here / "iteration22_perf.py",
                ]
            },
            "archive": ancestry,
            "model_path": "CPUExecutionProvider",
            "batch": BATCH,
            "assembly": "Reorder fallback only with original candidates and budget",
        },
    )
    if args.fold == "validation":
        require(read(OUT / "dev.json")["protocol"] == expected, "Development protocol differs")
    if (OUT / f"{args.fold}.json").exists():
        require(read(OUT / f"{args.fold}.json")["protocol"] == expected, "Fold protocol differs")
        return
    base = rss()
    model, load = timed(CrossEncoder)
    check_ram()
    planned = [r for r in read(COHORT) if r["fold"] == args.fold]
    run(args.fold, model, planned, expected, frozen, load | {"rss_before_bytes": base})


if __name__ == "__main__":
    main()
