"""Reviewed original questions and same-history contrasts for binding supervision."""

from pathlib import Path

from research.context_interaction.data import original
from research.context_selection.data import digest, read

from .counterfactual_data import add_pair, key, write_new
from .counterfactual_topical import inputs
from .counterfactual_verified_scale import OUTPUT as VERIFIED

OUTPUT = Path("outputs/requirement-binding")

# Each requirement identifies original facts, followed by interpretive support.
# A missing native entry means the published question was too ambiguous to use.
REVIEWS = (
    (0, (("number of goals", (), (6,)), ("purpose of the game", (), (6,)),
         ("players", (), (6,)), ("video-game version", (), (6,))), (
        "Which game did you usually watch, and did you say you used to play soccer?",
        (("regular viewing", (1,), ()), ("past participation", (5,), ())),
    ), "The new game is identified in turn 6. The ordinary soccer history is separate."),
    (2, (), (
        "What voting requirement did I say forces more deliberation, and who cracked the gavel?",
        (("deliberation rule", (4,), ()), ("person who cracked the gavel", (4,), ())),
    ), "The dress-code question names its subject. The voting rule and gavel are earlier facts."),
    (3, (), (
        "What instrument made the metallic horror-film sounds, and which movie was first "
        "planned as horror?",
        (("instrument", (6,), ()), ("earlier plan", (7,), ())),
    ), "Comfort explains wearing T-shirts, while the original asks why they were invented."),
    (4, (("reason for Facebook's color", (), (12,)),), (
        "Why did the UK version of That '70s Show fail, and who narrated 52 episodes of "
        "Thomas the Tank Engine?",
        (("UK failure", (9,), ()), ("narrator", (5,), (4,))),
    ), "Facebook is named in turn 12. Its color and the reasons for a show failing are separate."),
    (5, (), (
        "What did you say Amazon's CEO put on a mountain, and how long would it run?",
        (("object", (3,), ()), ("duration", (3,), ())),
    ), "The native question identifies the first Amazon customer without the mountain story."),
    (6, None, (
        "When did the first speaker say Spotify launched, and what year had the other speaker "
        "mistakenly thought it launched?",
        (("first speaker's date", (2,), ()), ("second speaker's earlier belief", (3,), ())),
    ), "The two statements distinguish 2008 from the other speaker's earlier belief."),
    (7, (), (
        "What opportunity did MySpace turn down, and which event did the other speaker say "
        "The Social Network focused on?",
        (("declined opportunity", (6,), ()), ("film focus", (7,), (4,))),
    ), "The German restriction is specified in the question. Color blindness concerns Mark."),
    (8, (("cause of helium depletion", (), (13,)),), (
        "What percentage of Earth's surface did I say was covered with water, and what did "
        "I say about polar ice?",
        (("water coverage", (2,), ()), ("polar ice", (2,), ())),
    ), "The immediately preceding turn identifies the depletion being discussed."),
    (9, (("reason for no longer liking the 49ers", (), (5,)),
         ("opinion of the Patriots", (), ())), (
        "Which kind of football did you prefer, and how long did you say you lived in "
        "San Francisco?",
        (("preference", (1,), ()), ("residence duration", (5,), ())),
    ), "Where they lived explains their former preference. Their reason for changing is absent."),
    (10, (), (
        "What scoring record came up for Reggie Miller's sister, and what annual pay did "
        "the other speaker say Iverson would get before 55?",
        (("scoring", (5,), (2, 3)), ("annual pay", (9,), (7,))),
    ), "The earlier names identify the people in separate replies. The native shot question "
       "is direct."),
    (11, (), (
        "What did you say the first Amazon customer spent, and how long did I say the clock "
        "would last?",
        (("customer spend", (5,), ()), ("clock duration", (4,), ())),
    ), "The Sunday delivery question supplies its topic and condition in the current wording."),
    (12, (), (
        "Why did Fox pass on Star Wars merchandising rights, and how much did James Earl Jones "
        "get for his lines?",
        (("Fox decision", (6,), ()), ("voice actor's pay", (7,), ())),
    ), "Online terms and the earlier examples from film production are different topics."),
    (13, (), (
        "Why did you think Canada had a rule about radio music, and which old radio drama "
        "became an Alec Baldwin movie?",
        (("stated purpose", (7,), (6,)), ("adaptation", (9,), ())),
    ), "Turn 6 supplies the antecedent for the stated purpose. The Ohio question stands alone."),
    (14, (), (
        "Who made you a Patriots fan, and which school had a pink visitors' locker room?",
        (("reason for becoming a fan", (3,), ()), ("locker room location", (9,), ())),
    ), "The current question supplies the conditions about watching television."),
    (15, (), (
        "When did I say Netflix began streaming, and when did we say it added its own films "
        "and shows?",
        (("streaming date", (2,), ()), ("original programming date", (3,), (4,))),
    ), "Turn 4 establishes that the addition concerns its own content. Bill Murray is a "
       "new topic."),
    (16, (("earlier Simpsons viewing", (), (6, 7)),), None,
     "The two originals explain the period of television watching. Neither mentions the Simpsons."),
    (18, (), (
        "Which rapper did I say voiced the Reptar Wagon, and what did you say the film's "
        "humor was like?",
        (("voice actor", (4,), ()), ("humor", (5,), (4,))),
    ), "The purchasing terms question is unrelated to the film discussion."),
    (19, None, (
        "What did you say money does to the candidate selection process, and what does "
        "Australia require voters to do?",
        (("influence of money", (7,), ()), ("voting requirement", (11,), ())),
    ), "The two claims come from different points in the government discussion."),
)


def make_case(history, current, original_text, needs, family, source, review):
    requirements = []
    for name, facts, support in needs:
        if any(i >= len(history) for i in (*facts, *support)):
            raise ValueError("A contrast points beyond the original history")
        fids = [history[i]["id"] for i in facts]
        sids = [history[i]["id"] for i in support]
        requirements.append({
            "requirement": name, "facts": fids, "support": sids,
            "availability": "available" if facts else "partial" if support else "unavailable",
            "dependencies": [[s, f] for s in sids for f in fids],
        })
    keep = {mid for req in requirements for mid in (*req["facts"], *req["support"])}
    cid = key("reviewed-natural-scope-contrast", current["id"], original_text or current["text"])
    request = current | {"id": cid + "-q"}
    if original_text:
        request["text"] = original_text
    status = ("no_history_needed" if not needs else
              "sufficient" if all(req["facts"] for req in requirements) else "insufficient")
    return {
        "case_id": cid, "family": family, "source_dialogues": [source],
        "source_service": "Topical-Chat human dialogue", "source_row": current["id"],
        "question": request, "history": history, "status": status,
        "synthetic": bool(original_text), "original_request_verified": original_text is None,
        "source_review": review, "requirement_bindings": [requirements],
        "accepted_selections": [sorted(keep)],
        "verified_unnecessary": sorted({m["id"] for m in history} - keep),
        "verified_distractors": [],
    }


def run():
    raw, allowed, excluded, source, registration = inputs()
    queue = OUTPUT / "natural-scoped-contrast-queue.json"
    registered = read(queue)
    fit = VERIFIED / "fit.json"
    if (registered["source_sha256"], registered["registration_sha256"],
            registered["source_fit_sha256"]) != (source, registration, digest(fit)):
        raise ValueError("The reviewed fitting source changed")
    trusted = {sid for row in read(fit)["cases"] for sid in row["source_dialogues"]}
    held = {raw[sid]["article_url"] for row in read(OUTPUT / "natural-development.json")["cases"]
            for sid in row["source_dialogues"]}
    cases, pairs = [], []
    for index, verbatim, contrast, review in REVIEWS:
        row = registered["cases"][index]
        sid = row["sid"]
        article = raw[sid]["article_url"]
        originals = original(raw, sid)[:row["i"] + 1]
        if (sid not in trusted & allowed or article in held | excluded
                or originals != row["originals"]):
            raise ValueError("A training contrast does not match its reviewed originals")
        group = []
        for option in ((None, verbatim), contrast):
            if option is not None and option[1] is not None:
                wording, needs = option
                group.append(make_case(originals[:-1], originals[-1], wording, needs,
                                       key("binding-fit-article", article), sid, review))
        cases.extend(group)
        if len(group) == 2:
            add_pair(pairs, *group, "same_history_reviewed_meaning_change")
    path = OUTPUT / "natural-scoped-contrast-fit.json"
    write_new(path, {"cases": cases, "pairs": pairs, "answering_calls": 0})
    write_new(path.with_name(path.stem + "-receipt.json"), {
        "sha256": digest(path), "review_queue_sha256": digest(queue),
        "verbatim_requests": sum(row["original_request_verified"] for row in cases),
        "authored_contrasts": sum(row["synthetic"] for row in cases),
        "aligned_pairs": len(pairs), "answering_calls": 0,
    })


if __name__ == "__main__":
    run()
