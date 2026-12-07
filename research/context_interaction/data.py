"""Question switches, scope contrasts, and a fresh crowded human panel."""

import json
import re
from collections import Counter, defaultdict
from hashlib import sha256

from llm_memory_lab.store import Message
from research.context_selection.data import digest, read, write
from research.context_selector.data import row, witnesses

from .audit import OUT, PRIOR

TOPICAL = PRIOR / "data/topical-published-train.json"
PREF = re.compile(
    r"(?:^|[.!?]\s+)\s*(?:I (?:really )?(?:like|love|prefer)|my favorite \w+ is)\s+"
    r"([^.!?]{6,74})[.!?]",
    re.I,
)


def order(value):
    return sha256(("question-interaction:" + value).encode()).digest()


def original(raw, key):
    return [
        vars(
            Message(
                f"{key}:{i}",
                key,
                "",
                "user" if x["agent"] == "agent_1" else "assistant",
                x["message"],
                None if x["agent"] == "agent_1" else "speaker:second",
            )
        )
        for i, x in enumerate(raw[key]["content"])
    ]


def existing_articles():
    output = OUT.parent
    used = {
        r["family"]
        for path in (
            PRIOR / "corpus-test.json",
            output / "context-selection-selector/corpus-test.json",
            output / "context-selection-phase2/supervision.json",
        )
        for r in read(path)
        if "topical" in r["cohort"].casefold()
    }
    recorded = read(output / "context-selection/data/topical-test-freq.json")
    return used | {
        recorded[r["case"]]["article_url"]
        for r in read(output / "context-selection/frozen-test-panel.json")
        if r["case"] in recorded
    }


def natural_test(raw, articles):
    candidates = [
        (
            "t_795ff92e",
            "Which cartoon does the first speaker find too juvenile, and who is "
            "their favorite Simpsons character?",
            (4,),
            ("my favorite is Lisa",),
            "complementary",
        ),
        (
            "t_37fa8198",
            "Under which conditions does the first speaker like to travel?",
            (6,),
            ("when I have the time and money",),
            "reason",
        ),
        (
            "t_fd455adf",
            "What kind of commentary does the second speaker enjoy in cartoons?",
            (5,),
            ("cool satire on current events",),
            "preference",
        ),
        (
            "t_75bc05dd",
            "What appeal does the first speaker find in going to the movies?",
            (16,),
            ("fantasy escape from all of our problems",),
            "reason",
        ),
        (
            "t_19b35d25",
            "What option on the Nevada ballot does the first speaker like?",
            (8,),
            ("not vote for any of the candidates",),
            "preference",
        ),
        (
            "t_1ad3a294",
            "Which restaurant does the second speaker like, and what part do they say is best?",
            (7,),
            ("All those flavored syrups",),
            "complementary",
        ),
        (
            "t_2f3fbcb1",
            "What driving game did the second speaker say they had played?",
            (11,),
            ("because I played Gran Turismo",),
            "experience",
        ),
        (
            "t_33e39313",
            "What limitation of the game consoles did the second speaker say they never noticed?",
            (12, 13),
            ("display 54 colors", "never noticed the color shortage"),
            "support",
        ),
        (
            "t_2be3f787",
            "What reason did the second speaker give for Jim Carrey supposedly "
            "stopping dramatic roles?",
            (9,),
            ("belief system prevents him",),
            "reason",
        ),
        (
            "t_c5b4b1a2",
            "How did the second speaker say they like their chicken prepared?",
            (9,),
            ("fried with hot sauce",),
            "preference",
        ),
        (
            "t_642a588a",
            "Who did the first speaker describe as humble and likeable?",
            (9, 10),
            ("Do you like Taylor Swift", "humble and very likeable"),
            "implicit",
        ),
        (
            "t_9602811b",
            "What educational qualification did the first speaker associate "
            "with Queen's guitarist?",
            (16,),
            ("He had a PhD",),
            "direct",
        ),
        (
            "t_ffb1e7ba",
            "Which team's game did the first speaker attend, and in which city?",
            (4,),
            ("a Suns game, in Phoenix",),
            "complementary",
        ),
        (
            "t_5d6a3cec",
            "Which restriction on presidential candidates in Guatemala did the "
            "second speaker say they liked?",
            (15,),
            ("presidential relatives cant run",),
            "direct",
        ),
        (
            "t_12388866",
            "Which accomplishment made the first speaker realize Bruce Lee was a dancer?",
            (14,),
            ("cha cha championship back in 1958",),
            "historical",
        ),
        (
            "t_64b6d9ba",
            "Which film was the first speaker lukewarm about after being asked "
            "whether they had watched it?",
            (9, 10),
            ("watch the movie Wall-E", "not a big fan"),
            "support",
        ),
        (
            "t_a6efc1d8",
            "What did the first speaker say they preferred to dealing with "
            "repairs when they own a home?",
            (7, 8),
            ("I have bought two", "just calling MGMT"),
            "support",
        ),
        (
            "t_fc34bbcb",
            "Which two candies did the first speaker say they liked?",
            (10,),
            ("Reese's peanut butter cups and snickers",),
            "complementary",
        ),
    ]
    held = existing_articles()
    for prefix, question, indices, quotes, flag in candidates:
        (key,) = [k for k in raw if k.startswith(prefix)]
        article = raw[key]["article_url"]
        if article in held:
            continue
        held.add(article)
        turns = original(raw, key)
        if not all(q in turns[i]["text"] for i, q in zip(indices, quotes, strict=True)):
            raise ValueError(f"Natural review locator did not match {prefix}")
        donors = sorted(set(articles[article]) - {key}, key=order)[:3]
        history = [m for s in (*donors, key) for m in original(raw, s)]
        yield row(
            key,
            "test",
            article,
            "Topical-Chat-fresh-crowded",
            question,
            history,
            [[turns[i]["id"]] for i in indices],
            tags=[flag, "same_topic"],
            required_quotes=list(quotes),
            sessions=[*donors, key],
        )


def preference_switches(raw, forbidden):
    held = set(forbidden)
    count = Counter()
    for key in sorted(raw, key=order):
        article = raw[key]["article_url"]
        if article in held:
            continue
        history = original(raw, key)
        by_role = defaultdict(list)
        for i, message in enumerate(history):
            match = PREF.search(message["text"])
            if match and not re.search(r"\b(?:it|this|that|those|them|yeah)\b", match[1], re.I):
                by_role[message["role"]].append((i, match[1].strip()))
        a, b = by_role["user"], by_role["assistant"]
        if len(a) != 1 or len(b) != 1 or a[0][1].casefold() == b[0][1].casefold():
            continue
        split = "validation" if order(article)[0] < 44 else "train"
        if count[split] >= (30 if split == "train" else 8):
            continue
        held.add(article)
        count[split] += 1
        turns = [a[0], b[0]]
        for i, (ix, quote) in enumerate(turns):
            ordinal = ("first", "second")[i]
            yield row(
                f"{key}-switch-{i}",
                split,
                article,
                "Topical-Chat-stated-preference",
                f"What did the {ordinal} speaker explicitly say they liked or preferred?",
                history,
                [[history[ix]["id"]]],
                distractors=[history[turns[1 - i][0]]["id"]],
                tags=["attribution", "question_switch"],
                required_quotes=[quote],
                switch=key,
            )
        if count["train"] >= 30 and count["validation"] >= 8:
            break


def controls():
    topics = [
        ("workshop", "kiln", "ventilation", "loading gate"),
        ("library shift", "atrium", "ceremony", "pipe leak"),
        ("boat fitting", "stern", "ballast test", "a tide restriction"),
        ("lighting check", "stage", "glare", "a delivery delay"),
        ("catering trial", "kitchen", "safety review", "a broken oven"),
        ("art collection", "gallery", "paint drying", "a lock failure"),
        ("garden tour", "greenhouse", "night frost", "a cracked window"),
        ("phone pickup", "repair shop", "display repair", "a cable shortage"),
        ("bike lesson", "schoolyard", "a brake test", "a closed path"),
        ("sound rehearsal", "studio", "an amplifier test", "an outage"),
        ("dog appointment", "clinic", "a routine check", "an X-ray"),
        ("archival session", "reading room", "humidity reading", "an elevator fault"),
    ]
    names = ("Alex", "Jamie", "Robin", "Lee", "Charlie", "Dana", "Reese", "Sage")
    locations = ("Oak Hall", "Elm Hall", "Pine House", "Birch Hall", "Maple Center", "Spruce Annex")
    for i in range(72):
        scope = f"counterfactual-{i:03}"
        state = i // 12
        topic, site, reason, rival_reason = topics[i % len(topics)]
        a, b = names[i % len(names)], names[(i + 3) % len(names)]
        first = f"{locations[state]} {site}"
        second = f"{locations[(state + 1) % len(locations)]} {site}"
        previous = f"{8 + state % 4} AM"
        after = f"{2 + state % 5} PM"
        alternative = f"{4 + state % 3} PM"
        split = "train" if i < 48 else "validation" if i < 60 else "controls"
        facts = [
            ("a", a, f"I booked the {topic} at {first} for {previous}.", None),
            ("b", b, f"My {topic} at {second} still starts at {previous}.", None),
            ("a", b, f"Did the {topic} at {first} move because of {reason}?", None),
            ("a", a, "That's right. That was the reason.", 2),
            (
                "b",
                b,
                f"The booking at {second} changed to {alternative} because of {rival_reason}.",
                1,
            ),
            ("a", a, f"The {first} booking is now at {after}, instead of {previous}.", 0),
            ("b", b, f"I had heard the {first} booking was at {previous}.", None),
            ("a", a, f"The {topic} at {first} starts at {after}.", 0),
        ]
        history = [
            vars(
                Message(
                    f"{scope}:{j}",
                    f"{scope}:{episode}",
                    f"2026-03-{j + 1:02}",
                    "assistant",
                    text,
                    "speaker:" + speaker,
                    f"{scope}:{link}" if link is not None else None,
                )
            )
            for j, (episode, speaker, text, link) in enumerate(facts)
        ]
        options = [
            (
                "reason_a",
                f"Why did {a}'s {topic} at {first} move?",
                [[2, 3]],
                [4, 6],
                ["same_topic", "support", "reason", "question_switch"],
            ),
            (
                "reason_b",
                f"Why did {b}'s {topic} at {second} move?",
                [[4]],
                [3, 5, 6],
                ["same_topic", "reason", "attribution", "question_switch"],
            ),
            (
                "old_a",
                f"When was {a}'s {topic} at {first} originally booked?",
                [[0]],
                [1, 4, 6],
                ["historical", "attribution", "question_switch"],
            ),
            (
                "new_a",
                f"When is the {topic} at {first} now, and why did it move?",
                [[2, 3, 5], [2, 3, 7]],
                [4, 6],
                ["correction", "complementary", "support", "redundancy"],
            ),
            (
                "ambiguous",
                f"What time is the {topic} now?",
                [[4, 5], [4, 7]],
                [6],
                ["ambiguity", "complementary", "same_topic"],
            ),
        ]
        for kind, question, good, bad, tags in options:
            groups = [[history[j]["id"] for j in choice] for choice in good]
            yield row(
                f"{scope}-{kind}",
                split,
                scope,
                "controlled-question-switch",
                question,
                history,
                [[j] for j in groups[0]],
                alternatives=groups,
                distractors=[history[j]["id"] for j in bad],
                tags=tags,
                switch=scope,
            )


def main():
    pin = read(PRIOR / "data/topical-source.json")
    if digest(TOPICAL) != pin["sha256"]:
        raise ValueError("Natural source hash changed")
    raw = read(TOPICAL)
    articles = defaultdict(list)
    for k, r in raw.items():
        articles[r["article_url"]].append(k)
    test = list(natural_test(raw, articles))
    used = existing_articles() | {r["family"] for r in test}
    cases = [*test, *preference_switches(raw, used), *controls()]
    splits = ("train", "validation", "test", "controls")
    records = {s: [x for x in cases if x["split"] == s] for s in splits}
    scopes = {
        s: {m["conversation_id"] for x in v for m in x["history"]} for s, v in records.items()
    }
    for i, s in enumerate(splits):
        for t in splits[i + 1 :]:
            if scopes[s] & scopes[t]:
                raise ValueError("New question families overlap")
        for case in records[s]:
            if not all(w <= {m["id"] for m in case["history"]} for w in witnesses(case)):
                raise ValueError("Missing witnessed original")
        write(OUT / f"corpus-{s}.json", records[s])
    write(
        OUT / "populations.json",
        {
            "counts": {s: dict(Counter(x["cohort"] for x in r)) for s, r in records.items()},
            "family_counts": {s: len({x["family"] for x in r}) for s, r in records.items()},
            "source": pin,
            "corpus_sha256": {s: digest(OUT / f"corpus-{s}.json") for s in splits},
        },
    )
    print(json.dumps({s: len(r) for s, r in records.items()}), flush=True)


if __name__ == "__main__":
    main()
