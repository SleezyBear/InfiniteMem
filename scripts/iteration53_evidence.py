"""Normalize archived reviewer turn positions after retrieval choices are fixed."""

from iteration29_run import save
from iteration46_run import Review, delivery
from iteration47 import read_exact
from iteration53 import O45, O47, O52, OUT, historical_cases, key, labels_from
from iteration53_wire import Wire

from llm_memory_lab.iteration8 import digest, read
from llm_memory_lab.iteration10 import require
from llm_memory_lab.memory import Assembly, Source
from llm_memory_lab.store import Message


def read_corrected(path, corrections, scope=None):
    row = read(path)
    if scope and scope["case"] == row["id"]:
        require(digest(path) == scope["source_receipt"], "Attribution scope receipt changed")
        row["arms"].update(scope["arms"])
        row["wire_init_ms"] = scope["wire_init_ms"]
        row["examples"].update(scope["examples"])
    if correction := corrections.get(row["id"]):
        require(digest(path) == correction["source_receipt"], "Corrected receipt changed")
        for name, values in correction["arms"].items():
            row["arms"][name].update(values)
        row["missing_original_fit"] = correction["missing_original_fit"]
        row["examples"].update(correction["examples"])
    return row


def main():
    roster = read(O52 / "protocol.json")["case_roster"]
    archives, targets = historical_cases(roster)
    targets = {key(t): t for t in targets.values()}
    evidence = read(O45 / "analysis-source-evidence.json")
    parity = read(O47 / "summary.json")["case_receipts"]
    reviewed = Review()
    out = {}
    for case in roster:
        if key(case) not in archives:
            continue
        original = archives[key(case)]
        schema = original["evaluation_only"]
        path = OUT / "cases" / f"{case['id']}.json"
        expected = read_exact(O47 / "cases", case["id"], parity)["outcomes"]["compression"]
        row = read(path)
        if not any(isinstance(i, int) for g in schema["groups"] for i in g):
            require(
                row["arms"]["A"]["groups"] == expected["groups"],
                "Non-indexed A result differs from its original evidence receipt",
            )
            continue
        known = evidence[case["iteration45_id"]]
        groups = [g["registered_units"] for g in known["groups"]]
        messages = [Message(**m) for m in original["turns"]]
        by_id = {m.id: m for m in messages}
        sessions = schema["sessions"]
        converted = [
            sorted(
                {sessions[messages[i - 1].id] if sessions else messages[i - 1].id for i in group}
            )
            for group in schema["groups"]
        ]
        require(converted == groups, "Reviewer indices differ from registered source groups")
        labels = labels_from(schema | {"groups": groups})
        notes = reviewed.get(case, messages, labels)
        if target := targets.get(key(case)):
            for mid, item in target["source_labels"].items():
                kind = {
                    "essential_support": "support",
                    "useful_background": "background",
                    "irrelevant": "irrelevant",
                    "essential": "direct",
                }.get(item["label"])
                if kind:
                    notes[kind].add(mid)
            notes["dependencies"].update(map(tuple, target["reviewed_dependencies"]))
        outcomes = {}
        for name, condition in row["arms"].items():
            chosen = [by_id[mid] for mid in condition["original_ids"]]
            updated = delivery(
                Assembly(chosen, "", condition["chars"], 0, [], False, []), labels, notes
            )
            require(
                updated["original_ids"] == condition["original_ids"],
                "Evaluator-only correction changed delivery",
            )
            outcomes[name] = updated
        require(outcomes["A"]["groups"] == expected["groups"], "Evidence correction differs")
        pool = {m.id: Source(i, m) for i, m in enumerate(messages, 1) if m.id in original["pool"]}
        wire = Wire(Message(**original["question"]), pool)
        fixed = set(outcomes["A"]["original_ids"])
        missing = (notes["direct"] & pool.keys()) - fixed
        out[row["id"]] = {
            "source_receipt": digest(path),
            "arms": outcomes,
            "missing_original_fit": {k: wire.fits(fixed | {k}) for k in sorted(missing)},
            "examples": {k: by_id[k].text for k in sorted(missing)},
        }
    require(len(out) == 16, "Unexpected number of locator-based evaluation rows")
    save(
        OUT / "evidence-correction.json",
        {
            "cause": "Reviewed source manifest stores ordinal positions, unlike native labels.",
            "original_messages_or_selection_changed": 0,
            "receipts": out,
        },
    )


if __name__ == "__main__":
    main()
