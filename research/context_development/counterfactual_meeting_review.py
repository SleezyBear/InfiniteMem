"""Build original-message supervision from individually reviewed meeting topics."""

import argparse
from pathlib import Path

from llm_memory_lab.store import Message
from research.context_selection.data import digest, read

from .counterfactual_data import key, write_new
from .counterfactual_request_scope_data import OUT
from .counterfactual_verified_scale import reason_to_exclude

DATA = Path("outputs/context-selection-representation/data")
# Topic bounds include the competing remarks. Labels were checked against the
# full bounded exchange instead of inferred from the published answer spans.
REVIEW = (
    ("ES2008d", 4, (426, 438), None, ((429, 433, 435),),
     "Confusion about variants, one color per button, and up to three button colors."),
    ("Bro007", 4, (326, 343), None, ((336, 338, 339, 341),),
     "A single KLT at the end was untested, low-maintenance, and conditional on time."),
    ("ES2002b", 4, (331, 356), None, ((338, 341, 348, 356),),
     "Accessibility, less need to find the remote, recognition failures, and cost."),
    ("TS3005a", 3, (260, 273), None, ((261, 262, 268, 271),),
     "All ages and markets, British TV differences, and the potential cost consequence."),
    ("IS1001a", 4, (178, 189),
     "What were they going to bundle with the remote? Did they settle on making it optional?",
     ((184, 187, 188),), "The plastic and waterproof box were proposed. Packaging was open."),
    ("ES2015c", 5, (479, 509),
     "Which chip did they end up choosing, and what feature made them step up from simple?",
     ((496, 508), (500, 508), (502, 508), (496, 507), (500, 507), (502, 507)),
     "Repeated selections of the regular chip are valid alternatives. Lighting explains it."),
    ("TS3008a", 5, (260, 273),
     "Why did they want to group the buttons by function? How would that work for text?",
     ((264, 267, 269),), "Changing layouts confuse older people. Text functions go together."),
    ("education_8", 4, (33, 41),
     "Why was it hard to intervene quickly, and what softer measures were proposed?",
     ((34, 35),), "Cumbersome interventions prompted advice, guidance and enhanced monitoring."),
)

SUPPLEMENT = (
    ("Bed004", 1, (41, 56),
     "Were there really two different actors, and what clue did Grad C worry would give it away?",
     ((44, 45, 50), (45, 47, 50)),
     "The same person did both roles. Grad C worried a duplicate voice would expose it."),
    ("Bro016", 4, (464, 483),
     "Which of PhD F's two acoustic categories did they say was easier to measure in the signal?",
     ((472,),), "F says acoustic events are fairly easy to measure. E discusses another concept."),
    ("education_12", 10, (148, 155),
     "Could Julie give a ballpark figure for unforeseen costs? What baseline data had New Zealand?",
     ((152, 153),), "She declined the estimate and identified the three-month recording period."),
    ("covid_10", 4, (141, 144),
     "Who did Freeland say was already in touch with the plant and provincial authorities?",
     ((143,),), "Freeland identifies the Minister of Agriculture."),
    ("ES2002a", 4, (168, 181),
     "Did they have information on the competing products? What did the manager want to know?",
     ((170, 171, 173),), "The manager says no and wants to know what the same money buys."),
    ("ES2003c", 1, (129, 145),
     "What worried Marketing about fitting lights into the soft remote? Why avoid titanium?",
     ((137, 139),), "Titanium is costly overkill. Attaching LEDs to soft material is unresolved."),
    ("TS3006b", 2, (252, 264),
     "Which functions stay on the device, and where do the configuration options go?",
     ((256, 261),), "Basic functions are on the device. Configuration options are on the screen."),
    ("ES2007d", 2, (55, 78),
     "Why did Marketing think people could use either hand, and what was the mouse example?",
     ((64, 68),), "The control only uses button presses. A mixed-handed family shared one mouse."),
)


def run(*, supplement=False, named_roles=False):
    approved = {row["file"]: row["sha256"] for row in read(DATA / "meeting-sources.json")}
    cases, sources = [], {}
    named_roles = named_roles or supplement
    for name, query_index, bounds, wording, references, explanation in (
        SUPPLEMENT if supplement else REVIEW
    ):
        source = f"ExplainMeetSum/train/{name}.json"
        path = DATA / source
        if approved[source] != digest(path):
            raise ValueError(f"Unverified meeting source: {source}")
        sources[source] = approved[source]
        data = read(path)
        source_question = data["explainable_qmsum"]["specific_query_list"][query_index]["query"]
        lo, hi = bounds
        chat = f"meeting:{name}"
        history = []
        for i in range(lo, hi + 1):
            turn = data["meeting_transcripts"][i]
            if named_roles:
                # The external transcript format already supports named roles.
                # Vendor names are ignored by the learner, so use the actual role.
                original = Message(f"{chat}:{i}", chat, "", f"speaker:{turn['speaker']}",
                                   turn["content"])
            else:
                elapsed = i - lo
                stamp = f"2025-01-01T00:{elapsed // 60:02d}:{elapsed % 60:02d}Z"
                original = Message(f"{chat}:{i}", chat, stamp, "assistant", turn["content"],
                                   turn["speaker"])
            history.append(vars(original))
        cid = key("reviewed-meeting-request", name, str(query_index))
        request_stamp = "" if named_roles else "2025-01-01T00:01:00Z"
        request_text = wording or source_question
        question = vars(Message(cid + "-q", chat, request_stamp, "user", request_text))
        selections = [[f"{chat}:{i}" for i in option] for option in references]
        row = {
            "case_id": cid, "family": chat, "source_dialogues": [chat],
            "source_service": data["domain"], "history": history, "question": question,
            "accepted_selections": selections, "supporting_originals": [],
            "verified_distractors": [], "status": "sufficient", "source_review": explanation,
            "source_row": f"{source}:{query_index}", "synthetic": wording is not None,
            "request_origin": "edited_human_request" if wording else "verbatim_published_user_turn",
        }
        if reason := reason_to_exclude(row):
            raise ValueError(f"Invalid transcript reference: {reason}")
        cases.append(row)
    if supplement:
        stem = "meeting-scope-supplement-fit"
    elif named_roles:
        stem = "meeting-scope-named-roles-fit"
    else:
        stem = "meeting-scope-fit"
    path = OUT / f"{stem}.json"
    write_new(path, {"cases": cases, "pairs": [], "answering_calls": 0})
    write_new(OUT / f"{stem}-receipt.json", {
        "sha256": digest(path), "sources": sources, "training_only": True, "answering_calls": 0,
        "speaker_location": "role" if named_roles else "model",
    })


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--supplement", action="store_true")
    parser.add_argument("--named-roles", action="store_true")
    args = parser.parse_args()
    run(supplement=args.supplement, named_roles=args.named_roles)
