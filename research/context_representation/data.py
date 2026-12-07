"""New published supervision and separate source-reviewed crowded conversations."""

import re
from collections import Counter, defaultdict
from hashlib import sha256
from pathlib import Path

from llm_memory_lab.store import Message
from research.context_selection.data import digest, read, write
from research.context_selection.engine import exact_message_cost
from research.context_selector.data import normal, row, witnesses

from .encoder import OUT

OLD = Path("outputs/context-selection-selector")
DATA = OUT / "data"


def key(text):
    return sha256(text.encode()).digest()


def series(name):
    if re.match(r"^[A-Z]{2}\d+", name):
        return re.sub(r"[a-d]$", "", name)
    return re.split(r"[_\d]", name, maxsplit=1)[0]


def meetings(audit):
    old_names = set()
    for split in ("validation", "test"):
        old = read(OLD / f"corpus-{split}.json")
        old_names.update(
            series(c["family"].split(":")[-1])
            for c in old
            if c["cohort"].startswith("ExplainMeetSum")
        )
    for pin in read(DATA / "meeting-sources.json"):
        path = DATA / pin["file"]
        if digest(path) != pin["sha256"]:
            raise ValueError("Meeting source differs")
        role = {"train": "train", "val": "validation", "test": "transfer"}[path.parent.name]
        family = "explainmeet:" + path.stem
        # The release already separates exact meeting IDs. The known AMI
        # project series are excluded from new training if used in an old
        # validation or test; other shared domains remain session transfer.
        if (
            role == "train"
            and re.match(r"^[A-Z]{2}\d+", path.stem)
            and series(path.stem) in old_names
        ):
            audit["prior_held_out_project_series_excluded"] += 1
            continue
        meeting = read(path)
        turns = meeting["meeting_transcripts"]
        history = [
            vars(
                Message(
                    f"{family}:{i}",
                    family,
                    "",
                    "assistant",
                    t["content"],
                    "speaker:" + t["speaker"],
                )
            )
            for i, t in enumerate(turns)
        ]
        valid = []
        for q in meeting["explainable_qmsum"]["specific_query_list"]:
            targets = set()
            partial = set()
            invalid = False
            for a in q["explainable_answer"]:
                for e in a["evidence"]:
                    j = e["turn_index"]
                    matching = (
                        isinstance(j, int)
                        and 0 <= j < len(turns)
                        and bool(normal(e["content"]))
                        and normal(e["content"]) in normal(turns[j]["content"])
                        and e["speaker"] == turns[j]["speaker"]
                    )
                    if not matching:
                        invalid |= e["type"] == "CES"
                        continue
                    (targets if e["type"] == "CES" else partial).add(j)
            if invalid or not 1 <= len(targets) <= 6:
                audit["annotation_or_size_excluded"] += 1
                continue
            if sum(exact_message_cost(Message(**history[j])) + 1 for j in targets) > 5520:
                audit["originals_exceed_allowance"] += 1
                continue
            flags = ["complementary" if len(targets) > 1 else "direct"]
            if re.search(r"\b(?:who|whose|did [A-Z][a-z]+)\b", q["query"]):
                flags.append("attribution")
            if re.search(r"\b(?:why|reason)\b", q["query"], re.I):
                flags.append("reason")
            if any(
                re.search(
                    r"\b(?:initially|instead|moved|changed|actually)\b", history[j]["text"], re.I
                )
                for j in targets
            ):
                flags.append("update_language")
            valid.append(
                row(
                    family + ":" + key(q["query"]).hex()[:12],
                    role,
                    family,
                    "ExplainMeetSum-" + meeting["domain"],
                    q["query"],
                    history,
                    [[history[j]["id"]] for j in sorted(targets)],
                    background=[history[j]["id"] for j in sorted(partial - targets)],
                    tags=flags,
                    source_path=pin["file"],
                    source_sha256=pin["sha256"],
                    verification="author CES text and speaker verified inside original turn",
                )
            )
        yield from sorted(valid, key=lambda item: key(item["case_id"]))[:3]


def crowded_test():
    # Manually adjudicated locators in the author's original human dialogues.
    cases = [
        (
            "t_f80e5a79",
            "In the John Lithgow chat, what movie did the first speaker's children keep watching?",
            (9, 10),
            ("John Lithgow", "Harry and the Hendersons"),
            "support",
        ),
        (
            "t_46fba21f",
            "Which musician did the first speaker recall their parents discussing?",
            (10,),
            ("Marilyn Manson in particular",),
            "attribution",
        ),
        (
            "t_11787321",
            "Which band did the second speaker call their favorite, and what did "
            "they say its guitarist used to make his guitar?",
            (9,),
            ("My favorite band is queen",),
            "complementary",
        ),
        (
            "t_0fa18584",
            "What two memories of watching television did the first speaker recall?",
            (6,),
            ("the first color tv at my folks house",),
            "historical",
        ),
        (
            "t_4c15be3b",
            "In the satellite radio discussion, why did the first speaker value "
            "the choice of stations?",
            (3, 4),
            ("satellite radio", "hearing the same songs"),
            "reason",
        ),
        (
            "t_cb4abc4e",
            "Where does the second speaker prefer to drive, and why?",
            (7,),
            ("prefer to drive in rural areas",),
            "reason",
        ),
        (
            "t_dfbe14a2",
            "In the discussion about a comedy version of Green Lantern, who "
            "was the first speaker's favorite comedic actor?",
            (7, 8),
            ("Green Lantern film", "Bill Murray"),
            "attribution",
        ),
        (
            "t_feb18915",
            "What band did the second speaker say they love when discussing "
            "the Ramones' tour schedule?",
            (2, 3),
            ("the ramones", "I love Linkin Park"),
            "support",
        ),
        (
            "t_439c8f58",
            "What did the first speaker like about jazz as it spread?",
            (3, 4),
            ("New Orleans", "incorporated the local music cultures"),
            "implicit",
        ),
        (
            "t_462336e0",
            "What difficulty does the second speaker report despite liking to read?",
            (7,),
            ("forget things after ive read",),
            "direct",
        ),
        (
            "t_5634c373",
            "Has the second speaker played fantasy sports, and what do they "
            "think might appeal to others?",
            (13,),
            ("I have never down fantasy sports",),
            "experience",
        ),
        (
            "t_7c8d6b5c",
            "What kind of phone did the second speaker say they used to have?",
            (11,),
            ("a rotary phone",),
            "historical",
        ),
        (
            "t_769628b6",
            "Which football teams did each speaker say they supported or liked?",
            (7, 8),
            ("I'm a Steelers fan", "I like the patriots"),
            "complementary",
        ),
        (
            "t_61dfce6a",
            "What does the second speaker collect?",
            (13,),
            ("I like to collect hats",),
            "preference",
        ),
        (
            "t_86c54864",
            "What is the first speaker's preferred way to do large assembly "
            "projects, and which family member joins them?",
            (4,),
            ("follow the directions of large assemblies",),
            "support",
        ),
        (
            "t_05fb6957",
            "Which actor did the second speaker name when they agreed comedy was a good genre?",
            (3,),
            ("my favorite actors is Bill Murray",),
            "attribution",
        ),
    ]
    pin = read(DATA / "topical-source.json")
    path = DATA / pin["file"]
    if digest(path) != pin["sha256"]:
        raise ValueError("Topical-Chat source differs")
    raw = read(path)
    articles = defaultdict(list)
    for cid, turnset in raw.items():
        articles[turnset["article_url"]].append(cid)
    prior_p2 = read(Path("outputs/context-selection-phase2/supervision.json"))
    old_articles = {
        c["family"] for c in read(OLD / "corpus-test.json") if c["cohort"] == "Topical-Chat-human"
    }
    old_articles.update(r["family"] for r in prior_p2 if r["cohort"] == "topical-rare")
    previous = read(Path("outputs/context-selection/data/topical-test-freq.json"))
    old_articles.update(
        previous[r["case"]]["article_url"]
        for r in read(Path("outputs/context-selection/frozen-test-panel.json"))
        if r["case"] in previous
    )
    seen = set(old_articles)
    for prefix, question, indices, quotes, tag in cases:
        matches = [c for c in raw if c.startswith(prefix)]
        if len(matches) != 1:
            raise ValueError("Ambiguous Topical-Chat locator")
        cid = matches[0]
        article = raw[cid]["article_url"]
        if article in seen:
            continue
        seen.add(article)
        original = raw[cid]["content"]
        if not all(s in original[i]["message"] for i, s in zip(indices, quotes, strict=True)):
            raise ValueError(f"Source locator changed for {prefix}")
        donors = sorted([d for d in articles[article] if d != cid], key=key)[:3]
        history = []
        for session in (*donors, cid):
            history.extend(
                vars(
                    Message(
                        f"{session}:{i}",
                        session,
                        "",
                        "user" if t["agent"] == "agent_1" else "assistant",
                        t["message"],
                        None if t["agent"] == "agent_1" else "speaker:second",
                    )
                )
                for i, t in enumerate(raw[session]["content"])
            )
        yield row(
            cid,
            "test",
            article,
            "Topical-Chat-crowded",
            question,
            history,
            [[f"{cid}:{i}"] for i in indices],
            tags=[tag, "crowded"],
            source_sessions=[*donors, cid],
            evidence_locators=list(zip(indices, quotes, strict=True)),
            verification="source-reviewed originals with unjudged dialogues from the same article",
        )


def main():
    audit = Counter()
    new = list(meetings(audit))
    previous = {split: read(OLD / f"corpus-{split}.json") for split in ("train", "validation")}
    seen = {c["case_id"] for arm in previous.values() for c in arm}
    if any(c["case_id"] in seen for c in new):
        raise ValueError("Unseen training corpus overlaps development cases")
    groups = previous | {"transfer": [], "test": list(crowded_test())}
    for c in new:
        groups[c["split"]].append(c)
    for split, cases in groups.items():
        for c in cases:
            ids = {m["id"] for m in c["history"]}
            if len(ids) != len(c["history"]) or not all(w <= ids for w in witnesses(c)):
                raise ValueError("Resulting case has an ambiguous source")
        write(OUT / f"corpus-{split}.json", cases)
    write(
        OUT / "data-inventory.json",
        {
            "counts": {s: dict(Counter(c["cohort"] for c in a)) for s, a in groups.items()},
            "new_meeting_cases": dict(Counter(c["split"] for c in new)),
            "audit": dict(audit),
            "hashes": {s: digest(OUT / f"corpus-{s}.json") for s in groups},
        },
    )


if __name__ == "__main__":
    main()
