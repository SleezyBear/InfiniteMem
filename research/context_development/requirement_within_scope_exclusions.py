"""Certify other-field literal replies within verified source conversations."""

from collections import Counter

from research.context_selection.data import digest, read

from . import state_supervision as sgd
from .counterfactual_data import source_inputs, write_new
from .counterfactual_deep_training import roster
from .requirement_binding_training import OUTPUT
from .requirement_verified_slots import SOURCE


def other_field_replies(dialogue, service):
    """Require a typed adjacent request plus a verbatim single-field response."""
    turns = dialogue["turns"]
    for i, (parent, turn) in enumerate(zip(turns, turns[1:]), 1):
        if (parent["speaker"], turn["speaker"]) != ("SYSTEM", "USER"):
            continue
        fields = {
            span["slot"] for frame in turn["frames"] if frame["service"] == service
            for span in frame["slots"]
            if turn["utterance"][span["start"]:span["exclusive_end"]].strip()
            == turn["utterance"].strip()
        }
        if len(fields) != 1:
            continue
        field, = fields
        if any(action["act"] == "REQUEST" and action["slot"] == field
               for frame in parent["frames"] if frame["service"] == service
               for action in frame["actions"]):
            yield i, field


def run():
    rows, _, _, _, inherited = roster()
    verified = read(SOURCE)
    if verified["fitting_case_ids_sha256"] != inherited["fit_case_ids_sha256"]:
        raise ValueError("The typed source bindings belong to a different fitting roster")
    dialogues, _, release_pins = source_inputs("train")
    if release_pins != verified["source_release_sha256"]:
        raise ValueError("The original publisher training release differs")
    sources, certified, counts = {}, {}, Counter()
    for row in rows:
        case = row["case_id"]
        alternatives = verified["bindings"].get(case)
        if not alternatives:
            continue
        primary = row["source_dialogues"][0]
        if primary not in sources:
            sources[primary] = dict(other_field_replies(dialogues[primary], row["source_service"]))
        needed_fields = {
            requirement["requirement"] for plan in alternatives for requirement in plan
        }
        targets = set().union(*map(set, row["accepted_selections"]))
        original = sgd.originals(dialogues[primary])
        present = {m["id"]: m for m in row["history"]}
        outside = []
        for i, field in sources[primary].items():
            utterance, parent = original[i], original[i - 1]
            if field in needed_fields or utterance["id"] in targets:
                continue
            if present.get(utterance["id"]) == utterance and present.get(parent["id"]) == parent:
                outside.append({"id": utterance["id"], "parent": parent["id"], "field": field})
        if outside:
            certified[case] = outside
            counts[row["status"]] += len(outside)
    write_new(OUTPUT / "verified-within-scope-exclusions.json", {
        "typed_bindings_sha256": digest(SOURCE), "release_sha256": release_pins,
        "fitting_case_ids_sha256": inherited["fit_case_ids_sha256"],
        "counts": dict(counts), "exclusions": certified, "answering_calls": 0,
    })


if __name__ == "__main__":
    run()
