"""Register reviewed meaning changes in intact conversational histories."""

from research.context_interaction.data import original
from research.context_selection.data import digest, read

from .counterfactual_data import add_pair, key, write_new
from .counterfactual_request_scope_data import OUT, write_roster
from .counterfactual_topical import inputs
from .counterfactual_verified_scale import OUTPUT

# Only registered training conversations are eligible. Each prompt pair changes
# what must be retrieved while the original message sequence stays fixed.
REVIEW = (
    ("ef4d6fde", 18, (
        ("Which two systems did you say you played the older Star Wars games on?", ((11,),)),
        ("What made Kylo Ren feel different to you in The Force Awakens?", ((15,),)),
    )),
    ("7b7353ed", 6, (
        ("Why did you call the Indians your team, and when did the Cubs beat them?", ((3, 5),)),
        ("What did you claim about the Cubs winning a World Series while the Ottoman Empire "
         "was still around?", ((1,),)),
    )),
    ("9f0553e9", 24, (
        ("How does the smell of fish affect me when someone cooks it inside?", ((18,),)),
        ("What's my usual approach when I'm cooking just to get myself fed?", ((16,),)),
    )),
    ("9f0553e9", 24, (
        ("What did I guess could explain why the jellyfish seems immortal?", ((22,),)),
        ("What childhood scene did I say comes back to me when I smell summer rain?", ((2,),)),
    )),
    ("2e638288", 10, (
        ("Which singer got called the best country singer for people who don't listen to "
         "country, and whose record did I say she'd been listening to?", ((2, 3),)),
        ("Who did you say was credited with playing a laptop on Radiohead albums?", ((9,),)),
    )),
    ("c1ac3e14", 12, (
        ("Which movie did you say Bill Murray thought was the best comedy ever?", ((9,),)),
        ("Which movie was the one you said you'd already seen about a dozen times?", ((11,),)),
    )),
    ("74762ee0", 12, (
        ("What did I say the Norwegian government does when you publish a book?", ((8,),)),
        ("How many adults in the United States did you say have a library card?", ((9,),)),
    )),
    ("a82f908c", 8, (
        ("What did I say made 212 easier to dial as a New York area code?", ((2,),)),
        ("How thick did you say the undersea data cables are, and where are they laid?", ((1,),)),
    )),
    ("5397f181", 18, (
        ("What was the name of the Linkin Park record, and which track did I keep replaying?",
         ((14, 16),)),
        ("Why did you avoid getting records at Walmart, and what SNL sketch did you like?",
         ((11, 13),)),
    )),
    ("346b0a01", 14, (
        ("Which presidents did I actually name as two of the wealthiest?", ((10,),)),
        ("Which president did you say was the first to be photographed at an inauguration?",
         ((7,),)),
    )),
)


def run():
    raw, eligible, excluded, source_sha, _ = inputs()
    source = OUTPUT / "fit.json"
    if digest(source) != read(OUTPUT / "source-receipt.json")["fit_sha256"]:
        raise ValueError("The audited fitting source changed")
    allowed = {sid for row in read(source)["cases"] for sid in row["source_dialogues"]}
    sessions = {sid[2:10]: sid for sid in sorted(allowed & eligible)
                if raw[sid]["article_url"] not in excluded}
    if len(sessions) != sum(raw[sid]["article_url"] not in excluded for sid in allowed & eligible):
        raise ValueError("Training conversation prefixes must be unique")
    cases, pairs = [], []
    for prefix, until, requests in REVIEW:
        sid = sessions[prefix]
        messages = original(raw, sid)
        history, source_turn = messages[:until], messages[until]
        family = key("reviewed-conversation-meaning", sid, *(question for question, _ in requests))
        rows = []
        for question, choices in requests:
            cid = key(family, question)
            refs = [[history[index]["id"] for index in choice] for choice in choices]
            rows.append({
                "case_id": cid, "family": family, "source_dialogues": [sid],
                "source_service": "Topical-Chat human dialogue", "source_row": source_turn["id"],
                "distinction": "conversation_meaning", "history": history,
                "question": source_turn | {"id": cid + "-q", "text": question},
                "accepted_selections": refs, "status": "sufficient", "synthetic": True,
                "request_origin": "offline_source_reviewed_question", "verified_distractors": [],
                "supporting_originals": [],
            })
        cases.extend(rows)
        add_pair(pairs, *rows, "same_history_reviewed_meaning_change")
    stem = "conversation-meaning-fit"
    checksum = write_roster(stem, cases, pairs)
    write_new(OUT / f"{stem}-receipt.json", {
        "sha256": checksum, "source_sha256": source_sha, "verified_fitting_sha256": digest(source),
        "distinct_requests": len(cases), "comparisons": len(pairs), "answering_calls": 0,
    })


if __name__ == "__main__":
    run()
