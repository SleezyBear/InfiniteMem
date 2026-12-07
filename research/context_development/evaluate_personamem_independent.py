"""Open the frozen PersonaMem independent personas and evaluate once."""

import json
import sqlite3
from contextlib import closing
from pathlib import Path

from research.context_development.data import OUT
from research.context_development.evaluate import score
from research.context_development.personamem_selector import select_case
from research.context_interaction.model import cards
from research.context_interaction.tokens import TokenMemory
from research.context_repair.runtime import source_map
from research.context_repair.tools.compact_tokenizer import CompactCapacity
from research.context_selection.data import digest, write
from research.context_selection.engine import CAP
from research.context_selection.profile import resource
from research.context_selection.train import Cache
from research.context_selection_phase2.train import frame_for
from research.context_selector.data import witnesses


def freeze_check():
    freeze = json.loads((OUT / "personamem-freeze.json").read_text(encoding="utf-8"))
    for group in ("models", "code", "data"):
        for name, record in freeze[group].items():
            path = Path(record["path"])
            if not path.exists() or digest(path) != record["sha256"]:
                raise ValueError(f"Frozen {group} artifact changed: {name}")
    return freeze


def main():
    freeze = freeze_check()
    cases = json.loads((OUT / "personamem-independent.json").read_text(encoding="utf-8"))
    if len(cases) != 120:
        raise ValueError(f"Independent sample has {len(cases)} cases")
    capacity = CompactCapacity()
    diag = OUT / "diagnostics"
    words = diag / "personamem-tokens.sqlite3"
    pooled = diag / "personamem-pooled.sqlite3"
    records = []
    with closing(sqlite3.connect(words)) as tdb, closing(sqlite3.connect(pooled)) as pdb:
        packets = TokenMemory(tdb)
        cache = Cache(pdb, packets)
        for number, case in enumerate(cases, 1):
            frame = frame_for(case, cache)
            bank = cards(packets, frame.question, frame.history, ("token",))["token"]
            stock = [m["id"] for m in case["history"][:5]]
            groups = [set(g) for g in witnesses(case)]
            for arm in ("characters", "matched-tokens"):
                if arm == "characters":
                    count = frame.price
                    limit = CAP
                else:
                    meter = capacity.meter(frame.question, source_map(frame))
                    limit = capacity.limit

                    def count(group, meter=meter):
                        return meter.count(frame.history[i].id for i in group)

                selected = select_case(frame, bank, stock, count, limit)
                ids = [frame.history[i].id for i in sorted(selected)]
                outcome = {
                    "stock": stock,
                    "selected": ids,
                    "moves": [],
                    "pool": [m.id for m in frame.history],
                    "contextual_assessments": 0,
                }
                result = score(case, outcome)
                result["all_evidence_complete"] = all(group <= set(ids) for group in groups)
                records.append(
                    {
                        "id": case["case_id"],
                        "family": case["family"],
                        "arm": arm,
                        **result,
                    }
                )
            if number % 10 == 0:
                print("cases", number, flush=True)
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
    write(OUT / "personamem-independent-sel6-results.json", payload)
    print(totals, flush=True)


if __name__ == "__main__":
    main()
