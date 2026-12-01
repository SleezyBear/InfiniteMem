"""Fresh model-backed parity and resource checks for Iteration 14."""

from time import perf_counter

from .external import write_json
from .iteration8 import digest, read
from .iteration8_checkpoint3 import case_path, histories
from .iteration8_runner import BatchEncoder, CachedModelBatches, open_store
from .iteration8_thresholds import enumerate_candidates
from .iteration9_scoring import original_channels
from .iteration10 import load_inputs, require
from .iteration10_experiment import peak
from .iteration13 import archive, pins
from .iteration14 import run_packing
from .iteration14_audit import OUT

GROWTH = "0f6be2b8fdaf10d52fd46415183f0a38"


def examples(rule):
    wanted = {(GROWTH, f"growth-{n}") for n in (250, 2500, 25000)}
    cases = [read(p) for p in sorted((OUT / "cases" / "synthetic").glob("*.json"))]
    for change in ("gained", "lost"):
        affected = [r for r in cases if r["diffs"][rule][change]]
        if affected:
            row = max(affected, key=lambda r: len(r["diffs"][rule][change]))
            wanted.add((row["family"], row["variant"]))
    wanted.add(("666148cdb00a4a1982efc5a524166394", "similar-500"))
    return wanted


def fresh_case(key, variant, hist, calibration, decision, freeze):
    messages, question, labels = hist
    archive12 = archive("synthetic", key, variant, decision)
    archive14 = read(case_path(OUT / "cases", "synthetic", key, variant))
    require(archive14["protocol"] == freeze["protocol"], "Fresh scope not frozen")
    start = perf_counter()
    encoder = BatchEncoder(CachedModelBatches(), capacity=96)
    rule = freeze["selected"]
    with open_store(OUT, encoder, len(messages)) as store:
        store.ingest(messages)
        preparation = (perf_counter() - start) * 1000
        with store.snapshot() as db:
            candidates = enumerate_candidates(store, db, question)
            channels = original_channels(
                {n: getattr(candidates, n) for n in ("bm25", "anchors", "semantic")}
            )
            packs, fallback = run_packing(
                db,
                question,
                labels,
                channels,
                calibration,
                (rule,),
                archive12["preparing"]["rescue"],
            )
            elapsed = (perf_counter() - start) * 1000
            require(
                packs["tiered"] == archive12["packed"][decision["selected"]]
                and packs[rule] == archive14["packs"][rule],
                "Fresh policy outcomes differ",
            )
            common = elapsed - sum(fallback.values())
            sqlite = (
                db.execute("PRAGMA page_count").fetchone()[0]
                * db.execute("PRAGMA page_size").fetchone()[0]
            )
    return {
        "family": key,
        "variant": variant,
        "history": len(messages),
        "prep_ms": preparation,
        "fallback_ms": fallback,
        "full_path_ms": {n: common + ms for n, ms in fallback.items()},
        "sqlite_logical_bytes": sqlite,
    }


def main():
    _, data, catalogue, _, selection = load_inputs()
    calibration = selection["calibration"]["individual"]
    decision, _ = pins()
    freeze = read(OUT / "freeze.json")
    require(
        read(OUT / "run-validation.json")["protocol"] == freeze["protocol"], "Full replay required"
    )
    wanted = examples(freeze["selected"])
    rows = []
    for key, variant, *hist in histories("synthetic", wanted, data, catalogue):
        rows.append(fresh_case(key, variant, hist, calibration, decision, freeze))
        print("Fresh parity", variant, flush=True)
    require(len(rows) == len(wanted), "Incomplete fresh inventory")
    write_json(
        OUT / "fresh.json",
        {"cases": rows, "freeze": digest(OUT / "freeze.json"), "peak_working_set_bytes": peak()},
        pretty=True,
    )


if __name__ == "__main__":
    main()
