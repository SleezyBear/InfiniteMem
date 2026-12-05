"""Measure observable patterns in the already delivered additions."""

from collections import Counter, defaultdict
from pathlib import Path

from iteration29_run import save
from iteration53 import O52, historical_cases, key
from iteration53_evidence import read_corrected

from llm_memory_lab.iteration8 import read
from llm_memory_lab.iteration8_checkpoint3 import histories
from llm_memory_lab.iteration10 import load_inputs, require
from llm_memory_lab.store import Message

OUT = Path("outputs/iteration54")
P53 = OUT.parent / "iteration53"


def patterns(case, messages, row):
    by_id = {m.id: m for m in messages}
    d = row["arms"]["D"]
    base = set(row["arms"]["A"]["original_ids"])
    retained = set(d["original_ids"])
    add = retained - base
    fields = Counter()
    examples = {}
    seen = set()
    protected_parent = {by_id[k].reply_to for k in retained if by_id[k].reply_to}
    groups = {k for arm in row["arms"].values() for k in arm["direct"]}
    for mid in [*row["arms"]["A"]["original_ids"], *(k for k in d["original_ids"] if k in add)]:
        m = by_id[mid]
        identity = m.role, m.conversation_id, m.timestamp, m.text
        if mid in add:
            status = next(
                (
                    name
                    for name in ("irrelevant", "direct", "support", "background", "separate")
                    if mid in d[name]
                ),
                "unreviewed",
            )
            condition = {
                "exact_text_role_conversation_time": identity in seen,
                "exact_repeat_with_nonempty_timestamp": identity in seen and bool(m.timestamp),
                "literal_authored_blank_layout": "from another venue." in m.text
                and "It is a blank layout and gives no instruction for our work." in m.text,
            }
            for label, matched in condition.items():
                if matched:
                    fields[label, status] += 1
                    fields[label, "reply_parent"] += mid in protected_parent
                    fields[label, "known_direct_any_arm"] += mid in groups
                    if label not in examples:
                        examples[label] = {"case": case["id"], "original": vars(m)}
        seen.add(identity)
    return fields, examples


def main():
    eligible = {r["id"]: r for r in read(O52 / "protocol.json")["case_roster"]}
    natural, _ = historical_cases(eligible.values())
    amend = read(P53 / "evidence-correction.json")["receipts"]
    scope = read(P53 / "attribution-scope-correction.json")
    _, data, catalogue, _, _ = load_inputs()
    work = {}
    totals, example = defaultdict(Counter), defaultdict(dict)
    for path in (OUT / "expansion-cases").glob("*.json"):
        case = eligible[path.stem]
        row = read_corrected(P53 / "cases" / path.name, amend, scope)
        if case["track"] == "synthetic":
            work[key(case)] = case, row
        else:
            messages = [Message(**m) for m in natural[key(case)]["turns"]]
            counts, found = patterns(case, messages, row)
            totals[case["corpus"]].update(counts)
            example[case["corpus"]].update(found)
    for fam, var, messages, _, _ in histories("synthetic", set(work), data, catalogue):
        case, row = work.pop((fam, var))
        counts, found = patterns(case, messages, row)
        totals["synthetic"].update(counts)
        example["synthetic"].update(found)
    require(not work, "Unmatched fixture")
    save(
        OUT / "observable-pattern-audit.json",
        {
            "totals": {
                part: {"|".join(k): v for k, v in sums.items()} for part, sums in totals.items()
            },
            "examples": example,
            "method": "Audit literal patterns in frozen deliveries.",
        },
    )


if __name__ == "__main__":
    main()
