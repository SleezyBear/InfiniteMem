"""Verify what a short conversational reply depends on in original fit dialogues."""

import argparse

from research.context_interaction.data import original
from research.context_selection.data import digest, read

from .counterfactual_data import key, write_new
from .counterfactual_request_scope_data import OUT, write_roster
from .counterfactual_topical import inputs
from .counterfactual_verified_scale import OUTPUT

# These cover short agreement, disagreement, incomplete understanding and
# adjacent distractors. Each question asks for facts present on both sides.
REVIEW = (
    ("t_ac32d2cb-f28c-4023-a3a6-d5629645d8a5", 11,
     "What older phones did you ask whether I remembered, and what dialing fact did I give?"),
    ("t_5328d32b-04d7-47ee-86ef-46e83bbd263a", 5,
     "What kind of listening website did you mention, and had I heard of it before?"),
    ("t_e0490fb1-895a-46e2-9198-a8a40f2b0689", 12,
     "What did I ask you about the Warriors, and who were you happy to see beat them?"),
    ("t_6677cee6-5d06-4115-9f1c-dbb8178b687e", 7,
     "What did you ask me about the clock, and where did I think it should go?"),
    ("t_c55e4f1c-dcfd-4fa5-9e7c-3bc059d4a62f", 4,
     "Which actor did I ask about after we discussed the salary, and what role did you mention?"),
    ("t_4f1836ca-d844-4150-9a3f-382d59335a62", 5,
     "Which college locker room did you ask if I'd visited, and had I traveled that far?"),
    ("t_967e8865-cfd9-4b95-ab4b-25f7b18e1944", 10,
     "When we moved on from Drake, what did I ask you and which TV crossover did you mention?"),
    ("t_edab5d8f-11cd-4acf-8dc7-e30bed082592", 7,
     "Who did you ask if I'd met in the Europe conversation, and what was my answer?"),
    ("t_d22b3050-f16e-4eae-9916-86d7f55d21b5", 13,
     "What offer came up when we discussed LeBron at 18, and what did I think of the amount?"),
    ("t_82c6e535-03ed-4154-a835-5fd7fdeaa47f", 5,
     "What did you ask about how often I watch the sky, and what Moon example did I mention?"),
    ("t_25ef1cd6-908a-49bd-a789-c3121c2e3b25", 14,
     "Who did I ask about after the car-horn discussion, and did you recognize him?"),
)

SUPPLEMENT = (
    ("t_61fd5c89-f68c-43c1-aa00-732dd5004f8c", 16,
     "What did I ask you about travel, and did you say you get to do it often?", ()),
    ("t_c90dd214-935e-4faa-9177-bb633499a7ea", 16,
     "Who was I asking about with the granny-style shot, and had you seen him do it?", (14,)),
    ("t_592b8e77-deac-4e9e-b1c4-e90e3087321a", 13,
     "Which game were we discussing, and how did I reply when you asked if I play games?", (12,)),
    ("t_bf27b16e-becd-49e6-ab08-bd0c36f8f521", 14,
     "What baseball story did I bring up after kickball, and did you know what happened?", ()),
    ("t_3983d01c-c57e-4ee8-9fad-6ea30f5b6168", 6,
     "Who did I say was Eminem's favorite superhero, and did you already know that?", ()),
    ("t_7a5ee772-f6a0-467d-8f26-54375e3707e6", 4,
     "Whose original career ambition did I bring up, and had you heard about it before?", (3,)),
    ("t_d8637fdc-9eb5-4c72-a32b-b34552f133d8", 4,
     "What did I ask whether you knew about Nevada land ownership? Was it news to you?", ()),
    ("t_0dfcac78-2d99-476d-8906-52f5b2a48e42", 5,
     "What news did you ask whether I'd heard after the radio chat, and how did I reply?", ()),
    ("t_61f30d31-b6ab-4ada-ab91-2e7eec7bdc7c", 7,
     "Which player did you ask if I liked, and what did I think of him?", ()),
    ("t_2cbf16e3-7588-4a28-97a9-bd6900204cff", 12,
     "What did I ask about reality TV, and which show did you say you'd watched before?", ()),
    ("t_f2b1c47a-9dd2-4b9e-ac1b-41e7f4d74dee", 7,
     "What decade did you ask me about, and which show did I say I liked as a kid?", ()),
)

DEVELOPMENT = (
    ("t_17ba5b0b-f387-4c52-a3bd-5bf39f8ad71d", 8,
     "What did I ask after Blockbuster, and what do you leave playing in the background?", ()),
    ("t_417a9c7e-2cab-46f6-aa42-5f3d24531c20", 8,
     "What did I ask whether you knew about the Air Jordan shoes, and did you already know?", ()),
    ("t_46e23142-55ac-4907-b4ea-d875456ea16b", 14,
     "What phone-related program did I ask you about, and did you already know how it worked?", ()),
    ("t_93b07e86-0649-4db7-b089-19567fbd51e2", 8,
     "What did I ask about next weekend, and why did you have mixed feelings?", ()),
    ("t_92513dc8-a362-4942-a314-cdfc6dba0bbd", 12,
     "Which radios did I ask whether you'd heard of, and did you think you could make one?", ()),
    ("t_4158a835-ff82-44e8-a8c3-000acc8ab76f", 6,
     "How did we each reply when asked whether we watch theater much?", (5,)),
    ("t_88620b9d-33d7-4dd4-aac6-c67ac0575b62", 14,
     "Did you say Brady was the best ever when I asked what you thought?", ()),
    ("t_4dde1c1b-9c13-4f77-b052-28e55acaecf2", 17,
     "What genre did you ask if I liked, and which show did I give as a favorite?", ()),
)


def run(*, supplement=False, development=False):
    raw, allowed, excluded, source_sha, _ = inputs()
    split = "development" if development else "fit"
    source = OUTPUT / f"{split}.json"
    if digest(source) != read(OUTPUT / "source-receipt.json")[f"{split}_sha256"]:
        raise ValueError("The verified source population changed")
    eligible = {sid for row in read(source)["cases"] for sid in row["source_dialogues"]}
    if development:
        prior = (OUT / "independent-natural-development.json", OUT / "local-scope-development.json",
                 OUT / "natural-wording-controlled-development.json",
                 OUT.parent / "fresh-open-development.json", OUTPUT / "authored-development.json",
                 OUTPUT / "fit.json")
        used = {sid for path in prior for row in read(path)["cases"]
                for sid in row["source_dialogues"]}
        eligible -= used
    cases, pairs = [], []
    reviewed = DEVELOPMENT if development else SUPPLEMENT if supplement else [
        (*entry, ()) for entry in REVIEW
    ]
    for sid, start, prompt, context in reviewed:
        if sid not in eligible or sid not in allowed or raw[sid]["article_url"] in excluded:
            raise ValueError("A verified reply source is outside the intended source population")
        history = original(raw, sid)[:start + 2]
        ask, reply = history[-2:]
        if ask["role"] == reply["role"] or reply["reply_to"] is not None:
            raise ValueError("The nominated reply is not an unlinked conversational response")
        support = [history[i]["id"] for i in context] + [ask["id"]]
        ref = [*support, reply["id"]]
        family = key("reviewed-reply-dependencies", sid, str(start))
        rows = []
        for linked in (False, True):
            cid = key(family, "explicit-reply" if linked else "conversation-order")
            originals = history[:-1] + [reply | {"reply_to": ask["id"]}] if linked else history
            rows.append({
                "case_id": cid, "family": family, "source_dialogues": [sid],
                "source_service": "Topical-Chat human dialogue", "source_row": reply["id"],
                "distinction": "historical_reply_dependency", "history": originals,
                "question": ask | {"id": cid + "-q", "role": "user", "model": None,
                                   "text": prompt},
                "accepted_selections": [ref], "status": "sufficient", "synthetic": True,
                "request_origin": "reviewed_reply_link_intervention" if linked
                else "offline_source_reviewed_question",
                "verified_distractors": [], "supporting_originals": support,
            })
        a, b = rows
        cases.extend(rows)
        pairs.append({"left": a["case_id"], "right": b["case_id"],
                      "type": "same_question_verified_reply_link", "present_in_both": ref,
                      "stable_necessary": ref, "became_necessary": [], "became_unnecessary": [],
                      "aligned": [], "mass_delta": 0})
    stem = "historical-reply-supplement-fit" if supplement else "historical-reply-dependencies-fit"
    if development:
        stem = "historical-reply-development"
    checksum = write_roster(stem, cases, pairs)
    write_new(OUT / f"{stem}-receipt.json", {
        "sha256": checksum, "source_sha256": source_sha, "verified_source_sha256": digest(source),
        "verified_exchanges": len(pairs), "explicit_link_variants": len(pairs),
        "answering_calls": 0,
    })


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    choice = parser.add_mutually_exclusive_group()
    choice.add_argument("--supplement", action="store_true")
    choice.add_argument("--development", action="store_true")
    args = parser.parse_args()
    run(supplement=args.supplement, development=args.development)
