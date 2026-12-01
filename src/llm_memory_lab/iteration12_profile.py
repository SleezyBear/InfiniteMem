"""Fresh serial retrieval measurements on the frozen Iteration 12 policies."""

from time import perf_counter

from .assembly import assemble_provenance, available_sources
from .external import write_json
from .iteration8 import digest, read
from .iteration8_checkpoint3 import case_path, histories
from .iteration8_runner import BatchEncoder, CachedModelBatches, open_store
from .iteration8_thresholds import enumerate_candidates, expand
from .iteration9_scoring import original_channels
from .iteration10 import load_inputs, require
from .iteration10_admission import CUTOFF, corrected_scores, ranked
from .iteration10_experiment import peak
from .iteration11_rules import compression_boundaries, original_admission
from .iteration12 import char_measure, judge_pack
from .iteration12_packing import pack_rescue
from .iteration12_trace import BUDGET, OUT, REGRESSIONS

GROWTH = (
    "0f6be2b8fdaf10d52fd46415183f0a38",
    "191ecf8f01396e5bd3364abbb7b5bfd0",
    "36e345fe9d74a44e27855b78458abd4a",
    "470b946bfa1b47d35a80dea813434710",
)


def elapsed(start):
    return (perf_counter() - start) * 1000


def selected_orders(channels, calibration):
    start = perf_counter()
    scores, control = original_admission(channels, calibration)
    fused_ms = elapsed(start)
    start = perf_counter()
    boundary = compression_boundaries(channels, scores, control)["compression"]
    primary = control[:boundary]
    compression_ms = elapsed(start)
    start = perf_counter()
    corrected = corrected_scores(channels, calibration, scores)
    rescues = [seq for seq in ranked(scores) if scores[seq] < CUTOFF <= corrected[seq]]
    combined = primary + rescues
    return {"control": control, "compress": primary, "corrected": combined}, {
        "fusion_admission_ms": fused_ms,
        "compression_ms": compression_ms,
        "rescue_admission_ms": elapsed(start),
    }


def measure_policy(db, question, labels, name, order, primary, selected, incumbent, archive):
    start = perf_counter()
    bundles, _ = expand(db, order, True, {})
    expansion_ms = elapsed(start)
    start = perf_counter()
    sources = available_sources(bundles)
    kwargs = {"measure": char_measure(question, sources)}
    if name == "corrected":
        packed = pack_rescue(
            question, bundles, BUDGET, primary, selected, incumbent=incumbent, **kwargs
        )
    else:
        packed = assemble_provenance(question, bundles, BUDGET, **kwargs)
    packing_ms = elapsed(start)
    archived_name = selected if name == "corrected" else name
    archive_scope = archive["preparing"]["rescue" if name == "corrected" else name]
    require(
        len(order) == archive_scope["seeds"] and len(sources) == archive_scope["pre"]["sources"],
        "Fresh retrieval size differs",
    )
    packed_archive = (
        archive["control_packed"] if name == "control" else archive["packed"][archived_name]
    )
    require(
        judge_pack(packed, labels) == packed_archive, f"Fresh packing parity differs for {name}"
    )
    return {
        "expansion_ms": expansion_ms,
        "assembly_ms": packing_ms,
        "seeds": len(order),
        "sources": len(sources),
        "peak_working_set_bytes": peak(),
    }, packed


def profile_case(key, variant, hist, calibration, selected, protocol):
    messages, question, labels = hist
    archive = read(case_path(OUT / "cases", "synthetic", key, variant))
    require(archive["protocol"] == protocol, "Profile case ancestry differs")
    start = perf_counter()
    encoder = BatchEncoder(CachedModelBatches(), capacity=96)
    encoder_ms = elapsed(start)
    with open_store(OUT, encoder, len(messages)) as store:
        store.ingest(messages)
        preparation_ms = elapsed(start)
        with store.snapshot() as db:
            start = perf_counter()
            candidates = enumerate_candidates(store, db, question)
            channels = original_channels(
                {n: getattr(candidates, n) for n in ("bm25", "anchors", "semantic")}
            )
            discovery_ms = elapsed(start)
            orders, scores = selected_orders(channels, calibration)
            policy_timings = {}
            incumbent = None
            for name, order in orders.items():
                times, packed = measure_policy(
                    db,
                    question,
                    labels,
                    name,
                    order,
                    len(orders["compress"]),
                    selected,
                    incumbent,
                    archive,
                )
                if name == "compress":
                    incumbent = packed
                    # The correction without rescue takes the stock path by design.
                    require(
                        judge_pack(packed, labels) == archive["packed"]["corrected-no-rescue"],
                        "No-rescue correction parity differs",
                    )
                admission = scores["fusion_admission_ms"]
                if name != "control":
                    admission += scores["compression_ms"]
                if name == "corrected":
                    admission += scores["rescue_admission_ms"]
                pack_total = times["expansion_ms"] + times["assembly_ms"]
                if (
                    name == "corrected"
                    and selected == "incumbent"
                    and orders[name] != orders["compress"]
                ):
                    pack_total += policy_timings["compress"]["retrieval_and_packing_ms"]
                policy_timings[name] = times | {
                    "admission_ms": admission,
                    "retrieval_and_packing_ms": pack_total,
                    "full_path_ms": preparation_ms + discovery_ms + admission + pack_total,
                }
            sqlite_bytes = (
                db.execute("PRAGMA page_count").fetchone()[0]
                * db.execute("PRAGMA page_size").fetchone()[0]
            )
    return {
        "family": key,
        "variant": variant,
        "history": len(messages),
        "fold": archive["fold"],
        "encoder_construction_ms": encoder_ms,
        "preparation_ms": preparation_ms,
        "discovery_ms": discovery_ms,
        "channels_ms": candidates.milliseconds,
        "semantic_candidates": len(candidates.semantic),
        "scoring": scores,
        "policies": policy_timings,
        "sqlite_logical_bytes": sqlite_bytes,
    }


def main():
    _, data, catalogue, _, selection = load_inputs()
    freeze = read(OUT / "freeze.json")
    require(
        read(OUT / "run-validation.json")["protocol"] == freeze["protocol"],
        "Complete validation required",
    )
    wanted = {(k, f"growth-{size}") for k in GROWTH for size in (250, 2500, 25000)}
    wanted |= REGRESSIONS["synthetic"] | {("1199dd18e6a2ed6714623d453840fde8", "paraphrase-0")}
    rows = []
    for key, variant, *hist in histories("synthetic", wanted, data, catalogue):
        rows.append(
            profile_case(
                key,
                variant,
                hist,
                selection["calibration"]["individual"],
                freeze["selected"],
                freeze["protocol"],
            )
        )
        print("Fresh parity", rows[-1]["fold"], variant, flush=True)
    require(len(rows) == len(wanted), "Missing fresh cases")
    write_json(
        OUT / "fresh.json",
        {"freeze": digest(OUT / "freeze.json"), "cases": rows, "peak_working_set_bytes": peak()},
        pretty=True,
    )


if __name__ == "__main__":
    main()
