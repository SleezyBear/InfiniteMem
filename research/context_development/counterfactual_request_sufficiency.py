"""Teach the difference between asking which fact was said and supplying it now."""

from research.context_interaction.data import original
from research.context_selection.data import digest, read

from .counterfactual_data import add_pair, key, write_new
from .counterfactual_request_scope_data import OUT, write_roster
from .counterfactual_topical import inputs
from .counterfactual_verified_scale import OUTPUT

# In each pair the question that asks which alternative was actually stated
# needs the original. The second request supplies its own fact and can be done
# directly. The histories are unedited and identical between the two requests.
REVIEW = (
    ("t_ef4d6fde-f667-46ec-b7cb-86372fcc99fe", 18, (12,),
     "Did I say James Earl Jones got $7,500 for the Vader lines, or $75,000?",
     "James Earl Jones got $7,500 for the Vader lines. Put that in a short caption."),
    ("t_9f0553e9-80e0-4a77-904e-3d15bd8e1e8e", 24, (18,),
     "Did I say fish smells make me feel sick, or just that I don't like the smell?",
     "The smell of cooked fish makes me feel sick. Can you soften the wording?"),
    ("t_74762ee0-e050-46c3-9ffa-bfbe5cedd6e2", 12, (8,),
     "Did I say Norway buys a hundred copies of newly published books or a thousand?",
     "Norway buys a thousand copies when you publish a book. Make this fit in a short note."),
    ("t_a82f908c-621a-493c-8304-b706eaa2411a", 8, (7,),
     "Did you say Burger King wanted people to unfriend five friends or ten?",
     "Burger King offered one Whopper for unfriending ten people. Word that more simply."),
    ("t_5397f181-bf93-4e5f-bb20-577c61649192", 18, (16,),
     "Which track did I say I kept playing, In the End or Numb?",
     "I kept playing In the End over and over. Can you make that sound less repetitive?"),
    ("t_7b7353ed-e29e-4ce5-9546-73491cbd401f", 6, (3,),
     "Did you say the Cubs beat the Indians in 2015 or 2016?",
     "The Cubs beat the Indians in 2016. Use that to make a simple flashcard."),
    ("t_2e638288-5daa-4d4e-94e5-4de2575f4b7c", 10, (9,),
     "Did you say Thom Yorke played guitar or laptop on some Radiohead records?",
     "Thom Yorke was credited with playing laptop on some Radiohead records. Make it a headline."),
    ("t_c1ac3e14-8b61-4574-95d4-dc78535c0f01", 12, (9,),
     "Which did you say Bill Murray called the best comedy, Kung Fu Hustle or Groundhog Day?",
     "Bill Murray called Kung Fu Hustle the best comedy ever. Give me a short version."),
    ("t_c55e4f1c-dcfd-4fa5-9e7c-3bc059d4a62f", 6, (1, 2),
     "Which actor did you say you liked, and was the House salary I gave $700,000 or $70,000?",
     "Hugh Laurie was paid $700,000 per episode of House. Make this a quick one-sentence note."),
    ("t_f8ef39b1-05ce-4173-8702-62780b4ab54e", 6, (5,),
     "Was the 1916 football score you mentioned 22–0 or 222–0?",
     "The 1916 football game ended 222–0. How would you read that score aloud?"),
    ("t_d22b3050-f16e-4eae-9916-86d7f55d21b5", 15, (13,),
     "You mentioned an offer to LeBron at 18. Was that from Reebok or Nike?",
     "At 18 LeBron received an offer from Reebok. Give me a neutral headline for that."),
    ("t_25ef1cd6-908a-49bd-a789-c3121c2e3b25", 16, (13,),
     "Did you say Audi improved its horns because of heavy use in India or because of snow?",
     "Audi improved its horns after heavy use in India. Make that brief and clear."),
)


def run():
    raw, allowed, excluded, source_sha, _ = inputs()
    source = OUTPUT / "fit.json"
    if digest(source) != read(OUTPUT / "source-receipt.json")["fit_sha256"]:
        raise ValueError("The audited fitting population changed")
    eligible = {sid for row in read(source)["cases"] for sid in row["source_dialogues"]}
    cases, pairs = [], []
    for sid, end, indices, past, current in REVIEW:
        if sid not in eligible or sid not in allowed or raw[sid]["article_url"] in excluded:
            raise ValueError("A reviewed original belongs to a different population")
        history = original(raw, sid)[:end]
        refs = [history[i]["id"] for i in indices]
        family = key("request-supplies-fact", sid, past)
        rows = []
        for prompt, choice in ((past, refs), (current, [])):
            cid = key(family, prompt)
            rows.append({
                "case_id": cid, "family": family, "history": history,
                "source_dialogues": [sid], "source_service": "Topical-Chat human dialogue",
                "source_row": f"{sid}:{end}", "synthetic": True,
                "request_origin": "offline_source_reviewed_question",
                "distinction": "recalled_vs_supplied_fact",
                "question": {"id": cid + "-q", "conversation_id": sid, "timestamp": "",
                             "text": prompt, "role": "user"},
                "accepted_selections": [choice], "supporting_originals": [],
                "verified_distractors": [],
                "status": "sufficient" if choice else "no_history_needed",
            })
        cases.extend(rows)
        add_pair(pairs, *rows, "same_history_requested_fact_vs_supplied_fact")
    stem = "request-sufficiency-fit"
    checksum = write_roster(stem, cases, pairs)
    write_new(OUT / f"{stem}-receipt.json", {
        "sha256": checksum, "source_sha256": source_sha, "verified_fit_sha256": digest(source),
        "verified_pairs": len(pairs), "distinct_requests": len(cases), "answering_calls": 0,
    })


if __name__ == "__main__":
    run()
