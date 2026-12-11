"""Add verbatim first requests and manually checked natural follow-ups from fitting sources."""

import re
from collections import Counter

from research.context_selection.data import digest, read

from . import state_supervision as sgd
from .counterfactual_data import key, source_inputs, write_new
from .counterfactual_request_first import FIT, frame_at
from .counterfactual_request_scope_data import OUT
from .counterfactual_verified_scale import reason_to_exclude

# Offline source annotations. Turn indices only identify the published originals.
# Each negative was checked to concern a different event, venue or business.
REVIEWED = (
    ("1_00025", 10, (9,), (7,), "insufficient", "Hana's address is for the previous restaurant."),
    ("1_00071", 12, (11,), (9,), "insufficient", "The liquor response was about Che Fico."),
    ("2_00033", 10, (9,), (7,), "insufficient", "Shabu Club and Shabu House are different."),
    ("12_00002", 10, (9,), (), "insufficient", "Pier 17 is known. The new start time is absent."),
    ("61_00015", 20, (19,), (17,), "insufficient", "The music answer was for Bistro Aix."),
    ("61_00103", 8, (7,), (5,), "insufficient", "The earlier phone was for Balboa Dental Care."),
    ("98_00012", 12, (11,), (9,), "insufficient", "The hip-hop category was for Blowout."),
    ("98_00058", 10, (5, 7, 9), (), "sufficient", "Both events are at Observatory North Park."),
    ("98_00074", 8, (7,), (5,), "insufficient", "The address belongs to Nationals Park."),
    ("98_00077", 12, (7, 9, 11), (), "sufficient", "Both events use the same Stanford Stadium."),
    ("98_00108", 12, (11,), (9,), "sufficient", "The requested venue is the Regent Theater."),
)
NEW_REQUEST = re.compile(
    r"\b(?:I (?:need|want|would like|am looking|am searching)|I['’]m (?:looking|searching)|"
    r"(?:could|can|would) you (?:help|find|book|suggest|show)|please (?:find|book|help))\b",
    re.IGNORECASE,
)
PREVIOUS = re.compile(
    r"\b(?:again|as before|as usual|same (?:one|place|time)|we discussed|you mentioned|"
    r"the other|that (?:one|place|time)|previous|another|repeat|remind)\b", re.IGNORECASE,
)


def case(dialogue, at, choices, distractors, status, explanation, *, history=None):
    messages = sgd.originals(dialogue)
    sid = dialogue["dialogue_id"]
    q = messages[at]
    cid = key("native-continuation", sid, str(at), q["text"])
    service, = dialogue["turns"][at]["frames"]
    row = {
        "case_id": cid, "family": key("published-request-first-family", sid),
        "source_dialogues": [sid], "source_service": service["service"],
        "history": messages[:at] if history is None else history,
        "question": q | {"id": cid + "-q"},
        "accepted_selections": [[messages[i]["id"] for i in choices]],
        "supporting_originals": [messages[i]["id"] for i in choices[:-1]],
        "verified_distractors": [messages[i]["id"] for i in distractors],
        "source_row": f"{sid}:{at}", "status": status, "synthetic": history is not None,
        "request_origin": "verbatim_published_user_turn", "source_review": explanation,
    }
    if reason := reason_to_exclude(row):
        raise ValueError(f"Invalid source review at {sid}:{at}: {reason}")
    return row


def run():
    raw, _, sources = source_inputs("train")
    registered = FIT / "published-request-fit.json"
    if digest(registered) != read(FIT / "published-request-fit-receipt.json")["sha256"]:
        raise ValueError("Registered natural fitting conversations changed")
    allowed = {sid for row in read(registered)["cases"] for sid in row["source_dialogues"]}
    spoken = read(FIT / "spoken-request-source-audit.json")
    reviewed = [case(raw[sid], at, selected, wrong, status, explanation)
                for sid, at, selected, wrong, status, explanation in REVIEWED if sid in allowed]
    audited = reviewed + spoken["accepted_training_cases"]
    donor_source = FIT / "reviewed-open-conversation-fit.json"
    if digest(donor_source) != read(FIT / "reviewed-open-conversation-fit-receipt.json")["sha256"]:
        raise ValueError("Unrelated original conversations changed")
    donors = read(donor_source)["cases"]
    fresh, seen = [], set()
    for sid in sorted(allowed):
        dialogue = raw[sid]
        turns = dialogue["turns"]
        index = next(i for i, turn in enumerate(turns) if turn["speaker"] == "USER")
        utterance = turns[index]["utterance"]
        if len(turns[index]["frames"]) != 1 or not NEW_REQUEST.search(utterance):
            continue
        if PREVIOUS.search(utterance) or sgd.identity(utterance) in seen:
            continue
        service = turns[index]["frames"][0]["service"]
        frame = frame_at(turns[index], service)
        if "INFORM_INTENT" not in {a["act"] for a in frame["actions"]}:
            continue
        donor = min(donors, key=lambda r: key("unrelated-source-history", sid, r["case_id"]))
        history = donor["history"] + sgd.originals(dialogue)[:index]
        added = case(dialogue, index, (), (), "no_history_needed",
                     "The first user turn starts a new task. The earlier chat is unrelated.",
                     history=history)
        added["source_dialogues"] += donor["source_dialogues"]
        fresh.append(added)
        seen.add(sgd.identity(utterance))
    files = {"fresh-requests-fit": fresh, "audited-natural-continuation-fit": audited}
    for stem, rows in files.items():
        path = OUT / f"{stem}.json"
        write_new(path, {"cases": rows, "pairs": [], "answering_calls": 0})
        write_new(path.with_name(path.stem + "-receipt.json"), {
            "sha256": digest(path), "distinct_authored_requests": len(rows),
            "source_shas": sources, "from_registered_fitting_only": True,
            "status": Counter(row["status"] for row in rows), "answering_calls": 0,
        })
        print(stem, len(rows), flush=True)


if __name__ == "__main__":
    run()
