"""Prepare disjoint source-verified data, with attributed natural hard negatives."""

import re
from collections import Counter, defaultdict
from hashlib import sha256
from pathlib import Path

from research.context_evidence_set.data import OUT as DIRECT
from research.context_evidence_set.data import TOPICAL, article_exclusions
from research.context_interaction.data import original
from research.context_repair.data import OUT as REPAIR
from research.context_selection.data import digest, read, write
from research.context_selector.data import row, witnesses

OUT = Path("outputs/context-selection-development")
SIGNAL = re.compile(
    r"\b(?:my (?:all[- ]time )?favou?rite (?P<topic>[a-z][\w -]{1,24}) (?:is|was)|"
    r"i (?:really |also )?(?P<preference>prefer|enjoy|love|like)) (?P<value>[^!?.;\n]{4,90})",
    re.IGNORECASE,
)


def key(value):
    return sha256(("context-development-first:" + value).encode()).digest()


def split_family(family):
    group = key(family)[0]
    return "fit" if group < 184 else "development" if group < 217 else "held-out"


def source_matches(history):
    voices = defaultdict(list)
    for i, message in enumerate(history):
        match = SIGNAL.search(message["text"])
        if not match:
            continue
        value = match["value"].strip()
        # Require a stand-alone stated object or activity. Pronouns and
        # conditionals require separate supervision rather than assumed labels.
        if re.match(
            r"(it|that|them|him|her|these|those|this|if|how|when|you)\b", value, re.IGNORECASE
        ):
            continue
        voices[message["role"]].append((i, value, match["topic"]))
    return voices


def new_natural(raw, excluded):
    groups = defaultdict(list)
    for k, c in raw.items():
        if c["article_url"] not in excluded:
            groups[c["article_url"]].append(k)
    quota = {"fit": 105, "development": 32, "held-out": 38}
    found = Counter()
    for family in sorted(groups, key=key):
        split = split_family(family)
        if found[split] >= quota[split] or len(groups[family]) < 4:
            continue
        speakers = sorted(groups[family], key=key)
        for session in speakers:
            source = original(raw, session)
            both = source_matches(source)
            if len(both["user"]) != 1 or len(both["assistant"]) != 1:
                continue
            roles = [both["user"][0], both["assistant"][0]]
            if roles[0][1].casefold() == roles[1][1].casefold():
                continue
            donor = [k for k in speakers if k != session][:3]
            history = [m for k in [*donor, session] for m in original(raw, k)]
            for j, (i, value, topic) in enumerate(roles):
                label = "first" if j == 0 else "second"
                ask = (
                    f"What did the {label} speaker say was their favorite {topic}?"
                    if topic
                    else f"What did the {label} speaker explicitly say they liked?"
                )
                yield row(
                    f"attributed:{session}:{j}",
                    split,
                    family,
                    "topical-source-contrast",
                    ask,
                    history,
                    [[source[i]["id"]]],
                    tags=["attribution", "near_topic"],
                    distractors=[source[roles[1 - j][0]]["id"]],
                    original_quote=value,
                    target_session=session,
                    source_sessions=[*donor, session],
                )
            found[split] += 1
            break
        if all(found[s] >= n for s, n in quota.items()):
            break


def main():
    prior = {s: read(DIRECT / f"{s}.json") for s in ("train", "validation", "test", "structured")}
    public = read(TOPICAL.parent / "topical-source.json")
    if digest(TOPICAL) != public["sha256"]:
        raise ValueError("Source release changed")
    excluded = article_exclusions()
    for a in (*prior.values(), read(REPAIR / "fresh.json")):
        excluded.update(r["family"] for r in a)
    new = list(new_natural(read(TOPICAL), excluded))
    groups = {
        "fit": [*prior["train"], *(r for r in new if r["split"] == "fit")],
        "development": [*prior["validation"], *(r for r in new if r["split"] == "development")],
        "held-out": [r for r in new if r["split"] == "held-out"],
    }
    roster = {}
    for name, cases in groups.items():
        if len({r["case_id"] for r in cases}) != len(cases) or not cases:
            raise ValueError(f"Invalid {name} roster")
        for case in cases:
            originals = {m["id"]: m for m in case["history"]}
            if not all(w <= originals.keys() for w in witnesses(case)):
                raise ValueError("Missing checked witness")
            if "original_quote" in case:
                identity = case["groups"][0][0]
                if case["original_quote"] not in originals[identity]["text"]:
                    raise ValueError("Natural teacher lost evidence locator")
        roster[name] = {
            "families": {r["family"] for r in cases},
            "sessions": {m["conversation_id"] for r in cases for m in r["history"]},
        }
    for i, (name, scope) in enumerate(roster.items()):
        for other in list(roster)[i + 1 :]:
            if any(scope[k] & roster[other][k] for k in scope):
                raise ValueError(f"Independent split differs for {name}/{other}")
    for name, cases in groups.items():
        path = OUT / f"{name}.json"
        if path.exists():
            if read(path) != cases:
                raise ValueError(f"Registered {name} changed")
        else:
            write(path, cases)
    write(
        OUT / "training-inventory.json",
        {
            s: {
                "cases": len(cases),
                "sources": dict(Counter(r["cohort"] for r in cases)),
                "families": len(roster[s]["families"]),
                "sessions": len(roster[s]["sessions"]),
                "sha256": digest(OUT / f"{s}.json"),
            }
            for s, cases in groups.items()
        },
    )
    print({s: len(c) for s, c in groups.items()}, flush=True)


if __name__ == "__main__":
    main()
