"""Derive historical evidence for original user requests in the registered SGD training split."""

import argparse
import re
from collections import Counter, defaultdict
from itertools import combinations

from research.context_selection.data import digest, read

from . import state_supervision as sgd
from .counterfactual_data import (
    DESTINATION,
    EXPOSED,
    add_pair,
    key,
    literal,
    source_inputs,
    write_new,
)
from .counterfactual_scoped_supervision import OUTPUT
from .counterfactual_training import load_checked

FIT = OUTPUT / "request-first"
IDENTITY = {
    "restaurant_name", "event_name", "movie_name", "dentist_name",
    "theater_name", "hotel_name", "stylist_name",
}
ACCEPT = re.compile(
    r"^(?:yes|yeah|yep|sure|ok(?:ay)?|great|perfect|correct|right|"
    r"that(?:'?s| is)? (?:good|great|fine|correct|right|sounds|works)|"
    r"it (?:is|sounds|works)|sounds|that one|please do|go ahead|let'?s do)\b",
    re.I,
)
NEGATION = re.compile(r"\b(?:no|not|but|except|another|other|instead|incorrect|change)\b", re.I)
ANAPHORA = re.compile(
    r"\b(?:it|they|them|its|their|there|that|those|he|she|the (?:venue|event|place))\b"
    r"|^(?:what|when|where|how) (?:is|are|does|do|much|long|late|early|about)\b"
    r"|^(?:what|where|when)'s\b",
    re.I,
)


def frame_at(turn, service):
    candidates = [f for f in turn["frames"] if f["service"] == service]
    return candidates[0] if len(candidates) == 1 else None


def values(action):
    return {v for v in [*action.get("values", ()), *action.get("canonical_values", ())] if v}


def anchors(turn, service):
    frame = frame_at(turn, service)
    if not frame:
        return {}
    found = defaultdict(set)
    for a in frame["actions"]:
        if a["act"] != "OFFER" or a["slot"] not in IDENTITY:
            continue
        for label in values(a):
            if literal(turn["utterance"], label):
                found[sgd.identity(label)].add(label)
    return found


def strict_acceptance(prompt):
    return bool(ACCEPT.match(prompt.strip())) and not (
        NEGATION.search(prompt) or "?" in prompt or len(prompt.split()) > 15
    )


def prior_single_offer(turns, index, service):
    """Find the last still-relevant offer, allowing intervening factual replies."""
    safe = {"INFORM", "OFFER", "INFORM_COUNT", "REQ_MORE"}
    for i in range(index - 1, -1, -1):
        turn = turns[i]
        frame = frame_at(turn, service)
        if not frame or len(turn["frames"]) != 1:
            return None
        actions = {a["act"] for a in frame["actions"]}
        if turn["speaker"] == "USER":
            if not actions <= {"REQUEST", "SELECT", "AFFIRM"}:
                return None
            continue
        if "OFFER" in actions:
            if not actions <= safe:
                return None
            matches = anchors(turn, service)
            if len(matches) == 1:
                return i, matches
            return None
        if not actions <= safe:
            return None
    return None


def prior_grounded_fields(turns, index, service, needed, state):
    """Trace omitted booking fields to still-current, explicit original turns."""
    origins = {}
    for slot in needed:
        active = {sgd.identity(v) for v in state.get(slot, ()) if sgd.identity(v)}
        if len(active) != 1:
            return None
        seen = set()
        for at in range(index - 2, -1, -1):
            before = frame_at(turns[at], service)
            if before is None:
                continue
            candidates = [
                a for a in before["actions"] if a["slot"] == slot
                and a["act"] in {"INFORM", "OFFER", "CONFIRM"} and values(a)
            ]
            if not candidates:
                continue
            matching = [
                a for a in candidates if any(sgd.identity(v) in active for v in values(a))
            ]
            if not matching:
                break
            if len(matching) != len(candidates):
                return None
            # For a historical offer, require that the user accepted the
            # offered entity in its next turn before it became active state.
            exact = [a for a in matching if any(
                literal(turns[at]["utterance"], v) for v in values(a)
            )]
            if not exact:
                continue
            if all(a["act"] == "OFFER" for a in exact):
                following = frame_at(turns[at + 1], service)
                if not following or {a["act"] for a in following["actions"]} != {"SELECT"}:
                    continue
            seen.add(at)
        # Independent repetitions might offer alternate sufficient sets.
        # In this first pass, send them to manual review.
        if len(seen) != 1:
            return None
        origins[slot], = seen
    return origins


def resolve_original_request(turns, index, frame, schemas):
    """Return only independently observable evidence for supported request shapes."""
    service = frame["service"]
    prompt, previous = turns[index]["utterance"], turns[index - 1]
    other = frame_at(previous, service)
    if previous["speaker"] != "SYSTEM" or not other or len(previous["frames"]) != 1:
        return None, "no_single_preceding_service"
    own, past = {a["act"] for a in frame["actions"]}, {a["act"] for a in other["actions"]}
    text = previous["utterance"]
    if "REQUEST_ALTS" in own:
        # Listing prior offers fails to retain search constraints and reasons
        # for earlier rejections, which are not exhaustively annotated.
        return None, "alternatives_need_full_constraint_verification"
    if own == {"AFFIRM"} and past == {"CONFIRM"} and strict_acceptance(prompt):
        active = frame["state"]["active_intent"]
        intents = schemas[service]["intents"]
        intent = next((item for item in intents if item["name"] == active), None)
        if not intent or not intent["is_transactional"]:
            return None, "no_verified_transaction"
        slots = {a["slot"] for a in other["actions"]}
        expected = set(intent["required_slots"]) | (
            set(intent["optional_slots"]) & frame["state"]["slot_values"].keys()
        )
        exact = {a["slot"]: sorted(v for v in values(a) if literal(text, v))
                 for a in other["actions"]}
        if not expected or any(not refs for refs in exact.values()):
            return None, "confirmation_value_not_literal"
        missing = expected - slots
        if missing:
            support = prior_grounded_fields(
                turns, index, service, missing, frame["state"]["slot_values"],
            )
            if support is None:
                return None, "confirmation_missing_active_fields"
            return (
                "confirmation_with_prior_fields", "sufficient",
                [sorted({index - 1, *support.values()})],
                {"confirmation_fields": exact, "prior_fields": support},
            ), None
        return ("confirmation", "sufficient", [[index - 1]], exact), None
    if own not in ({"SELECT"}, {"REQUEST"}):
        return None, "request_shape_unverified"
    found = prior_single_offer(turns, index, service)
    if found is None:
        return None, "single_subject_not_proven"
    offer_index, subjects = found
    subject, aliases = next(iter(subjects.items()))
    if any(literal(prompt, item) for item in aliases):
        return None, "current_request_names_subject"
    if any(literal(turn["utterance"], item) for turn in turns[:offer_index] for item in aliases):
        return None, "repeated_or_aliased_subject_requires_review"
    if own == {"SELECT"} and offer_index == index - 1 and strict_acceptance(prompt):
        return ("accept_offer", "sufficient", [[offer_index]], {"subject": subject}), None
    if own != {"REQUEST"} or not ANAPHORA.search(prompt.strip()):
        return None, "implicit_reference_unverified"
    requested = {a["slot"] for a in frame["actions"]}
    if requested & {a["slot"] for a in other["actions"]}:
        return None, "offer_already_provides_part_of_answer"
    # Earlier service results can make the request more than a pure reference
    # resolution task. Leave them for review unless no answer was ever emitted.
    if any(
        a["slot"] in requested and values(a) for turn in turns[:index]
        if turn["speaker"] == "SYSTEM"
        for prior in turn["frames"] if prior["service"] == service for a in prior["actions"]
    ):
        return None, "earlier_value_requires_entity_scope_review"
    return (
        "followup_to_named_offer", "insufficient", [[offer_index]],
        {"subject": subject, "unanswered_slots": sorted(requested)},
    ), None


def build():
    # Only registered public fitting files and previously exposed development
    # requests are read. In particular, no raw confirmation partition is used.
    train, schema, pins = source_inputs("train")
    core, older, receipt = load_checked()
    exposed = read(EXPOSED)["cases"]
    support_path = DESTINATION / "support-counterfactual-supplement.json"
    support_pin = read(DESTINATION / "support-counterfactual-supplement-receipt.json")["sha256"]
    if digest(support_path) != support_pin:
        raise ValueError("Previously used support supervision changed")
    earlier_fit = [*core["cases"], *read(support_path)["cases"]]

    def source_prefixes(rows):
        prefixes = set()
        for row in rows:
            by_session = defaultdict(list)
            for message in row["history"]:
                if message["conversation_id"].startswith("sgd:"):
                    by_session[message["conversation_id"]].append(sgd.identity(message["text"]))
            prefixes.update(tuple(group[:4]) for group in by_session.values() if len(group) >= 4)
        return prefixes

    dev_prefixes = source_prefixes([*older, *exposed])
    prior_train_ids = {s for r in earlier_fit for s in r["source_dialogues"]}
    prior_train_prefixes = source_prefixes(earlier_fit)
    cases, development, pairs = [], [], []
    rejected = Counter()
    for sid, dialogue in sorted(train.items()):
        turns = dialogue["turns"]
        source_prefix = tuple(sgd.identity(turn["utterance"]) for turn in turns[:4])
        if source_prefix in dev_prefixes:
            rejected["existing_development_history"] += 1
            continue
        messages = sgd.originals(dialogue)
        by_prompt = defaultdict(list)
        # A stable reservation among unused source conversations leaves a
        # substantial human-worded development subset outside every new arm.
        hold_out = (
            sid not in prior_train_ids
            and source_prefix not in prior_train_prefixes
            and int(key("question-first-development-source", sid)[:2], 16) < 85
        )
        for index, turn in enumerate(turns):
            if not index or turn["speaker"] != "USER" or len(turn["frames"]) != 1:
                continue
            frame, = turn["frames"]
            match, exclusion = resolve_original_request(turns, index, frame, schema)
            if exclusion:
                rejected[exclusion] += 1
                continue
            kind, status, choices, proof = match
            cid = key("human-request-first-v1", sid, str(index), turn["utterance"])
            witness_sets = [[messages[j]["id"] for j in chosen] for chosen in choices]
            common = set.intersection(*(set(choice) for choice in choices))
            case = {
                "case_id": cid, "family": key("published-request-first-family", sid),
                "source_dialogues": [sid], "source_service": frame["service"],
                "source_row": f"{sid}:{index}", "history": messages[:index],
                "question": messages[index] | {"id": cid + "-q"},
                "accepted_selections": witness_sets,
                "required_facts": [messages[index - 1]["id"]] if status == "sufficient" else [],
                "supporting_originals": [
                    messages[j]["id"] for j in sorted(common)
                    if status == "insufficient" or j < index - 1
                ],
                "verified_distractors": [], "status": status, "synthetic": False,
                "distinction": kind, "request_origin": "verbatim_published_user_turn",
                "turn": index, "source_check": proof,
            }
            if hold_out:
                development.append(case)
                continue
            cases.append(case)
            by_prompt[turn["utterance"]].append(case)
        for group in by_prompt.values():
            for a, b in combinations(group, 2):
                # Contrast two occurrences of the exact same utterance only
                # when the observable intended referent actually changed.
                if a["status"] == b["status"] and a["source_check"] != b["source_check"]:
                    add_pair(pairs, a, b, "same_question_changed_history")
    info = {
        "training_sources": pins, "source_registration_sha256": receipt["fit_sha256"],
        "counts": Counter(r["distinction"] for r in cases),
        "sources": Counter(r["source_service"] for r in cases),
        "dialogues": len({r["family"] for r in cases}),
        "natural_prompt_strings": len({r["question"]["text"] for r in cases}),
        "fitting_requires_nonadjacent_original": sum(
            all(any(mid != r["history"][-1]["id"] for mid in ref)
                for ref in r["accepted_selections"])
            for r in cases
        ),
        "development_requires_nonadjacent_original": sum(
            all(any(mid != r["history"][-1]["id"] for mid in ref)
                for ref in r["accepted_selections"])
            for r in development
        ),
        "selection_sizes": Counter(min(map(len, r["accepted_selections"])) for r in cases),
        "pair_counts": Counter(p["type"] for p in pairs), "exclusions": rejected,
        "development_counts": Counter(r["distinction"] for r in development),
        "development_dialogues": len({r["family"] for r in development}),
        "answering_calls": 0,
    }
    return cases, pairs, development, info


def main(*, preview):
    cases, pairs, development, info = build()
    if preview:
        for group in sorted(info["counts"]):
            rows = sorted((r for r in cases if r["distinction"] == group),
                          key=lambda r: key("question-first-independent-review", r["case_id"]))
            for row in rows[:5]:
                required = {m for option in row["accepted_selections"] for m in option}
                originals = [m["text"] for m in row["history"] if m["id"] in required]
                print(group, row["source_row"], row["question"]["text"],
                      originals, row["source_check"], flush=True)
    else:
        FIT.mkdir(exist_ok=True)
        path = FIT / "published-request-fit.json"
        held = FIT / "published-request-development.json"
        write_new(path, {"cases": cases, "pairs": pairs, "answering_calls": 0})
        write_new(held, {"cases": development, "answering_calls": 0})
        write_new(FIT / "published-request-fit-receipt.json", info | {
            "sha256": digest(path), "development_sha256": digest(held),
        })
    print(info, flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--preview", action="store_true")
    main(preview=parser.parse_args().preview)
