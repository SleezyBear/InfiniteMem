"""Confirm fresh encoder parity on cases where the frozen rules change retrieval."""

from time import perf_counter

from .external import write_json
from .iteration8 import read
from .iteration8_checkpoint3 import case_path, histories
from .iteration8_runner import BatchEncoder, CachedModelBatches, open_store
from .iteration8_thresholds import enumerate_candidates
from .iteration9_eval import positions
from .iteration9_scoring import original_channels
from .iteration10 import load_inputs, require
from .iteration10_admission import configurations
from .iteration10_experiment import LARGE, ROOT, frozen_protocol, measured, peak, roster

PARAPHRASE = ("1199dd18e6a2ed6714623d453840fde8", "paraphrase-0")


def receipt(case):
    return read(case_path(ROOT / "cases", "synthetic", *case))


def saved_volume(case):
    policies = receipt(case)["results"]
    return policies["control"]["seeds"] - policies["A"]["seeds"]


def fresh_case(case, messages, question, labels, calibration, freeze):
    archived = receipt(case)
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
                {name: getattr(candidates, name) for name in ("bm25", "anchors", "semantic")}
            )
            start = perf_counter()
            selected, _ = configurations(
                channels, calibration, freeze["width_ratio"], freeze["repetition_share"]
            )
            scoring_ms = (perf_counter() - start) * 1000
            index_bytes = (
                db.execute("PRAGMA page_count").fetchone()[0]
                * db.execute("PRAGMA page_size").fetchone()[0]
            )
            _, irrelevant = positions(messages, labels)
            results = {}
            for name, ids in selected.items():
                result = measured(db, question, labels, ids, {}, irrelevant)
                reference = archived["results"][name]
                results[name] = {
                    "parity": result["seeds"] == reference["seeds"]
                    and all(result[s] == reference[s] for s in ("unrestricted", "packed")),
                    "seeds": result["seeds"],
                    "expanded": result["unrestricted"]["sources"],
                    "expansion_ms": result["expansion_ms"],
                    "packing_and_measurement_ms": result["packing_and_measurement_ms"],
                    "peak_working_set_bytes": peak(),
                }
    return {
        "family": case[0],
        "variant": case[1],
        "history": len(messages),
        "fold": archived["fold"],
        "preparation_ms": preparation_ms,
        "discovery_ms": discovery_ms,
        "scoring_ms": scoring_ms,
        "sqlite_logical_bytes": index_bytes,
        "policies": results,
    }


def main():
    previous, data, catalogue, _, selection = load_inputs()
    freeze, pin = frozen_protocol()
    wanted = {PARAPHRASE}
    for fold in ("dev", "validation"):
        require(read(ROOT / f"run-{fold}.json")["freeze"] == pin, "Fold signature differs")
        large = sorted(case for case in roster(previous, fold, "synthetic") if case[1] == LARGE)
        most_reduced = max(large, key=saved_volume)
        require(saved_volume(most_reduced) > 0, "No triggered large case in fold")
        wanted.add(most_reduced)
    outcomes = []
    for key, variant, messages, question, labels in histories("synthetic", wanted, data, catalogue):
        current = fresh_case(
            (key, variant),
            messages,
            question,
            labels,
            selection["calibration"]["individual"],
            freeze,
        )
        outcomes.append(current)
        all_match = all(p["parity"] for p in current["policies"].values())
        print(current["fold"], variant, "fresh rule-trigger parity", all_match, flush=True)
    require(len(outcomes) == len(wanted), "Missing rule-trigger profile")
    result = {"freeze": pin, "cases": outcomes, "peak_working_set_bytes": peak()}
    write_json(ROOT / "fresh-triggered.json", result, pretty=True)


if __name__ == "__main__":
    main()
