"""Verify the shortened stock packing path against native Qwen and unchanged Compression."""

import argparse
import shutil
import sqlite3
from contextlib import closing
from pathlib import Path
from statistics import median
from tempfile import TemporaryDirectory
from time import perf_counter

from llm_memory_lab.memory import Source
from llm_memory_lab.store import Message
from research.context_repair.tools.count_only_qwen import DEFAULT, CountOnlyCapacity
from research.context_repair.tools.token_cache import CachedCapacity
from research.context_selection.data import digest, read, write
from research.context_selection_phase2.live import retrieve_rows

from .bounded_runtime import FastStockRuntime
from .data import OUT
from .engine import Runtime, candidates
from .evaluate import CALIBRATION
from .profile_episode_repairs import EPISODE_PROMPTS
from .profile_paired_25k import variants


def run(source, calibration, native, capacity, questions):
    with TemporaryDirectory(dir=OUT) as temp:
        path = Path(temp) / source.name
        shutil.copyfile(source, path)
        shutil.copyfile(source.with_suffix(".tokens.sqlite3"), path.with_suffix(".tokens.sqlite3"))
        with FastStockRuntime(path, token_capacity=capacity) as engine:
            engine.index_token_parts()
            for i, text in enumerate(questions):
                question = Message(f"stock-audit-{i}", "stock-audit", "", "user", text)
                with engine.store.snapshot() as db, engine.encoder.request(question):
                    bundles, pool, *_ = candidates(db, question, engine.encoder, calibration, {})
                    started = perf_counter()
                    expected = Runtime.compression_stocks(engine, question, bundles, pool,
                                                          capacity, "token")[1]
                    standard_ms = (perf_counter() - started) * 1000
                    started = perf_counter()
                    observed = engine.compression_stocks(question, bundles, pool, capacity,
                                                         "token")[1]
                    short_ms = (perf_counter() - started) * 1000
                    native_result = Runtime.compression_stocks(engine, question, bundles, pool,
                                                               native, "token")[1]
                    a, b = (meter.exact(question, pool, observed) for meter in (native, capacity))
                    yield {
                        "query_number": i,
                        "same_ordered_ids": observed == expected == native_result,
                        "same_exact_count": a == b and b <= capacity.limit, "tokens": a,
                        "standard_ms": standard_ms, "shortened_ms": short_ms,
                    }
                if (i + 1) % 5 == 0:
                    print("stock parity", i + 1, flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--profile", type=Path)
    args = parser.parse_args()
    if args.output.exists():
        parser.error("Choose a fresh output path")
    source = OUT / "scale/natural.sqlite3"
    if args.profile is not None:
        profile = read(args.profile)
        if profile["arm"] != "matched-tokens":
            parser.error("Provide the matched-token profile")
        native = CachedCapacity()
        measured = []
        with closing(sqlite3.connect(source.resolve().as_uri() + "?mode=ro", uri=True)) as db:
            for row in profile["rows"]:
                question = Message(**row["question"])
                ordered = row["original_ids"]
                found = retrieve_rows(db, (), ordered)
                pool = {m.id: Source(i, m) for i, m in found.items()}
                actual = native.exact(question, pool, ordered)
                if actual != row["cost"] or actual > native.limit:
                    raise ValueError(f"Native Qwen count differs for {question.id}")
                measured.append({"id": question.id, "tokens": actual})
        write(args.output, {"profile": str(args.profile), "profile_sha256": digest(args.profile),
                            "verified": len(measured), "records": measured,
                            "answering_calls": 0})
        print("Native Qwen matched", len(measured), "profile contexts", flush=True)
        return
    capacity = CountOnlyCapacity(DEFAULT.with_name("qwen-count-only-mapped"))
    calibration = read(CALIBRATION)["calibration"]["individual"]
    records = list(run(source, calibration, CachedCapacity(), capacity,
                       [*variants()[:24], *EPISODE_PROMPTS]))
    summary = {
        "queries": len(records),
        "exact_matches": sum(r["same_ordered_ids"] and r["same_exact_count"] for r in records),
        "standard_packing_median_ms": median(r["standard_ms"] for r in records),
        "shortened_packing_median_ms": median(r["shortened_ms"] for r in records),
    }
    write(args.output, {"summary": summary, "records": records, "answering_calls": 0})
    if summary["exact_matches"] != len(records):
        raise ValueError("Stock policy or exact Qwen count changed")
    print(summary, flush=True)


if __name__ == "__main__":
    main()
