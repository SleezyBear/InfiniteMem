"""Build a source-linked corpus of adjudicable context choices."""

import re
from collections import Counter
from hashlib import sha256
from itertools import product
from pathlib import Path

from llm_memory_lab.store import Message
from research.context_selection.data import archive, authored, digest, read, write
from research.context_selection.engine import exact_message_cost

from .audit import OUT, PHASE2, archive_cases

DATA = OUT / "data"
SPLITS = {"train": "train", "val": "validation", "test": "test"}
REASON = re.compile(r"\b(?:because|due to|so that|reason)\b", re.I)
UPDATE = re.compile(r"\b(?:instead|correction|initially|actually|no longer|changed)\b", re.I)
IMPLICIT = re.compile(r"^(?:well[, ]+)?(?:it|that|this|they|he|she|yes|no)\b", re.I)
GENERIC = {"yes", "no", "okay", "ok", "sure", "right", "yeah", "nope"}


def key(text):
    return sha256(text.encode()).hexdigest()


def normal(text):
    return " ".join(re.findall(r"\w+", text.casefold()))


def row(cid, split, family, cohort, question, history, groups, **evidence):
    return {
        "case_id": cid,
        "split": split,
        "family": family,
        "cohort": cohort,
        "history": history,
        "question": vars(Message(cid + "-q", family, "", "user", question)),
        "groups": groups,
        "distractors": [],
        "background": [],
        "tags": [],
    } | evidence


def meeting_cases(scope, audit):
    source_path = DATA / "meeting-sources.json"
    for pin in read(source_path):
        rel = Path(pin["file"])
        file = DATA / rel
        split = SPLITS[rel.parent.name]
        if split not in scope:
            continue
        if digest(file) != pin["sha256"]:
            raise ValueError("Published meeting file changed")
        meeting = read(file)
        name = file.stem
        family = "explainmeet:" + name
        # AMI designs and ICSI work recur across meetings with the same stem.
        # The cross-split audit below also checks those prefixes.
        series = re.sub(r"[a-d]$", "", name) if re.match(r"^[A-Z]{2}\d+", name) else name
        history = []
        transcript = meeting["meeting_transcripts"]
        for i, turn in enumerate(transcript):
            history.append(
                vars(
                    Message(
                        f"{family}:{i}",
                        family,
                        "",
                        "assistant",
                        turn["content"],
                        "speaker:" + turn["speaker"],
                    )
                )
            )
        entry = meeting["explainable_qmsum"]
        admitted = 0
        for q in sorted(entry["specific_query_list"], key=lambda r: key(r["query"])):
            witnesses = set()
            partial = set()
            locators = []
            for answer in q["explainable_answer"]:
                for e in answer["evidence"]:
                    j = e["turn_index"]
                    if not isinstance(j, int) or not 0 <= j < len(history):
                        audit["invalid_turn"] += 1
                        continue
                    if normal(e["content"]) not in normal(transcript[j]["content"]):
                        audit["unmatched_source_content"] += 1
                        continue
                    if e["speaker"] != transcript[j]["speaker"]:
                        audit["unmatched_speaker"] += 1
                        continue
                    if not normal(e["content"]):
                        continue
                    (witnesses if e["type"] == "CES" else partial).add(j)
                    locators.append([j, e["type"], e["content"]])
            if not 1 <= len(witnesses) <= 6:
                audit["unbounded_evidence_set"] += 1
                continue
            # A failed locator in CES would silently weaken the definition of completion.
            if any(
                e["type"] == "CES" and [e["turn_index"], e["type"], e["content"]] not in locators
                for a in q["explainable_answer"]
                for e in a["evidence"]
            ):
                audit["unverified_evidence_set"] += 1
                continue
            if sum(exact_message_cost(Message(**history[i])) + 1 for i in witnesses) > 5450:
                audit["full_originals_too_large"] += 1
                continue
            flags = (
                ["source_attribution"]
                if re.search(r"\b(?:who|whose|did [A-Z][a-z]+)\b", q["query"])
                else []
            )
            if len(witnesses) > 1:
                flags += ["complementary"]
            elif not flags:
                flags += ["direct"]
            if "why" in q["query"].casefold():
                flags += ["reason"]
            texts = " ".join(history[j]["text"] for j in witnesses)
            if UPDATE.search(texts):
                flags += ["update_language"]
            if any(IMPLICIT.search(history[j]["text"]) for j in witnesses):
                flags += ["implicit"]
            cid = family + "-" + key(q["query"])[:10]
            yield row(
                cid,
                split,
                family,
                "ExplainMeetSum-" + meeting["domain"],
                q["query"],
                history,
                [[history[j]["id"]] for j in sorted(witnesses)],
                background=[history[j]["id"] for j in sorted(partial - witnesses)],
                tags=flags,
                series=series,
                scope_ids=[family],
                evidence_locators=locators,
                verification="author CES span and same speaker verified inside intact turn",
            )
            admitted += 1
            if admitted == 3:
                break


def controls():
    # Crossed roles and state variants. Each family has source-defined distinctions
    # and alternative sufficient sets rather than messages treated as globally bad.
    for i, (name, activity, place, alternate, reason, original, updated) in enumerate(
        [
            (
                "Mara",
                "kiln safety tour",
                "North Annex",
                "River Annex",
                "the stair rail was loose",
                "8 AM",
                "3 PM",
            ),
            (
                "Owen",
                "bike fitting",
                "Chestnut Workshop",
                "Larch Workshop",
                "the elevator was out",
                "10 AM",
                "4 PM",
            ),
            (
                "Jules",
                "art pickup",
                "Glass Studio",
                "Print Studio",
                "the loading gate was locked",
                "7 AM",
                "5 PM",
            ),
            (
                "Noor",
                "sound check",
                "West Hall",
                "East Hall",
                "a cable had failed",
                "11 AM",
                "6 PM",
            ),
            (
                "Imani",
                "garden briefing",
                "Cedar Shed",
                "Elm Shed",
                "the benches were wet",
                "6 AM",
                "2 PM",
            ),
            (
                "Lin",
                "camera test",
                "Blue Room",
                "Green Room",
                "the outlet was faulty",
                "9 AM",
                "1 PM",
            ),
            (
                "Dia",
                "gallery rehearsal",
                "Harbor Stage",
                "Inland Stage",
                "the ceiling needed repair",
                "8 AM",
                "7 PM",
            ),
            (
                "Ren",
                "fabric class",
                "Felt Studio",
                "Yarn Studio",
                "the dye had not arrived",
                "10 AM",
                "5 PM",
            ),
        ]
    ):
        family = "new-authored-" + str(i)
        split = "train" if i < 5 else "validation" if i == 5 else "test"
        examples = [
            ("user", 0, f"{name} booked the {activity} at {place} for {original}.", None),
            ("assistant", 0, f"Did {name} move the {activity} because {reason}?", None),
            ("user", 0, "Yes, that is exactly why we changed the time.", 1),
            ("user", 0, f"The {activity} at {place} is now at {updated} instead of {original}.", 0),
            ("assistant", 1, f"I would keep the {activity} at {original} at {alternate}.", None),
            (
                "user",
                1,
                f"The separate {activity} at {alternate} still starts at {original}.",
                None,
            ),
            ("user", 0, f"{name} confirmed {updated} at {place} because {reason}.", None),
            ("assistant", 0, "All right, thank you for letting me know.", None),
        ]
        history = [
            vars(
                Message(
                    f"{family}:{j}",
                    f"{family}:{episode}",
                    f"2026-01-{j + 1:02d}",
                    speaker,
                    text,
                    "fixture" if speaker == "assistant" else None,
                    f"{family}:{reply}" if reply is not None else None,
                )
            )
            for j, (speaker, episode, text, reply) in enumerate(examples)
        ]
        ids = [m["id"] for m in history]
        for label, ask, alternatives, bad, tags in [
            (
                "state",
                f"When is the {activity} at {place} now, and why was it rescheduled?",
                [[3, 2, 1, 0], [6]],
                [4, 5],
                ["correction", "reason", "cross_experience", "implicit"],
            ),
            (
                "past",
                f"When had {name} initially booked the {activity} at {place}?",
                [[0]],
                [4, 5],
                ["historical", "attribution", "separate_experience"],
            ),
            (
                "support",
                f"Did we confirm the reason for moving the {activity} at {place}, and what was it?",
                [[1, 2], [6]],
                [4, 5],
                ["support", "endorsement", "interchangeable"],
            ),
        ]:
            choices = [[ids[j] for j in group] for group in alternatives]
            yield row(
                family + "-" + label,
                split,
                family,
                "authored",
                ask,
                history,
                [[k] for k in choices[0]],
                alternatives=choices,
                distractors=[ids[j] for j in bad],
                known_support=[ids[1], ids[2]],
                tags=tags,
                scope_ids=[family],
                verification="controlled source requirement and distinct same-topic episode",
            )


def train_sources():
    archive_panel = list(archive_cases())
    excluded_families = {r["family"] for r in archive_panel}
    excluded_cases = {r["case_id"] for r in archive_panel}
    excluded_turns = {m["id"] for r in archive_panel for m in r["history"]}
    released, _ = archive()
    for x in released + authored():
        if x["partition"] not in {"training", "calibration"} or not x["sets"]:
            continue
        if (
            x["case_id"] in excluded_cases
            or x.get("family") in excluded_families
            or any(m["id"] in excluded_turns for m in x["history"])
        ):
            continue
        options = [sorted(g) for g in x["sets"] if g]
        if not options or x["corpus"] in ("locomo", "longmemeval"):
            continue
        labels = x.get("source_labels", {})
        yield row(
            x["case_id"],
            "train" if x["partition"] == "training" else "validation",
            x["component"],
            x["corpus"],
            x["question"]["text"],
            x["history"],
            [[k] for k in options[0]],
            alternatives=options,
            distractors=[
                k for k, v in labels.items() if v["label"] in {"misleading", "irrelevant"}
            ],
            background=[k for k, v in labels.items() if v["label"] == "useful_background"],
            known_support=[k for k, v in labels.items() if v["label"] == "essential_support"],
            tags=x.get("tags", ["released_review"]),
            incumbent=x.get("archived_compression"),
            verification="released, reviewed sufficient alternatives or authored exact controls",
        )
    for x in read(PHASE2 / "supervision.json"):
        if x["split"] not in {"train", "validation"}:
            continue
        # Do not use controls or the previously reported test as independent data.
        yield x | {"verification": "author slot spans with source corroboration"}


def _thread_groups(case):
    # Evidence groups are exactly the annotated groups.  Adjacency alone does
    # not establish informational equivalence, so no automatic Q/A merge is done.
    return [set(g) for g in case.get("groups", ())]


def witnesses(case):
    if "alternatives" in case:
        return [frozenset(g) for g in case["alternatives"]]
    deps = case.get("dependencies", {})
    groups = _thread_groups(case)
    return [
        frozenset(k for i in g for k in (i, *deps.get(i, ()))) for g in product(*groups)
    ][:64]


def open_topic_test():
    # Questions and witness locators reviewed directly in previously unused
    # human-human conversations. Keep public fact claims scoped to the speaker.
    cases = (
        (
            "t_a16bcd40",
            "What book did the first speaker especially like in junior high?",
            (16,),
            ("Go Ask Alice",),
            ("preference", "attribution"),
        ),
        (
            "t_64a32d26",
            "Which superhero is the first speaker's favorite, and why are they "
            "unenthusiastic about most other DC heroes?",
            (2,),
            ("too unbelievable",),
            ("preference", "reason", "attribution"),
        ),
        (
            "t_64659bdf",
            "What group does the first speaker admire, and what reason do they give?",
            (4,),
            ("influence from them",),
            ("reason", "complementary"),
        ),
        (
            "t_763578c0",
            "What did the second speaker say Justin Timberlake wore, and what "
            "did the disguise let him do?",
            (7,),
            ("walk around with his kids unnoticed",),
            ("attribution", "complementary"),
        ),
        (
            "t_e98dc317",
            "What experience did each participant have with soccer when they or "
            "a family member were young?",
            (3, 4, 5),
            ("soccer", "coached it", "used to play"),
            ("implicit", "support", "attribution"),
        ),
        (
            "t_67791f66",
            "How did the first speaker say George Lucas retained the revenue rights?",
            (6,),
            ("licensing and merchandising",),
            ("reason", "direct"),
        ),
        (
            "t_5b283ae2",
            "Which national football team was the second speaker's favorite?",
            (9,),
            ("My favorite team is the US",),
            ("preference", "separate_experience"),
        ),
        (
            "t_7f628703",
            "Which two Playstation games did the first speaker particularly like?",
            (4, 6),
            ("I love Metal Gear Solid", "also Final Fantasy 7"),
            ("implicit", "complementary"),
        ),
        (
            "t_8519b0bf",
            "How did the first speaker's concert attendance change, and why?",
            (1, 2),
            ("Do you ever go to concerts", "No time, little money"),
            ("historical", "reason", "support"),
        ),
        (
            "t_19b99ffe",
            "Why did the first speaker say Reel Big Fish rerecorded their albums?",
            (10,),
            ("lost the rights",),
            ("reason", "direct"),
        ),
        (
            "t_0028f7db",
            "Which instrument did the second speaker play, and what other instrument "
            "did they want to play but never did?",
            (15,),
            ("I also wanted to play the Violin but never did",),
            ("attribution", "historical"),
        ),
        (
            "t_6e37ba37",
            "What happened to the second speaker's corn snake, and why?",
            (3,),
            ("my house was too cold",),
            ("reason", "direct"),
        ),
        (
            "t_265e700d",
            "Which television show does the first speaker like, and why?",
            (16,),
            ("reminds me of my childhood",),
            ("preference", "reason"),
        ),
        (
            "t_49c54f71",
            "Which football team did the first speaker previously follow, and which do they "
            "favor now?",
            (2,),
            ("a Rams fan until they moved",),
            ("historical", "correction", "preference"),
        ),
        (
            "t_b4898205",
            "Which quarterback did the first speaker list as a favorite, and what did they "
            "say about his degrees?",
            (10,),
            ("Alex Smith",),
            ("preference", "attribution", "complementary"),
        ),
        (
            "t_4ea127ff",
            "What physical play does the second speaker especially enjoy watching in football?",
            (7,),
            ("soul jarring, hit",),
            ("preference", "direct"),
        ),
        (
            "t_e7c4e3d6",
            "Who is the second speaker's all-time favorite left-handed quarterback?",
            (13,),
            ("Vick is my favorite",),
            ("preference", "attribution"),
        ),
        (
            "t_022a9e43",
            "Did both speakers name the same favorite football team, and which one?",
            (8, 9),
            ("Patriots are mine", "are my favorite team, also"),
            ("attribution", "complementary", "support"),
        ),
        (
            "t_08cdc9e9",
            "What lesson did the first speaker draw from the lopsided defeat?",
            (13, 14),
            ("222 point defeat", "game plan the coaches came up with clearly did not work"),
            ("reason", "attribution", "implicit"),
        ),
    )
    data = read(DATA / "topical-valid_rare.json") | read(DATA / "topical-valid_freq.json")
    prior_ids = {c["case"] for c in read(Path("outputs/context-selection/frozen-test-panel.json"))}
    prior_articles = {
        c["family"] for c in read(PHASE2 / "supervision.json") if c["cohort"] == "topical-rare"
    }
    previous_freq = read(Path("outputs/context-selection/data/topical-test-freq.json"))
    previous_articles = {previous_freq[i]["article_url"] for i in prior_ids if i in previous_freq}
    for prefix, question, indices, quotes, tags in cases:
        ids = [i for i in data if i.startswith(prefix)]
        if len(ids) != 1:
            raise ValueError("Ambiguous source locator")
        cid = ids[0]
        source = data[cid]
        if cid in prior_ids or source["article_url"] in (prior_articles | previous_articles):
            continue
        original = source["content"]
        if not all(q in original[j]["message"] for j, q in zip(indices, quotes, strict=True)):
            raise ValueError("Edited or invalid conversation locator")
        history = [
            vars(
                Message(
                    f"{cid}:{j}",
                    cid,
                    "",
                    "user" if m["agent"] == "agent_1" else "assistant",
                    m["message"],
                    None if m["agent"] == "agent_1" else "speaker:second",
                )
            )
            for j, m in enumerate(original)
        ]
        yield row(
            cid,
            "test",
            source["article_url"],
            "Topical-Chat-human",
            question,
            history,
            [[history[j]["id"]] for j in indices],
            tags=list(tags),
            evidence_locators=list(zip(indices, quotes, strict=True)),
            verification="independently source-reviewed message locators and speaker",
        )


def boundary_controls():
    filler = (
        "The old humidity sheets and freight tallies remain in the archive. "
        "Staff can use the binders for routine inventory and for their previous reports. "
    ) * 11
    scenarios = [
        (
            "self-contained",
            "I packed three pens and bought two more today. How many pens do I have?",
            [("user", "old", "I lent my brother my bag of seven markers last year.")],
            [[]],
            [],
            ["self_contained"],
        ),
        (
            "unavailable",
            "Has the depot confirmed the spare battery delivery for my boat?",
            [
                (
                    "user",
                    "distinct",
                    "The depot confirmed a spare battery for the maintenance truck.",
                ),
                (
                    "user",
                    "boat",
                    "The marina still has no confirmation for the boat battery shipment.",
                ),
            ],
            [[1]],
            [0],
            ["insufficient", "separate_experience"],
        ),
        (
            "late-original",
            "What is the corrected locker number on the signed card for the west archive?",
            [
                ("user", "archive", "The old west archive locker number was 31."),
                (
                    "user",
                    "archive",
                    filler + "On the signed card, the west locker is corrected to 17.",
                ),
                (
                    "user",
                    "east",
                    "The signed card for the east archive kept the locker number at 31.",
                ),
            ],
            [[1]],
            [0, 2],
            ["late_span", "correction", "separate_experience"],
        ),
        (
            "cross-episode",
            "Why did Jo say the booking after the final rehearsal needed to move?",
            [
                ("user", "rehearsal", "Jo called the booking after the final rehearsal 'Copper'."),
                (
                    "user",
                    "booking",
                    "Jo said Copper needed to move because the sound booth flooded.",
                ),
                ("assistant", "earlier", "Could the booking before the dress rehearsal move?"),
            ],
            [[0, 1]],
            [2],
            ["indirect", "cross_conversation", "reason", "support"],
        ),
    ]
    for key_name, question, turns, good, bad, tags in scenarios:
        family = f"boundary-{key_name}"
        history = [
            vars(
                Message(
                    f"{family}:{i}",
                    f"{family}:{session}",
                    "",
                    role,
                    text,
                    "fixture" if role == "assistant" else None,
                )
            )
            for i, (role, session, text) in enumerate(turns)
        ]
        alternatives = [[history[j]["id"] for j in group] for group in good]
        yield row(
            family,
            "test",
            family,
            "authored",
            question,
            history,
            [[j] for j in alternatives[0]],
            alternatives=alternatives,
            distractors=[history[j]["id"] for j in bad],
            tags=tags,
            verification="controlled boundary condition",
        )


def main():
    seen = {}
    audit = Counter()
    cases = [
        *train_sources(),
        *controls(),
        *meeting_cases(set(SPLITS.values()), audit),
        *open_topic_test(),
        *boundary_controls(),
    ]
    partitions = {
        split: {c["series"] for c in cases if c["split"] == split and "series" in c}
        for split in ("train", "validation", "test")
    }
    # Keep the published test untouched. Drop earlier sets from overlapping AMI
    # meeting series so project participants and scenario continuations stay apart.
    cases = [
        c
        for c in cases
        if c.get("series")
        not in (
            partitions["test"]
            if c["split"] == "validation"
            else partitions["test"] | partitions["validation"]
            if c["split"] == "train"
            else set()
        )
    ]
    for c in cases:
        ids = {x["id"] for x in c["history"]}
        verified = witnesses(c)
        if not verified or not all(g <= ids for g in verified):
            raise ValueError(f"Invalid witness in {c['case_id']}")
        if seen.setdefault(c["family"], c["split"]) != c["split"]:
            raise ValueError("Conversation-level split overlap")
    for split in ("train", "validation", "test"):
        write(OUT / f"corpus-{split}.json", [c for c in cases if c["split"] == split])
    write(
        OUT / "corpus-inventory.json",
        {
            "case_counts": dict(Counter(f"{c['split']}/{c['cohort']}" for c in cases)),
            "family_counts": dict(Counter(split for split in seen.values())),
            "category_counts": dict(
                Counter(f"{c['split']}/{tag}" for c in cases for tag in c["tags"])
            ),
            "meeting_source_checks": dict(audit),
            "corpus_hashes": {
                s: digest(OUT / f"corpus-{s}.json") for s in ("train", "validation", "test")
            },
        },
    )


if __name__ == "__main__":
    main()
