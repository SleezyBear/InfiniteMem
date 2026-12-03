"""Prepare label-separated Set A prompts and retrieval references for Iteration 29."""

from dataclasses import asdict
from pathlib import Path

from checkpoint4_local.engine import single, store_for
from iteration22_perf import check_ram, timed
from iteration24 import original_inputs, sync_ingest
from iteration24_cohort import spec

from llm_memory_lab.iteration8 import digest, read
from llm_memory_lab.iteration8_runner import BatchEncoder, CachedModelBatches
from llm_memory_lab.iteration9 import fixed
from llm_memory_lab.iteration10 import load_inputs, require
from llm_memory_lab.iteration10_experiment import peak
from llm_memory_lab.iteration13 import archive, pins
from llm_memory_lab.store import Message

OUT = Path("outputs/iteration29")
OLD = Path("outputs/iteration28/protocol.json")
FRESH = {
    "07ad9c454baa1bd441e14cd6afaa3daf": (
        114,
        115,
        1,
        "direct",
        "Livestorm, chosen for analytics to track lead-generation metrics.",
    ),
    "02c0880cd51395e51304495743f325de": (
        48,
        117,
        2,
        "outdated",
        "Approved for Delivery after final managerial sign-off.",
    ),
    "0b1682f15ff19000f41c6c8bcef13a80": (
        130,
        131,
        2,
        "support",
        "Protect 7–10 AM for deep work and schedule meetings outside it.",
    ),
    "0191ed96c0d353119a494bebe134bdf0": (
        3,
        4,
        5,
        "direct",
        "Quick Weeknight Dinners, Batch-Prepped Lunches, Weekend/Flexible Meals.",
    ),
}
REMOVE = {
    "08d5912d2925a80d6c652aa14f6745e8",
    "08a8dce5729ee74f3e394bc3196cb5a9",
    "0ca01f684070b0b125e3f3f0d32ef1f6",
    "40988f8e3519331bfd33cbe1b7a98563",
}
NATURAL_ANSWERS = {
    "084ed2505be3532310bfcb4325f3d091": "VeriCore Analytics.",
    "0897f22ca3ddf7ae4445593ad0fc5a4a": "Cedar Ridge, Mount Rainier Prep and Willamette Valley.",
    "0d1909f094c8684cf6185f5e4cf8ea74": "Approximately 75 ounces a day.",
    "1730ff11ff2ca16c5a6baffb19fc9e16": "Increase expansion revenue by 10%.",
    "010d0c88d7d0cb8380a9ed49a1d0cc5d": "United Airlines, MileagePlus.",
    "09da4629e94b2494cec6be1f1f229e40": "Data drift.",
    "1b40a5fe5f86dc1f36fbe92cb3ec98d7": "Offer an option avoiding the migraine-triggering markers.",
    "172182718c51c50e220b41d2ed59537c": "A Lenovo ThinkPad.",
    "0c317f8b6ceaf4dfd06a09b593e28b59": "Self-paced online. The Monday class was cancelled.",
    "075f0e8530b5e4d7bc1e4ab098b8e9ae": "Suggest a low-cost activity replacing the shopping loop.",
    "078775c43e0ae47b5249df8d12b3d2bc": "Suggest an asynchronous, low-bandwidth activity.",
    "026f4c5da2398f6b531579d061976871": "6 PM.",
}
CONTROL_ANSWERS = {
    "dev": (
        "Briar Street Bakery.",
        "Ilana.",
        "Orla, 8:40 Tuesday.",
        "A washout closed the road to cars, but the shuttle was exempt.",
        "Alder Street side door.",
        "The booking reference is absent.",
        "Friday's recital room is unknown.",
        "Willow Deli, same time.",
        "43.",
        "Apple, banana, pear.",
        "Ask which branch or give the West Branch decision conditionally.",
    ),
    "validation": (
        "HF-204.",
        "Bottom drawer of the garage workbench.",
        "09:12 to Riverside, Nadia meets them.",
        "They blocked the lobby emergency exit signs.",
        "Mateo.",
        "The courier is unknown.",
        "Sunday's trail is unknown.",
        "9:05.",
        "Yes.",
        "Double it.",
        "Ask which conference or give the April booking conditionally.",
    ),
}


def fresh_case(row, messages, question, labels):
    family = row["family"]
    b, c, d, kind, answer = FRESH[family]
    require(labels.hits({messages[c - 1].id}), "Fresh candidate lacks Set A evidence label")
    require(not labels.hits({messages[d - 1].id}), "Fresh distractor is registered evidence")
    lookup = {str(i): asdict(messages[i - 1]) for i in sorted((b, c, d))}
    return {
        "id": family,
        "fold": "validation",
        "origin": "Set A",
        "fresh": True,
        "question": asdict(question),
        "kind": kind,
        "answer": answer,
        "turns": lookup,
        "inputs": {k: [lookup[str(i)]["id"]] for k, i in (("A", c), ("B", b), ("A-negative", d))},
    }


def rubric(row):
    b, c, d = (row["inputs"][x][0] for x in ("B", "A", "A-negative"))
    kind = row["kind"]
    if kind == "direct":
        return {"direct": [c], "unknown": [b], "irrelevant": [d], "ideal": [c]}
    if kind == "joint":
        return {"direct": [b, c], "irrelevant": [d], "ideal": [b, c]}
    if kind == "support":
        needed = [b, c] if row["origin"] == "controlled" else [c]
        return {"support": [c], "unknown": [b], "irrelevant": [d], "ideal": needed}
    if kind == "outdated":
        support = [b] if row["id"] == "02c0880cd51395e51304495743f325de" else []
        return {
            "direct": [c],
            "supersedes": [[c, b]],
            "support": support,
            "irrelevant": [d],
            "ideal": [*support, c],
        }
    if kind == "redundant":
        return {
            "direct": [b, c],
            "equivalent_alternatives": [[b], [c]],
            "irrelevant": [d],
            "ideal": [b],
        }
    if kind == "answer-in-background":
        return {"direct": [b], "irrelevant": [c, d], "ideal": [b]}
    if kind in {"wrong-experience", "insufficient"}:
        return {"irrelevant": [c, d], "unknown": [b], "ideal": [b]}
    if kind == "uncertain":
        return {"unknown": [b, c], "irrelevant": [d], "ideal": [b, c]}
    require(kind == "no-memory", "Unexpected judged role")
    return {"irrelevant": [b, c, d], "ideal": []}


def reference(history, question, boundaries, embedder, calibration):
    with store_for(OUT, False, embedder, len(history)) as store:
        _, index = timed(lambda: sync_ingest(store, history, boundaries))
        packed = {
            policy: asdict(single(store, question, calibration, policy))
            for policy in ("production", "compress")
        }
        check_ram()
    return packed, index


def item(row, history, question, boundaries, embedder, calibration):
    selected = rubric(row)
    kind = row["kind"]
    status = (
        "unnecessary"
        if kind == "no-memory"
        else "ambiguous"
        if kind == "uncertain"
        else "insufficient"
        if kind in {"insufficient", "wrong-experience"}
        else "sufficient"
    )
    lookup = {m.id: asdict(m) for m in history}
    candidate_ids = {row["inputs"][name][0] for name in ("A", "B", "A-negative")}
    require(candidate_ids <= lookup.keys(), "Candidate ID outside original prefix")
    for message in row["turns"].values():
        require(lookup[message["id"]] == message, "Original source differs from frozen review")
    packed, indexing = reference(history, question, boundaries, embedder, calibration)
    arms = {
        "A": [],
        "B": list(packed["compress"]["packed"]),
        "C": [m.id for m in history if m.id in candidate_ids],
        "E": [m.id for m in history if m.id in selected["ideal"]],
        "production": list(packed["production"]["packed"]),
    }
    included = set().union(*arms.values())
    public = {
        "id": row["id"],
        "question": asdict(question),
        "arms": arms,
        "messages": {k: v for k, v in lookup.items() if k in included},
    }
    review = {
        "id": row["id"],
        "kind": kind,
        "fold": row["fold"],
        "origin": row["origin"],
        "fresh": row.get("fresh", False),
        "status": status,
        "answer": row["answer"],
        **selected,
        "retrieval": packed,
        "indexing": indexing,
    }
    return public, review


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    require(not (OUT / "protocol.json").exists(), "Iteration 29 panel already prepared")
    old = read(OLD)
    rows = {r["id"]: dict(r) for r in old["cases"] if r["id"] not in REMOVE}
    for r in rows.values():
        if r["origin"] == "Set A":
            r["answer"] = NATURAL_ANSWERS[r["id"]]
        else:
            r["answer"] = CONTROL_ANSWERS[r["fold"]][int(r["id"].rsplit("-", 1)[1])]
    _, data, catalogue, _, selection = load_inputs()
    frozen, ancestry = pins()
    old_families = {r["id"] for r in old["cases"]}
    prior24 = read(Path("outputs/iteration24/roster.json"))
    prior27 = read(Path("outputs/iteration27/protocol.json"))
    old_families.update(r["family"] for r in read(Path("outputs/iteration22/cohort.json")))
    old_families.update(
        r["family"] for r in prior24["pilot"] + sum(prior24["relevance"].values(), [])
    )
    old_families.update(r["family"] for r in sum(prior27["roster"].values(), []))
    require(not old_families.intersection(FRESH), "Validation families were already used")
    specs = [
        spec("convomem", (key, key), frozen)
        for key in ({k for k, r in rows.items() if r["origin"] == "Set A"} | FRESH.keys())
    ]
    require(
        all(r["fold"] == "validation" for r in specs if r["family"] in FRESH),
        "Not a validation family",
    )
    embedder, loading = timed(lambda: BatchEncoder(CachedModelBatches(), capacity=96))
    require(embedder.encoder.providers == ["CPUExecutionProvider"], "Expected CPU embedding")
    calibration = selection["calibration"]["individual"]
    prepared = []
    for spec_row, history, question, labels, boundaries in original_inputs(specs, data, catalogue):
        key = spec_row["family"]
        row = fresh_case(spec_row, history, question, labels) if key in FRESH else rows[key]
        inputs, review = item(row, history, question, boundaries, embedder, calibration)
        saved = archive("convomem", key, key, frozen)["packed"]["compress"]
        delivery = review["retrieval"]["compress"]
        require(
            (
                len(delivery["packed"]),
                delivery["chars"],
                sorted(labels.hits(set(delivery["packed"]))),
            )
            == (saved["sources"], saved["chars"], saved["hits"]),
            "Compression reconstruction differs from its archived Set A reference",
        )
        prepared.append((inputs, review))
    for row in rows.values():
        if row["origin"] == "controlled":
            history = [
                Message(**value)
                for _, value in sorted(row["turns"].items(), key=lambda x: int(x[0]))
            ]
            prepared.append(
                item(
                    row, history, Message(**row["question"]), [len(history)], embedder, calibration
                )
            )
    prepared.sort(key=lambda pair: (pair[1]["fold"], pair[0]["id"]))
    require(len({p["id"] for p, _ in prepared}) == 38, "Incomplete or duplicated panel")
    require(sum(r["fresh"] for _, r in prepared) == 4, "Missing fresh validation families")
    require(
        all(sum(r["fold"] == fold for _, r in prepared) == 19 for fold in ("dev", "validation")),
        "Fold size differs",
    )
    fixed(OUT / "inputs.json", {"cases": [p for p, _ in prepared]})
    fixed(OUT / "rubric.json", {"cases": [r for _, r in prepared]})
    fixed(
        OUT / "protocol.json",
        {
            "inputs_sha256": digest(OUT / "inputs.json"),
            "rubric_sha256": digest(OUT / "rubric.json"),
            "implementation_sha256": digest(Path(__file__)),
            "input_ancestry": ancestry,
            "iteration28_sha256": digest(OLD),
            "embedding_load": loading,
            "prep_peak_bytes": peak(),
            "conversational_calls": 0,
            "conversational_status": "blocked: LM Studio unreachable",
        },
    )


if __name__ == "__main__":
    main()
