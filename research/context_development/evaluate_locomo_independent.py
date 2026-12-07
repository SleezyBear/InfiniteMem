"""Open and evaluate the frozen natural-conversation independent split once."""

import json
import shutil
import sqlite3
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory

from llm_memory_lab.store import Message
from research.context_development.data import OUT
from research.context_development.evaluate import CALIBRATION, load_constructor, score
from research.context_development.locomo import cases_for, load, sample_cases, samples
from research.context_development.locomo_selector import select_case
from research.context_interaction.model import cards
from research.context_interaction.tokens import TokenMemory
from research.context_repair.runtime import Runtime, sessions, source_map
from research.context_repair.tools.compact_tokenizer import CompactCapacity
from research.context_selection.data import digest, write
from research.context_selection.engine import CAP
from research.context_selection.profile import resource
from research.context_selection.train import Cache
from research.context_selection_phase2.train import frame_for


def freeze_check():
    freeze = json.loads((OUT / "locomo-freeze.json").read_text(encoding="utf-8"))
    for group in ("models", "code", "data"):
        for name, record in freeze[group].items():
            expected = record.get("sha256") if isinstance(record, dict) else record
            path = Path(record["path"]) if isinstance(record, dict) else Path(name)
            if not path.exists() or digest(path) != expected:
                raise ValueError(f"Frozen {group} artifact changed: {name}")
    return freeze


def independent_cases(limit=120):
    data = load()
    _, independent = samples(data)
    cases = []
    for conversation in data:
        if conversation["sample_id"] in independent:
            cases.extend(cases_for(conversation, "independent"))
    return sample_cases(cases, limit)


def main():
    freeze = freeze_check()
    cases = independent_cases()
    write(OUT / "locomo-independent.json", cases)
    constructor = load_constructor()
    calibration = json.loads(Path(CALIBRATION).read_text(encoding="utf-8"))["calibration"][
        "individual"
    ]
    capacity = CompactCapacity()
    diag = OUT / "diagnostics"
    words = diag / "locomo-independent-tokens.sqlite3"
    pooled = diag / "locomo-independent-pooled.sqlite3"
    for source, target in (
        (OUT / "compact-tokens.sqlite3", words),
        (OUT / "compact-pooled.sqlite3", pooled),
    ):
        if not target.exists():
            shutil.copy2(source, target)
    records = []
    with closing(sqlite3.connect(words)) as tdb, closing(sqlite3.connect(pooled)) as pdb:
        packets = TokenMemory(tdb)
        cache = Cache(pdb, packets)
        for items in sessions(cases, set()):
            with (
                TemporaryDirectory(dir=OUT) as root,
                Runtime(Path(root) / "memory.sqlite3") as engine,
            ):
                engine.extend([Message(**m) for m in items[0]["history"]])
                for case in items:
                    question = Message(**case["question"])
                    captured = {}

                    def capture(frame, bank, base, full, captured=captured):
                        captured["base"] = base
                        captured["full"] = full
                        return {}, {}

                    engine.request(question, constructor, calibration, capacity, capture)
                    frame = frame_for(case, cache)
                    bank = cards(packets, frame.question, frame.history, ("token",))["token"]
                    for arm, stock in (
                        ("characters", captured["base"]),
                        ("matched-tokens", captured["full"]),
                    ):
                        if arm == "characters":
                            count = frame.price
                            limit = CAP
                        else:
                            meter = capacity.meter(frame.question, source_map(frame))
                            limit = capacity.limit

                            def count(group, meter=meter):
                                return meter.count(frame.history[i].id for i in group)

                        selected, moves, _ = select_case(frame, bank, stock, count, limit)
                        ids = [frame.history[i].id for i in sorted(selected)]
                        outcome = {
                            "stock": stock,
                            "selected": ids,
                            "moves": moves,
                            "pool": [m.id for m in frame.history],
                            "contextual_assessments": 0,
                        }
                        result = score(case, outcome)
                        result["all_evidence_complete"] = all(
                            set(group) <= set(ids) for group in case["groups"]
                        )
                        records.append(
                            {
                                "id": case["case_id"],
                                "family": case["family"],
                                "category": case["locomo_category"],
                                "arm": arm,
                                **result,
                            }
                        )
                    if len(records) % 10 == 0:
                        print("cases", len(records), flush=True)
    totals = {}
    for arm in ("characters", "matched-tokens"):
        subset = [r for r in records if r["arm"] == arm]
        totals[arm] = {
            "cases": len(subset),
            "before_complete": sum(int(r["before_complete"]) for r in subset),
            "complete": sum(int(r["complete"]) for r in subset),
            "gains": sum(int(r["gains"]) for r in subset),
            "losses": sum(int(r["losses"]) for r in subset),
            "all_evidence_complete": sum(int(r["all_evidence_complete"]) for r in subset),
            "candidate_has_witness": sum(int(r["candidate_has_witness"]) for r in subset),
        }
    payload = {
        "freeze": freeze,
        "totals": totals,
        "process_resource": resource(),
        "cases": records,
        "answering_calls": 0,
    }
    write(OUT / "locomo-independent-sel4-results.json", payload)
    print(totals, flush=True)


if __name__ == "__main__":
    main()
