"""Licensed source-original evidence sets and conversation-disjoint partitions."""

import re
from collections import Counter, defaultdict
from hashlib import sha256
from pathlib import Path

from llm_memory_lab.store import Message
from research.context_selection.data import digest, read, write

OUT = Path("outputs/context-selection-phase2")
PINS = {
    "tm1-woz.json": "cd3bc4e968487315d412c044d30af2bf0a4b33c3ef8b74c589f1e1fa832bf72f",
    "tm2-flights.json": "86b37b5ae25f530fd18ced78800d30c3b54f7b34bb208ecb51842718f04e760b",
    "topical-rare.json": "4f21a18be16e310840280678e7bb4646852573b239b69183ddf8898f40119567",
}
# These are supervision schemas and question-writing phrases, never runtime features.
FIELDS = {
    "movie_ticket": (
        "movie tickets",
        {
            "name.movie": "film title",
            "name.theater": "theater",
            "time.start": "showtime",
            "num.tickets": "number of tickets",
            "type.screening": "screening format",
        },
    ),
    "restaurant_reservation": (
        "restaurant booking",
        {
            "name.restaurant": "restaurant",
            "time.reservation": "reservation time",
            "num.guests": "party size",
            "type.seating": "seating preference",
        },
    ),
    "auto_repair": (
        "car service appointment",
        {
            "date.appt": "appointment date",
            "time.appt": "appointment time",
            "reason.appt": "reason for service",
            "name.vehicle": "vehicle",
        },
    ),
    "pizza_ordering": (
        "pizza order",
        {
            "name.pizza": "kind of pizza",
            "size.pizza": "pizza size",
            "type.crust": "crust choice",
            "name.store": "pizza shop",
        },
    ),
    "coffee_ordering": (
        "coffee order",
        {
            "name.drink": "drink",
            "size.drink": "drink size",
            "type.milk": "type of milk",
            "location.store": "coffee shop location",
        },
    ),
    "uber_lyft": (
        "ride request",
        {
            "location.from": "pickup location",
            "location.to": "destination",
            "type.ride": "ride type",
            "time.pickup": "pickup time",
            "num.people": "party size",
        },
    ),
    "flight_search": (
        "flight request",
        {
            "origin": "departure airport",
            "destination1": "destination",
            "date.depart_origin": "outbound date",
            "date.return": "return date",
            "seating_class": "cabin class",
            "time_of_day": "time of day",
        },
    ),
}
VAL_INSTRUCTIONS = {"auto-repair-2", "movie-tickets-2", "restaurant-table-2"}


def order(key):
    return sha256(key.encode()).digest()


def normalized(text):
    return " ".join(re.findall(r"[\w]+", text.casefold()))


def load(name):
    file = OUT / "data" / name
    if digest(file) != PINS[name]:
        raise ValueError(f"Source file differs: {name}")
    return read(file)


def source_messages(row):
    return [
        Message(
            f"{row['conversation_id']}:{i}",
            row["conversation_id"],
            "",
            x["speaker"].lower(),
            x["text"],
            "taskmaster-human-operator" if x["speaker"] == "ASSISTANT" else None,
        )
        for i, x in enumerate(row["utterances"])
    ]


def extract(row, counts):
    """Cross-check author spans with literal offsets and spoken-user corroboration."""
    fields = defaultdict(list)
    for i, message in enumerate(row["utterances"]):
        for span in message.get("segments", ()):
            if message["text"][span["start_index"] : span["end_index"]] != span["text"]:
                counts["invalid_author_offsets"] += 1
                continue
            key = normalized(span["text"])
            if not key or key in {
                "yes",
                "there",
                "it",
                "that",
                "sure",
                "for",
                "then",
                "now",
                "to",
                "the",
            }:
                counts["generic_anchors_excluded"] += 1
                continue
            for ann in span["annotations"]:
                name = ann["name"]
                status = "stated"
                if name.endswith((".accept", ".reject")):
                    name, status = name.rsplit(".", 1)
                domain, _, field = name.partition(".")
                if domain in FIELDS and field in FIELDS[domain][1]:
                    fields[(domain, field)].append(
                        (i, key, span["text"], status, message["speaker"])
                    )
    verified = {}
    for (domain, field), spans in fields.items():
        accepted = {v for _, v, _, status, _ in spans if status == "accept"}
        user = {v for _, v, _, status, who in spans if who == "USER" and status != "reject"}
        rejected = {v for _, v, _, status, _ in spans if status == "reject"}
        values = (accepted & user) - rejected
        if not accepted and len(user) == 1:
            # A second turn, from the listener, must echo the same annotated value.
            echo = {
                v for _, v, _, status, who in spans if who == "ASSISTANT" and status != "reject"
            }
            values = (user & echo) - rejected
        if len(values) != 1 or len(accepted - values) or len(user - values - rejected):
            counts["ambiguous_values_excluded"] += 1
            continue
        (value,) = values
        # Only original user turns or agent confirmations explicitly annotated
        # as accepted can serve as interchangeable sources.
        members = sorted(
            {
                i
                for i, v, _, status, who in spans
                if v == value and status != "reject" and (who == "USER" or status == "accept")
            }
        )
        if field in ("time.start", "time.appt", "time.reservation", "time.pickup"):
            members = [
                i
                for i in members
                if re.search(
                    r"\d{1,2}:\d{2}|\b[ap]\.?m\.?\b|\b(?:noon|midnight|o.clock)\b",
                    row["utterances"][i]["text"],
                    re.I,
                )
            ]
        if not members:
            counts["ambiguous_clock_values_excluded"] += 1
            continue
        old = sorted(
            {
                i
                for i, v, _, status, _ in spans
                if status == "reject" and v != value and i < max(members)
            }
        )
        old = [i for i in old if i not in members]
        quoted = next(text for _, v, text, _, _ in spans if v == value)
        verified[(domain, field)] = (members, old, quoted)
        counts["source_corroborated_slots"] += 1
    return verified


def dialogue_case(row, split, counts, donor=None):
    fields = extract(row, counts)
    grouped = defaultdict(dict)
    for (domain, name), value in fields.items():
        grouped[domain][name] = value
    if not grouped:
        return None
    domain = max(grouped, key=lambda k: (len(grouped[k]), k))
    domain_name, schema = FIELDS[domain]
    present = grouped[domain]
    if len(present) < 2:
        return None
    cid = row["conversation_id"]
    history = source_messages(row)
    # Prefer a corrected field when present, then a different source that adds
    # another requirement. Use hash order independent of model outputs.
    names = sorted(present, key=lambda k: (not bool(present[k][1]), order(cid + k)))
    anchor = ""
    if donor and domain == "flight_search":
        anchors = [k for k in ("origin", "destination1") if k in present]
        if not anchors:
            return None
        names = [k for k in names if k not in anchors]
        if len(names) < 2:
            return None
        anchor = "".join(
            f" {word} {present[key][2]}"
            for key, word in (("origin", "from"), ("destination1", "to"))
            if key in anchors
        )
        other_fields = extract(donor, Counter())
        if all(
            normalized(other_fields.get((domain, k), (None, None, ""))[2])
            == normalized(present[k][2])
            for k in anchors
        ):
            return None
    if not any(set(present[names[0]][0]) != set(present[k][0]) for k in names[1:]):
        return None
    second = next(k for k in names[1:] if present[k][0] != present[names[0]][0])
    chosen = [names[0], second]
    labels = [schema[k] for k in chosen]
    required = [[history[j].id for j in present[k][0]] for k in chosen]
    dependencies = {}
    for k in chosen:
        for j in present[k][0]:
            if j and len(normalized(history[j].text).split()) <= 3 and "?" in history[j - 1].text:
                dependencies[history[j].id] = [history[j - 1].id]
    distractors = sorted({history[j].id for k in chosen for j in present[k][1]})
    if donor:
        other = source_messages(donor)
        history = other + history if order(cid)[-1] % 2 else history + other
        donor_fields = extract(donor, Counter())
        distractors += sorted(
            {other[j].id for k in chosen for j in donor_fields.get((domain, k), ([], [], ""))[0]}
        )
    correction = any(present[k][1] for k in chosen)
    if order(cid)[1] % 2:
        question = f"For the {domain_name}{anchor}, what were the {labels[0]} and {labels[1]}?"
    else:
        question = f"Remind me of the {labels[0]} and {labels[1]} for that {domain_name}{anchor}."
    return {
        "case_id": cid,
        "family": row["instruction_id"],
        "split": split,
        "cohort": "tm2-contrast" if donor else "tm1-spoken",
        "history": [vars(m) for m in history],
        "question": vars(Message(cid + "-q", cid, "", "user", question)),
        "groups": required,
        "facets": labels,
        "dependencies": dependencies,
        "distractors": sorted(set(distractors) - set().union(*map(set, required))),
        "tags": ["complementary", "attribution"]
        + (["correction"] if correction else [])
        + (["separate_experience", "cross_conversation", "crowding"] if donor else []),
        "scope_ids": [cid, donor["conversation_id"]] if donor else [cid],
        "witness_quotes": [present[k][2] for k in chosen],
    }


TOPICAL_REVIEW = (
    (
        "t_c4a18bdd-5fc8-4c1d-a635-f755fa4d3fc8",
        9,
        "In the first Spider-Man film the second speaker saw, what did Stan Lee do in his cameo?",
        [[3]],
        [],
        ["direct", "speaker"],
        "saved a little girl",
    ),
    (
        "t_140180ec-3fca-4ad1-85be-ad54ded54de3",
        11,
        "Which actor's performance did the first speaker enjoy, "
        "and what role did the other person identify?",
        [[4], [5]],
        [1],
        ["support", "complementary", "speaker"],
        "tech genius sister",
    ),
    (
        "t_c84dedbe-6d62-4aba-a920-b057929f1fba",
        9,
        "Why did the first speaker start learning piano, and why did they give it up?",
        [[2], [4], [6]],
        [3],
        ["reasons", "implicit", "complementary", "support"],
        "mom's idea",
    ),
    (
        "t_1c4639e9-f21d-4672-9654-b0f1de439d94",
        12,
        "How did the first speaker say Google Maps learns about traffic?",
        [[4]],
        [8],
        ["direct", "separate_experience"],
        "android devices",
    ),
    (
        "t_2324b94a-8012-4ecc-82ef-12386cc69ef4",
        12,
        "Who was the second speaker's favourite superhero, and what made that hero unusual?",
        [[9], [10, 11]],
        [],
        ["implicit", "support", "complementary"],
        "planet full of superheroes",
    ),
    (
        "t_7e613310-eff8-48b0-a430-0aff6b60f7e8",
        8,
        "What short story made the second speaker put Space Odyssey among their favourites?",
        [[5]],
        [2],
        ["reason", "speaker"],
        "The Sentinel",
    ),
    (
        "t_a08aa238-fa2c-4ba0-9b41-79abd4513b26",
        12,
        "Which two genres does the first speaker actually prefer over Kanye West?",
        [[6]],
        [2, 5],
        ["speaker", "correction", "preference"],
        "techno and alternative rock",
    ),
    (
        "t_de97d521-a6af-430d-81b9-a8b8836b82b9",
        8,
        "Which console did the second speaker prefer, and why?",
        [[3]],
        [2],
        ["reason", "speaker"],
        "only system",
    ),
    (
        "t_98f1313b-c86a-4d5f-a870-a3ee0ef2bab0",
        12,
        "Why did the first speaker classify Star Wars as space fantasy?",
        [[8]],
        [10],
        ["reason", "separate_experience"],
        "religion and mysticism",
    ),
    (
        "t_4cfa7b69-594c-4a20-bad2-9ab34b99c5db",
        12,
        "Which deliberately bad movie was the first speaker's favourite, and what happens in it?",
        [[4], [6]],
        [3, 9, 11],
        ["support", "complementary", "misleading"],
        "giant tomatoes invading",
    ),
)


def topical_cases():
    data = load("topical-rare.json")
    result = []
    for cid, prefix, query, groups, distractors, tags, quote in TOPICAL_REVIEW:
        original = data[cid]
        turns = original["content"][:prefix]
        if len(turns) != prefix or not any(quote in turns[j]["message"] for g in groups for j in g):
            raise ValueError("Hand-reviewed source locator no longer matches")
        history = [
            Message(
                f"{cid}:{i}",
                cid,
                "",
                "user" if x["agent"] == "agent_1" else "assistant",
                x["message"],
                None if x["agent"] == "agent_1" else "topical-human-speaker-2",
            )
            for i, x in enumerate(turns)
        ]
        result.append(
            {
                "case_id": cid,
                "family": original["article_url"],
                "split": "test",
                "cohort": "topical-rare",
                "tags": tags,
                "facets": [],
                "history": [vars(m) for m in history],
                "question": vars(Message(cid + "-q", cid, "", "user", query)),
                "groups": [[history[j].id for j in g] for g in groups],
                "distractors": [history[j].id for j in distractors],
                "scope_ids": [cid],
                "witness_quotes": [quote],
            }
        )
    return result


def build():
    counts = Counter()
    buckets = Counter()
    cases = []
    rows = sorted(load("tm1-woz.json"), key=lambda r: order(r["conversation_id"]))
    for row in rows:
        instruction = row["instruction_id"]
        split = "validation" if instruction in VAL_INSTRUCTIONS else "train"
        limit = 20 if split == "validation" else 64
        if buckets[instruction] >= limit:
            continue
        case = dialogue_case(row, split, counts)
        if case:
            buckets[instruction] += 1
            cases.append(case)
    rows = sorted(load("tm2-flights.json"), key=lambda r: order(r["conversation_id"]))
    # Each donor is used once and exclusively in the separately acquired test source.
    for left, right in zip(rows[::2], rows[1::2], strict=False):
        case = dialogue_case(left, "test", counts, donor=right)
        if case:
            cases.append(case)
        if sum(c["cohort"] == "tm2-contrast" for c in cases) >= 36:
            break
    cases += topical_cases()
    # Add the previously unseen authored scenario families only as exposed capability controls.
    from research.context_selection.data import authored

    for case in authored():
        if case["partition"] != "test":
            continue
        # Preserve alternatives as an OR of complete contexts where supplied.
        groups = [sorted(g) for g in case["sets"]]
        cases.append(
            case
            | {
                "split": "control",
                "family": case["component"],
                "cohort": "phase1-authored",
                "groups": [[j] for j in groups[0]] if groups else [],
                "alternatives": groups,
                "distractors": [
                    i
                    for i, label in case["source_labels"].items()
                    if label["label"] == "misleading"
                ],
                "scope_ids": [case["case_id"]],
                "facets": [],
            }
        )
    # Remove source-label containers from transport records that use immutable originals only.
    cases = [{k: v for k, v in c.items() if k not in {"sets", "source_labels"}} for c in cases]
    scopes = [i for c in cases for i in c["scope_ids"]]
    if len(scopes) != len(set(scopes)):
        raise ValueError("A conversation was assigned twice")
    for case in cases:
        ids = {m["id"] for m in case["history"]}
        if not set().union(*map(set, case["groups"])) <= ids:
            raise ValueError("Missing original in witness set")
    write(OUT / "supervision.json", cases)
    write(
        OUT / "data-audit.json",
        {
            "source_sha256": PINS,
            "source_counts": dict(Counter(c["cohort"] for c in cases)),
            "splits": dict(Counter(c["split"] for c in cases)),
            "instructions": dict(buckets),
            "automated_cross_checks": dict(counts),
            "distinct_conversations": len(set(scopes)),
            "correction_cases": dict(
                Counter(c["split"] for c in cases if "correction" in c["tags"])
            ),
            "interchangeable_cases": dict(
                Counter(c["split"] for c in cases if any(len(g) > 1 for g in c["groups"]))
            ),
        },
    )


if __name__ == "__main__":
    build()
