"""Verify actual alternative requests with their active constraints and prior offers."""

import argparse
from collections import Counter, defaultdict
from math import prod

from research.context_selection.data import digest, read

from . import state_supervision as sgd
from .counterfactual_data import key, literal, source_inputs, write_new
from .counterfactual_request_first import FIT, IDENTITY, frame_at, values
from .counterfactual_scoped_supervision import minimal_options
from .counterfactual_verified_scale import reason_to_exclude

# Corpus annotation quarantine. The original reverses the performer and venue.
REVIEWED_EXCLUSIONS = {"12_00059:4": "offer_surface_roles_conflict_with_public_annotation"}


def constraints(frame):
    return {slot: {sgd.identity(value) for value in choices}
            for slot, choices in frame["state"]["slot_values"].items() if choices}


def verify(turns, at, frame):
    service = frame["service"]
    original = turns[at]["utterance"]
    active = frame["state"]["active_intent"]
    state = constraints(frame)
    wording = set(sgd.identity(original).split())
    if not state or any(len(choices) != 1 or "dontcare" in choices for choices in state.values()):
        return None, "constraints_not_explicit"
    if len(original.split()) > 12 or not wording & {"other", "another", "else", "more"}:
        return None, "possible_new_constraints"
    if wording & {"mentioned", "suggested", "recommended", "under", "instead", "near", "with"}:
        return None, "not_a_request_for_another_under_the_same_constraints"
    sources, offers = defaultdict(set), defaultdict(set)
    for index, turn in enumerate(turns[:at]):
        observed = frame_at(turn, service)
        if observed is None or len(turn["frames"]) != 1:
            if not turn["frames"] and index == 0:
                continue
            return None, "service_changed"
        text = turn["utterance"]
        if turn["speaker"] == "USER":
            if observed["state"]["active_intent"] != active:
                return None, "intent_changed"
            actions = {a["act"] for a in observed["actions"]}
            if not actions <= {"INFORM", "INFORM_INTENT", "REQUEST_ALTS"}:
                return None, "previous_user_decision_requires_review"
            for action in observed["actions"]:
                slot = action["slot"]
                if action["act"] != "INFORM" or slot not in state:
                    continue
                if not any(sgd.identity(v) in state[slot] for v in values(action)):
                    sources[slot].clear()
                    continue
                if any(literal(text, v) for v in values(action)):
                    sources[slot].add(frozenset({index}))
            continue
        acts = {action["act"] for action in observed["actions"]}
        if not acts <= {"REQUEST", "OFFER", "INFORM_COUNT", "REQ_MORE"}:
            return None, "earlier_system_detail_requires_review"
        if "OFFER" not in acts:
            continue
        previous = frame_at(turns[index - 1], service) if index else None
        if previous is None or constraints(previous) != state:
            return None, "prior_offer_under_other_constraints"
        named = [a for a in observed["actions"] if a["act"] == "OFFER" and a["slot"] in IDENTITY]
        if not named:
            return None, "offer_has_no_verifiable_name"
        for item in named:
            names = {sgd.identity(value) for value in values(item) if literal(text, value)}
            if len(names) != 1:
                return None, "offer_not_uniquely_named_in_original"
            name, = names
            offers[name].add(frozenset({index}))
    if not offers or any(not sources[slot] for slot in state):
        return None, "missing_constraint_or_offer"
    for index in {i for turns_by_slot in sources.values() for ts in turns_by_slot for i in ts}:
        observed = frame_at(turns[index], service)
        if any(a["act"] == "INFORM" and a["slot"] in state and not any(
            sgd.identity(v) in state[a["slot"]] for v in values(a)
        ) for a in observed["actions"]):
            return None, "selected_constraint_also_contains_superseded_value"
    parts = [*(sources[slot] for slot in state), *offers.values()]
    if prod(map(len, parts)) > 48:
        return None, "unreviewed_combinations"
    return (minimal_options(parts), state, sorted(offers)), None


def run(preview):
    train, _, pins = source_inputs("train")
    published = read(FIT / "published-request-fit-receipt.json")
    held_path = FIT / "published-request-development.json"
    if published["development_sha256"] != digest(held_path):
        raise ValueError("The conversation-separated development roster changed")
    held = {s for row in read(held_path)["cases"] for s in row["source_dialogues"]}
    # The first verifier also records sessions excluded for overlap with old development.
    from .counterfactual_request_first import build

    eligible, _, _, _ = build()
    permitted_dialogues = {s for row in eligible for s in row["source_dialogues"]}
    rows, rejected = [], Counter()
    for sid in sorted(permitted_dialogues - held):
        dialogue = train[sid]
        turns, messages = dialogue["turns"], sgd.originals(dialogue)
        for index, turn in enumerate(turns):
            if not index or turn["speaker"] != "USER" or len(turn["frames"]) != 1:
                continue
            frame, = turn["frames"]
            if {a["act"] for a in frame["actions"]} != {"REQUEST_ALTS"}:
                continue
            if why := REVIEWED_EXCLUSIONS.get(f"{sid}:{index}"):
                rejected[why] += 1
                continue
            result, why = verify(turns, index, frame)
            if why:
                rejected[why] += 1
                continue
            options, state, offers = result
            cid = key("published-alternative-request-v1", sid, str(index), turn["utterance"])
            choices = [[messages[i]["id"] for i in sorted(option)] for option in options]
            row = {
                "case_id": cid, "family": key("published-request-first-family", sid),
                "source_dialogues": [sid], "source_service": frame["service"],
                "source_row": f"{sid}:{index}", "history": messages[:index],
                "question": messages[index] | {"id": cid + "-q"},
                "accepted_selections": choices,
                "supporting_originals": sorted(set.intersection(*map(set, choices))),
                "verified_distractors": [], "status": "insufficient", "synthetic": False,
                "distinction": "prior_constraints_and_offers",
                "request_origin": "verbatim_published_user_turn",
                "source_check": {"active_constraints": {k: sorted(v) for k, v in state.items()},
                                 "options_already_offered": offers},
            }
            if invalid := reason_to_exclude(row):
                raise ValueError(invalid)
            rows.append(row)
    info = {"requests": len(rows), "conversations": len({r["family"] for r in rows}),
            "selection_sizes": Counter(min(map(len, r["accepted_selections"])) for r in rows),
            "many_valid_sets": sum(len(r["accepted_selections"]) > 1 for r in rows),
            "rejected": rejected, "published_source_pins": pins, "answering_calls": 0}
    if preview:
        examples = sorted(rows, key=lambda r: key("review-alternative-request", r["case_id"]))
        for row in examples[:25]:
            ids = set().union(*map(set, row["accepted_selections"]))
            print(row["source_row"], row["question"]["text"],
                  [m["text"] for m in row["history"] if m["id"] in ids], row["source_check"])
    elif rows:
        path = FIT / "published-alternative-fit.json"
        write_new(path, {"cases": rows, "pairs": [], "answering_calls": 0})
        write_new(FIT / "published-alternative-fit-receipt.json", info | {"sha256": digest(path)})
    print(info, flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--preview", action="store_true")
    run(parser.parse_args().preview)
