"""Register untouched natural evidence beyond explicit preference pairs."""

from collections import defaultdict

from research.context_evidence_set.data import OUT as DIRECT
from research.context_evidence_set.data import TOPICAL, article_exclusions
from research.context_interaction.data import original
from research.context_repair.data import OUT as REPAIR
from research.context_selection.data import digest, read, write
from research.context_selector.data import row

from .data import OUT, key

REVIEWED = (
    (
        "ec22786d",
        "What did the second speaker previously use to get rid of gym-bag smells?",
        [9],
        ["wipe mine out with a Lysol wipe"],
        "historical",
    ),
    (
        "6dbccd5a",
        "What first brought the first speaker to Reddit?",
        [10],
        ["because of a video game subreddit"],
        "reason",
    ),
    (
        "d3ca0425",
        "Why did the first speaker say they stopped being a Taylor Swift fan?",
        [11, 12],
        ["are you a fan of Taylor Swift", "she removed her music from spotify"],
        "support",
    ),
    (
        "468e130a",
        "Which band did the second speaker remember listening to a lot?",
        [13],
        ["relient k. I used to listen to them a lot"],
        "historical",
    ),
    (
        "cf959d93",
        "How did the first speaker's Facebook use change?",
        [14],
        ["i used to use facebook all the time"],
        "correction",
    ),
    (
        "68f24dc9",
        "What subject did both speakers say they like learning about online?",
        [14, 15],
        ["I like to learn about the universe", "I do too."],
        "support",
    ),
    (
        "4d1fcf4a",
        "Why did the first speaker say Ronald Reagan was rejected for a film role?",
        [8],
        ["that presidential look"],
        "reason",
    ),
    (
        "6b320ab7",
        "What did the first speaker's family do to prevent winter coats on their horses?",
        [4],
        ["put them in the barn before dark"],
        "complementary",
    ),
    (
        "ad45ad4a",
        "Who was the second speaker's favorite superhero, and why?",
        [9],
        ["deadpool because of the comedy"],
        "reason",
    ),
    (
        "1f251927",
        "Which record did the second speaker still have, and what were they missing?",
        [13],
        ["Dark Side of the Moon", "don't have a record player anymore"],
        "update",
    ),
    (
        "6ea9f4db",
        "What live activity did the first speaker say they used to do more often?",
        [7, 8],
        ["Do you like going to concerts?", "I used to go to more"],
        "implicit",
    ),
    (
        "7c845343",
        "How did the first speaker shoot free throws when they were younger?",
        [10],
        ["shoot free throws granny style"],
        "historical",
    ),
    (
        "a1eecda9",
        "Which football player's rise surprised both speakers, and what draft round "
        "did the second speaker mention?",
        [6, 7],
        ["brady", "sixth round pick"],
        "complementary",
    ),
    (
        "15eb9cbf",
        "What did the first speaker say about their previous experience with soccer "
        "and what do they try to watch?",
        [3, 4],
        ["I've played soccer", "I try to watch the World Cup"],
        "support",
    ),
    (
        "c2cf63f1",
        "Which rappers did both speakers say they enjoyed?",
        [19, 20],
        ["Tupac", "they are both good at it"],
        "implicit",
    ),
    (
        "ab145228",
        "What kind of dogs did the second speaker used to own?",
        [16],
        ["I used to have some Yorkies"],
        "historical",
    ),
)


def main():
    raw = read(TOPICAL)
    original_digest = read(TOPICAL.parent / "topical-source.json")["sha256"]
    if digest(TOPICAL) != original_digest:
        raise ValueError("Held-out original release differs")
    excluded = article_exclusions()
    for path in (
        *(OUT / f"{s}.json" for s in ("fit", "development", "held-out")),
        DIRECT / "test.json",
        REPAIR / "fresh.json",
    ):
        excluded.update(c["family"] for c in read(path))
    candidates = defaultdict(list)
    for k, c in raw.items():
        candidates[c["article_url"]].append(k)
    output = []
    for prefix, q, positions, quotes, kind in REVIEWED:
        (cid,) = [k for k in raw if k.startswith(f"t_{prefix}")]
        family = raw[cid]["article_url"]
        if family in excluded:
            raise ValueError("Reviewed independent family overlaps an earlier panel")
        excluded.add(family)
        chosen = original(raw, cid)
        if not all(any(word in chosen[i]["text"] for i in positions) for word in quotes):
            raise ValueError(f"Source locator changed for {cid}")
        donors = sorted(set(candidates[family]) - {cid}, key=key)[:3]
        history = [m for k in (*donors, cid) for m in original(raw, k)]
        output.append(
            row(
                cid,
                "held-out",
                family,
                "Topical-Chat-mixed-capabilities",
                q,
                history,
                [[chosen[i]["id"]] for i in positions],
                tags=[kind, "same_topic"],
                target_session=cid,
                source_sessions=[*donors, cid],
                source_locators=positions,
                reviewed_quotes=quotes,
            )
        )
    target = OUT / "held-out-mixed.json"
    if target.exists() and read(target) != output:
        raise ValueError("Independent evaluation inputs already registered differently")
    write(target, output)
    write(
        OUT / "held-out-mixed-pin.json",
        {"scope": digest(target), "original": original_digest, "cases": len(output)},
    )
    print("Registered", len(output), "additional independent mixed-capability cases", flush=True)


if __name__ == "__main__":
    main()
