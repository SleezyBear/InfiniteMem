"""Profile the frozen Compression path and optional CPU relevance pass."""

from collections import defaultdict
from pathlib import Path
from time import perf_counter, process_time

import psutil
from iteration22_cross import CrossEncoder

from llm_memory_lab.assembly import assemble_provenance, available_sources
from llm_memory_lab.external import write_json
from llm_memory_lab.iteration8 import read
from llm_memory_lab.iteration8_checkpoint3 import histories
from llm_memory_lab.iteration8_runner import BatchEncoder, CachedModelBatches, open_store
from llm_memory_lab.iteration8_thresholds import expand
from llm_memory_lab.iteration9 import read_control
from llm_memory_lab.iteration9_scoring import original_channels
from llm_memory_lab.iteration10 import load_inputs, require
from llm_memory_lab.iteration10_experiment import peak, roster
from llm_memory_lab.iteration11_rules import compression_boundaries, original_admission
from llm_memory_lab.iteration12 import char_measure, judge_pack
from llm_memory_lab.iteration13 import archive, pins

OUT = Path("outputs/iteration22")
CEILING = 500_000_000
BUDGET = 6000


class ResourceCeiling(RuntimeError):
    pass


def check_ram():
    used = peak()
    if used > CEILING:
        raise ResourceCeiling(f"Observed process peak {used:,} bytes exceeds {CEILING:,} bytes")


def rss():
    return psutil.Process().memory_info().rss


def timed(call):
    start, cpu = perf_counter(), process_time()
    result = call()
    seconds = perf_counter() - start
    consumed = process_time() - cpu
    return result, {
        "ms": seconds * 1000,
        "cpu_ms": consumed * 1000,
        "cpu_percent_one_core": 100 * consumed / seconds,
        "rss_bytes": rss(),
        "process_peak_bytes": peak(),
    }


def compression(db, question, channels, calibration):
    scores, qualified = original_admission(channels, calibration)
    end = compression_boundaries(channels, scores, qualified)["compression"]
    bundles, _ = expand(db, qualified[:end], True, {})
    return bundles, available_sources(bundles), scores


def parity(bundles, sources, reference, question, labels):
    expected = reference["preparing"]["compress"]
    require(len(bundles) == expected["seeds"], "Compression seed count differs")
    require(len(sources) == expected["pre"]["sources"], "Compression pool count differs")
    hits = labels.hits(labels.support(s.message for s in sources.values()))
    require(sorted(hits) == expected["pre"]["hits"], "Compression pool evidence differs")
    baseline = assemble_provenance(
        question, bundles, BUDGET, measure=char_measure(question, sources)
    )
    require(
        judge_pack(baseline, labels) == reference["packed"]["compress"],
        "Compression delivery differs from archive",
    )
    return baseline


def exchanges(bundles, sources):
    replies = defaultdict(set)
    for key, source in sources.items():
        if (parent := source.message.reply_to) in sources:
            replies[key].add(parent)
            replies[parent].add(key)
    components = {}
    for key in replies:
        if key in components:
            continue
        component, pending = {key}, [key]
        while pending:
            for other in replies[pending.pop()] - component:
                component.add(other)
                pending.append(other)
        components.update(dict.fromkeys(component, component))
    groups = {}
    covered = set()
    for bundle in bundles:
        ids = {bundle.seed.message.id} | {
            edge.source.message.id for edge in bundle.expansions if not edge.evidence
        }
        ids.update({part for key in ids for part in components.get(key, ())})
        ordered = tuple(sorted(ids, key=lambda key: sources[key].sequence))
        groups[ordered] = None
        covered.update(ids)
    for key in sorted(sources.keys() - covered, key=lambda item: sources[item].sequence):
        ordered = tuple(sorted(components.get(key, {key}), key=lambda key: sources[key].sequence))
        groups[ordered] = None
    return list(groups)


def passages(sources, groups):
    return [
        "\n".join(f"{sources[key].message.role}: {sources[key].message.text}" for key in group)
        for group in groups
    ]


def archived_pool(track, key, variant, messages, question, labels, ref, protocol, calibration):
    _, trace = read_control(track, key, variant, protocol["prior_criteria"])
    channels = original_channels(trace)
    with open_store(OUT, None, len(messages)) as store:
        store.ingest(messages)
        with store.snapshot() as db:
            bundles, sources, scores = compression(db, question, channels, calibration)
    baseline = parity(bundles, sources, ref, question, labels)
    return bundles, sources, scores, channels, baseline


def pilot():
    previous, data, catalogue, protocol, selection = load_inputs()
    calibration = selection["calibration"]["individual"]
    frozen, _ = pins()
    planned = roster(previous, "dev")
    archived = read(Path("outputs/iteration21/dev.json"))["rows"]
    natural = sorted(
        (r for r in archived if not r["strict"]), key=lambda r: r["collisions"]["seeds"]
    )
    picked = [natural[len(natural) // 2], natural[-1]]
    keys = {(r["family"], r["variant"]) for r in picked}
    base = rss()
    embedder, embedding_load = timed(lambda: BatchEncoder(CachedModelBatches(), capacity=96))
    check_ram()
    encoder, cross_load = timed(CrossEncoder)
    check_ram()
    rows = []
    report = {
        "base_rss_bytes": base,
        "embedding_load": embedding_load,
        "cross_load": cross_load,
        "two_models_rss_bytes": rss(),
        "rows": rows,
    }
    write_json(OUT / "pilot.json", report, pretty=True)
    for track in {planned[key]["track"] for key in keys}:
        targets = {key for key in keys if planned[key]["track"] == track}
        for f, v, messages, question, labels in histories(track, targets, data, catalogue):
            bundles, sources, _, _, _ = archived_pool(
                track,
                f,
                v,
                messages,
                question,
                labels,
                archive(track, f, v, frozen),
                protocol,
                calibration,
            )
            lookup = list(sources)
            texts = passages(sources, [(key,) for key in lookup])
            bundles_text = passages(sources, exchanges(bundles, sources))
            single, cold = timed(lambda: encoder.score(question.text, texts[:1], check=check_ram))
            normal = [
                timed(lambda text=text: encoder.score(question.text, [text], check=check_ram))[1]
                for text in texts
            ]
            results, pool = timed(lambda: encoder.score(question.text, texts, check=check_ram))
            _, connected = timed(
                lambda: encoder.score(question.text, bundles_text, check=check_ram)
            )
            serial_result, serial = timed(
                lambda: encoder.score(question.text, texts, batch=1, check=check_ram)
            )
            a, _ = results
            b, _ = serial_result
            rows.append(
                {
                    "family": f,
                    "variant": v,
                    "history": len(messages),
                    "candidates": len(texts),
                    "exchange_candidates": len(bundles_text),
                    "first_single": cold,
                    "warm_singles": normal,
                    "pool_batch": pool,
                    "pool_serial": serial,
                    "exchange_batch": connected,
                    "batch_max_abs_logit_delta": max(
                        abs(x["score"] - y["score"]) for x, y in zip(a, b, strict=True)
                    ),
                    "batch_top_changed": max(range(len(a)), key=lambda i: a[i]["score"])
                    != max(range(len(b)), key=lambda i: b[i]["score"]),
                    "first_score": single[0][0]["score"],
                }
            )
            check_ram()
            write_json(OUT / "pilot.json", report, pretty=True)
            print("Pilot", len(messages), len(texts), round(pool["ms"], 1), flush=True)
    require(len(rows) == 2, "Pilot coverage differs")
    require(embedder.encoder.providers == ["CPUExecutionProvider"], "Embedding is not CPU-only")
    report["complete"] = True
    report["peak_bytes"] = peak()
    write_json(OUT / "pilot.json", report, pretty=True)


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    pilot()
