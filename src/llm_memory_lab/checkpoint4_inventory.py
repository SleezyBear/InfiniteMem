"""Opaque Checkpoint 4 inventory and label-free source separation checks."""

from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path

from .external_data import opaque, pinned_file
from .iteration8 import digest, read
from .iteration8_continue import SEED, serial_hash
from .iteration8_convomem import fingerprint
from .iteration8_external import SPLIT_SEED, Dialogue, normalize, partition, rows
from .iteration8_runner import config_manifest
from .iteration10 import FROZEN, NEW_SEAL, PINS, require, verify_seals
from .store import Message

ROOT = FROZEN.parent
DOCUMENT = "checkpoint1/nolima-plan.json"


def disjoint(a, b, name):
    require(set(a).isdisjoint(b), f"Cross-population overlap in {name}")


def expected_receipts(plans, hashes):
    starter, synthetic, standalone, conversation, convo, document = plans
    expected = {}
    counts = {p: Counter() for p in "AB"}
    families = {p: set() for p in "AB"}
    for kind, source in (("starter", starter["families"]), ("generated", synthetic["append"])):
        for family, row in source.items():
            pop = row["set"]
            require(family not in families[pop], f"Duplicate {kind} family")
            families[pop].add(family)
            for variant in row["instances"]:
                counts[pop]["synthetic"] += 1
                if pop == "B":
                    key = opaque(SEED, family, variant)
                    expected["synthetic", key] = (hashes[1], [key])
    for pop in "AB":
        disjoint(families[pop], standalone["families"][pop], "synthetic and standalone families")
        families[pop].update(standalone["families"][pop])
        for key in standalone["families"][pop]:
            counts[pop]["synthetic"] += 1
            if pop == "B":
                expected["standalone", key] = (hashes[2], [key])
    disjoint(*families.values(), "synthetic families")
    conv_pin = serial_hash(
        {"original": hashes[3], "policies": config_manifest(), "prior_lexical": {}}
    )
    exclusions = {p: Counter() for p in "AB"}
    identities = {p: set() for p in "AB"}
    for key, row in conversation["assignments"].items():
        pop, name = row["set"], row["source"]
        cases = []
        for identity, status in row["questions"].items():
            require(identity not in identities[pop], "Duplicate registered question")
            identities[pop].add(identity)
            if status == "eligible":
                cases.append(identity)
            else:
                exclusions[pop][f"{name}/{status}"] += 1
        counts[pop][name] += len(cases)
        if pop == "B" and cases:
            expected["conversational", key] = (conv_pin, cases)
    disjoint(*identities.values(), "conversational questions")
    for pop in "AB":
        cohort = convo["assignments"][pop]
        require(len({r["key"] for r in cohort}) == len(cohort), "Duplicate ConvoMem case")
        counts[pop]["convomem"] = len(cohort)
        if pop == "B":
            for item in cohort:
                key = item["key"]
                expected["convomem", key] = (hashes[4], [key])
    require(document["set"] == "B", "NoLiMa is not reserved for B")
    counts["A"]["nolima"] = 0
    counts["B"]["nolima"] = len(document["instances"])
    for key in document["instances"]:
        expected["nolima", key] = (hashes[5], [key])
    return expected, counts, exclusions, {p: len(families[p]) for p in "AB"}


def metadata_separation(conversation, convo):
    original = {p: [r for r in conversation["assignments"].values() if r["set"] == p] for p in "AB"}
    for field in ("participant", "component"):
        disjoint(*({r[field] for r in original[p]} for p in "AB"), field)
    for field in ("key", "persona", "component", "source"):
        disjoint(*({r[field] for r in convo["assignments"][p]} for p in "AB"), f"ConvoMem {field}")


def public_dialogues(rumba, turns):
    result = {}
    for row in rows(rumba):
        key = opaque(SPLIT_SEED, "rumba", row["conversation_idx"])
        if key in result:
            continue
        participant = opaque(SPLIT_SEED, "rumba", row["user_id"])
        d = Dialogue("rumba", participant, key, [], {}, [])
        for session in sorted(
            row["conversation"], key=lambda x: datetime.fromisoformat(x["session_datetime"])
        ):
            session_key = opaque(key, str(session["session_idx"]))
            for i, turn in enumerate(session["conversation"]):
                identity = opaque(session_key, i)
                d.messages.append(Message(identity, session_key, "", turn["role"], turn["message"]))
                d.sessions[identity] = session_key
        result[key] = d
    for i, row in enumerate(rows(turns)):
        participant = opaque(SPLIT_SEED, "lufy", row["user_name"])
        key = opaque(participant, row["conversation_id"])
        d = result.setdefault(key, Dialogue("lufy", participant, key, [], {}, []))
        if row["role"] != "system":
            identity = opaque(key, i)
            d.messages.append(Message(identity, key, "", row["role"], row["content"]))
            d.sessions[identity] = key
    return result


def source_audit(conversation, convo, document):
    rp, lp, qp = [
        pinned_file(dataset, name)
        for dataset, name in (
            ("rumba", "rumba-en.jsonl"),
            ("lufy", "turns.jsonl"),
            ("lufy", "qa.jsonl"),
        )
    ]
    require([rp[1], lp[1], qp[1]] == conversation["pins"], "Conversation release pins differ")
    dialogues = public_dialogues(rp[0], lp[0])
    assignments = conversation["assignments"]
    require(dialogues.keys() == assignments.keys(), "Source conversation inventory differs")
    split = partition(dialogues.values())
    histories = defaultdict(set)
    for key, d in dialogues.items():
        row = assignments[key]
        require(
            (row["component"], row["set"]) == split[key] and row["participant"] == d.participant,
            "Recomputed conversation assignment differs",
        )
        normalized = [normalize(m.text) for m in d.messages]
        if normalized:
            histories[row["set"]].add(serial_hash(normalized))
    for path, expected in convo["files"].items():
        require(digest(Path(path)) == expected, "ConvoMem release differs")
    by_fingerprint, filler_fingerprints = defaultdict(set), defaultdict(set)
    for pop in "AB":
        by_file = defaultdict(list)
        for item in convo["assignments"][pop]:
            by_file[item["source"]].append(item)
        for path, items in by_file.items():
            data = read(Path(path))["evidence_items"]
            for item in items:
                turns = data[item["row"]]["conversations"]
                keys = [fingerprint(c) for c in turns]
                require(keys == item["conversations"], "ConvoMem selected source differs")
                by_fingerprint[pop].update(keys)
                histories[pop].update(
                    serial_hash([normalize(m["text"]) for m in c["messages"]])
                    for c in turns
                    if c["messages"]
                )
        for persona in {r["persona"] for r in convo["assignments"][pop]}:
            fill = read(Path(convo["filler"][persona]))["evidence_items"][:8]
            for item in fill:
                for c in item["conversations"]:
                    if c["messages"]:
                        filler_fingerprints[pop].add(fingerprint(c))
                        histories[pop].add(
                            serial_hash([normalize(m["text"]) for m in c["messages"]])
                        )
    disjoint(*(by_fingerprint[p] | filler_fingerprints[p] for p in "AB"), "ConvoMem source text")
    disjoint(histories["A"], histories["B"], "normalized released histories")
    return {
        "dialogues_repartitioned": len(dialogues),
        "convomem_files_hashed": len(convo["files"]),
        "normalized_histories": {p: len(histories[p]) for p in "AB"},
        "convomem_selected_fingerprints": {p: len(by_fingerprint[p]) for p in "AB"},
        "convomem_filler_fingerprints": {p: len(filler_fingerprints[p]) for p in "AB"},
        "nolima_component": document["source_component"],
    }


def inventory():
    paths = [ROOT / name for name in (*PINS, DOCUMENT)]
    hashes = [digest(p) for p in paths]
    require(hashes[:-1] == list(PINS.values()), "An original population hash changed")
    plans = [read(p) for p in paths]
    expected, counts, exclusions, families = expected_receipts(plans, hashes)
    verify_seals()
    closure = read(FROZEN / "final-receipt-audit.json")
    require(
        closure["population_plan_hashes"] == PINS
        and closure["verified_counts"] == counts
        and not closure["missing"],
        "Reconstruction closure differs",
    )
    actual = set()
    track_counts = Counter()
    for path in (FROZEN / "sealed").glob("*/*.json"):
        key = path.parent.name, path.stem
        receipt = read(path)
        require(
            key in expected and (receipt["plan"], receipt["cases"]) == expected[key],
            "Opaque receipt membership differs",
        )
        actual.add(key)
        track_counts[key[0]] += 1
    require(
        actual == expected.keys() and track_counts == closure["sealing"]["receipts_by_track"],
        "Opaque track closure differs",
    )
    metadata_separation(plans[3], plans[4])
    separation = source_audit(plans[3], plans[4], plans[5])
    return {
        "plans": dict(zip((*PINS, DOCUMENT), hashes, strict=True)),
        "cases": counts,
        "exclusions": exclusions,
        "synthetic_registered_families": families,
        "sealed_pairs": dict(track_counts),
        "sealed_roster_sha256": serial_hash(sorted(expected.items())),
        "closure_sha256": digest(FROZEN / "final-receipt-audit.json"),
        "regenerated_seal": NEW_SEAL,
        "separation": separation,
    }
