"""Measure normal indexed retrieval at the three frozen growth sizes."""

from pathlib import Path
from time import perf_counter

from iteration22 import alternative
from iteration22_cross import BATCH, CrossEncoder
from iteration22_perf import (
    BUDGET,
    OUT,
    check_ram,
    compression,
    parity,
    passages,
    rss,
    timed,
)

from llm_memory_lab.assembly import assemble_provenance
from llm_memory_lab.external import write_json
from llm_memory_lab.iteration8 import digest, read
from llm_memory_lab.iteration8_checkpoint3 import histories
from llm_memory_lab.iteration8_runner import BatchEncoder, CachedModelBatches, open_store
from llm_memory_lab.iteration8_thresholds import enumerate_candidates
from llm_memory_lab.iteration9 import fixed
from llm_memory_lab.iteration9_scoring import original_channels
from llm_memory_lab.iteration10 import load_inputs, require
from llm_memory_lab.iteration10_experiment import peak
from llm_memory_lab.iteration12 import char_measure, judge_pack
from llm_memory_lab.iteration13 import archive, pins
from llm_memory_lab.memory import assemble


def core(store, db, question, calibration, embeddings):
    embeddings.cache.clear()
    candidates = enumerate_candidates(store, db, question)
    channels = original_channels(
        {name: getattr(candidates, name) for name in ("bm25", "anchors", "semantic")}
    )
    bundles, sources, _ = compression(db, question, channels, calibration)
    measure = char_measure(question, sources)
    first = assemble(question, bundles, BUDGET, measure=measure)
    baseline = assemble_provenance(question, bundles, BUDGET, baseline=first, measure=measure)
    return bundles, sources, first, baseline, measure


def augmented(model, question, state, batch):
    bundles, sources, first, baseline, measure = state
    ids = sorted(sources, key=lambda key: sources[key].sequence)
    texts = passages(sources, [(key,) for key in ids])
    scores, _ = model.score(question.text, texts, batch=batch, check=check_ram)
    values = {key: row["score"] for key, row in zip(ids, scores, strict=True)}
    return alternative(question, bundles, sources, first, baseline, measure, values)


def case(model, store, question, labels, ref, embeddings, calibration):
    cold, first = None, None
    runs = []
    with store.snapshot() as db:
        initial, cold = timed(lambda: core(store, db, question, calibration, embeddings))
        archived = parity(initial[0], initial[1], ref, question, labels)
        check_ram()
        for _ in range(5):
            base, base_time = timed(lambda: core(store, db, question, calibration, embeddings))
            check_ram()
            require(
                judge_pack(base[3], labels) == judge_pack(archived, labels),
                "Warm Compression parity differs",
            )

            def request(batch):
                state = core(store, db, question, calibration, embeddings)
                check_ram()
                _, scoring = timed(lambda: augmented(model, question, state, batch))
                return scoring

            added, combined = timed(lambda: request(BATCH))
            serial, combined_serial = timed(lambda: request(1))
            check_ram()
            result = {
                "baseline": base_time,
                "augmented": combined,
                "assessment": added,
                "serial_assessment": serial,
                "serial_augmented": combined_serial,
            }
            if first is None:
                first = result
            else:
                runs.append(result)
    return {
        "candidates": len(initial[1]),
        "cold_baseline": cold,
        "first_augmented": first,
        "warm": runs,
    }


def main():
    require((OUT / "dev.json").exists(), "Complete the relevance pilot and development first")
    files = [
        OUT / "growth.json",
        OUT / "protocol.json",
        Path(__file__),
        Path("src/llm_memory_lab/minilm.json"),
    ]
    signature = fixed(
        OUT / "indexed-protocol.json",
        {
            "inputs": {p.name: digest(p) for p in files},
            "repeats": "First indexed baseline, then one first augmented and four warm requests",
            "capacity": 96,
        },
    )
    _, data, catalogue, _, selection = load_inputs()
    calibration = selection["calibration"]["individual"]
    frozen, _ = pins()
    wanted = {(r["family"], r["variant"]): r for r in read(OUT / "growth.json").values()}
    output = OUT / "indexed-growth.json"
    if output.exists():
        saved = read(output)
        require(saved["protocol"] == signature, "Growth protocol differs")
        if saved.get("complete"):
            return
    else:
        saved = {"protocol": signature, "rows": []}
    done = {(x["family"], x["variant"]) for x in saved["rows"]}
    baseline_rss = rss()
    started = perf_counter()
    embedder, load_embed = timed(lambda: BatchEncoder(CachedModelBatches(), capacity=96))
    check_ram()
    model, load_cross = timed(CrossEncoder)
    check_ram()
    saved["models"] = {
        "initial_rss_bytes": baseline_rss,
        "embedder": load_embed,
        "cross": load_cross,
    }
    for f, v, messages, q, labels in histories("synthetic", wanted.keys() - done, data, catalogue):
        spec = wanted[f, v]
        require(len(messages) == spec["size"], "Unexpected indexed history size")
        ref = archive("synthetic", f, v, frozen)
        with open_store(OUT, embedder, len(messages)) as store:
            _, indexing = timed(lambda: store.ingest(messages))
            check_ram()
            row = case(model, store, q, labels, ref, embedder, calibration)
            require(row["candidates"] == spec["pool"], "Full indexed pool changed")
        saved["rows"].append(spec | row | {"indexing": indexing})
        write_json(output, saved, pretty=True)
        print("Indexed growth", len(messages), row["candidates"], flush=True)
    require(len(saved["rows"]) == len(wanted), "Missing growth histories")
    saved["complete"] = True
    saved["peak_bytes"] = peak()
    saved["wall_seconds"] = perf_counter() - started
    write_json(output, saved, pretty=True)


if __name__ == "__main__":
    main()
