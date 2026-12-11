"""Register a new conversation-separated source-reviewed development diagnostic."""

from pathlib import Path

from research.context_interaction.data import original
from research.context_selection.data import digest, read

from .counterfactual_data import key, write_new
from .counterfactual_request_scope_data import OUT as SCOPED
from .counterfactual_topical import inputs
from .counterfactual_verified_scale import OUTPUT as VERIFIED

OUTPUT = Path("outputs/requirement-binding")
# The complete prefixes were read before any binding checkpoint was evaluated.
# Each item specifies a source position, optional authored recall question,
# and the reviewed fact and supporting turns available before the request.
REVIEWS = (
    (0, None, (5,), (), "The final question asks about former NBA players going broke."),
    (1, "What did you say about women qualifying to play, and how many minutes of "
        "actual game time did I mention?", (3, 4), (1,),
        "The third turn's plural pronoun refers to the women introduced in turn 1."),
    (2, "What happened to the dog that ran for office, and how did Hank do?", (5, 7), (),
        "The dog wins a mayoral election and Hank places third in a Senate election."),
    (3, None, (), (), "The speaker names Musk and describes the car in the current request."),
    (4, None, (5,), (), "The question asks what the other speaker meant by running on water."),
    (5, None, (), (7,), "The question identifies the first arrested senator. The name is absent."),
    (6, None, (), (11,),
     "The prior turn describes the barn sale without giving the seller's reason."),
    (7, None, (), (9,), "The Facebook divorce statistic is supplied, with no explanation for it."),
    (8, "Who did you say opposed separating children from parents, and what did you think "
        "would be a better approach?", (3, 5), (),
        "The first answer names evangelicals. The second proposes an economic approach."),
    (9, None, (), (9,), "The guest house is described as larger. The reason is absent."),
    (10, None, (), (), "The cheerleader restaurant rule is already stated in the request."),
    (11, "What did you say the Netherlands was doing to protect animals, and why?", (7,), (5,),
     "Turn 5 binds the country to the subsequent reply about bridges and traffic."),
    (12, None, (), (9,),
     "Only the preceding question identifies the topic of 'how about yourself'."),
    (13, None, (), (), "The speaker supplies both Judge Judy and the salary claim."),
    (14, "Which show did you say you watch now, which did you used to watch, and how many "
         "episodes did I say the UK remake had?", (5, 6), (),
     "Turn 5 supplies both shows and the remake relation. Turn 6 supplies ten episodes."),
    (15, None, (), (13,), "The prior turn identifies the daughter. Her age is unstated."),
    (16, "What numbers did you cite about financial trouble after retirement in the NFL and "
         "the NBA?", (5,), (), "One original reports both numbers, with separate time horizons."),
    (17, "What fraction of WikiLeaks information did you think was accurate, and why did you "
         "think there was something to it?", (11,), (10,),
     "Turn 10 identifies the information source and turn 11 supplies the estimate and reason."),
    (18, None, (), (3,), "The helium forecast is stated. Its cause and mechanism are absent."),
    (19, None, (), (), "The question itself specifies the origin claim about tipping hats."),
    (20, None, (), (13,), "Only the Soviet Superman version is identified. Its title is unstated."),
    (21, None, (), (),
     "The question introduces Facebook and asks about the listener's current use."),
    (23, None, (), (), "The request specifies the leagues and the rule analogy itself."),
    (24, "Which third president did you name when I guessed Washington and Jefferson?",
     (11,), (10,),
     "The guesses in turn 10 bind the 'other guy' in the reply to the same list."),
    (25, None, (), (4, 5),
     "The nickname and the question about whether it is real establish scope."),
    (26, None, (), (), "The question specifies Iceland and its Facebook constitution effort."),
    (27, None, (), (), "The Zimbabwe question identifies the subject inside the current request."),
    (28, "What deal did you say Blockbuster turned down, and what did you say Netflix was worth?",
     (13,), (),
     "One original names the rejected acquisition, the offer and the claimed valuation."),
    (29, None, (), (),
     "The request identifies the first president of Zimbabwe without antecedents."),
    (30, None, (), (), "The question about Athenian elections introduces a fully named subject."),
    (31, "What was your objection when I suggested employers fire people for going online "
         "at work?", (13,), (11, 12),
     "The proposed firing and its confirmation establish what would leave employers understaffed."),
)


def run():
    raw, allowed, excluded, source, registration = inputs()
    queue_path = OUTPUT / "natural-development-source-queue.json"
    queue = read(queue_path)
    if (queue["source_sha256"], queue["registration_sha256"]) != (source, registration):
        raise ValueError("The reviewed candidate sources changed")
    fit = VERIFIED / "fit.json"
    fit_pin = read(VERIFIED / "source-receipt.json")["fit_sha256"]
    if fit_pin != digest(fit):
        raise ValueError("The fitting source roster changed")
    earlier = (
        VERIFIED / "authored-development.json", SCOPED / "independent-natural-development.json",
        SCOPED / "historical-reply-development.json", SCOPED / "native-scope-development.json",
        SCOPED / "local-scope-development.json",
        SCOPED / "natural-wording-controlled-development.json",
        SCOPED.parent / "fresh-open-development.json",
    )
    other_articles = {
        raw[sid]["article_url"] for path in (fit, *earlier) for row in read(path)["cases"]
        for sid in row["source_dialogues"] if sid in raw
    }
    cases, articles = [], set()
    for row, text, facts, support, rationale in REVIEWS:
        saved = queue["cases"][row]
        sid, position = saved["sid"], saved["i"]
        article = raw[sid]["article_url"]
        if sid not in allowed or article in excluded | other_articles | articles:
            raise ValueError("A reviewed conversation is outside the untouched authorized pool")
        originals = original(raw, sid)[:position + 1]
        if saved["originals"] != originals or any(i >= position for i in (*facts, *support)):
            raise ValueError("An evidence locator does not match the original prefix")
        if set(facts) & set(support):
            raise ValueError("A reviewed evidence original has conflicting roles")
        articles.add(article)
        identity = key("requirement-binding-natural-v1", sid, str(position))
        question = originals[-1] | {"id": identity + "-q"}
        if text:
            question["text"] = text
        refs = [originals[i]["id"] for i in sorted(set(facts) | set(support))]
        cases.append({
            "case_id": identity, "family": key(article), "source_dialogues": [sid],
            "source_service": "Topical-Chat human dialogue", "source_row": originals[-1]["id"],
            "question": question, "history": originals[:-1],
            "required_facts": [originals[i]["id"] for i in facts],
            "supporting_originals": [originals[i]["id"] for i in support],
            "verified_distractors": [], "accepted_selections": [refs],
            "status": "sufficient" if facts else "insufficient" if support else "no_history_needed",
            "source_review": rationale, "synthetic": text is not None,
        })
    path = OUTPUT / "natural-development.json"
    write_new(path, {"cases": cases, "answering_calls": 0})
    write_new(OUTPUT / "natural-development-receipt.json", {
        "sha256": digest(path), "source_sha256": source,
        "selection_queue_sha256": digest(queue_path),
        "registration_sha256": registration, "fit_sha256": fit_pin, "requests": len(cases),
        "article_families": len(articles),
        "verbatim_requests": sum(not r["synthetic"] for r in cases),
        "answering_calls": 0,
    })


if __name__ == "__main__":
    run()
