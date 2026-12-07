"""Derive changed-slot evidence from exact published dialogue-state spans."""

import argparse
import re
from collections import Counter, defaultdict
from itertools import combinations

from llm_memory_lab.store import Message
from research.context_selection.data import digest, read, write
from research.context_selector.data import row, witnesses

from .data import OUT, key

SOURCE = OUT / "sgd-source"
REVISION = "e852981ae34990f4358979625854259302feaa78"
PINS = {
    "dev-001.json": "fe3a8ed9e160c15e20e7cfd16d03734b4473df0d3864f2ad687ea9eeee5eea52",
    "dev-schema.json": "8fee8b1211500a4a1fb071765150e3267d20148bcad72a22c04bb1fdcd649366",
    "LICENSE.txt": "71a43a169b52bb1b39510b65ec5b43b4bbb59196d449a835fe58b50af6a72742",
    "train-001.json": "5ce28a6e656bc88c1da29c983d243d5a81eb37de92698da3864d1cf02894ca24",
    "train-002.json": "56a06f9762593b27f5b34225de4ce37da5e83c9c5747e56bca2899f147d88b3e",
    "train-schema.json": "97b6c21673aa7e5c2d1ceef52aa35170c565223cdcbf33bb24c69739bda04a82",
}
EXPANDED_PINS = {
    "train-012.json": "483b09fc9ad3d5b7285d2e1bc44057f1286ea3e73d7ff191fcec5e1acb364412",
    "train-037.json": "6e6bd6787f30640305ce0dc1b1dac8fa3d9b53ab0dd28c224519ff727cea916f",
    "train-061.json": "1b1b9c6c8a8113f49e18998512f7d5fea2141be7bec48aac201f306586ac15ce",
    "train-098.json": "b08094174ff819f259ea64c199e8d3c5141006b11e00b428be21d5b7e452bc0b",
    "dev-010.json": "76d9ff1656e8cad2287cd5cd44bb8e18df0bd8cc7d3340543e1980b61241d3f8",
    "dev-015.json": "8d8d7b25c21e4a24ed5b3adf0310a66124496f6d3d9a962ca2e77a29eac0f51a",
}
DOMAIN = {
    "Buses": "bus trip",
    "Flights": "flight",
    "Hotels": "hotel booking",
    "Music": "music request",
    "Movies": "movie search",
    "Restaurants": "restaurant request",
    "RideSharing": "ride",
    "Services": "service appointment",
    "RentalCars": "rental car",
    "Events": "event search",
    "Calendar": "calendar event",
    "Trains": "train trip",
}


def identity(text):
    return " ".join(re.findall(r"\w+", text.casefold()))


def states(dialogue, service, fields, audit, verified=False):
    mapping = defaultdict(list)
    for i, turn in enumerate(dialogue["turns"]):
        if turn["speaker"] != "USER":
            continue
        for frame in turn["frames"]:
            if frame["service"] != service:
                continue
            active = frame["state"]["slot_values"]
            for span in frame["slots"]:
                slot = span["slot"]
                values = active.get(slot, ())
                if slot not in fields or not values or (not verified and len(values) != 1):
                    continue
                a, b = span["start"], span["exclusive_end"]
                utt = turn["utterance"]
                if not 0 <= a < b <= len(utt):
                    audit["invalid_span"] += 1
                    continue
                exact = utt[a:b]
                if identity(exact) not in {identity(v) for v in values} or not identity(exact):
                    audit["not_exact_user_state"] += 1
                    continue
                if not mapping[slot] or identity(mapping[slot][-1][1]) != identity(exact):
                    mapping[slot].append((i, exact))
    return mapping


def published(dialogue, service):
    timeline = defaultdict(list)
    for i, turn in enumerate(dialogue["turns"]):
        if turn["speaker"] != "USER":
            continue
        for frame in turn["frames"]:
            if frame["service"] == service:
                for name, value in frame["state"]["slot_values"].items():
                    if value:
                        timeline[name].append((i, set(map(identity, value))))
    return timeline


def originals(dialogue):
    family = "sgd:" + dialogue["dialogue_id"]
    return [
        vars(
            Message(
                f"{family}:{i}",
                family,
                f"2025-01-01T00:{i // 60:02d}:{i % 60:02d}Z",
                "user" if turn["speaker"] == "USER" else "assistant",
                turn["utterance"],
                "sgd-system-paraphrase" if turn["speaker"] == "SYSTEM" else None,
            )
        )
        for i, turn in enumerate(dialogue["turns"])
    ]


def new_rows(dialogue, other, schema, partition, audit, verified=False):
    (service,) = dialogue["services"]
    domain = DOMAIN[service.split("_")[0]]
    fields = {s["name"] for s in schema[service]["slots"] if not s["is_categorical"]}
    observed = states(dialogue, service, fields, audit, verified)
    donor = states(other, service, fields, audit, verified)
    timeline = published(dialogue, service) if verified else {}
    main = originals(dialogue)
    outsider = originals(other)
    family = "sgd-service:" + service
    cid = main[0]["conversation_id"]
    scenarios = []

    def published_matches(field, value, end):
        if not verified:
            return True
        if not timeline[field]:
            return False
        return identity(value) in timeline[field][-1 if end else 0][1]

    def grounded(excluded):
        for name, values in sorted(observed.items()):
            if name in excluded or len(values) != 1:
                continue
            index, anchor = values[0]
            term = identity(anchor)
            stable = published_matches(name, anchor, False) and published_matches(
                name, anchor, True
            )
            if (
                stable
                and len(term) > 3
                and not any(f" {term} " in f" {identity(message['text'])} " for message in outsider)
            ):
                return index, name.replace("_", " "), anchor
        return None

    for slot, points in observed.items():
        if len(points) < 2:
            continue
        (before, old_value), (after, new_value) = points[0], points[-1]
        old, new = identity(old_value), identity(new_value)
        if old == new or old in new or new in old:
            continue
        if verified and (
            not published_matches(slot, old_value, False)
            or not published_matches(slot, new_value, True)
            or timeline[slot][0][1] & timeline[slot][-1][1]
        ):
            audit["ambiguous_or_changed_after_exact_span"] += 1
            continue
        scope = grounded({slot})
        if scope is None:
            continue
        anchor, field_name, requested = scope
        field = slot.replace("_", " ")
        prefix = f"In the {domain} request with {field_name} {requested}"
        cases = [
            (f"{prefix}, what {field} did I first specify?", before, old_value, after),
            (f"{prefix}, what {field} did I ultimately specify?", after, new_value, before),
        ]
        for j, (q, witness, value, negative) in enumerate(cases):
            if f" {identity(value)} " in f" {identity(main[negative]['text'])} ":
                continue
            rival = [
                k
                for k, text in donor.get(slot, ())
                if identity(text) != identity(value)
                and f" {identity(value)} " not in f" {identity(outsider[k]['text'])} "
            ]
            evidence = dict(
                witness_quotes=[value],
                source_anchor={"id": main[anchor]["id"], "text": requested},
                tags=["historical" if j == 0 else "correction", "separate_experience"],
                distractors=[main[negative]["id"], *(outsider[k]["id"] for k in rival)],
            )
            scenarios.append((f"{slot}-{j}", q, [witness], anchor, evidence))
    for i, j in combinations(sorted(observed), 2):
        (first, val1), (last, val2) = observed[i][-1], observed[j][-1]
        if first == last or not (donor.get(i) and donor.get(j)):
            continue
        if identity(val1) == identity(val2):
            continue
        if not published_matches(i, val1, True) or not published_matches(j, val2, True):
            audit["unverified_final_slot_pair"] += 1
            continue
        scope = grounded({i, j})
        if scope is None:
            continue
        anchor, field_name, requested = scope
        q = (
            f"For the {domain} request with {field_name} {requested}, what were the final "
            f"{i.replace('_', ' ')} and {j.replace('_', ' ')}?"
        )
        rivals = [
            idx
            for field, val in ((i, val1), (j, val2))
            for idx, mention in donor[field]
            if identity(val) != identity(mention)
        ]
        if rivals:
            scenarios.append(
                (
                    f"{i}-{j}",
                    q,
                    [first, last],
                    anchor,
                    {
                        "witness_quotes": [val1, val2],
                        "source_anchor": {"id": main[anchor]["id"], "text": requested},
                        "tags": ["complementary", "separate_experience"],
                        "distractors": sorted({outsider[k]["id"] for k in rivals}),
                    },
                )
            )
    for kind, question, indices, anchor, annotations in scenarios:
        if not all(
            value in main[i]["text"]
            for i, value in zip(indices, annotations["witness_quotes"], strict=True)
        ):
            raise ValueError("A slot quote does not match the original source")
        if annotations["source_anchor"]["text"] not in main[anchor]["text"]:
            raise ValueError("The question's identifying detail is missing from the original")
        groups = [[main[i]["id"]] for i in dict.fromkeys([*indices, anchor])]
        annotations["distractors"] = [k for k in annotations["distractors"] if [k] not in groups]
        result = row(
            f"{cid}:{kind}",
            partition,
            family,
            "sgd-human-paraphrased-task",
            question,
            [*outsider, *main],
            groups,
            source_dialogues=[dialogue["dialogue_id"], other["dialogue_id"]],
            **annotations,
        )
        if not all(w <= {m["id"] for m in result["history"]} for w in witnesses(result)):
            raise ValueError("A reviewed state witness is unavailable")
        yield result


def main(expanded, verified):
    sources = PINS | EXPANDED_PINS if expanded else PINS
    label = "sgd-states-expanded" if expanded else "sgd-states"
    if verified:
        label += "-verified"
    if {p: digest(SOURCE / p) for p in sources} != sources:
        raise ValueError("The fixed Schema-Guided Dialogue inputs changed")
    audit = Counter()
    service_groups = {}
    definitions = {}
    for split in ("train", "dev"):
        definitions[split] = {s["service_name"]: s for s in read(SOURCE / f"{split}-schema.json")}
        groups = defaultdict(list)
        for filename in sorted(p for p in sources if p.startswith(f"{split}-0")):
            for d in read(SOURCE / filename):
                services = d["services"]
                if len(services) == 1 and services[0].split("_")[0] in DOMAIN:
                    groups[services[0]].append(d)
        service_groups[split] = groups
    # Use disjoint service families and source conversations, even when both
    # published shards represent the same task domain.
    shared = set(service_groups["train"]) & set(service_groups["dev"])
    reserved = {g for g in shared if key(g)[0] > 170}
    registered = {}
    for split, use in (("train", "fit"), ("dev", "development")):
        cases = []
        groups = service_groups[split]
        admitted = (
            set(groups) - reserved
            if split == "train"
            else (reserved | (set(groups) - set(service_groups["train"])))
        )
        for service in sorted(admitted):
            transcripts = sorted(groups[service], key=lambda d: key(d["dialogue_id"]))
            left, right = transcripts[::2], transcripts[1::2]
            for d, rival in zip(left, right):
                cases.extend(new_rows(d, rival, definitions[split], use, audit, verified))
        path = OUT / f"{label}-{use}.json"
        if path.exists() and read(path) != cases:
            raise ValueError("The existing state supervision registration differs")
        write(path, cases)
        registered[use] = {
            "sha256": digest(path),
            "cases": len(cases),
            "families": len({c["family"] for c in cases}),
            "types": dict(Counter(tag for c in cases for tag in c["tags"])),
        }
    write(
        OUT / f"{label}-pin.json",
        {
            "revision": REVISION,
            "license": "CC BY-SA 4.0",
            "source": "https://github.com/google-research-datasets/dstc8-schema-guided-dialogue",
            "release_sha256": sources,
            "validation_notes": dict(audit),
            "checked_first_and_final_published_aliases": verified,
            "splits": registered,
            "answering_calls": 0,
        },
    )
    print(registered, flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--expanded", action="store_true")
    parser.add_argument("--verify-final-state", action="store_true")
    args = parser.parse_args()
    main(args.expanded, args.verify_final_state)
