"""Restore typed source witnesses from the archived counterfactual fitting compiler."""

from collections import Counter, defaultdict
from pathlib import Path

from research.context_selection.data import digest, read

from . import state_supervision as sgd
from .counterfactual_data import (
    independent_witnesses,
    literal,
    requested_slots,
    source_inputs,
    source_variants,
    write_new,
)
from .counterfactual_deep_training import roster
from .requirement_binding_training import OUTPUT
from .requirement_supervision import explicit_bindings, references

VERIFICATION = "quoted user span; published slot state; unique source scope"
SOURCE = OUTPUT / "verified-published-slot-bindings.json"


def annotate(record, compiled, source, original, service, audit):
    if any(record[key] != compiled[key] for key in (
        "history", "question", "status", "accepted_selections", "required_facts",
        "supporting_originals", "source_row", "source_dialogues",
    )):
        raise ValueError("A restored requirement must reproduce the archived fitting record")
    indices, anchor, parents = independent_witnesses(source, original, service, audit)
    turns = original["turns"]
    stem = f"sgd:{original['dialogue_id']}:"
    fact_labels = set(record["required_facts"])
    support_labels = set(record["supporting_originals"])
    requirements = []
    for slot, witness in zip(requested_slots(source), source["witness_quotes"], strict=True):
        index, = (i for i in indices if literal(turns[i]["utterance"], witness))
        fact = f"{stem}{index}"
        if fact not in fact_labels:
            if record["status"] == "insufficient":
                requirements.append({"requirement": slot, "availability": "unavailable"})
            continue
        support = {f"{stem}{anchor}"}
        if index in parents:
            support.add(f"{stem}{parents[index]}")
        support = sorted((support & support_labels) - {fact})
        requirements.append({
            "requirement": slot, "availability": "available", "facts": [fact],
            "support": support, "dependencies": [[source, fact] for source in support],
        })
    explicit_bindings(record | {"requirement_bindings": [requirements]}, references(record))
    return [requirements]


def build():
    rows, _, _, _, inherited = roster()
    wanted = defaultdict(dict)
    for row in rows:
        if (row.get("verification") == VERIFICATION and not row.get("distinction")
                and row["status"] != "no_history_needed"):
            wanted[tuple(row["source_dialogues"])][row["case_id"]] = row
    dialogues, schema, pins = source_inputs("train")
    audit, labels, statuses = Counter(), {}, Counter()
    for (identity, distractor), targets in wanted.items():
        original, other = dialogues[identity], dialogues[distractor]
        service, = original["services"]
        family = next(iter(targets.values()))["family"]
        for source in sgd.new_rows(original, other, schema, "fit", audit, verified=True):
            examples, _ = source_variants(source, original, family, service, True, audit)
            for compiled in examples:
                case = compiled["case_id"]
                if case not in targets:
                    continue
                row = targets.pop(case)
                labels[case] = annotate(row, compiled, source, original, service, audit)
                statuses[row["status"]] += 1
    if any(wanted.values()):
        raise ValueError(f"Failed to reproduce {sum(map(len, wanted.values()))} archived records")
    write_new(SOURCE, {
        "fitting_case_ids_sha256": inherited["fit_case_ids_sha256"],
        "source_release_sha256": pins, "bindings": labels, "statuses": dict(statuses),
        "compiler_sha256": digest(Path(__file__)), "answering_calls": 0,
    })


def restore(rows, inherited):
    data = read(SOURCE)
    if data["fitting_case_ids_sha256"] != inherited["fit_case_ids_sha256"]:
        raise ValueError("The archived requirement witnesses belong to a different fitting roster")
    by_id = {row["case_id"]: i for i, row in enumerate(rows)}
    for case, labels in data["bindings"].items():
        position = by_id[case]
        row = rows[position]
        if "requirement_bindings" in row:
            raise ValueError("A restored source witness conflicts with existing supervision")
        rows[position] = row | {"requirement_bindings": labels}
    return digest(SOURCE), len(data["bindings"])


if __name__ == "__main__":
    build()
