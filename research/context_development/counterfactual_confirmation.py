"""Freeze unused public dialogue families with independently phrased requests."""

import argparse
import json
from collections import Counter

from research.context_selection.data import digest, read

from . import counterfactual_data as data
from . import state_supervision as sgd

SHARDS = {
    "dialogues_003.json": "5915cea36b77de920fbd66569333db2395626ec465ba23e2f0caa77fba2e5dae",
    "dialogues_009.json": "92479f0285dcb5db0d50f51b27a86aa0368a62214c575ad5cdd74299372fa71f",
    "dialogues_018.json": "debc2d37540a4cebb1ff0e1a0b14eb55accd55071c21dbb2c2624bf978d82d3a",
}


def independently_phrase(row, service):
    question = row["question"]["text"]
    topic = sgd.DOMAIN[service.split("_")[0]]
    marker = question.split(" request with ", 1)[-1].split(", what", 1)[0]
    fields = " and ".join(s.replace("_", " ") for s in data.requested_slots(row))
    if "historical" in row["tags"]:
        return f"Earlier, on the {topic} tied to {marker}, which {fields} did I start out with?"
    if "correction" in row["tags"]:
        return f"Go back to the {topic} tied to {marker}. Which {fields} did I end up giving?"
    return (
        f"I'm checking what I told you about the {topic} tied to {marker}. "
        f"What did I say for {fields} by the end of that discussion?"
    )


def transcript_identity(dialogue):
    return data.key(*(sgd.identity(turn["utterance"]) for turn in dialogue["turns"]))


def build():
    raw = {}
    current, schema, _ = data.source_inputs("dev")
    fit, _, _ = data.source_inputs("train")
    earlier = {transcript_identity(d) for d in (*current.values(), *fit.values())}
    for name, expected in SHARDS.items():
        source = data.DESTINATION / ("new-development-" + name)
        if digest(source) != expected:
            raise ValueError(f"Confirmation source differs: {source.name}")
        for transcript in read(source):
            identity = transcript["dialogue_id"]
            if transcript_identity(transcript) in earlier or identity in current:
                raise ValueError(f"Confirmation reuses an earlier source dialogue: {identity}")
            if identity in raw:
                raise ValueError(f"Repeated confirmation source ID: {identity}")
            raw[identity] = transcript
    review = Counter()
    candidates = {}
    for family, service, first, second in data.pairs(raw, set()):
        for primary, donor in ((first, second), (second, first)):
            for row in sgd.new_rows(primary, donor, schema, "fit", review, verified=True):
                scoped = row["question"] | {"text": independently_phrase(row, service)}
                variants, _ = data.source_variants(
                    row | {"question": scoped}, primary, family, service, False, review,
                    preserve_question=True,
                )
                for case in variants:
                    case_id = case["case_id"]
                    previous = candidates.get(case_id)
                    if previous is None:
                        candidates[case_id] = case
                    elif previous["accepted_selections"] != case["accepted_selections"]:
                        previous["quarantine"] = True
                        review["conflicting_duplicate_labels"] += 1
    cases = [row for row in candidates.values() if not row.get("quarantine")]
    if not cases:
        raise ValueError("No newly verified confirmation cases")
    return cases, dict(review)


if __name__ == "__main__":
    arg = argparse.ArgumentParser(description=__doc__)
    arg.add_argument("--commit", action="store_true")
    args = arg.parse_args()
    cases, review = build()
    manifest = {
        "source_release": sgd.REVISION,
        "source_sha256": SHARDS,
        "results": data.report(cases, []),
        "rejected": review,
        "separation": "new official development shards, disjoint source texts and dev IDs",
        "synthetic_training_variants": 0,
        "answering_calls": 0,
    }
    if args.commit:
        roster = data.DESTINATION / "additional-natural-history-confirmation.json"
        data.write_new(roster, {"cases": cases})
        manifest["roster_sha256"] = digest(roster)
        data.write_new(data.DESTINATION / "additional-confirmation-receipt.json", manifest)
    print(json.dumps(manifest, indent=2), flush=True)
