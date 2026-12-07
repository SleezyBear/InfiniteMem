"""Register fresh crowded source conversations before running repair."""

from pathlib import Path

from research.context_evidence_set.data import OUT as DIRECT
from research.context_evidence_set.data import TOPICAL, article_exclusions, order
from research.context_interaction.data import original
from research.context_selection.data import digest, read, write
from research.context_selector.data import row, witnesses

OUT = Path("outputs/context-selection-repair")
FIXTURES = (
    (
        "a1affd94",
        "What did the first speaker catch as a child even though it looked like a snake?",
        (15, 16),
        ("legless lizards", "I used to catch them"),
        (),
        "implicit",
    ),
    (
        "6500a489",
        "What were the children the second speaker babysat in graduate school "
        "watching and playing?",
        (3,),
        ("watching and playing Pokemon",),
        (),
        "historical",
    ),
    (
        "c1c35cd5",
        "Why did the first speaker call dogs man's best helper?",
        (4,),
        ("dogs perform so many roles for humans",),
        (),
        "reason",
    ),
    (
        "26431f22",
        "How has the first speaker's experience of listening to rap changed?",
        (14,),
        ("not so much anymore, but still enjoy it",),
        ((15, "experience"),),
        "update",
    ),
    (
        "ebcb5e55",
        "What did the second speaker remember dancing to at childhood birthday parties?",
        (13,),
        ("dance to various Disney Soundtracks",),
        (),
        "historical",
    ),
    (
        "b7858a8e",
        "Why did the first speaker sign up for Netflix after using a different video service?",
        (5, 6),
        ("I used to use Blockbuster", "excessive with their fees"),
        (),
        "support",
    ),
    (
        "4c48fedf",
        "Which travel show did the second speaker call one of their favourites?",
        (17,),
        ("The Food Ranger on YouTube",),
        (),
        "direct",
    ),
    (
        "45d17f28",
        "What does the first speaker particularly enjoy seeing after a goal in soccer?",
        (16,),
        ("a dance they have worked out in advance",),
        (),
        "preference",
    ),
    (
        "5b455e60",
        "In the conversation about Thor, which actresses did the two speakers "
        "prefer, respectively?",
        (16, 18, 19),
        ("really liked Thor", "enjoyed Natalie Portman", "prefer Rene Russo"),
        (),
        "speaker",
    ),
    (
        "7adbba83",
        "What did the first speaker used to write?",
        (4,),
        ("enjoy most poetry, and I used to write some",),
        (),
        "implicit",
    ),
    (
        "772afa01",
        "Why did the second speaker think they rarely saw stray dogs?",
        (11,),
        ("I live in urban cities",),
        ((12, "experience"),),
        "speaker",
    ),
    (
        "ee389361",
        "What sort of videos does the second speaker remember seeing when YouTube was free?",
        (9,),
        ("mostly cute animals",),
        (),
        "historical",
    ),
    (
        "5874b46d",
        "What sport did the second speaker use to play, and what do they watch now?",
        (3,),
        ("play volleyball. But, anymore",),
        ((2, "experience"),),
        "update",
    ),
    (
        "0da99f05",
        "Who did the second speaker root for after a trade to Denver?",
        (2, 3),
        ("Allen Iverson played for both our teams", "rooted for him when he was on Denver"),
        (),
        "support",
    ),
    (
        "32146d0f",
        "Which device do the first speaker's parents have, and do they plan to get one themselves?",
        (9, 10),
        ("Amazon Alexa", "my parents have one"),
        ((11, "experience"),),
        "implicit",
    ),
    (
        "c646dc30",
        "Why does the second speaker rarely play video games now?",
        (15,),
        ("Not much now. Lost interest.",),
        (),
        "update",
    ),
    (
        "bed5d78c",
        "Which two shows did the first speaker watch when they were younger?",
        (6,),
        ("I also watched Thomas the Train",),
        (),
        "complement",
    ),
    (
        "b1a13891",
        "Why did the first speaker think the wrestling scene had been on WCW?",
        (12,),
        ("Hogan was behind the bar acting",),
        (),
        "reason",
    ),
)


def freeze_data():
    raw = read(TOPICAL)
    source = read(TOPICAL.parent / "topical-source.json")
    if digest(TOPICAL) != source["sha256"]:
        raise ValueError("Original public release changed")
    forbidden = article_exclusions() | {
        c["family"] for s in ("train", "validation", "test") for c in read(DIRECT / f"{s}.json")
    }
    by_article = {}
    for k, source_row in raw.items():
        if source_row["article_url"] not in forbidden:
            by_article.setdefault(source_row["article_url"], []).append(k)
    cases = []
    for prefix, question, wanted, quotes, rival, tag in FIXTURES:
        (identity,) = [k for k in raw if k.startswith(f"t_{prefix}")]
        family = raw[identity]["article_url"]
        if family in forbidden:
            raise ValueError(f"Independent family reused: {prefix}")
        forbidden.add(family)
        target = original(raw, identity)
        for i, q in zip(wanted, quotes, strict=True):
            if q not in target[i]["text"]:
                raise ValueError(f"Source evidence differs: {prefix} turn {i}")
        donors = sorted(set(by_article[family]) - {identity}, key=order)[:6]
        if len(donors) < 3:
            raise ValueError("Crowded source panel requires at least three distinct donor sessions")
        sessions = [*donors, identity]
        history = [m for k in sessions for m in original(raw, k)]
        categories = [tag, "crowded"]
        # The original topic/antecedent can be essential even in a short quote.
        support = [target[wanted[0]]["id"]] if len(wanted) > 1 else []
        cases.append(
            row(
                identity,
                "test",
                family,
                "Topical-Chat-repair-fresh",
                question,
                history,
                [[target[i]["id"]] for i in wanted],
                tags=categories,
                distractors=[target[i]["id"] for i, _ in rival],
                competing_types={target[i]["id"]: t for i, t in rival},
                known_support=support,
                target_session=identity,
                source_sessions=sessions,
                source_quotes=quotes,
            )
        )
    for case in cases:
        assert all(w <= {m["id"] for m in case["history"]} for w in witnesses(case))
    dest = OUT / "fresh.json"
    if (OUT / "freeze.json").exists() and read(dest) != cases:
        # JSON encodes the fixture tuples as lists.
        normalized = [c | {"source_quotes": list(c["source_quotes"])} for c in cases]
        if read(dest) != normalized:
            raise ValueError("Independent roster was already registered")
    write(dest, cases)
    print("Registered", len(cases), "fresh article families", flush=True)


if __name__ == "__main__":
    freeze_data()
