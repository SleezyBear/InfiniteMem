from collections import Counter

import pytest

pytest.importorskip("torch")

from research.context_development.requirement_scale_slot_scope import certify  # noqa: E402


def frame(service, slot=None, value=None, canonical=None, act="INFORM"):
    actions, slots = [], []
    if slot:
        actions.append({"act": act, "slot": slot, "values": [value],
                        "canonical_values": [canonical or value]})
    return {"service": service, "slots": slots, "actions": actions,
            "state": {"slot_values": {slot: [value]} if slot else {}}}


def dialogue(service, turns):
    return {"services": [service], "turns": [
        {"speaker": speaker, "utterance": text, "frames": frames} for speaker, text, frames in turns]}


def history(name, d):
    return [{"id": f"sgd:{name}:{i}", "conversation_id": f"sgd:{name}",
             "role": "user" if t["speaker"] == "USER" else "assistant", "text": t["utterance"]}
            for i, t in enumerate(d["turns"])]


def build():
    primary = dialogue("Flights_1", [
        ("USER", "Find a flight leaving March 3rd to Paris.",
         [frame("Flights_1", "departure_date", "March 3rd", "2019-03-03")]),
        ("SYSTEM", "There is a flight at 9 am.", [frame("Flights_1")]),
    ])
    unrelated = dialogue("Flights_1", [
        ("USER", "Find a flight leaving May 9th to Rome.",
         [frame("Flights_1", "departure_date", "May 9th", "2019-05-09")]),
        ("SYSTEM", "There is a flight at noon.", [frame("Flights_1")]),
    ])
    literal_rival = dialogue("Flights_2", [
        ("USER", "I need to fly out March 3rd.",
         [frame("Flights_2", "departure_date", "March 3rd", "2019-03-03")]),
    ])
    canonical_rival = dialogue("Flights_2", [
        ("USER", "Book me something for the 3rd of March.",
         [frame("Flights_2", "departure_date", "3rd of March", "2019-03-03")]),
    ])
    other_domain = dialogue("Restaurants_1", [
        ("USER", "A table in Paris please.", [frame("Restaurants_1", "city", "Paris")]),
    ])
    dialogues = {"P": primary, "U": unrelated, "L": literal_rival, "C": canonical_rival,
                 "R": other_domain}
    return dialogues


def test_certifies_only_dialogues_without_the_identifying_value():
    dialogues = build()
    routed = [m for n in ("P", "U", "L", "C", "R") for m in history(n, dialogues[n])]
    gold = ["sgd:P:0"]
    row = {"case_id": "x", "question": {"text": "For the flight request with departure date "
                                                "March 3rd, what was the destination?"},
           "history": routed, "accepted_selections": [gold], "required_facts": gold,
           "supporting_originals": []}
    source = {"source_service": "Flights_1", "source_dialogues": ["P"],
              "history": history("P", dialogues["P"]), "verification": {"ok": True},
              "accepted_selections": [gold]}
    audit = Counter()
    certified = set(certify(row, source, dialogues, audit))
    assert {"sgd:U:0", "sgd:U:1", "sgd:R:0"} == certified
    assert audit["literal_rival_kept_unlabeled"] == 1
    assert audit["canonical_rival_kept_unlabeled"] == 1


def test_rewritten_originals_and_non_identifying_requests_stay_unlabeled():
    dialogues = build()
    routed = history("P", dialogues["P"]) + history("U", dialogues["U"])
    routed[-1] = dict(routed[-1], text="A rewritten version of the system turn.")
    gold = ["sgd:P:0"]
    source = {"source_service": "Flights_1", "source_dialogues": ["P"],
              "history": history("P", dialogues["P"]), "verification": {"ok": True}}
    row = {"case_id": "x", "question": {"text": "For the flight request with departure date "
                                                "March 3rd, what was the destination?"},
           "history": routed, "accepted_selections": [gold], "required_facts": gold,
           "supporting_originals": []}
    audit = Counter()
    assert certify(row, source, dialogues, audit) == []
    assert audit["text_differs_kept_unlabeled"] == 1
    row["question"] = {"text": "Yes, that works for me."}
    assert certify(row, source, dialogues, Counter()) == []
