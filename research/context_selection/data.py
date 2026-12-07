"""Verified development inputs and separately authored and source-reviewed holdouts."""

import json
from collections import defaultdict
from pathlib import Path

from llm_memory_lab.memory import Source, _serialize
from llm_memory_lab.store import Message

OUT = Path("outputs/context-selection")
ARCHIVE = Path("outputs/iteration41/completed")
TOPICAL = OUT / "data/topical-test-freq.json"
TOPICAL_SHA = "3c65693d59e40a1fb58ead35dcfe85fbcc88ea93a4d74557df620996f72c8f08"


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def rows(path):
    with path.open(encoding="utf-8-sig") as handle:
        return [json.loads(line) for line in handle if line.strip()]


def digest(path):
    with path.open("rb") as handle:
        from hashlib import file_digest

        return file_digest(handle, "sha256").hexdigest()


def write(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(value, ensure_ascii=False, indent=2), encoding="utf-8")
    tmp.replace(path)


def verified_sets(item):
    alternatives = [set(group) for group in item.get("reviewed_sufficient_alternatives", ())]
    if alternatives:
        return alternatives
    if item["corpus"] == "synthetic":
        labels = item.get("source_labels", {})
        required = {
            i for i, v in labels.items() if v["label"] in ("essential", "essential_support")
        }
        if required and all(labels[i].get("provenance") == "authored_fixture" for i in required):
            return [required]
    return []


def archive():
    names = (
        "case-targets.jsonl",
        "originals.jsonl",
        "contexts.jsonl",
        "training-targets.jsonl",
        "calibration-targets.jsonl",
        "final-reserve.json",
    )
    pins = read(ARCHIVE / "hashes.json")
    for name in names:
        if digest(ARCHIVE / name) != pins[name]:
            raise ValueError(f"Authorized development file changed: {name}")
    reserve = read(ARCHIVE / "final-reserve.json")
    if reserve["materialized_questions"] != 0:
        raise ValueError("Reserve materialized")
    excluded = {c for group in reserve["components"].values() for c in group}
    targets = {r["case_id"]: r for r in rows(ARCHIVE / names[0])}
    history = {r["case_id"]: r for r in rows(ARCHIVE / names[1])}
    choices = {r["pair_id"]: r for r in rows(ARCHIVE / names[2])}
    decisions = defaultdict(list)
    for filename in names[3:5]:
        for row in rows(ARCHIVE / filename):
            pair = choices[row["pair_id"]]
            if not row["definitive"] or pair["case_id"] != row["case_id"]:
                raise ValueError("Unverified replacement decision")
            decisions[row["case_id"]].append(pair | {"verdict": row["verdict"]})
    separate = defaultdict(set)
    result = []
    for key, label in targets.items():
        if label["component"] in excluded or label["family"] in excluded:
            raise ValueError("Unexpected reserved component in development source")
        if label["partition"] not in ("training", "calibration"):
            raise ValueError("Only released development partitions are permitted")
        original = history[key]
        if "id" not in original["question"]:
            # Ten release reviews provide only the question text.
            question = Message(f"{key}-query", key, "", "user", original["question"]["text"])
            original = original | {"question": vars(question)}
        known = {m["id"] for m in original["history"]}
        cite = set(label.get("source_labels", {}))
        verified = verified_sets(label)
        pairs = label.get("reviewed_dependencies", [])
        for pair in decisions[key]:
            cite.update(pair["before_ids"] + pair["after_ids"])
        cite.update(i for group in verified + pairs for i in group)
        if not cite <= known or len(known) != len(original["history"]):
            raise ValueError(f"Missing cited original or duplicate identity in {key}")
        separate[label["partition"]].add(label["component"])
        result.append(original | label | {"sets": verified, "decisions": decisions[key]})
    if separate["training"] & separate["calibration"]:
        raise ValueError("Training and calibration share a source family")
    return result, pins


def fixture(key, partition, tags, question, turns, good, harmful, edges=(), insufficient=False):
    """Controlled examples whose exact original requirements are specified at authorship."""
    history = []
    for i, row in enumerate(turns):
        person, episode, text, *reply = row
        history.append(
            vars(
                Message(
                    f"{key}-{i}",
                    f"{key}-{episode}",
                    f"2026-01-{episode:02d}T12:00:00",
                    person,
                    text,
                    "fixture" if person == "assistant" else None,
                    f"{key}-{reply[0]}" if reply else None,
                )
            )
        )
    ids = [m["id"] for m in history]
    support = {b for a, b, role in edges if role in ("support", "reason", "endorsement")}
    labels = {
        ids[i]: {"label": "essential_support" if i in support else "essential"}
        for option in good
        for i in option
    }
    labels.update({ids[i]: {"label": "misleading"} for i in harmful})
    return {
        "case_id": key,
        "component": key,
        "partition": partition,
        "corpus": "authored",
        "tags": tags,
        "question": vars(Message(f"{key}-q", key, "", "user", question)),
        "history": history,
        "sets": [set(ids[i] for i in group) for group in good],
        "source_labels": labels,
        "edges": [(ids[a], ids[b], rel) for a, b, rel in edges],
        "reviewed_dependencies": [],
        "decisions": [],
        "insufficient": insufficient,
    }


def authored():
    f = fixture
    return [
        f(
            "reschedule-train",
            "training",
            ["correction", "separate_event"],
            "When is my violin lesson now?",
            [
                ("user", 1, "The violin lesson with Dara was booked for Tuesday at five."),
                (
                    "user",
                    2,
                    "Dara's violin lesson is now on Thursday at six instead of Tuesday at five.",
                ),
                ("user", 3, "I kept my Tuesday guitar class with Ben at five."),
            ],
            [[1]],
            [0, 2],
            [(0, 1, "update"), (0, 2, "distinct")],
        ),
        f(
            "repair-train",
            "training",
            ["support", "indirect"],
            "Which replacement worked on the blue cabinet?",
            [
                (
                    "user",
                    1,
                    "The blue cabinet's lower hinge snapped. It is the one by the back door.",
                ),
                ("assistant", 1, "Try the offset hinge on that one.", 0),
                ("user", 1, "The offset hinge fitted neatly and it closes again.", 1),
                ("user", 2, "The bathroom cabinet needed a straight hinge instead."),
            ],
            [[0, 2]],
            [3],
            [(2, 0, "support"), (0, 3, "distinct")],
        ),
        f(
            "precedent-train",
            "training",
            ["reason", "endorsement"],
            "What did I settle on for the jam and why?",
            [
                (
                    "assistant",
                    1,
                    "Try the little jars so they fit in your neighbours' bread boxes.",
                ),
                ("user", 1, "Good idea. I bought a dozen of the little ones for the jam.", 0),
                ("assistant", 2, "Big jars are often cheaper per ounce."),
            ],
            [[0, 1]],
            [2],
            [(0, 1, "endorsement"), (1, 0, "reason")],
        ),
        f(
            "costs-train",
            "training",
            ["complementary", "historical"],
            "What did the two pottery orders cost together?",
            [
                ("user", 1, "At the pottery fair I paid 24 dollars for the cups."),
                ("user", 2, "The pottery bowls came later. Those were 15 dollars."),
                ("user", 3, "My birthday pottery lesson cost 40."),
            ],
            [[0, 1]],
            [2],
            [(0, 1, "same_event"), (0, 2, "distinct")],
        ),
        f(
            "garden-train",
            "training",
            ["speaker", "mismatch"],
            "Which herbs did Rowan dislike?",
            [
                ("user", 1, "Rowan here, I love thyme but can't stand cilantro."),
                ("assistant", 1, "River told me they hate thyme and often cook with cilantro."),
                ("user", 2, "River can have the cilantro from my planter."),
            ],
            [[0]],
            [1],
            [(0, 1, "distinct")],
        ),
        f(
            "tea-train",
            "training",
            ["redundancy", "equivalent"],
            "Which tea do I pack on the ferry?",
            [
                ("user", 1, "I pack lapsang on the ferry. The smoky taste is lovely."),
                ("user", 2, "For ferries I bring lapsang; it is my usual travel tea."),
                ("user", 3, "I bring herbal mint tea on long bus journeys."),
            ],
            [[0], [1]],
            [2],
            [(0, 1, "same_event"), (0, 2, "distinct")],
        ),
        f(
            "nobody-train",
            "training",
            ["insufficient"],
            "What is Tess's gate code?",
            [
                ("user", 1, "Tess moved into the end house on our street."),
                ("assistant", 1, "Tess said she would tell you the gate code some other day."),
                ("user", 2, "The shared workshop gate code is 7004."),
            ],
            [],
            [2],
            [(1, 2, "distinct")],
            insufficient=True,
        ),
        f(
            "bench-cal",
            "calibration",
            ["historical", "correction"],
            "Which bench was reserved before the hall moved us?",
            [
                ("user", 1, "Our makers group initially reserved bench nine at West Hall."),
                ("user", 2, "West Hall moved our makers group from bench nine to bench six."),
                ("user", 3, "Bench four is booked for a separate group."),
            ],
            [[0], [1]],
            [2],
            [(0, 1, "update"), (0, 2, "distinct")],
        ),
        f(
            "pastry-cal",
            "calibration",
            ["support", "reason"],
            "Why did I make the shared tart nut-free?",
            [
                ("user", 1, "Jo has a severe walnut allergy."),
                ("user", 2, "I dropped the walnut crust from the tart because Jo is sharing it."),
                ("assistant", 2, "A pecan crust would be delicious for another party."),
            ],
            [[0, 1]],
            [2],
            [(1, 0, "reason")],
        ),
        f(
            "field-test",
            "test",
            ["implicit", "indirect", "support", "cross_conversation"],
            "What finally let me use the evening allotment again?",
            [
                (
                    "user",
                    1,
                    "The east allotment is my evening plot. Its gate was binding at the bottom.",
                ),
                (
                    "user",
                    2,
                    "The groundskeeper rehung the gate at my east plot; "
                    "I could get through at dusk.",
                ),
                ("user", 3, "They replaced the gate lock at the school allotment last year."),
            ],
            [[0, 1]],
            [2],
            [(1, 0, "support"), (1, 2, "distinct")],
        ),
        f(
            "theatre-test",
            "test",
            ["current", "cancellation", "separate_event", "misleading"],
            "Which matinee have I still got tickets for?",
            [
                (
                    "user",
                    1,
                    "I have a Sunday matinee ticket for Blue Glass "
                    "and a Saturday ticket for North Wind.",
                ),
                (
                    "user",
                    2,
                    "The theatre cancelled my Sunday Blue Glass matinee. "
                    "The Saturday show still stands.",
                ),
                ("assistant", 3, "Blue Glass is listed in the old programme for Sunday."),
            ],
            [[0, 1]],
            [2],
            [(0, 1, "update")],
        ),
        f(
            "trail-test",
            "test",
            ["complementary", "historical", "relation"],
            "How many miles did my two storm surveys cover?",
            [
                ("user", 1, "For the storm survey I walked the canal reach, four miles."),
                ("user", 2, "The second storm-survey route was the ridge, seven miles."),
                ("user", 3, "I walked nine miles scouting the ridge before any of the surveying."),
            ],
            [[0, 1]],
            [2],
            [(0, 1, "same_event"), (1, 2, "distinct")],
        ),
        f(
            "badge-test",
            "test",
            ["speaker", "endorsement", "reason"],
            "Which badge material did I agree to use and why?",
            [
                (
                    "assistant",
                    1,
                    "I'd use fabric badges. They won't rattle against borrowed microphones.",
                ),
                ("user", 1, "Let's do that for the choir badges.", 0),
                ("assistant", 2, "Metal badges look nice on the marching team."),
                ("user", 2, "That's for their uniforms, not our microphones."),
            ],
            [[0, 1]],
            [2],
            [(0, 1, "endorsement"), (1, 0, "reason")],
        ),
        f(
            "plant-test",
            "test",
            ["redundancy", "equivalent", "separate_event"],
            "What did I give my aunt for the balcony?",
            [
                ("user", 1, "For my aunt's balcony I gave her a pot of rosemary."),
                ("user", 2, "The balcony gift for my aunt was the potted rosemary."),
                ("user", 3, "Her next-door neighbour got a pot of sage for his kitchen."),
            ],
            [[0], [1]],
            [2],
            [(0, 1, "same_event"), (1, 2, "distinct")],
        ),
        f(
            "school-test",
            "test",
            ["insufficient", "speaker"],
            "Which school does Ondine's younger daughter attend?",
            [
                ("user", 1, "Ondine has two daughters, one younger and one older."),
                ("assistant", 1, "I don't know which school the younger daughter attends."),
                ("user", 2, "Her older daughter attends Spring Grove."),
            ],
            [[0, 1]],
            [2],
            [(0, 1, "support")],
            insufficient=True,
        ),
        f(
            "math-test",
            "test",
            ["self_contained"],
            "What is 13 plus 19?",
            [
                ("user", 1, "I ran a total of 31 miles last week."),
                ("assistant", 1, "Your previous running total was 29 miles."),
            ],
            [[], [0], [1], [0, 1]],
            [],
            insufficient=False,
        ),
        f(
            "generator-test",
            "test",
            ["crowding", "correction", "separate_event"],
            "Which circuit do we use for the library fundraiser after the electrician's visit?",
            [
                ("user", 1, "The library fundraiser tent was booked on circuit C."),
                *[
                    (
                        "user",
                        2 + i,
                        f"The school fundraiser electrician inspection {i} "
                        "mentions the tent and circuit C. "
                        + "Setup was discussed for the school. "
                        * 8,
                    )
                    for i in range(16)
                ],
                (
                    "user",
                    19,
                    "The library fundraiser tent was moved off circuit C to circuit Q "
                    "because the electrician found damage to the socket.",
                ),
            ],
            [[17]],
            [*range(1, 17)],
            [(0, 17, "update"), (1, 17, "distinct")],
        ),
        f(
            "permit-test",
            "test",
            ["historical", "correction", "separate_event"],
            "What was the permit deadline before the city gave the market an extension?",
            [
                ("user", 1, "The night market's original permit deadline was May 14."),
                ("user", 2, "The city extended the night market permit deadline to May 28."),
                ("user", 3, "The parade permit still has a deadline of May 21."),
            ],
            [[0]],
            [2],
            [(0, 1, "update"), (0, 2, "distinct")],
        ),
    ]


def topical():
    """Manual question/evidence pairs from untouched author-release test conversations."""
    if not TOPICAL.exists():
        return []
    if digest(TOPICAL) != TOPICAL_SHA:
        raise ValueError("Topical-Chat source differs")
    data = read(TOPICAL)
    # Numbered source offsets are validated below against the exact author text.
    fact_checks = [
        (
            "t_6b2dbf55-a78f-48e5-83dd-d372bcaf5f79",
            14,
            "What two everyday objects were said to make a wartime receiver?",
            [12],
            [],
            "razorblade",
            ["direct", "indirect"],
        ),
        (
            "t_f5297c3e-d4fc-425e-a3f9-f3a231464d1d",
            12,
            "Which speaker's childhood favourite was the Disney channel?",
            [6],
            [7],
            "favorite channel",
            ["speaker", "similar_experience"],
        ),
        (
            "t_771b05e0-caf7-4895-93b6-5be299bb8519",
            14,
            "What career contrast was the announced Tom vs Time documentary about?",
            [4, 5],
            [],
            "6th round draft",
            ["implicit", "support"],
        ),
        (
            "t_a63bd1b7-7175-483e-942d-b405356238e5",
            16,
            "What were the two scores mentioned, when tied and when speaker two stopped viewing?",
            [4, 5],
            [],
            "13-3",
            ["complementary", "chronology"],
        ),
        (
            "t_4ce4ac49-cc7f-451c-afa3-4b8532f40d1e",
            16,
            "Which two teams did the speakers associate with the running back who never fumbled?",
            [8, 10, 11],
            [],
            "Bengals",
            ["support", "indirect", "complementary"],
        ),
        (
            "t_1f25680a-3698-489f-9b50-3ea202aeb451",
            16,
            "Why does speaker two mainly text instead of making calls?",
            [15],
            [],
            "call center",
            ["reason", "preference"],
        ),
        (
            "t_261b1e3d-d555-479c-809e-ebcd62ddb134",
            16,
            "Which narrator's Thomas episodes did speaker one say they saw all of?",
            [10],
            [11, 12],
            "Alec Baldwin",
            ["separate_experience", "speaker"],
        ),
        (
            "t_c7b15d97-203c-4c8d-944c-8eb42cfbecf4",
            16,
            "Did the person who preferred basketball watch any football games that season?",
            [1, 6, 7],
            [],
            "havent watched",
            ["speaker", "support", "historical"],
        ),
        (
            "t_5e1daebd-c4be-4618-bf66-c3a7b1bf9b64",
            16,
            "What profession did the first speaker say they and several friends share?",
            [11, 12],
            [],
            "I'm one",
            ["implicit", "support"],
        ),
        (
            "t_c8e8d94c-e9f8-4a46-a072-c0d900239f8e",
            16,
            "What did the broadcast win an Emmy for and which network got it?",
            [8, 10],
            [],
            "superimposed yellow line",
            ["complementary", "support"],
        ),
        (
            "t_25cc5f0d-4f81-4978-9c96-998cdd1ebbb7",
            16,
            "Why did the first person mostly watch Netflix?",
            [10],
            [],
            "don't have cable",
            ["reason", "implicit"],
        ),
        (
            "t_defdb705-dba5-4347-8313-52eb9fc67bcd",
            16,
            "Who does the second person like at quarterback and why?",
            [11],
            [13],
            "Baker Mayfield",
            ["reason", "speaker", "separate_experience"],
        ),
    ]
    panel = []
    used_articles = set()
    for cid, prefix, question, required, distractors, quote, tags in fact_checks:
        row = data[cid]
        turns = row["content"][:prefix]
        if (
            row["article_url"] in used_articles
            or len(turns) != prefix
            or quote not in turns[required[-1]]["message"]
        ):
            raise ValueError(f"Natural source review anchor changed: {cid}")
        used_articles.add(row["article_url"])
        source = []
        for x in turns:
            role = "user" if x["agent"] == "agent_1" else "assistant"
            source.append((role, 1, x["message"]))
        item = fixture(cid, "test", tags, question, source, [required], distractors)
        # The "assistant" slot represents the second human. Do not invent dates or replies.
        for i, turn in enumerate(item["history"]):
            turn.update(
                timestamp="",
                model="topical_human_speaker_2"
                if i < prefix and turn["role"] == "assistant"
                else None,
            )
        item["corpus"] = "topical-human-human"
        item["source_review"] = {
            "article_family": row["article_url"],
            "required_offsets": required,
            "distractor_offsets": distractors,
            "exact_anchor": quote,
        }
        panel.append(item)
    return panel


def serialize_set(item, ids):
    return _serialize(
        Message(**item["question"]),
        {
            row["id"]: Source(i, Message(**row))
            for i, row in enumerate(item["history"])
            if row["id"] in ids
        },
    )[1]
