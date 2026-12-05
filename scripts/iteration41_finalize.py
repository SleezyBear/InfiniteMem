"""Validate offline review decisions and write separate labels and feature tables."""

import re
from collections import Counter, defaultdict
from dataclasses import asdict

from iteration41_prepare import OUT, stable_id

from llm_memory_lab.iteration8 import digest, read
from llm_memory_lab.iteration9 import fixed
from llm_memory_lab.iteration10 import require
from llm_memory_lab.memory import Source, _serialize
from llm_memory_lab.store import Message

LABELS = {
    "E": "essential",
    "S": "essential_support",
    "B": "useful_background",
    "R": "redundant_in_context",
    "I": "irrelevant",
    "M": "misleading",
    "U": "uncertain",
}
# Explicit dependencies and sufficient sets judged from the original conversations.
# Each entry contains (dependent, support) and one or more sufficient alternatives.
WITNESSES = {
    0: ([], [[152]]),
    1: ([(150, 149)], [[149, 150], [151]]),
    2: ([(55, 53)], [[53, 55], [58]]),
    3: ([(34, 31), (34, 33)], [[31, 33, 34]]),
    5: ([], [[170]]),
    6: ([(49, 48)], [[50]]),
    8: ([], [[13]]),
    9: ([], [[135]]),
    10: ([(18, 11)], [[11, 18]]),
    11: ([(40, 39)], [[39, 40]]),
    12: ([(50, 47)], [[47, 50]]),
    13: ([], [[331, 349]]),
    14: ([], [[47, 61]]),
    15: ([], [[517]]),
    16: ([], [[89]]),
    17: ([], [[145]]),
    18: ([], [[95]]),
    19: ([], [[25, 160], [161]]),
    20: ([], [[141]]),
    21: ([], [[131]]),
    22: ([], [[115], [116]]),
    23: ([(150, 149)], [[149, 150]]),
    30: ([(115, 147)], [[115, 147]]),
    31: ([], [[103]]),
    32: ([(12, 11)], [[11, 12]]),
    33: ([(34, 33)], [[33, 34], [21, 32]]),
    34: ([(96, 95)], [[95, 96]]),
    35: ([(18, 17)], [[17, 18]]),
    36: ([(8, 9)], [[8, 9]]),
    38: ([(119, 117)], []),
    39: ([], [[285, 333]]),
    40: ([], [["D2:8"], ["D2:10"]]),
    41: ([], [["D1:2", "D1:3"], ["D1:4", "D2:1"]]),
    42: ([], [["answer_a25d4a91_2/0"], ["answer_a25d4a91_2/1"]]),
    43: ([], [["answer_280352e9/4"], ["answer_280352e9/5"]]),
    45: ([], [["3/4"]]),
    47: ([], [[]]),
}
QUESTIONS = {
    37: "Uncertain marital status. A name change and assistant inference do not prove marriage.",
    38: "Uncertain whether the two dated actions fully answer the intended procedure question.",
    44: "Uncertain which diary is intended. The request can introduce a new entry.",
    46: "No earlier Brittany discussion located. Do not fill this absence from a different topic.",
    47: "Self-contained arithmetic. A prior count that repeats a number adds no information.",
    48: "Insufficient evidence. No original message states the booking reference.",
    49: "Insufficient evidence. The earlier room belongs to a Tuesday lesson.",
}
ORIGINS = {
    "convomem": "generated_conversation",
    "rumba": "human_authored_user_simulation_with_generated_assistant",
    "lufy": "human_user_assistant",
    "locomo": "generated_conversation",
    "longmemeval": "generated_conversation",
    "memuse": "human_user_assistant",
    "controlled": "authored_synthetic",
}


def parse(path):
    reviews, decisions = {}, defaultdict(list)
    for line in path.read_text(encoding="utf-8-sig").splitlines():
        if not line.strip():
            continue
        number, *fields = line.split("|")
        if number.endswith("+"):
            change, verdict, rationale = fields
            added, dropped = change.split(">")
            decisions[int(number[:-1])].append(
                (
                    set(filter(None, added.split(","))),
                    set(filter(None, dropped.split(","))),
                    verdict,
                    rationale,
                )
            )
        else:
            review = {}
            for field in re.split(r";(?=[\w-]+(?:[:/]\d+)?:[ESBRIMU]:)", fields[0]):
                key, label, reason = field.split(":", 2)
                # LoCoMo identifiers contain one literal colon.
                if key.startswith("D") and label.isdecimal():
                    key = f"{key}:{label}"
                    label, reason = reason.split(":", 1)
                require(key not in review and reason.strip(), "Duplicate or empty review")
                review[key] = {"label": LABELS[label], "justification": reason}
            reviews[int(number)] = review
    return reviews, decisions


def pair_records(row, baseline_features, reviewed, dependencies, witnesses, decisions):
    case_id = row["id"]
    baseline = row["baseline"]
    if baseline is None:
        require(not decisions, "Supplementary case cannot supply a Compression replacement")
        return [], [], [], {}
    original = set(map(str, baseline["turns"]))
    question = Message(**row["question"])
    turns = row["turns"]
    pool = {str(p["sequence"]) for p in baseline_features["pool"].values()}
    id_by_turn = {n: m["id"] for n, m in turns.items()}

    def payload(keys):
        sources = {n: Source(int(n), Message(**turns[n])) for n in keys}
        return _serialize(question, sources)

    def ids(keys):
        return [id_by_turn[n] for n in sorted(keys, key=int)]

    def broken(keys):
        known = {m["id"] for m in turns.values()}
        selected = set(ids(keys))
        return {
            (turns[n]["id"], turns[n]["reply_to"])
            for n in keys
            if turns[n]["reply_to"] in known - selected
        }

    old_evidence, old_text = payload(original)
    require(len(old_text) == baseline["chars"], "Baseline serialization mismatch")
    output, features, blind, mapping = [], [], [], {}
    for include, drop, verdict, reason in decisions:
        added = include - original
        after = (original | added) - drop
        require(
            added and drop and drop <= original and added <= pool and not (include & drop),
            f"{case_id}: invalid add/drop pair",
        )
        require((added | drop) <= reviewed.keys(), f"{case_id}: missing review of changed turn")
        after_evidence, after_text = payload(after)
        new_explicit_breaks = sorted(broken(after) - broken(original))
        new_reviewed_breaks = [
            [id_by_turn[child], id_by_turn[parent]]
            for child, parent in dependencies
            if child in after
            and parent not in after
            and (child not in original or parent in original)
        ]
        source_losses = [
            id_by_turn[n]
            for n in sorted(drop, key=int)
            if reviewed[n]["label"] in {"essential", "essential_support", "useful_background"}
        ]
        pair_id = stable_id(case_id, ids(added), ids(drop))
        fits = len(after_text) <= 6000
        if verdict == "beneficial":
            require(
                not new_explicit_breaks and not new_reviewed_breaks and not source_losses,
                f"{case_id}: beneficial record loses reviewed information or breaks a dependency",
            )
        output.append(
            {
                "pair_id": pair_id,
                "verdict": verdict,
                "review_provenance": "AI-reviewed, second review pending",
                "fit": fits,
                "use_for_training": False,
                "justification": reason,
                "lost_reviewed_useful_ids": source_losses,
                "new_explicit_reply_breaks": new_explicit_breaks,
                "new_reviewed_dependency_breaks": new_reviewed_breaks,
                "reviewed_sufficiency_before": any(set(w) <= original for w in witnesses),
                "reviewed_sufficiency_after": any(set(w) <= after for w in witnesses),
            }
        )
        features.append(
            {
                "pair_id": pair_id,
                "case_id": case_id,
                "add_ids": ids(added),
                "drop_ids": ids(drop),
                "retained_ids": ids(original & after),
                "baseline_chars": len(old_text),
                "proposed_chars": len(after_text),
                "add_source_chars": {
                    id_by_turn[n]: len(payload({n})[1]) - len(payload(set())[1])
                    for n in sorted(added, key=int)
                },
                "drop_source_chars": {
                    id_by_turn[n]: len(payload({n})[1]) - len(payload(set())[1])
                    for n in sorted(drop, key=int)
                },
            }
        )
        blind_id = stable_id("blind", pair_id)
        flip = bool(int(blind_id[0], 16) % 2)
        originals = [[asdict(m) for m in ev] for ev in (old_evidence, after_evidence)]
        blind.append(
            {
                "card_id": blind_id,
                "question": question.text,
                "left": originals[flip],
                "right": originals[not flip],
            }
        )
        mapping[blind_id] = {"pair_id": pair_id, "proposed_side": "left" if flip else "right"}
    return output, features, blind, mapping


def main():
    roster_file = OUT / "roster.json"
    cards = read(OUT / "review-cards.json")
    features_file = OUT / "retrieval-features.json"
    features = read(features_file)
    require(cards["roster"] == features["roster"] == digest(roster_file), "Roster pin differs")
    decision_file = OUT / "review-decisions.txt"
    reviews, decisions = parse(decision_file)
    require(set(reviews) == set(range(50)) and len(cards["cases"]) == 50, "Review coverage differs")
    output, pairs, blind, mapping = [], [], [], {}
    feature_rows = features["cases"]
    for i, row in enumerate(cards["cases"]):
        reviewed = reviews[i]
        turns = row["turns"]
        require(reviewed.keys() <= turns.keys(), f"{i}: reviewed turn is missing")
        edges, alternatives = WITNESSES.get(i, ([], []))
        edges = [(str(a), str(b)) for a, b in edges]
        alternatives = [[str(n) for n in seq] for seq in alternatives]
        require(
            all(n in turns for seq in [*edges, *alternatives] for n in seq),
            f"{i}: witness refers to missing original",
        )
        scored, records, packet, key = pair_records(
            row, feature_rows.get(row["id"]), reviewed, edges, alternatives, decisions[i]
        )
        pairs.extend(records)
        blind.extend(packet)
        mapping.update(key)
        output.append(
            {
                "case_id": row["id"],
                "question": row["question"],
                "corpus": row["corpus"],
                "cluster": row["cluster"],
                "origin": ORIGINS[row["corpus"]],
                "scope_sha256_prefix": stable_id(row["corpus"], [m for m in turns.values()]),
                "archived_compression": row["baseline"] is not None,
                "known_scope_size": len(turns),
                "annotation_provenance": "AI semantic review of released originals",
                "review_pending": True,
                "question_review": QUESTIONS.get(i),
                "memory_labels": [
                    {"original_id": turns[n]["id"], "locator": n, **label}
                    for n, label in reviewed.items()
                ],
                "reviewed_dependencies": [[turns[a]["id"], turns[b]["id"]] for a, b in edges],
                "reviewed_sufficient_alternatives": [
                    [turns[n]["id"] for n in seq] for seq in alternatives
                ],
                "replacement_labels": scored,
            }
        )
    replacements = [label for row in output for label in row["replacement_labels"]]
    require(len({p["pair_id"] for p in pairs}) == len(pairs), "Duplicate pair IDs")
    pin = digest(decision_file)
    fixed(OUT / "annotations.json", {"roster": cards["roster"], "decisions": pin, "cases": output})
    fixed(
        OUT / "replacement-features.json",
        {
            "roster": cards["roster"],
            "retrieval_features_sha256": digest(features_file),
            "pairs": pairs,
        },
    )
    fixed(OUT / "blinded-review.json", sorted(blind, key=lambda r: r["card_id"]))
    fixed(OUT / "blinded-review-key.json", mapping)
    summary = {
        "questions": len(output),
        "distinct_history_prefixes": len({x["scope_sha256_prefix"] for x in output}),
        "family_components": len({x["cluster"] for x in output}),
        "by_corpus": dict(Counter(x["corpus"] for x in output)),
        "by_origin": dict(Counter(x["origin"] for x in output)),
        "memory_labels": dict(Counter(y["label"] for row in output for y in row["memory_labels"])),
        "all_replacement_labels": dict(Counter(x["verdict"] for x in replacements)),
        "fitting_replacement_labels": dict(Counter(x["verdict"] for x in replacements if x["fit"])),
        "over_budget_pairs": [i for i, x in enumerate(replacements) if not x["fit"]],
        "beneficial_components": len(
            {
                r["cluster"]
                for r in output
                if any(x["fit"] and x["verdict"] == "beneficial" for x in r["replacement_labels"])
            }
        ),
        "beneficial_questions": sum(
            any(x["fit"] and x["verdict"] == "beneficial" for x in r["replacement_labels"])
            for r in output
        ),
        "blinded_reviews_completed": 0,
    }
    fixed(OUT / "summary.json", summary)
    print(summary)


if __name__ == "__main__":
    main()
