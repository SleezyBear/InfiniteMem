"""Pin natural requests derived from verified, unused development conversations."""

from research.context_interaction.data import original
from research.context_selection.data import digest, read

from .counterfactual_data import key, write_new
from .counterfactual_request_first import FIT
from .counterfactual_request_scope_data import OUT
from .counterfactual_topical import inputs
from .counterfactual_verified_scale import OUTPUT, load_roster

# Each question preserves the verified facts, speaker and available history of
# its reviewed source row. These questions are held out from training.
WORDING = {
    "915496481295": (
        "What did you like about jazz, and which book did I want to read from "
        "the military reading lists?"
    ),
    "30210a4a4eeb": "Which sitcom was I saying I love even though I'm still behind?",
    "c9b8ff6dc1af": 'Can you put "watching it sometimes" inside single quotes for me?',
    "6da6ea0054e7": "Which kind of movies did I say I liked him in, and where did you grow up?",
    "36c5542377cc": "When did you used to watch the show, back when you were in college?",
    "b71b93ec95de": 'Make the name "Robin Williams" the heading of a one-line note.',
    "c4ac3a97e466": "Did I say I like animals generally, or only if they won't hurt me?",
    "f7083fd53d5b": "Which team did you like that went undefeated in 2010?",
    "e04faeffdf0a": "What warning about curling irons did you like?",
    "240c95353c71": (
        "Why did you used to love the Drew Carey Show, and which comedian did you say you liked?"
    ),
    "a6445a151ad4": "Which album were you talking about when you said you remember it coming out?",
    "7fd34b6f0fa0": (
        "You liked the drive-throughs at which places, and where did I say I love going in summer?"
    ),
    "30cd93c377a8": "When do I binge Netflix? Did I tell you which series I usually binge?",
    "fe968e15f01e": 'Could you capitalize this as a title, "action movies"?',
    "7b5c2c98465f": "How did your taste in concert venues change after those big arena shows?",
    "2916d30d5ecc": "What did the family find out when they put a tiny camera on their cat?",
    "1674953f07d8": "Which Stephen King movie did I say was great?",
    "4cf43d28eef5": (
        "Which did you like more, Seinfeld or 3rd Rock, and which one did you watch in reruns?"
    ),
    "3a1d6db46e4b": "Which car-related word's origin made me smile?",
    "3882e52dc973": "When do you like watching horror movies?",
    "027b41626dfe": "Which movie did I say I really loved?",
    "0957eecdad76": 'Please copy this exactly, "Micheal Jordan some".',
    "f3659e72b538": "Which movie did I watch without knowing it had been a book?",
    "c6982baf8410": "Why wasn't I personally excited about using that alternative to driving?",
    "96bb0c4c9d8d": 'Use "miniature golf" as the title of a note for me.',
    "2677cffd8f2f": "Why don't I watch as many movies as I used to?",
    "8168d776130d": (
        "Which team did you follow in DC, and which nickname did you like on the New Zealand side?"
    ),
    "d5c1b5224b15": (
        "Who did I meet at school in Okinawa, and did I used to follow specific soccer teams?"
    ),
    "648b4affe1d1": "Whose State of the Union speeches did I use to watch? When did I trail off?",
    "3ce2a1fe5522": "How do I feel about comedy in general?",
    "65c6de97b627": "Which cartoon did I give as an example of the ones I still like?",
    "29928392b73c": 'Put this in quotes exactly as I wrote it, "hiccups, they are so annoying".',
    "a60372423e94": 'Use this exact line on a note, "baseball, played it in college".',
    "6ebd91b1ca4d": "Which gymnastics event did I tell you I like watching?",
    "93e31cc723fc": (
        "Which kind of music did you say you like along with other working-class styles?"
    ),
    "08ee15095cd2": "What two kinds of albums did you mention enjoying?",
    "b5898eb16fc4": "Which show did I say I loved before mentioning the episode without Bart?",
    "585b1085bbe0": "When I'm away from work, do I usually prefer texting or calling?",
    "ce4c4f303544": "What do you prefer to the outlaw country singers we talked about?",
    "24e7bd540ac9": "Whose narration did you like best?",
    "827ddd81fcef": "How much per episode did you say Laurie was making?",
    "dd5d00e40790": "Did I swim competitively when I was a kid?",
    "aec223c8f152": "Where did you grow up and which team did you meet there?",
    "f4c001fc255a": (
        "What soundtrack did I listen to on vinyl, and which guitar sound did I say I liked?"
    ),
    "af498d026898": "What did I remember about the way Muhammad Ali taunted opponents?",
    "40647a390140": "Which cartoons did I mention finding funny as a kid?",
    "c8764b9671f5": "Which band did we both like, and when did I say I owned their CD?",
    "c1e82544142c": (
        "Which director did you say you loved, and what scene from The Terminator did you bring up?"
    ),
    "cbbedad12f6a": (
        "Which sport did you love going to see, and did I say I liked dogs or cats better?"
    ),
    "ca2ad349ec8e": "Which burger did I say I love, especially when it's free?",
    "82266e3fabfd": "Did you tell me you loved just dogs, or both dogs and cats?",
}


def verify_original_histories(cases):
    raw, eligible, excluded, _, _ = inputs()
    for row in cases:
        sid, = row["source_dialogues"]
        if sid not in eligible or raw[sid]["article_url"] in excluded:
            raise ValueError("A new development conversation is outside approved inputs")
        history = row["history"]
        if history != original(raw, sid)[:len(history)]:
            raise ValueError("A development history differs from the published originals")


def prepare():
    source = OUTPUT / "development.json"
    pin = read(OUTPUT / "source-receipt.json")["development_sha256"]
    if digest(source) != pin:
        raise ValueError("The verified development source changed")
    fit, _, _, earlier, _ = load_roster(8000)
    older = earlier + read(OUTPUT / "authored-development.json")["cases"]
    older.extend(read(FIT / "fresh-open-development.json")["cases"])
    used_dialogues = {sid for row in fit + older for sid in row["source_dialogues"]}
    fitting_families = {row["family"] for row in fit}
    cases = []
    for row in read(source)["cases"]:
        prefix = row["case_id"][:12]
        if prefix not in WORDING:
            continue
        if (
            used_dialogues.intersection(row["source_dialogues"])
            or row["family"] in fitting_families
        ):
            raise ValueError("A new development conversation crossed into existing inputs")
        cid = key("independent-natural-development", row["case_id"])
        cases.append(
            row
            | {
                "case_id": cid,
                "source_case_id": row["case_id"],
                "question": row["question"] | {"id": cid + "-q", "text": WORDING[prefix]},
            }
        )
    if len(cases) != len(WORDING):
        raise ValueError("A reviewed conversation was lost or duplicated")
    verify_original_histories(cases)
    path = OUT / "independent-natural-development.json"
    write_new(path, {"cases": cases, "answering_calls": 0})
    write_new(
        OUT / "independent-natural-development-receipt.json",
        {
            "development_sha256": digest(path),
            "source_sha256": pin,
            "requests": len(cases),
            "distinct_dialogues": len({s for r in cases for s in r["source_dialogues"]}),
            "scope": "New questions for unused development conversations. No fitting access.",
            "answering_calls": 0,
        },
    )


if __name__ == "__main__":
    prepare()
