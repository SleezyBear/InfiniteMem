"""Verify when a requested value needs the preceding assistant's question."""

import argparse
import json
from collections import Counter

from research.context_selection.data import digest

from . import counterfactual_data as data
from . import state_supervision as sgd


def predecessor(utterances, index, service, slot):
    if index == 0 or utterances[index - 1]["speaker"] != "SYSTEM":
        return None
    offered = {
        action["slot"]
        for frame in utterances[index - 1]["frames"] if frame["service"] == service
        for action in frame["actions"]
        if action["act"] == "REQUEST"
    }
    return index - 1 if offered == {slot} else None


def linked_variants(row, dialogue, family, service, audit):
    slots = data.requested_slots(row)
    if len(slots) != 2:
        return
    verification = data.independent_witnesses(row, dialogue, service, audit)
    if verification is None:
        return
    selected, anchor, existing_dependencies = verification
    turns = dialogue["turns"]
    name = dialogue["dialogue_id"]
    stem = f"sgd:{name}:"
    history = sorted(row["history"], key=lambda message: message["conversation_id"])
    for slot, value in zip(slots, row["witness_quotes"], strict=True):
        index, = (i for i in selected if data.literal(turns[i]["utterance"], value))
        if index == anchor:
            audit["reply_also_identifies_the_event"] += 1
            continue
        parent = predecessor(turns, index, service, slot)
        if parent is None:
            audit["no_unambiguous_source_request"] += 1
            continue
        original_id = f"{stem}{index}"
        old = next(message for message in history if message["id"] == original_id)
        parent_id = f"{stem}{parent}"
        if not any(message["id"] == parent_id and message["role"] == "assistant"
                   for message in history):
            raise ValueError("The original supporting prompt is absent")
        older = {f"{stem}{i}" for i in selected if i != index}
        support = {f"{stem}{parent_index}" for i, parent_index in existing_dependencies.items()
                   if i != index}
        explicit_id = f"{original_id}:explicit-{slot}"
        bare_id = original_id if sgd.identity(old["text"]) == sgd.identity(value) else (
            f"{original_id}:bare-{slot}"
        )
        target = slot.replace("_", " ")
        styles = (
            f"The {target} is {value}.",
            f"I gave {value} as the {target}.",
            f"For the {target}, I want {value}.",
        )
        utterance = styles[int(data.key(name, slot, value)[:8], 16) % len(styles)]
        explicit = old | {"id": explicit_id, "text": utterance}
        bare = old if bare_id == original_id else old | {"id": bare_id, "text": f"{value}."}
        compiled = []
        question = "Use what I said in that conversation. " + row["question"]["text"]
        for replacement, required_parent in ((explicit, set()), (bare, {parent_id})):
            substitute = [replacement if message["id"] == original_id else message
                          for message in history]
            case = data.item(
                row, family, service, "sufficient", question, substitute,
                older | {replacement["id"]}, f"{stem}{anchor}", support | required_parent,
                synthetic=True,
            )
            case["verification"] = (
                "published state and literal value; unique typed request in the preceding turn; "
                "only the verified response is rewritten"
            )
            compiled.append(case)
        links = []
        data.add_pair(
            links, *compiled, "same_question_changed_support", [(explicit_id, bare_id)]
        )
        if len(links) != 1 or parent_id not in links[0]["became_necessary"]:
            raise ValueError("The comparison did not introduce a verified dependency")
        canonical = (name, slot, index)
        yield canonical, compiled, links[0]


def build():
    raw, schema, pins = data.source_inputs("train")
    rows, edges, seen = {}, [], set()
    audit = Counter()
    for family, service, left, right in data.pairs(raw, set()):
        for primary, donor in ((left, right), (right, left)):
            for row in sgd.new_rows(primary, donor, schema, "fit", audit, verified=True):
                for key, candidates, edge in linked_variants(row, primary, family, service, audit):
                    if key in seen:
                        continue
                    case_ids = {case["case_id"] for case in candidates}
                    if len(case_ids) != 2 or rows.keys() & case_ids:
                        raise ValueError("Repeated counterfactual support request")
                    seen.add(key)
                    rows.update((case["case_id"], case) for case in candidates)
                    edges.append(edge)
    if not rows:
        raise ValueError("No source-verifiable supporting contrast remained")
    return list(rows.values()), edges, pins, dict(audit)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--commit", action="store_true")
    args = parser.parse_args()
    rows, edges, pins, audit = build()
    existing = data.read(data.DESTINATION / "fit.json")
    assignments = {row["case_id"]: row["accepted_selections"] for row in existing["cases"]}
    repeated = sum(row["case_id"] in assignments for row in rows)
    if any(
        assignments.get(row["case_id"], row["accepted_selections"]) != row["accepted_selections"]
        for row in rows
    ):
        raise ValueError("A supplemental example disagrees with an existing reference")
    manifest = {
        "source_sha256": pins,
        "result": data.report(rows, edges),
        "unchanged_requests_already_in_core": repeated,
        "new_requests_relative_to_core": len(rows) - repeated,
        "verification_exclusions": audit,
        "scope": "training-only synthetic variants of verified native slot replies",
        "answering_calls": 0,
    }
    if args.commit:
        destination = data.DESTINATION / "support-counterfactual-supplement.json"
        data.write_new(destination, {"cases": rows, "pairs": edges})
        manifest["sha256"] = digest(destination)
        receipt = data.DESTINATION / "support-counterfactual-supplement-receipt.json"
        data.write_new(receipt, manifest)
    print(json.dumps(manifest, indent=2), flush=True)
