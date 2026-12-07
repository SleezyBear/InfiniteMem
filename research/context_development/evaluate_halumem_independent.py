"""Open and evaluate the frozen HaluMem independent split once."""

import json
import shutil
import sqlite3
from contextlib import closing
from pathlib import Path

from research.context_development.data import OUT
from research.context_development.evaluate import score
from research.context_development.halumem import (
    cases_for,
    load,
    sample,
    split_users,
)
from research.context_development.semantic_features import SemanticFeatures
from research.context_development.semantic_selector import select_case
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
    freeze = json.loads((OUT / "halumem-freeze.json").read_text(encoding="utf-8"))
    for group in ("models", "code"):
        for name, record in freeze[group].items():
            path = Path(record["path"])
            if not path.exists() or digest(path) != record["sha256"]:
                raise ValueError(f"Frozen {group} artifact changed: {name}")
    return freeze


def independent_cases():
    data = load()
    _, independent = split_users(data)
    cases = []
    for user in data:
        if user["uuid"] in independent:
            cases.extend(cases_for(user, "independent", max_session=10))
    return sample(cases, 120)


def main():
    freeze = freeze_check()
    cases = independent_cases()
    if len(cases) != 120:
        raise ValueError(f"Independent sample has {len(cases)} cases, expected 120")
    write(OUT / "halumem-independent.json", cases)
    capacity = CompactCapacity()
    semantic = SemanticFeatures(OUT / "diagnostics" / "halumem-semantic-independent.npz")
    diag = OUT / "diagnostics"
    words = diag / "halumem-independent-tokens.sqlite3"
    pooled = diag / "halumem-independent-pooled.sqlite3"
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
        for number, case in enumerate(cases, 1):
            frame = frame_for(case, cache)
            stock = [m["id"] for m in case["history"][:20] if m["id"] in frame.ids]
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

                selected = select_case(frame, semantic, stock, count, limit)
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
    semantic.save()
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
    write(OUT / "halumem-independent-sel5-results.json", payload)
    print(totals, flush=True)


if __name__ == "__main__":
    main()
