"""Persist genuine Compression stock contexts for fast, resumable offline work.

The expensive part of every evaluation is the unchanged runtime: retrieval,
scoring and both stock assemblies.  This fixture captures the exact stock IDs
and the exact candidate pool once per case so selectors can be compared against
genuine Compression without repeatedly rebuilding it.
"""

import argparse
import json
from collections import defaultdict
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter

from llm_memory_lab.store import Message
from research.context_development.data import OUT
from research.context_development.evaluate import CALIBRATION, load_constructor
from research.context_repair.runtime import Runtime
from research.context_repair.tools.compact_tokenizer import CompactCapacity
from research.context_selection.data import write


def fixture_path(name):
    return OUT / "fixtures" / f"{Path(name).stem}.jsonl"


def load_fixture(name):
    path = Path(name)
    if not path.exists():
        path = fixture_path(name)
    records = {}
    if path.exists():
        for line in path.read_text(encoding="utf-8").splitlines():
            if line.strip():
                record = json.loads(line)
                records[record["id"]] = record
    return records


def build(cases_path, output=None, limit=None, force=False, *, reuse_history=False):
    cases = json.loads(Path(cases_path).read_text(encoding="utf-8"))
    if limit:
        cases = cases[:limit]
    destination = Path(output) if output else fixture_path(cases_path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    existing = {}
    if destination.exists() and not force:
        for line in destination.read_text(encoding="utf-8").splitlines():
            if line.strip():
                record = json.loads(line)
                existing[record["id"]] = record
    capacity = CompactCapacity()
    constructor = load_constructor()
    calibration = json.loads(Path(CALIBRATION).read_text(encoding="utf-8"))["calibration"][
        "individual"
    ]
    pending = [c for c in cases if c["case_id"] not in existing]
    histories = defaultdict(list)
    for case in pending:
        messages = tuple(Message(**m) for m in case["history"])
        group = None if reuse_history else case["case_id"]
        histories[(group, messages)].append(case)
    with destination.open("a", encoding="utf-8") as stream:
        number = 0
        for (_, messages), family_cases in histories.items():
            indexing = perf_counter()
            with (
                TemporaryDirectory(dir=OUT) as root,
                Runtime(Path(root) / "memory.sqlite3") as engine,
            ):
                engine.extend(messages)
                index_ms = (perf_counter() - indexing) * 1000
                for case in family_cases:
                    number += 1
                    began = perf_counter()
                    captured = {}

                    def capture(frame, bank, base, full, captured=captured):
                        captured["base"] = list(base)
                        captured["full"] = list(full)
                        captured["pool"] = [m.id for m in frame.history]
                        return {}, {}

                    engine.request(
                        Message(**case["question"]), constructor, calibration, capacity, capture,
                    )
                    base = set(captured["base"])
                    record = {
                        "id": case["case_id"],
                        **captured,
                        "base_chars": sum(len(m.text) for m in messages if m.id in base),
                        "pool_size": len(captured["pool"]),
                        "elapsed_ms": (perf_counter() - began) * 1000 + index_ms,
                    }
                    index_ms = 0
                    stream.write(json.dumps(record) + "\n")
                    stream.flush()
                    existing[record["id"]] = record
                    if number % 5 == 0:
                        print(
                            "fixture", number, "of", len(pending),
                            "pool", record["pool_size"], "base", len(record["base"]), flush=True,
                        )
    write(
        destination.with_suffix(".meta.json"),
        {
            "cases": len(existing),
            "source": str(cases_path),
            "answering_calls": 0,
        },
    )
    return existing


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cases")
    parser.add_argument("--output", type=Path)
    parser.add_argument("--limit", type=int)
    parser.add_argument("--force", action="store_true")
    parser.add_argument("--reuse-history", action="store_true")
    args = parser.parse_args()
    records = build(
        args.cases, args.output, args.limit, args.force, reuse_history=args.reuse_history,
    )
    print("fixtures", len(records), flush=True)


if __name__ == "__main__":
    main()
