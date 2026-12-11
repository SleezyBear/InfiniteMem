"""Source-grounded binding labels for verified fitting conversations."""

import argparse
from pathlib import Path

from research.context_interaction.data import original
from research.context_selection.data import digest, read

from .counterfactual_data import key, write_new
from .counterfactual_topical import inputs
from .counterfactual_verified_scale import OUTPUT as VERIFIED

OUTPUT = Path("outputs/requirement-binding")

# Each requirement supplies reviewed original positions and the necessary
# interpretation links. Empty rows are requests whose own wording suffices.
REVIEWS = (
    (0, None, (("mechanism of improvised radios", (), (3,)),), (),
     "The prior turn supplies the soldiers and materials. It gives no mechanism."),
    (1, None, (), (),
     "The current turn gives Rugrats and Busta Rhymes before asking where to stream it."),
    (2, "How many shows did you say the Ramones played, and how did you feel about your "
        "own travel for work?", (("Ramones count", (7,), ()), ("travel preference", (7,), ())),
     (3,), "The original distinguishes the Ramones from the earlier 324-show example."),
    (3, "Why did I put LeBron ahead of Curry, and which awards did you bring up?",
     (("reason for preference", (6,), ()), ("James awards", (7,), (6,))), (4,),
     "Curry's earlier preference does not answer why LeBron was rated higher."),
    (4, None, (), (), "Thomas the Tank and the narrator question are introduced here."),
    (5, None, (("reason for the local like-button restriction", (), (5,)),), (3,),
     "The fifth turn states the restriction. The buyout offer concerns another event."),
    (6, None, (), (), "The request identifies the Eiffel Tower impersonation on its own."),
    (7, None, (), (), "The prompt names kickball and Canada, a new topic."),
    (8, None, (("Michael Jackson patent", (9,), ()),), (),
     "The prior turn says Jackson patented dance equipment."),
    (9, None, (("Netflix subscriber count", (), (2, 3)),), (1,),
     "The earlier favorite is Netflix and the preceding turn keeps that referent. No count."),
    (10, "Why did I object to using so much water on golf courses, and how much did you say "
         "one course used?", (("speaker objection", (4,), ()), ("water amount", (5,), ())),
     (), "Scarcity and food needs explain the objection. The other turn gives 312,000 gallons."),
    (12, "Did you say you watch association football, and what other name did you know it by?",
     (("watching association football", (1,), ()), ("alternate name", (1,), ())), (),
     "The same turn says they do not watch and identifies soccer as the alternate term."),
    (13, None, (("nationality of the player traded for one dollar", (), ()),), (),
     "The question supplies enough to identify the desired player. His nationality is absent."),
    (14, "What did you say you do with your phone in the morning, and what surprised you "
         "about Everest?", (("phone habit", (3,), ()), ("Everest surprise", (3,), ())), (),
     "One original gives the habit and the surprising service on the summit."),
    (15, None, (), (), "The question supplies the Michigan judge and the form of their ruling."),
    (16, "What did you say you watch with your kids now, and which cartoon did you say "
         "you especially liked before?", (("current activity", (3,), ()),
                                           ("previous favorite", (1,), ())), (4,),
     "The other speaker's current Criminal Minds preference is not the past cartoon."),
    (17, None, (), (), "The Academy Awards question is fully expressed in the current turn."),
    (18, None, (), (), "The prompt names the musicians and their two uses of the piano."),
    (19, None, (("reason for the German like-button restriction", (), (7,)),), (3, 5),
     "The restriction is known and its reason is absent. The color scheme and offer are separate."),
    (20, "What reason did I give for Taylor Swift leaving Spotify, and why did I think "
         "people disliked her last album?", (("Spotify reason", (2,), ()),
                                              ("album reaction", (8,), (7,))), (5,),
     "The photo-avoidance explanation concerns another action."),
    (21, None, (("Brady draft year", (), (3,)),), (1,),
     "The previous question asks the year of Brady's draft. The 2001 underdog year is separate."),
    (22, None, (("league of the brothers playing together", (), (7,)),), (5,),
     "The previous message names the brothers. The league for that event is not established."),
)
FOLLOWUPS = (
    (0, None, (("plot of The 100", (), (3,)),), (),
     "The earlier turn names The 100 but gives no plot."),
    (2, None, (), (1,),
     "The current request names Cadillac. The earlier Ford is a different car."),
    (3, None, (("Jon Hamm's work", (), (11,)),), (1, 2, 3, 7, 10),
     "The last question names Jon Hamm. The other named actors' work is beside the point."),
    (4, None, (("identity of the first White House resident", (), (13,)),), (7, 8, 11),
     "The last original specifies the officeholder sought. The name is absent."),
    (5, None, (), (),
     "The request supplies the entire phrase about the lost Yankees player."),
    (8, None, (("Facebook color claim", (), (13,)),), (4, 12),
     "The last original identifies Facebook as the site. The reason for blue is absent."),
    (9, None, (("reason for concern about Fox News viewership", (), (9,)),), (),
     "The prior turn identifies the concern and comparison but offers no explanation."),
    (10, None, (("meaning of RBG", (), (11,)),), (7, 9, 10),
     "RBG is introduced in the last turn. The Avengers turns concern a different film."),
    (11, None, (("amount of the World Cup bonus donation", (), (3,)),), (2,),
     "The donation is the referent. The earlier athlete plays a different part in the discussion."),
    (12, None, (("meaning of dog company for Google", (), (1,)),), (0,),
     "The preceding turn identifies Google. The dog-blood discussion does not describe Google."),
    (13, None, (("reason Jim Carrey stopped making dramas", (), (11,)),), (7, 9, 10),
     "The reason for Caine getting into acting is irrelevant to Jim Carrey stopping dramas."),
    (15, None, (("origin of the Saints rule", (), (9,)),), (5, 7),
     "The question is about the Saints' player and cheerleader rule. Its origin is unstated."),
    (16, None, (("Nike presentation about Steph Curry", (), (4, 7)),), (),
     "Turn 4 names Curry. The pronouns refer to him and turn 7 identifies the presentation."),
    (17, None, (("purpose of the GIF experiment", (), (13,)),), (11,),
     "The prior turn names the GIF experiment. The emperor's papers are another subject."),
    (18, None, (("origin of compliment battle", (), (11,)),), (7, 8, 10),
     "The previous turn names the new style. No turn describes its geographic origin."),
    (19, None, (("identity of Demetri Martin", (), (13,)),), (9, 11),
     "The preceding question names Martin, distinct from the actor discussed earlier."),
    (20, None, (("reason college basketball banned dunking", (), (3,)),), (2,),
     "The earlier turn describes the dunking ban without explaining it."),
    (21, None, (("identity of Benjarvus Green-Ellis", (), (5,)),), (),
     "The name is the antecedent for 'he'. The earlier game score does not identify him."),
    (22, None, (("reason Aladdin animation was redone", (), (8, 10, 11)),), (5, 6, 7),
     "The three turns connect Robin Williams to Aladdin and the need to redo animation."),
    (23, None, (("definition of bromantic comedies", (), (11,)),), (5, 6, 9),
     "The last turn names the genre. Earlier examples deal with other kinds of comedy."),
)


def run(*, followups=False):
    raw, authorized, excluded, source, registration = inputs()
    queue_path = OUTPUT / (
        "natural-followup-fitting-queue.json" if followups else "natural-fit-source-queue.json"
    )
    queue = read(queue_path)
    if (queue["source_sha256"], queue["registration_sha256"]) != (source, registration):
        raise ValueError("The supervised fitting sources changed")
    fit = VERIFIED / "fit.json"
    if digest(fit) != read(VERIFIED / "source-receipt.json")["fit_sha256"]:
        raise ValueError("The established fitting roster changed")
    trusted = {s for row in read(fit)["cases"] for s in row["source_dialogues"]}
    dev = {s for row in read(OUTPUT / "natural-development.json")["cases"]
           for s in row["source_dialogues"]}
    dev_articles = {raw[s]["article_url"] for s in dev}
    cases = []
    for row, wording, requirements, misleading, review in FOLLOWUPS if followups else REVIEWS:
        source_row = queue["cases"][row]
        sid, at = source_row["sid"], source_row["i"]
        if sid not in trusted & authorized or raw[sid]["article_url"] in excluded | dev_articles:
            raise ValueError("A requirement annotation crossed a source boundary")
        originals = original(raw, sid)[:at + 1]
        if originals != source_row["originals"]:
            raise ValueError("The reviewed original prefix changed")
        annotations = []
        facts_all, supports_all = set(), set()
        for need, facts, support in requirements:
            if any(i >= at for i in (*facts, *support)):
                raise ValueError("A fitting annotation includes evidence after the request")
            fids, sids = ([originals[i]["id"] for i in ids] for ids in (facts, support))
            facts_all.update(fids)
            supports_all.update(sids)
            annotations.append({
                "requirement": need, "facts": fids, "support": sids,
                "availability": "available" if facts else "partial" if support else "unavailable",
                "dependencies": [[i, j] for i in sids for j in fids],
            })
        identity = key("binding-natural-reviewed-fit", sid, str(at))
        question = originals[-1] | {"id": identity + "-q"}
        if wording:
            question["text"] = wording
        selected = facts_all | supports_all
        cases.append({
            "case_id": identity, "family": key("binding-fit-article", raw[sid]["article_url"]),
            "question": question, "history": originals[:-1], "source_dialogues": [sid],
            "source_row": originals[-1]["id"], "source_service": "Topical-Chat human dialogue",
            "source_review": review, "synthetic": wording is not None,
            "original_request_verified": wording is None,
            "required_facts": sorted(facts_all), "supporting_originals": sorted(supports_all),
            "accepted_selections": [sorted(selected)],
            "verified_distractors": [originals[i]["id"] for i in misleading],
            "verified_unnecessary": sorted({m["id"] for m in originals[:-1]} - selected),
            "status": ("no_history_needed" if not annotations else
                       "sufficient" if all(r["facts"] for r in annotations) else "insufficient"),
            "requirement_bindings": [annotations],
        })
    path = OUTPUT / ("natural-followup-reviewed-fit.json" if followups else
                     "natural-reviewed-fit.json")
    write_new(path, {"cases": cases, "pairs": [], "answering_calls": 0})
    write_new(path.with_name(path.stem + "-receipt.json"), {
        "sha256": digest(path), "training_queue_sha256": digest(queue_path),
        "source_sha256": source, "previous_fitting_sha256": digest(fit),
        "new_verbatim_requests": sum(r["original_request_verified"] for r in cases),
        "authored_requests": sum(r["synthetic"] for r in cases),
        "fitting_only": True, "answering_calls": 0,
    })


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--followups", action="store_true")
    run(followups=parser.parse_args().followups)
