"""Supervise precise counterfactual omissions in independently authored families."""

import json
import sqlite3
from contextlib import closing
from pathlib import Path

from llm_memory_lab.semantic import MiniLM
from llm_memory_lab.store import Message
from research.context_selection.data import digest, write
from research.context_selection.train import Cache
from research.context_selector.audit import load_constructor
from research.context_selector.data import row
from research.context_selector.selector import Model

from .data import OLD
from .encoder import OUT
from .mine import offered, opaque_cache, packet


def create(split):
    families = [
        ("ceramic workshop", "reservations desk", "kiln inspection", "8 AM", "3 PM", "Avery"),
        ("bike repair", "Larch shop", "a delivery delay", "9 AM", "4 PM", "Bea"),
        ("museum collection", "north entrance", "a broken loading gate", "10 AM", "5 PM", "Cam"),
        ("orchestra rehearsal", "Green Hall", "an electrician's visit", "11 AM", "6 PM", "Drew"),
        ("pump repair", "Seaward shed", "a ballast test", "7 AM", "2 PM", "Ellis"),
        ("gallery walkthrough", "West Pavilion", "a broken handrail", "8 AM", "4 PM", "Francis"),
        ("sailing course", "harbor office", "a tide restriction", "9 AM", "3 PM", "Gray"),
        ("projection test", "Lower Studio", "a lamp shipment", "10 AM", "6 PM", "Harper"),
        ("field recording", "Cypress Gate", "a park closure", "11 AM", "7 PM", "Indigo"),
        ("photography class", "Old Depot", "a roof inspection", "8 AM", "5 PM", "Jay"),
        ("supply briefing", "River Annex", "a freight inspection", "7 AM", "4 PM", "Kit"),
        ("costume fitting", "Bramble Theater", "a wardrobe delay", "9 AM", "6 PM", "Leigh"),
        ("volunteer induction", "Maple Center", "a fire drill", "8 AM", "1 PM", "Morgan"),
        ("kayak handover", "Salt Pier", "a damaged gate lock", "7 AM", "5 PM", "Noor"),
        ("bread collection", "Elm Kitchen", "a failed oven element", "9 AM", "4 PM", "Oakley"),
        ("choir practice", "Blue School", "a heating outage", "11 AM", "6 PM", "Parker"),
    ]
    for i, (event, location, reason, old, new, person) in enumerate(families):
        if (i < 12) != (split == "train"):
            continue
        family = f"representation-control-{i}"
        turns = [
            ("user", "main", f"My {event} at {location} was first booked for {old}.", None),
            ("assistant", "main", f"Did you have to move the {event} because of {reason}?", None),
            ("user", "main", "Yes. That is the actual reason the booking moved.", 1),
            ("user", "main", f"My {event} at {location} now starts at {new}.", 0),
            ("assistant", "main", f"I wrote down {new} for the reservation.", 3),
            (
                "assistant",
                "confusable",
                f"The separate {event} across town is still at {old}.",
                None,
            ),
            (
                "assistant",
                "second",
                f"{person} guessed the original {event} would start at {new}.",
                None,
            ),
            (
                "user",
                "main",
                f"{person} suggested a different plan. My confirmed time is {new}.",
                3,
            ),
        ]
        history = [
            vars(
                Message(
                    f"{family}:{j}",
                    f"{family}:{episode}",
                    f"2026-02-{j + 1:02}",
                    speaker,
                    text,
                    "fixture" if speaker == "assistant" else None,
                    f"{family}:{parent}" if parent is not None else None,
                )
            )
            for j, (speaker, episode, text, parent) in enumerate(turns)
        ]
        control = [
            (
                "why",
                f"When is my {event} now, and why did it move?",
                [[0, 1, 2, 3]],
                [5, 6],
                ["correction", "reason", "support", "redundancy", "separate_experience"],
            ),
            (
                "history",
                f"What time was originally booked for my {event} at {location}?",
                [[0]],
                [5, 6],
                ["historical", "attribution", "separate_experience"],
            ),
            (
                "reason",
                f"Did I confirm the reason for moving the {event}, and what was it?",
                [[1, 2]],
                [5, 6],
                ["endorsement", "implicit", "support"],
            ),
        ]
        for kind, q, truth, bad, tags in control:
            alts = [[history[j]["id"] for j in s] for s in truth]
            yield row(
                family + "-" + kind,
                split,
                family,
                "controlled-counterfactuals",
                q,
                history,
                [[k] for k in alts[0]],
                alternatives=alts,
                distractors=[history[j]["id"] for j in bad],
                tags=tags,
                known_support=[history[1]["id"], history[2]["id"]],
                verification="authored source state and speaker, with known repeated confirmations",
            )


def main():
    reference = load_constructor()
    selector = Model.load(OLD / "contribution-rank-active.npz")
    cal_path = Path("outputs/iteration9/selection.json")
    from research.context_selection.data import read

    cal = read(cal_path)["calibration"]["individual"]
    train = list(create("train"))
    write(OUT / "corpus-controlled-train.json", train)
    write(OUT / "corpus-controlled-test.json", list(create("test")))
    target = OUT / "mined-controlled.jsonl"
    with closing(sqlite3.connect(opaque_cache())) as db, target.open("w", encoding="utf-8") as fh:
        cache = Cache(db, MiniLM())
        for case in train:
            recorded = packet(
                case, offered(case, None, cache, reference, cal), reference, selector, "train"
            )
            fh.write(json.dumps(recorded, ensure_ascii=False, separators=(",", ":")) + "\n")
    write(
        OUT / "controlled-inventory.json",
        {
            "training_cases": len(train),
            "authored_test_cases": len(list(create("test"))),
            "training_mined_sha256": digest(target),
            "test_sha256": digest(OUT / "corpus-controlled-test.json"),
        },
    )


if __name__ == "__main__":
    main()
