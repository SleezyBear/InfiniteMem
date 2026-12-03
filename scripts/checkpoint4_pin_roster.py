"""Freeze the Checkpoint 4 resource sample using only pinned registration metadata."""

import argparse
from itertools import combinations, permutations
from pathlib import Path

from checkpoint4_local.localio import digest, encode, hash_value, loads
from checkpoint4_local.population import profile_keys

from llm_memory_lab.checkpoint4_eval import POLICIES
from llm_memory_lab.checkpoint4_inventory import DOCUMENT, ROOT, expected_receipts
from llm_memory_lab.external_data import opaque
from llm_memory_lab.iteration8_continue import SEED, arithmetic_representatives, serial_hash
from llm_memory_lab.iteration10 import PINS


def require(condition):
    if not condition:
        raise ValueError("Checkpoint 4 opaque registration differs from frozen scope")


def roster():
    freeze = loads(Path("docs/checkpoint4.freeze.json").read_bytes())
    rules = loads(Path("docs/checkpoint4.approval-contract.json").read_bytes())
    names = (*PINS, DOCUMENT)
    paths = [ROOT / name for name in names]
    hashes = [digest(path) for path in paths]
    require(dict(zip(names, hashes, strict=True)) == freeze["population_pins"])
    plans = [loads(path.read_bytes()) for path in paths]
    starter, generated, standalone, conversation, convo, document = plans
    expected, counts, _, _ = expected_receipts(plans, hashes)
    require(serial_hash(sorted(expected.items())) == rules["case_roster_sha256"])

    # Invert the registered strict opaque IDs using structural metadata only.
    # The existing equivalence routine needs the operation topology, never rendered records.
    strict_rows = []
    for family, row in sorted(generated["append"].items()):
        if row["set"] != "B" or row["groups"] != 0:
            continue
        form = row["archetype"].removeprefix("B:standalone-")
        matches = []
        for combo in combinations("+-*/", 3):
            for ops in permutations(combo):
                for graph in (ops, (*ops, ops[0])):
                    if opaque(SEED, "B", row["domain"], form, *graph) == family:
                        matches.append((form, *graph))
        require(len(matches) == 1 and row["instances"] == ["base"])
        strict_rows.append(dict(id=family, structure=matches[0], groups=[], p="B"))
    require(len(strict_rows) == 324)
    representatives = arithmetic_representatives(strict_rows)

    meta = {}
    growth = {}
    for field, registry in (
        ("required_groups", starter["families"]),
        ("groups", generated["append"]),
    ):
        for family, row in registry.items():
            if row["set"] != "B":
                continue
            for variant in row["instances"]:
                key = opaque(SEED, family, variant)
                eligible = row[field] == 0 and (
                    field == "required_groups" or family in representatives
                )
                meta[key] = ("synthetic", family, variant, eligible and variant == "base")
                if variant == "growth-25000":
                    growth[family] = key
    for key in standalone["families"]["B"]:
        meta[key] = ("synthetic", key, "base", True)
    for (track, group), (_, members) in expected.items():
        if track == "conversational":
            plan = conversation["assignments"][group]
            for key in members:
                meta[key] = (plan["source"], plan["component"], "", False)
    for row in convo["assignments"]["B"]:
        meta[row["key"]] = ("convomem", row["component"], "", False)
    for key, row in document["instances"].items():
        meta[key] = ("nolima", row["family"], "", False)
    members = [key for _, keys in expected.values() for key in keys]
    require(len(members) == len(set(members)) == len(meta) == 6457 and set(members) == meta.keys())
    require(len(expected) == 5406 and counts["B"] == freeze["eligible_cases"])
    require(len(growth) == 51 and sum(row[3] for row in meta.values()) == 326)
    profile = profile_keys(meta)
    schedule = []
    for ordinal, key in enumerate(profile):
        start = ordinal % len(POLICIES)
        schedule.extend([key, name] for name in POLICIES[start:] + POLICIES[:start])
    require(len(schedule) == len({tuple(pair) for pair in schedule}) == 88)
    return {
        "profile_sha256": hash_value(profile),
        "profile_cases": profile,
        "profile_measurements": schedule,
        "growth25000_family_cases": growth,
        "case_roster_sha256": rules["case_roster_sha256"],
        "scope": {"eligible": 6457, "batches": 5406, "planned_outcomes": 25828},
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    record = roster()
    raw = encode(record)
    if args.output.exists():
        require(args.output.read_bytes() == raw)
    else:
        with args.output.open("xb") as output:
            output.write(raw)
    print("Profile roster SHA-256", record["profile_sha256"])
    print("Verified 22 cases, 88 scheduled measurements and 51 growth families.")


if __name__ == "__main__":
    main()
