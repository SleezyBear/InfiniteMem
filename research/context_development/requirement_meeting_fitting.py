"""Review original meeting requests and pin their exact requirement bindings."""

import argparse
from pathlib import Path

from llm_memory_lab.store import Message
from research.context_selection.data import digest, read

from .counterfactual_data import key, write_new

OUTPUT = Path("outputs/requirement-binding")
DATA = Path("outputs/context-selection-representation/data")

# Narrow reviewed cases from the released training meetings. Only claims whose
# direct evidence or support was checked against intact speaker turns enter fit.
REVIEW = (
    (1, (
        (("restrict actions by object type", (224,), ()),),
    ), "Grad D uses Enter for a public place and Vista for a landmark to avoid an explosion."),
    (2, (
        (("test the single KLT", (336, 338), ()),
         ("professor acceptance and condition", (339, 341), (338,))),
    ), "One KLT at the end replaces multiple KLTs. The professor says to try it if time allows."),
    (3, (
        (("shorter latency", (366,), ()), ("improved system", (375,), (366,))),
        (("shorter latency", (370,), ()), ("improved system", (375,), (370,))),
    ), "The professor states the shorter latency twice. The VAD explanation is by PhD A."),
    (5, (
        (("unknown costs and preparation", (149,), ()),
         ("expected effect on existing services", (151,), ()),
         ("whether to give an estimate", (153,), (152,))),
    ), "Morgan states the outstanding uncertainty, then explains why she cannot give a figure."),
    (6, (
        (("what the vector represents", (389,), ()),
         ("input to feature mapping", (393,), ()), ("current limit to detection", (401,), ())),
        (("what the vector represents", (389,), ()),
         ("input to feature mapping", (395,), ()), ("current limit to detection", (401,), ())),
    ), "Grad A describes binary phonological features and repeats the mapping in two turns."),
    (9, (
        (("what was synthesized", (158,), ()),
         ("opinion about the sound", (160, 162), (158,)),
         ("what the system leaves out", (178,), ())),
    ), "PhD D sounds like whispering and says the system ignores the excitation."),
    (13, (
        (("input being detected", (88,), ()),
         ("detector and mixture change", (90, 98), ()),
         ("training and pre-segmentation", (92, 94), ())),
    ), "The speaker describes their own detector, modification and segmentation work."),
)
FOLLOWUP = (
    (0, (
        (("button closes the circuit", (151,), ()), ("chip identifies the button", (153,), ()),
         ("signal amplification and infrared delivery", (155,), ())),
    ), "The designer describes the connection, the chip's identification and the TV response."),
    (4, (
        (("why she chose a butterfly", (187,), ()), ("where it landed and its colors", (189,), ()),
         ("confirmation of the peacock comparison", (192,), (190,)),
         ("what she did after it landed", (195,), ())),
    ), "The manager supplies the peacock analogy that Marketing accepts in the next reply."),
    (6, (
        (("what younger survey respondents valued", (28,), ()),
         ("fixed vocabulary and channel switching limitations", (30,), ()),
         ("training time, visitors and accents", (32,), ())),
    ), "Marketing calls the design attractive and describes specific problems with practical use."),
    (7, (
        (("ease of use and frequently used buttons", (58,), ()),
         ("covered controls, grip and power usage", (60,), ())),
    ), "User Interface gives the design preferences. The later engineer's screen is a new topic."),
    (9, (
        (("flip design and button placement", (206, 209), ()),
         ("other participants' reaction", (207, 208), (206,))),
        (("flip design and button placement", (206, 209), ()),
         ("other participants' reaction", (207, 210), (206,))),
    ), "The brief approvals refer to the proposed flip design. Marketing affirms it twice."),
    (10, (
        (("user-centered design and fewer buttons", (78,), ()),
         ("cost and complexity of a universal model", (78,), ()),
         ("focus on TV operation and appearance", (78,), ())),
    ), "The same turn explains all three ideas. The later fragments repeat the appearance point."),
    (11, (
        (("thumb power button", (29,), ()), ("channel up", (31,), ()),
         ("channel down", (31,), ()), ("volume up", (31,), ()), ("volume down", (31,), ()),
         ("blue lock button", (33,), (32,)), ("mute button", (35,), ()),
         ("numeric keypad", (39,), ())),
    ), "The question about the blue control supplies the physical description of the lock button."),
)


def run(*, followup=False):
    queue_path = OUTPUT / (
        "meeting-binding-followup-queue.json" if followup else "meeting-fit-source-queue-v2.json"
    )
    queue = read(queue_path)
    if queue["source_list_sha256"] != digest(DATA / "meeting-sources.json"):
        raise ValueError("The approved meeting source list changed")
    cases = []
    for index, alternatives, review in FOLLOWUP if followup else REVIEW:
        row = queue["cases"][index]
        path = DATA / row["file"]
        if path.parent.name != "train" or digest(path) != row["sha256"]:
            raise ValueError("The reviewed fitting transcript changed")
        release = read(path)
        turns = release["meeting_transcripts"]
        query = release["explainable_qmsum"]["specific_query_list"][row["request_index"]]
        if query["query"] != row["question"]:
            raise ValueError("The original published question changed")
        start, end = row["bounds"]
        session = f"meeting:{path.stem}"

        def identity(i):
            if not start <= i <= end:
                raise ValueError("A reviewed original lies outside the registered excerpt")
            return f"{session}:{i}"

        history = [vars(Message(identity(i), session, "", f"speaker:{turns[i]['speaker']}",
                                turns[i]["content"])) for i in range(start, end + 1)]
        bindings = []
        for alternative in alternatives:
            bindings.append([{
                "requirement": name, "availability": "available",
                "facts": [identity(i) for i in facts],
                "support": [identity(i) for i in supports],
                "dependencies": [[identity(i), identity(j)] for i in supports for j in facts],
            } for name, facts, supports in alternative])
        accepted = [sorted({
            message for req in option for message in (*req["facts"], *req["support"])
        }) for option in bindings]
        identity_key = key("binding-meeting-request", session, str(row["request_index"]))
        cases.append({
            "case_id": identity_key, "family": session, "source_dialogues": [session],
            "source_service": release["domain"],
            "source_row": f"{row['file']}:{row['request_index']}",
            "question": vars(Message(identity_key + "-q", session, "", "user", query["query"])),
            "history": history, "status": "sufficient", "synthetic": False,
            "requirement_bindings": bindings, "accepted_selections": accepted,
            "verified_distractors": [], "source_review": review, "original_request_verified": True,
        })
    filename = "meeting-binding-followup-fit.json" if followup else "meeting-reviewed-fit.json"
    path = OUTPUT / filename
    write_new(path, {"cases": cases, "pairs": [], "answering_calls": 0})
    write_new(path.with_name(path.stem + "-receipt.json"), {
        "sha256": digest(path), "source_queue_sha256": digest(queue_path),
        "verbatim_requests": len(cases), "fitting_only": True, "answering_calls": 0,
    })


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--followup", action="store_true")
    run(followup=parser.parse_args().followup)
