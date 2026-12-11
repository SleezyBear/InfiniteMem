"""Register fitting-only human follow-ups with individually checked evidence."""

from research.context_interaction.data import original
from research.context_selection.data import digest, read

from .counterfactual_data import add_pair, key, write_new
from .counterfactual_request_scope_data import OUT, write_roster
from .counterfactual_topical import inputs
from .counterfactual_verified_scale import OUTPUT

# Each prefix was read in full. An insufficient request still retains an original
# that identifies what the speaker is asking about. Matched edits supply that
# identification in the request itself while leaving the same history available.
REVIEW = (
    ("t_346b0a01-f5b8-448d-bc95-1833aedd5fbe", 14, (13,), (3, 5, 7),
     "The previous speaker asks about the first president to occupy the White House.",
     "Who was the first president to live in the White House?"),
    ("t_2e638288-5daa-4d4e-94e5-4de2575f4b7c", 10, (), (),
     "The request explicitly asks for a definition of prog rock. The Radiohead anecdote is extra.",
     None),
    ("t_c1ac3e14-8b61-4574-95d4-dc78535c0f01", 12, (11,), (),
     "The previous question identifies bromantic comedies. The history never defines them.",
     "I haven't heard the term bromantic comedies before. What are they?"),
    ("t_f8ef39b1-05ce-4173-8702-62780b4ab54e", 6, (5,), (),
     "The 1916 game with the 222–0 score is the event. The explanation is missing.",
     "How did a team come to lose a 1916 football game 222–0?"),
    ("t_5397f181-bf93-4e5f-bb20-577c61649192", 18, (17,), (13, 14, 16),
     "The 94-week chart run is the referent. The earlier Linkin Park discussion is separate.",
     None),
    ("t_9f0553e9-80e0-4a77-904e-3d15bd8e1e8e", 24, (23,), (19, 20, 22),
     "The FDA book-burning was the topic. Its date and subject are not given.",
     "What were the books the FDA burned about, and when did that occur?"),
    ("t_ef4d6fde-f667-46ec-b7cb-86372fcc99fe", 18, (17,), (),
     "Only the last original states the claim that Star Wars led to Titanic and Avatar.",
     "How is Star Wars responsible for Titanic and Avatar being made?"),
    ("t_74762ee0-e050-46c3-9ffa-bfbe5cedd6e2", 12, (11,), (),
     "The pronoun refers to the UK edition of That '70s Show. Its title was not mentioned.",
     "What was the UK version of That '70s Show called?"),
    ("t_ef2d3e60-32b9-4eba-be26-bbb73cab52f8", 8, (7,), (4, 5, 6),
     "The speaker introduces Jon Hamm. The preceding salary exchange concerns Hugh Laurie.",
     "I'm not sure who Jon Hamm is. Can you tell me?"),
    ("t_dd450482-027a-4278-bb20-61a661027db4", 8, (7,), (2, 3, 4),
     "The preceding message identifies the Family Guy episode as the Stephen King one.",
     "What happened in the Stephen King episode of Family Guy?"),
    ("t_a82f908c-621a-493c-8304-b706eaa2411a", 8, (7,), (3, 5, 6),
     "The action was Burger King's Whopper offer for unfriending ten people.",
     "Why would Burger King give out a Whopper for unfriending ten people?"),
    ("t_87d05bcd-6ea1-4019-8857-454b9bf07cb8", 6, (), (3, 4, 5),
     "The question explicitly shifts to Michael Caine. The earlier reason is about Jim Carrey.",
     None),
)


def run():
    raw, allowed, excluded, source, registration = inputs()
    fit = OUTPUT / "fit.json"
    fit_hash = read(OUTPUT / "source-receipt.json")["fit_sha256"]
    if digest(fit) != fit_hash:
        raise ValueError("The audited fitting source changed")
    fitting = {sid for row in read(fit)["cases"] for sid in row["source_dialogues"]}
    cases, pairs = [], []
    for sid, position, refs, misleading, explanation, rewording in REVIEW:
        if sid not in fitting or sid not in allowed or raw[sid]["article_url"] in excluded:
            raise ValueError("A reviewed source is outside the authorized training conversations")
        messages = original(raw, sid)
        current = messages[position]
        if current["role"] != "user" or any(i >= position for i in (*refs, *misleading)):
            raise ValueError("The reviewed question or its evidence is out of sequence")
        family = key("verbatim-followup", sid, str(position))
        row = {
            "case_id": family, "family": family, "source_dialogues": [sid],
            "source_service": "Topical-Chat human dialogue", "source_row": current["id"],
            "history": messages[:position], "question": current | {"id": family + "-q"},
            "accepted_selections": [[messages[i]["id"] for i in refs]],
            "verified_distractors": [messages[i]["id"] for i in misleading],
            "required_facts": [], "supporting_originals": [messages[i]["id"] for i in refs],
            "status": "insufficient" if refs else "no_history_needed",
            "distinction": "human_followup", "synthetic": False, "source_review": explanation,
        }
        cases.append(row)
        if rewording:
            cid = key(family, rewording)
            edited = row | {
                "case_id": cid, "question": row["question"] | {"id": cid + "-q", "text": rewording},
                "accepted_selections": [[]], "supporting_originals": [], "synthetic": True,
                "status": "no_history_needed", "source_review": (
                    "The request identifies the missing fact in its own words. No prior original "
                    "answers it or is needed to identify what it asks about."
                ),
            }
            cases.append(edited)
            add_pair(pairs, row, edited, "question_resolves_referent")
    name = "verbatim-followup-fit"
    checksum = write_roster(name, cases, pairs)
    write_new(OUT / f"{name}-receipt.json", {
        "sha256": checksum, "source_sha256": source, "registered_scale_sha256": registration,
        "fitting_sha256": fit_hash, "verbatim_requests": len(REVIEW),
        "reviewed_request_interventions": len(pairs), "answering_calls": 0,
    })


if __name__ == "__main__":
    run()
