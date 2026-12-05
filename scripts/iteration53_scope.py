"""Replay one scoped attribution case without metadata from a reviewed reference."""

from iteration29_run import save
from iteration46_run import Review
from iteration47 import read_exact
from iteration53 import (
    O47,
    O52,
    OUT,
    archived_speakers,
    evaluate,
    historical_cases,
    key,
    labels_from,
    tokenizer,
)

from llm_memory_lab.iteration8 import digest, read
from llm_memory_lab.iteration10 import require
from llm_memory_lab.memory import Assembly, Bundle, Expansion, Source, _serialize
from llm_memory_lab.store import Message


def main():
    roster = read(O52 / "protocol.json")["case_roster"]
    scoped = read(O52 / "attribution-strata.json")["disagreements"]
    sources, targets = historical_cases(roster)
    cases = [r for r in roster if r["iteration45_id"] in scoped and key(r) in sources]
    require(len(cases) == 1, "Unexpected overlap with the retrospective attribution audit")
    case = cases[0]
    card = sources[key(case)]
    question = Message(**card["question"])
    messages = [Message(**raw) for raw in card["turns"]]
    pool = {m.id: Source(i, m) for i, m in enumerate(messages, 1) if m.id in card["pool"]}
    bundles = [
        Bundle(pool[seed], tuple(Expansion(pool[k], why) for k, why in edges), ())
        for seed, edges in card["bundles"]
    ]
    evidence, payload = _serialize(question, {k: pool[k] for k in card["baseline"]})
    baseline = Assembly(evidence, payload, len(payload), len(payload.encode()), [], False, [])
    labels = labels_from(card["evaluation_only"])
    notes = Review().get(case, messages, labels)
    target = next((t for t in targets.values() if key(t) == key(case)), None)
    if target:
        for mid, item in target["source_labels"].items():
            bucket = {
                "essential_support": "support",
                "useful_background": "background",
                "irrelevant": "irrelevant",
                "essential": "direct",
            }.get(item["label"])
            if bucket:
                notes[bucket].add(mid)
        notes["dependencies"].update(map(tuple, target["reviewed_dependencies"]))
    p47 = read(O47 / "summary.json")["case_receipts"]
    p52 = read(O52 / "summary.json")["receipt_sha256"]
    src = OUT / "cases" / f"{case['id']}.json"
    old = read(src)
    new = evaluate(
        case,
        messages,
        question,
        labels,
        bundles,
        pool,
        baseline,
        notes,
        read_exact(O47 / "cases", case["id"], p47)["outcomes"]["compression"],
        archived_speakers(case, baseline, p52, pool),
        tokenizer(),
        old["retrieval_replay_ms"],
    )
    require(
        all(new["arms"][arm]["original_ids"] == old["arms"][arm]["original_ids"] for arm in "ABC"),
        "The attribution correction changed a control",
    )
    require(
        not new["arms"]["D"]["attribution"] and not new["arms"]["E"]["attribution"],
        "Review-derived speaker metadata leaked",
    )
    save(
        OUT / "attribution-scope-correction.json",
        {
            "case": case["id"],
            "source_receipt": digest(src),
            "reason": "Operational provenance may use only the archived original B source map. "
            "A speaker witnessed in an evaluator-selected short reference is diagnostic.",
            "arms": {arm: new["arms"][arm] for arm in "DE"},
            "wire_init_ms": new["wire_init_ms"],
            "examples": new["examples"],
        },
    )


if __name__ == "__main__":
    main()
