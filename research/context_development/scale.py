"""Index and measure a resumable 25,000-distinct natural conversation history."""

import argparse
from itertools import islice
from time import perf_counter

import numpy as np

from llm_memory_lab.store import MemoryBlocked, Message
from research.context_evidence_set.data import TOPICAL, article_exclusions
from research.context_evidence_set.evaluate import CALIBRATION
from research.context_interaction.data import original
from research.context_repair.tools.compact_tokenizer import CompactCapacity
from research.context_selection.data import digest, read, write
from research.context_selection.profile import measured, metrics, resource
from research.context_selector.audit import load_constructor

from .data import OUT, key
from .engine import Runtime

SIZE = 25_000
ORIGINALS = (
    Message(
        "profile-original",
        "profile-museum",
        "2026-08-04",
        "user",
        "The museum banquet citrus pickup at Gable Warehouse was booked for 6 PM Tuesday.",
    ),
    Message(
        "profile-other",
        "profile-festival",
        "2026-08-14",
        "user",
        "The festival citrus pickup at Gable Warehouse is booked for 8 PM Tuesday.",
    ),
)
CORRECTION = Message(
    "profile-correction",
    "profile-museum",
    "2026-08-16",
    "user",
    "Gable moved the museum banquet citrus pickup from 6 PM to 11 AM Tuesday.",
    reply_to="profile-original",
)
QUERIES = (
    "What is the updated museum banquet citrus pickup time at Gable Warehouse?",
    "What was the original museum banquet pickup time, and what did it move to?",
    "When is the citrus order for the festival due at Gable Warehouse?",
    "What was the earlier time for the museum citrus collection?",
    "Contrast the new museum pickup time with the festival pickup time.",
)
BARRIER = Message("profile-barrier", "profile-request", "", "user", "Check the resource barrier.")
LEGACY_BARRIER_ID = "natural-scale-4"


def public_stream():
    roster = {
        c["family"] for s in ("fit", "development", "held-out") for c in read(OUT / f"{s}.json")
    }
    roster.update(article_exclusions())
    raw = read(TOPICAL)
    observed = set()
    for cid in sorted(raw, key=key):
        if raw[cid]["article_url"] in roster:
            continue
        for m in original(raw, cid):
            if m["text"] in observed:
                continue
            observed.add(m["text"])
            yield Message(**m)


def size(engine):
    with engine.store.snapshot() as db:
        return db.execute("SELECT count(*) FROM messages").fetchone()[0]


def prepare():
    data = OUT / "scale"
    data.mkdir(parents=True, exist_ok=True)
    target = data / "natural-25000.json"
    frozen = list(islice(public_stream(), SIZE - len(ORIGINALS)))
    frozen.extend(ORIGINALS)
    if len(frozen) != SIZE or len({m.text for m in frozen}) != SIZE:
        raise ValueError("Could not produce the 25,000-distinct-original profile")
    lock = {
        "source_release": digest(TOPICAL),
        "source_ids": [m.id for m in frozen],
        "exact_unique_texts": len(frozen),
        "source_conversations": len({m.conversation_id for m in frozen}),
    }
    if target.exists() and read(target) != lock:
        raise ValueError("Natural profile inputs changed")
    if not target.exists():
        write(target, lock)
        write(data / "natural-originals.json", [vars(m) for m in frozen])
    print("Registered natural-scale profile", lock["source_conversations"], "conversations")


def main(trained, characters, cached, compact, focused, unified=False):
    data = OUT / "scale"
    target = data / "natural-25000.json"
    lock = read(target)
    begin = perf_counter()
    if len(lock["source_ids"]) != SIZE or lock["exact_unique_texts"] != SIZE:
        raise ValueError("Profile originals do not match the pinned roster")
    profile = "focused" if focused else "compact" if compact else "trained" if trained else "stock"
    if unified:
        profile = "unified"
    if characters:
        profile += "-character-only"
    if cached:
        profile += "-cached"
    profiles = OUT / f"natural-25000-{profile}.json"
    constructor = load_constructor()
    cal = read(CALIBRATION)["calibration"]["individual"]
    lookup, tokenizer = (None, None) if characters else measured(CompactCapacity)
    if trained or compact:
        from .evaluate import launch
        from .selector import Edits, Model, exchange
        from .train import CONTRAST_MODEL, MODEL

        model = Model.load(CONTRAST_MODEL if compact else MODEL)
    else:
        model = None
    unified_heads = None
    unified_semantic = None
    if unified:
        from .semantic_features import SemanticFeatures
        from .unified import Heads

        unified_heads = Heads.load()
        unified_semantic = SemanticFeatures(data / "natural-25000-semantic-texts.npz")
    if compact:
        from research.context_selection_phase2.construct import build

        from .compact import COMPACT_MODEL, FOCUS_MODEL, select

        weight = FOCUS_MODEL if focused else COMPACT_MODEL
        receipt = OUT / ("focused-receipt.json" if focused else "compact-receipt.json")
        compact_model = Model.load(weight)
        if digest(weight) != read(receipt)["weights"]:
            raise ValueError("Compact profiling artifact changed")
    else:
        compact_model = None
    # Allow 32 MiB for resident source packets while measuring the full system.
    runtime, startup = measured(
        lambda: Runtime(data / "natural.sqlite3", packet_cache_bytes=32 * 1024**2 if cached else 0)
    )
    with runtime as engine:
        n = size(engine)
        with engine.store.snapshot() as db:
            indexed = [r[0] for r in db.execute("SELECT id FROM messages ORDER BY sequence")]
        prefix = [*lock["source_ids"], CORRECTION.id]
        marker = indexed[len(prefix) :]
        if indexed[: len(prefix)] != prefix[:n] or marker not in (
            [],
            [BARRIER.id],
            [LEGACY_BARRIER_ID],
        ):
            raise ValueError("Persistent resource profile does not match the registration")

        def ingest():
            if n >= SIZE:
                return
            frozen = [Message(**m) for m in read(data / "natural-originals.json")]
            if (
                list(lock["source_ids"]) != [m.id for m in frozen]
                or len({m.text for m in frozen}) != SIZE
            ):
                raise ValueError("Profile originals changed")
            for i in range(n, SIZE, 512):
                engine.extend(frozen[i : i + 512])
                if (i - n) // 512 % 8 == 0:
                    print("Natural profile indexed", min(i + 512, SIZE), "of", SIZE, flush=True)

        _, index = measured(ingest)
        if n <= SIZE:
            _, append = measured(lambda: engine.extend([CORRECTION]))
        else:
            append = None
        samples = []
        for j, text in enumerate(QUERIES):
            question = Message(f"natural-benchmark-{j}", "profile-request", "", "user", text)
            expected, reference = measured(lambda: engine.compression(question, cal))

            def stock(frame, bank, base, full):
                result = {
                    "routed": len(frame.history),
                    "stock": base,
                    "update_immediately_visible": CORRECTION.id in frame.ids,
                }
                if unified_heads is not None:
                    from research.context_selection.engine import CAP

                    from .unified import apply_case, prepare

                    started = perf_counter()
                    prepared = prepare(
                        frame,
                        bank,
                        base,
                        frame.price,
                        CAP,
                        unified_semantic,
                        unified_heads,
                        candidate_limit=64,
                    )
                    if prepared.options:
                        priority = (
                            0.4 * prepared.witness
                            + 0.2 * prepared.complete
                            + 0.4 * prepared.sem
                        )
                        accept = np.maximum(prepared.witness, prepared.sem)
                        chosen, detail = apply_case(
                            prepared,
                            unified_heads,
                            unified_semantic,
                            frame.price,
                            CAP,
                            mode="witness",
                            max_edits=8,
                            gate_threshold=0.75,
                            protect_threshold=0.50,
                            verify=False,
                            safe_gate=0.0,
                            priority_scores=priority,
                            accept_scores=accept,
                            old_protect=False,
                        )
                    else:
                        chosen, detail = prepared.stock, {}
                    result["selected"] = [frame.history[i].id for i in sorted(chosen)]
                    result["model_ms"] = (perf_counter() - started) * 1000
                    result["gate"] = detail.get("gate")
                    result["tested_edits"] = detail.get("assessed", 0)
                    result["update_delivered"] = CORRECTION.id in result["selected"]
                    return result
                if model is not None:
                    if characters:
                        started = perf_counter()
                        edits = Edits(frame, bank)
                        if compact_model is None:
                            chosen, _ = exchange(edits, model, base)
                        else:
                            from research.context_selection.engine import CAP

                            options = build(frame, constructor, base)[0]
                            chosen, _, checked = select(
                                edits,
                                compact_model,
                                base,
                                frame.price,
                                CAP,
                                options,
                                focused=focused,
                            )
                            result["tested_edits"] = checked
                        result["selected"] = [frame.history[i].id for i in sorted(chosen)]
                        result["model_ms"] = (perf_counter() - started) * 1000
                    else:
                        decisions, timing = launch(
                            frame,
                            bank,
                            base,
                            full,
                            model,
                            lookup,
                            constructor,
                            compact=compact_model,
                            compact_focus=focused,
                        )
                        result["selected"] = decisions["characters"]["selected"]
                        result["model_ms"] = timing
                    result["update_delivered"] = CORRECTION.id in result["selected"]
                return result

            (revision, stage), speed = measured(
                lambda: engine.request(question, constructor, cal, lookup, stock, matched=False)
            )
            if expected != revision["stock"]:
                raise ValueError("Stock expansion optimization differs from Compression")
            samples.append(
                revision | {"stages": stage, "resource": speed, "compression": reference}
            )
        if marker:
            baseline = OUT / "natural-25000-before-batching.json"
            blocked = read(baseline if baseline.exists() else OUT / "natural-25000-stock.json")[
                "barrier"
            ]
        else:
            engine.store._start_answer(BARRIER)
            try:
                engine.request(question, constructor, cal, lookup, stock, matched=False)
            except MemoryBlocked:
                blocked = True
            else:
                blocked = False
            finally:
                engine.store._finish_answer(BARRIER.id, None, {})
        check = {
            "workload": digest(target),
            "index": index,
            "indexing_resumed_from": n,
            "prior_barrier_marker": marker,
            "append": append,
            "tokenizer": tokenizer,
            "startup": startup,
            "requests": samples,
            "wall_ms": metrics([r["resource"]["ms"] for r in samples]),
            "peak": resource(),
            "elapsed_s": perf_counter() - begin,
            "barrier": blocked,
            "cpu_provider": engine.encoder.encoder.providers,
            "answering_calls": 0,
            "character_only": characters,
            "cached_packets": len(engine.encoder.indexed_packets) if cached else 0,
            "cached_packet_bytes": engine.encoder.packet_bytes if cached else 0,
        }
        write(profiles, check)
        print("Natural profile", check["wall_ms"], check["peak"], flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--prepare", action="store_true")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--trained", action="store_true")
    mode.add_argument("--compact", action="store_true")
    mode.add_argument("--focused", action="store_true")
    mode.add_argument("--unified", action="store_true")
    parser.add_argument("--characters", action="store_true")
    parser.add_argument("--cached-packets", action="store_true")
    args = parser.parse_args()
    if args.prepare:
        prepare()
    else:
        main(
            args.trained,
            args.characters,
            args.cached_packets,
            args.compact or args.focused,
            args.focused,
            args.unified,
        )
