"""Source-verified evidence alternatives and untouched human conversations."""

from collections import Counter, defaultdict
from hashlib import sha256
from pathlib import Path

from llm_memory_lab.store import Message
from research.context_interaction.data import existing_articles, original, preference_switches
from research.context_selection.data import digest, read, write
from research.context_selector.data import row, witnesses

OUT = Path("outputs/context-selection-evidence-set")
PRIOR = Path("outputs/context-selection-interaction")
REP = Path("outputs/context-selection-representation")
TOPICAL = REP / "data/topical-published-train.json"


def order(text):
    return sha256(("evidence-set-41:" + text).encode()).digest()


def article_exclusions():
    return existing_articles() | {
        r["family"]
        for p in ("train", "validation", "test")
        for r in read(PRIOR / f"corpus-{p}.json")
        if "topical" in r["cohort"].casefold()
    }


def natural_test(raw):
    fixtures = [
        (
            "t_3315ed90",
            "What did the second speaker enjoy doing even though they found it "
            "increasingly frightening to leave the US?",
            [7],
            ["love to travel"],
            "preference",
        ),
        (
            "t_884c3d36",
            "What kind of television does the second speaker especially enjoy?",
            [11],
            ["mostly cartoons or animated series"],
            "preference",
        ),
        (
            "t_f5752766",
            "Which comic-book character did the second speaker call their all-time favorite?",
            [3],
            ["favorite of all time is Deadpool"],
            "attribution",
        ),
        (
            "t_ffb111d4",
            "Which device did the second speaker say stays with them most of the day?",
            [9],
            ["I love my Iphone"],
            "direct",
        ),
        (
            "t_47eedf94",
            "Who in the first speaker's family served in the Army?",
            [14],
            ["My husband is an Army vet"],
            "attribution",
        ),
        (
            "t_a6434d6a",
            "What computer warranty rule did the first speaker praise as discouraging smoking?",
            [9, 10],
            ["smoking near apple computers", "their part to stop smoking"],
            "support",
        ),
        (
            "t_63c64ff3",
            "Which film did the second speaker see just before returning to eighth grade?",
            [13],
            ["Episode IV came out in August"],
            "historical",
        ),
        (
            "t_a24433d7",
            "In the conversation about following the NFL season, which team did "
            "the first speaker say they liked?",
            [10],
            ["I like the Browns"],
            "attribution",
        ),
        (
            "t_31219f70",
            "Why was the second speaker worried about what their daughter watched on YouTube?",
            [2, 3],
            ["YouTube has negative consequences", "hard to police well"],
            "support",
        ),
        (
            "t_e9ff5e47",
            "Which three kinds of shows did the second speaker say they watch?",
            [3],
            ["Sometimes I watch travel shows"],
            "complementary",
        ),
        (
            "t_38aafc06",
            "What music does the second speaker use just to break the silence?",
            [7],
            ["bland/background music"],
            "direct",
        ),
        (
            "t_2923cbec",
            "In the discussion about Drew Brees, which team did the second "
            "speaker say they did not want to win?",
            [19],
            ["don't want to see the Patriots win"],
            "attribution",
        ),
        (
            "t_448b3ca2",
            "What two car features did the second speaker say they like?",
            [9],
            ["open from inside the car. And heated seats"],
            "complementary",
        ),
        (
            "t_1d3cc539",
            "Which basketball team did the second speaker name as their favorite?",
            [3],
            ["My favorite team is the wizards"],
            "preference",
        ),
        (
            "t_3d4903e7",
            "Why did the second speaker follow the Wizards for a while?",
            [3],
            ["used to live in DC"],
            "reason",
        ),
        (
            "t_0261cbc2",
            "Why did the second speaker say they no longer have cable?",
            [7],
            ["too expensive and I can watch anything"],
            "reason",
        ),
        (
            "t_2ed7084c",
            "Which speaker identified as a skydiver and which had never tried it?",
            [8, 9],
            ["As a skydiver", "I never went skydiving"],
            "complementary",
        ),
        (
            "t_d03be1ec",
            "Which book did the first speaker find surprising on the military reading list?",
            [8],
            ["Starship Troopers"],
            "direct",
        ),
        (
            "t_7f77ed6e",
            "Which actor was the first speaker referring to when they said they "
            "loved him in Austin Powers 3?",
            [9, 10],
            ["Michael Caine", "Austin Powers 3"],
            "implicit",
        ),
    ]
    topics = defaultdict(list)
    for k, r in raw.items():
        topics[r["article_url"]].append(k)
    forbidden = article_exclusions()
    for prefix, question, positions, quotes, reason in fixtures:
        (cid,) = [k for k in raw if k.startswith(prefix)]
        article = raw[cid]["article_url"]
        if article in forbidden:
            continue
        forbidden.add(article)
        source = original(raw, cid)
        if not all(t in source[i]["text"] for i, t in zip(positions, quotes, strict=True)):
            raise ValueError(f"Source locator mismatch: {prefix}")
        donors = sorted(set(topics[article]) - {cid}, key=order)[:3]
        sessions = [*donors, cid]
        history = [m for s in sessions for m in original(raw, s)]
        yield row(
            cid,
            "test",
            article,
            "Topical-Chat-evidence-sets",
            question,
            history,
            [[source[i]["id"]] for i in positions],
            tags=[reason, "same_topic"],
            target_session=cid,
            source_sessions=sessions,
            reviewed_quotes=quotes,
        )


def structured_controls():
    topics = (
        ("bike fitting", "mechanic", "a new brake cable"),
        ("choral rehearsal", "sound director", "a broken piano"),
        ("library archive visit", "librarian", "a water leak"),
        ("dog training session", "trainer", "a heat warning"),
        ("museum pickup", "registrar", "a crate inspection"),
        ("contract review", "manager", "a missing appendix"),
        ("school recital", "teacher", "an earlier rehearsal"),
        ("photography workshop", "lab manager", "a booking conflict"),
        ("boat lesson", "harbor steward", "a tide restriction"),
        ("theater work call", "crew lead", "a failed lift"),
        ("garden class", "horticulturist", "a frost warning"),
        ("catering collection", "chef", "a delivery delay"),
    )
    colors = ("Alder", "Birch", "Cedar", "Elm", "Larch", "Maple", "Oak", "Pine")
    people = ("Mara", "Ellis", "Dana", "Casey", "Morgan", "Lou", "Avery", "Jules")
    for idx in range(60):
        label = f"direct-control-{idx:03}"
        topic, role, reason = topics[idx % len(topics)]
        site = colors[idx % len(colors)] + " Hall"
        other = colors[(idx + 3) % len(colors)] + " Hall"
        person = people[(idx * 3) % len(people)]
        hour = f"{7 + idx % 5} AM"
        replacement = f"{1 + idx % 5} PM"
        latest = f"{6 + idx % 3} PM"
        phase = "train" if idx < 38 else "validation" if idx < 48 else "structured"
        named = [
            ("old", "user", f"I booked the {topic} at {site} for {hour}.", None),
            ("old", "assistant", f"Was the {topic} at {site} moved because of {reason}?", None),
            ("old", "user", f"Yes. {person} in the {role} role confirmed that reason.", 1),
            ("old", "user", f"The {topic} at {site} was moved from {hour} to {replacement}.", 0),
            ("other", "user", f"The separate {topic} at {other} is now at {latest}.", None),
            (
                "old",
                "user",
                f"{person}, the {role}, confirmed that the {topic} at {site} moved to "
                f"{replacement} because of {reason}.",
                None,
            ),
            (
                "other",
                "assistant",
                f"I thought the {topic} at {other} was because of {reason}.",
                None,
            ),
            ("old", "assistant", f"I will keep {replacement} in my notes.", 3),
        ]
        history = [
            vars(
                Message(
                    f"{label}:{i}",
                    f"{label}:{episode}",
                    f"2026-02-{i + 1:02}",
                    speaker,
                    text,
                    "fixture" if speaker == "assistant" else None,
                    f"{label}:{link}" if isinstance(link, int) else None,
                )
            )
            for i, (episode, speaker, text, link) in enumerate(named)
        ]
        registered = [
            (
                "new",
                f"When is the {topic} at {site} now and why was it moved?",
                [[1, 2, 3], [5]],
                [
                    (2, 1, "support"),
                    (3, 5, "equivalent"),
                    (3, 4, "separate"),
                    (3, 0, "supersedes"),
                    (2, 3, "complement"),
                ],
                [4, 6],
                ["correction", "reason", "complementary", "alternatives", "support"],
            ),
            (
                "past",
                f"When was the {topic} at {site} originally booked?",
                [[0]],
                [(0, 4, "separate"), (3, 0, "supersedes")],
                [4, 6],
                ["historical", "wrong_conversation"],
            ),
            (
                "other",
                f"When is the {topic} at {other} now?",
                [[4]],
                [(4, 3, "separate"), (4, 5, "separate")],
                [3, 5],
                ["separate_experience", "wrong_conversation"],
            ),
            (
                "implicit",
                f"Who confirmed the reason for rescheduling the {topic} at {site}?",
                [[1, 2], [5]],
                [(2, 1, "support"), (2, 4, "separate")],
                [4, 6],
                ["support", "implicit", "speaker"],
            ),
            (
                "ambiguous",
                f"What time is the {topic} now?",
                [[3, 4], [5, 4]],
                [(3, 5, "equivalent"), (3, 4, "separate"), (3, 4, "complement")],
                [6],
                ["ambiguity", "complementary"],
            ),
        ]
        for k, q, groups, relations, bad, tags in registered:
            ids = [[history[j]["id"] for j in g] for g in groups]
            yield row(
                label + "-" + k,
                phase,
                label,
                "controlled-evidence-set",
                q,
                history,
                [[v] for v in ids[0]],
                alternatives=ids,
                distractors=[history[j]["id"] for j in bad],
                typed_edges=[[history[a]["id"], history[b]["id"], t] for a, b, t in relations],
                tags=tags,
            )


def previous_data():
    # Sampling is by family hash and source class, before this phase's outcomes.
    scope = read(Path("outputs/context-selection-phase2/full-regression.json"))["cases"]
    previous_evaluation_families = {r["family"] for r in scope if r["stock_complete"] is not None}
    for split in ("train", "validation"):
        limits = Counter()
        prior = read(REP / f"corpus-{split}.json") + read(PRIOR / f"corpus-{split}.json")
        for case in sorted(prior, key=lambda row: order(row["case_id"])):
            if case["family"] in previous_evaluation_families:
                continue
            cohort = case["cohort"]
            cap = {"train": 48, "validation": 12}[split]
            if cohort == "controlled-question-switch":
                cap = 100 if split == "train" else 30
            if limits[cohort] >= cap:
                continue
            limits[cohort] += 1
            yield case | {"split": split}


def main():
    source = read(REP / "data/topical-source.json")
    if digest(TOPICAL) != source["sha256"]:
        raise ValueError("Original public release changed")
    raw = read(TOPICAL)
    independent = list(natural_test(raw))
    banned = article_exclusions() | {r["family"] for r in independent}
    natural_training = list(preference_switches(raw, banned))
    rows = [*previous_data(), *independent, *natural_training, *structured_controls()]
    names = ("train", "validation", "test", "structured")
    groups = {s: [r for r in rows if r["split"] == s] for s in names}
    for a, s in enumerate(names):
        current = {m["conversation_id"] for r in groups[s] for m in r["history"]}
        for t in names[a + 1 :]:
            if current & {m["conversation_id"] for r in groups[t] for m in r["history"]}:
                raise ValueError(f"Source sessions overlap: {s}, {t}")
        for case in groups[s]:
            if not all(w <= {m["id"] for m in case["history"]} for w in witnesses(case)):
                raise ValueError("Missing witness")
        write(OUT / f"{s}.json", groups[s])
    write(
        OUT / "populations.json",
        {
            "hashes": {s: digest(OUT / f"{s}.json") for s in names},
            "source": source,
            "counts": {s: dict(Counter(r["cohort"] for r in g)) for s, g in groups.items()},
            "alternatives": {s: sum(len(witnesses(c)) > 1 for c in g) for s, g in groups.items()},
            "typed": {s: sum(len(c.get("typed_edges", [])) for c in g) for s, g in groups.items()},
        },
    )
    print({s: len(g) for s, g in groups.items()}, flush=True)


if __name__ == "__main__":
    main()
