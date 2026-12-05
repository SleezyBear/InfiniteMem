"""Replay permitted archived Set A cases and audit verified speaker provenance."""

import argparse
from collections import Counter, defaultdict
from pathlib import Path
from time import perf_counter

from iteration22_perf import check_ram, compression, parity, timed
from iteration29_run import ANSWER, ANSWER_LIMIT, SETTINGS, encode, save, sha
from iteration38_run import valid
from iteration45_run import MAX_PROMPT_BYTES, prompt
from iteration46_run import Review, delivery
from iteration47 import CAP, read_exact
from iteration52_selection import enrich, identity_witness, pack_units, render

from llm_memory_lab.external_data import opaque, pinned_file
from llm_memory_lab.iteration8 import digest, read
from llm_memory_lab.iteration8_checkpoint3 import histories
from llm_memory_lab.iteration8_external import SPLIT_SEED, rows
from llm_memory_lab.iteration8_runner import open_store
from llm_memory_lab.iteration9 import read_control
from llm_memory_lab.iteration9_scoring import original_channels
from llm_memory_lab.iteration10 import load_inputs, require
from llm_memory_lab.iteration13 import archive, pins
from llm_memory_lab.memory import Assembly, Source
from llm_memory_lab.store import Message

OUT = Path("outputs/iteration52")
O45 = OUT.parent / "iteration45"
ANSWERS = O45 / "answers"
EXPANSION = OUT.parent / "iteration46/expansion.json"
PRIOR = OUT.parent / "iteration47"
RESERVE = OUT.parent / "iteration41/completed/final-reserve.json"
ARMS = ("A", "B", "C", "D")


def key(case):
    return case["family"], case["variant"]


def freeze(registry):
    registration = read(EXPANSION)["cases"]
    protected = set(read(RESERVE)["components"]["set_a_components"])
    require(registry["population"] == "A", "Set A registry required")
    for row in registration:
        unit = registry["units"][row["family"]]
        require(
            unit["cluster"] == row["cluster"]
            and unit["cluster"] not in protected
            and unit["track"] == row["track"]
            and row["variant"] in unit["cases"],
            "Case is outside the permitted Set A archive",
        )
    rubric = {
        key(r): r for r in read(O45 / "rubric.json") if r["track"] in {"convomem", "conversational"}
    }
    indexed = {key(r): r for r in registration}
    require(rubric.keys() <= indexed.keys(), "Iteration 45 conversational case missing")
    diagnostic = set(rubric)
    reviewed = read(OUT.parent / "iteration38/review-source.json")["cases"]
    diagnostic.update(key(r) for r in reviewed if key(r) in indexed)
    development_families = {indexed[k]["cluster"] for k in diagnostic}
    plan = {}
    for row in registration:
        k = key(row)
        if k in diagnostic:
            cohort = "diagnostic"
        elif (
            row["corpus"] == "lufy"
            and row["fold"] == "validation"
            and (row["cluster"] not in development_families)
        ):
            cohort = "family_separated"
        else:
            cohort = "expansion"
        plan[row["id"]] = row | {
            "cohort": cohort,
            "iteration45_id": rubric.get(k, {}).get("id"),
        }
    return plan


def source_speakers(path, families):
    originals, owners = {}, defaultdict(set)
    for i, row in enumerate(rows(path)):
        owner = opaque(SPLIT_SEED, "lufy", row["user_name"])
        family = opaque(owner, row["conversation_id"])
        if family not in families or row["role"] not in {"user", "assistant"}:
            continue
        msg = Message(
            opaque(family, i), family, row["conversation_date"] or "", row["role"], row["content"]
        )
        name = row["user_name"] if msg.role == "user" else row["assistant_name"]
        if name:
            originals[msg.id] = msg, name
        if row["user_name"]:
            owners[family].add(row["user_name"])
    return originals, {
        family: next(iter(names)) for family, names in owners.items() if len(names) == 1
    }


def verify_snapshot(path, spec):
    contract = read(path)
    require(contract == spec, "Iteration 52 frozen manifest differs")


class AnswerArchive:
    def __init__(self):
        self.verification = read(ANSWERS / "verification.json")
        self.model = read(ANSWERS / "run.json")["model"]
        self.inputs = {row["id"]: row for row in read(O45 / "inputs.json")}
        self.ledger = {row["id"]: row for row in read(O45 / "case-results.json")["cases"]}
        require(self.verification["status"] == "complete", "Iteration 45 is incomplete")
        verified = self.verification["receipt_sha256"]
        for path, field in (("answer-map.json", "answer_map_sha256"),):
            require(digest(ANSWERS / path) == self.verification[field], "Answer map changed")
        self.answer_keys = verified

    def request_key(self, supplied_prompt):
        return sha(
            encode(
                SETTINGS
                | {
                    "model": self.model["instance"],
                    "system_prompt": ANSWER,
                    "input": supplied_prompt,
                    "max_output_tokens": ANSWER_LIMIT,
                }
            )
        )

    def matched(self, iteration45_id, supplied_prompt):
        if iteration45_id is None:
            return None
        key = self.request_key(supplied_prompt)
        for arm, result in self.ledger[iteration45_id]["conditions"].items():
            if result["request_sha256"] != key:
                continue
            receipt = read_exact(ANSWERS, key, self.answer_keys)
            valid(receipt, key, self.model)
            require(receipt["answer"] == result["answer"], "Iteration 45 ledger answer differs")
            return {
                "receipt": key,
                "condition": arm,
                "answer": receipt["answer"],
                "grade": result["grade"],
            }
        return None


def attribution_audit(case, question, metadata, speakers, answers):
    case_id = case["iteration45_id"]
    if case_id is None or case["corpus"] != "lufy":
        return None
    row = answers.ledger[case_id]
    if row["paired"]["compression_to_necessary"]["complete"] != "loss":
        return None
    source = answers.inputs[case_id]
    owner = metadata.get(case["family"])
    require(owner is not None, "Missing exact registered participant")
    originals = {k: Message(**v) for k, v in source["messages"].items()}
    necessary, baseline = (source["arms"][arm] for arm in ("necessary", "compression"))
    named = {k for k, m in originals.items() if owner.casefold() in m.text.casefold()}
    witnesses = {k for k, m in originals.items() if identity_witness(m, owner) and k in speakers}
    sources = {k: Source(i, originals[k]) for i, k in enumerate(necessary)}
    names, blocked = enrich(question, sources, speakers, CAP, MAX_PROMPT_BYTES)
    _, chars, candidate_prompt = render(question, sources, names)
    facts = {
        k: {
            "text": originals[k].text,
            "role": originals[k].role,
            "speaker": speakers.get(k),
        }
        for k in necessary
    }
    return {
        "participant": owner,
        "question": question.text,
        "expected": row["reference"]["expected"],
        "originals": facts,
        "necessary_evidence_in_compression": sorted(set(necessary) & set(baseline)),
        "necessary_named_turns": sorted(set(necessary) & named),
        "compression_named_turns": {k: originals[k].text for k in baseline if k in named},
        "compression_identity_witnesses": sorted(set(baseline) & witnesses),
        "necessary_with_metadata": {
            "map": names,
            "blocked": blocked,
            "chars": chars,
            "request_sha256": answers.request_key(candidate_prompt),
            "answer": answers.matched(case_id, candidate_prompt),
        },
        "compression": answers.matched(case_id, prompt(source, baseline)),
        "necessary": answers.matched(case_id, prompt(source, necessary)),
    }


def compare(question, pool, baseline, speakers, participants):
    selected = {msg.id: pool[msg.id] for msg in baseline.evidence}
    (names, blocked), time_b = timed(
        lambda: enrich(question, selected, speakers, CAP, MAX_PROMPT_BYTES)
    )
    choices = [("A", selected, {}, [], None), ("B", selected, names, [], time_b)]
    for arm, provenance in (("C", {}), ("D", names)):
        (packed, decisions), elapsed = timed(
            lambda: pack_units(
                question, pool, selected, speakers, participants, provenance, CAP, MAX_PROMPT_BYTES
            )
        )
        choices.append((arm, packed, provenance, decisions, elapsed))
    return choices, blocked


def replay_case(case, messages, question, labels, context):
    previous, calibration, ancestry, review, raw, owners, old_receipts, answers = context
    track, family, variant = (case[name] for name in ("track", "family", "variant"))
    _, trace = read_control(track, family, variant, previous["prior_criteria"])
    start = perf_counter()
    with open_store(OUT, None, len(messages)) as store:
        store.ingest(messages)
        with store.snapshot() as db:
            bundles, pool, _ = compression(db, question, original_channels(trace), calibration)
    discovery_ms = (perf_counter() - start) * 1000
    reference = archive(track, family, variant, ancestry)
    baseline, time_a = timed(lambda: parity(bundles, pool, reference, question, labels))
    old = read_exact(PRIOR / "cases", case["id"], old_receipts)
    expected = old["outcomes"]["compression"]
    require(
        [m.id for m in baseline.evidence] == expected["original_ids"]
        and baseline.characters == expected["chars"]
        and len(pool) == old["pool_count"],
        "Exact Compression archive parity failure",
    )
    speakers = {}
    for msg in messages:
        if msg.id in raw:
            original, name = raw[msg.id]
            require(original == msg, "Speaker provenance differs from exact original")
            speakers[msg.id] = name
    archived = case["iteration45_id"]
    if archived:
        original = answers.inputs[archived]
        require(
            original["question"] == vars(question)
            and original["arms"]["compression"] == expected["original_ids"],
            "Iteration 45 and frozen Compression differ",
        )
    # Evaluator judgments are joined after the four choices are fixed.
    choices, blocked = compare(question, pool, baseline, speakers, owners)
    judged = review.get(case, messages, labels)
    if archived:
        prior = answers.ledger[archived]
        judged["support"].update(
            key for row in prior["conditions"].values() for key in row["support_ids"]
        )
        judged["background"].update(
            key for row in prior["conditions"].values() for key in row["background_ids"]
        )
    check_ram()
    outputs, details = {}, {}
    for arm, sources, names, decisions, elapsed in choices:
        require(set(expected["original_ids"]) <= sources.keys() <= pool.keys(), "Scope drift")
        evidence, chars, answering_prompt = render(question, sources, names)
        require(chars <= CAP, "Provenance packing exceeded its allowance")
        if names:
            require(
                all(
                    speakers.get(m.id) == name
                    for m in evidence
                    if (name := names.get(m.conversation_id, {}).get(m.role)) is not None
                ),
                "Incorrect attribution",
            )
        outcomes = delivery(Assembly(evidence, "", chars, 0, [], False, []), labels, judged)
        actual_replies = {
            (m.id, m.reply_to) for m in evidence if m.reply_to and m.reply_to not in sources
        }
        outcomes["broken_replies"] = sorted(actual_replies)
        outcomes["named_originals"] = sum(
            m.role in names.get(m.conversation_id, {}) for m in evidence
        )
        outcomes["attributed_required"] = sorted(
            m.id
            for m in evidence
            if m.id in judged["direct"] and m.role in names.get(m.conversation_id, {})
        )
        outcomes["attributed_required_users"] = sorted(
            m.id
            for m in evidence
            if m.id in judged["direct"]
            and m.role == "user"
            and "user" in names.get(m.conversation_id, {})
        )
        outcomes["prompt_bytes"] = len(answering_prompt.encode())
        outcomes["answer"] = answers.matched(archived, answering_prompt)
        outputs[arm] = outcomes
        details[arm] = {
            "names": names,
            "decisions": decisions,
            "time": elapsed if arm != "A" else time_a,
            "added_originals": {
                m.id: vars(m) for m in evidence if m.id not in expected["original_ids"]
            },
        }
    if archived:
        require(outputs["A"]["answer"] is not None, "Compression answer request differed")
    return case | {
        "question": question.text,
        "history_messages": len(messages),
        "pool_count": len(pool),
        "label_groups": len(labels.groups),
        "discovery_ms": discovery_ms,
        "metadata_overflow": blocked,
        "arms": outputs,
        "details": details,
        "forensic": attribution_audit(case, question, owners, speakers, answers),
    }


def manifest(plan, raw_pin):
    O45_FILES = (
        "inputs.json",
        "protocol.json",
        "rubric.json",
        "case-results.json",
        "answers/verification.json",
        "answers/run.json",
    )
    files = [
        EXPANSION,
        RESERVE,
        PRIOR / "summary.json",
        PRIOR / "protocol.json",
        *[O45 / name for name in O45_FILES],
        Path("scripts/iteration52.py"),
        Path("scripts/iteration52_selection.py"),
    ]
    return {
        "case_roster": list(plan.values()),
        "cap": CAP,
        "max_prompt_bytes": MAX_PROMPT_BYTES,
        "metadata_source": raw_pin,
        "pins": {p.as_posix(): digest(p) for p in files},
        "promotion_gate": "No prior original removals; no new dependency breaks; "
        "metadata must match exact originals and fit all limits; independent families reported",
        "scope": "Run diagnostic and family-separated phases before opening remaining cases.",
    }


def run(expand):
    OUT.mkdir(parents=True, exist_ok=True)
    registry, data, catalogue, previous, selection = load_inputs()
    plan = freeze(registry)
    path, raw_pin = pinned_file("lufy", "turns.jsonl")
    spec = manifest(plan, raw_pin)
    protocol = OUT / "protocol.json"
    if protocol.is_file():
        verify_snapshot(protocol, spec)
    else:
        save(protocol, spec)
    pin = digest(protocol)
    old_receipts = read(PRIOR / "summary.json")["case_receipts"]
    grades = AnswerArchive()
    ancestry, _ = pins()
    calibration = selection["calibration"]["individual"]
    review = Review()
    output = OUT / "cases"
    output.mkdir(exist_ok=True)
    start = perf_counter()
    phases = (
        ("diagnostic", "family_separated", "expansion")
        if expand
        else ("diagnostic", "family_separated")
    )
    count = 0
    for phase in phases:
        pending = defaultdict(dict)
        for case in plan.values():
            if case["cohort"] == phase:
                pending[case["track"]][key(case)] = case
        if expand and phase == "expansion":
            require((OUT / "expansion-approval.json").is_file(), "Measure pilot prior to expansion")
        lufy = {
            c["family"]
            for roster in pending.values()
            for c in roster.values()
            if c["corpus"] == "lufy"
        }
        raw, owners = source_speakers(path, lufy)
        context = (previous, calibration, ancestry, review, raw, owners, old_receipts, grades)
        for track, roster in pending.items():
            for k, case in list(roster.items()):
                destination = output / f"{case['id']}.json"
                if destination.is_file():
                    row = read(destination)
                    require(
                        row["protocol"] == pin and row["id"] == case["id"], "Incompatible resume"
                    )
                    del roster[k]
                    count += 1
            for family, variant, messages, question, labels in histories(
                track, set(roster), data, catalogue
            ):
                case = roster.pop((family, variant))
                row = replay_case(case, messages, question, labels, context)
                save(output / f"{case['id']}.json", row | {"protocol": pin})
                count += 1
                if count % 50 == 0:
                    print(f"Iteration 52 verified {count} cases", flush=True)
            require(not roster, f"Incomplete Iteration 52 source coverage: {track}")
        print(f"Iteration 52 {phase} complete ({count} cumulative)", flush=True)
    save(
        OUT / ("expansion-run.json" if expand else "pilot-run.json"),
        {
            "protocol": pin,
            "cases": count,
            "elapsed_seconds": perf_counter() - start,
            "phases": phases,
            "counts": dict(Counter(plan[key]["cohort"] for key in plan)),
        },
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--expand", action="store_true")
    run(parser.parse_args().expand)
