"""Pair real conversational facts while changing which chat a request refers to."""

import re
from collections import defaultdict
from itertools import combinations

from research.context_selection.data import digest, read

from .counterfactual_data import add_pair, key, write_new
from .counterfactual_request_scope_data import OUT, joined, write_roster
from .counterfactual_verified_scale import OUTPUT

CUES = {
    "i saw": r"see|saw|seen",
    "i visited": r"visit(?:ed)?",
    "i watched": r"watch(?:ed)?",
    "i bought": r"buy|bought",
    "i tried": r"try|tried",
    "i met": r"meet|met",
    "i remember": r"remember(?:ed)?",
}


def compile_cases(rows, limit):
    buckets = defaultdict(list)
    for row in rows:
        if (row["status"] != "sufficient" or len(row["source_proof"]) != 1
                or row["synthetic"] or len(row["source_dialogues"]) != 1):
            continue
        proof, = row["source_proof"]
        cue = proof["opening"].casefold()
        if cue not in CUES or proof["mode"] != "all":
            continue
        matching = CUES[cue]
        selected = set.union(*(set(choice) for choice in row["accepted_selections"]))
        # A literal cue is verified in the original roster. Reject broader phrasing if
        # another original by that speaker could answer the reworded question.
        if any(re.search(rf"\b(?:{matching})\b", m["text"], re.IGNORECASE)
               for m in row["history"] if m["role"] == proof["speaker"]
               and m["id"] not in selected):
            continue
        buckets[(proof["speaker"], cue)].append(row)
    selections, links = [], []
    used = set()
    for (speaker, cue), bucket in sorted(buckets.items(), key=lambda item: -len(item[1])):
        bucket = sorted(bucket, key=lambda r: key("local-scope-source", r["case_id"]))
        for left, right in combinations(bucket, 2):
            if left["family"] == right["family"]:
                continue
            sessions = left["source_dialogues"][0], right["source_dialogues"][0]
            if used.intersection(sessions):
                continue
            if left["source_proof"][0]["completion"] == right["source_proof"][0]["completion"]:
                continue
            person = "you say you" if speaker == "assistant" else "I say I"
            opening = cue[2:]
            wording = (
                f"In this chat, what did {person} {opening}?",
                f"Remind me what {'you said you' if speaker == 'assistant' else 'I said I'} "
                f"{opening} earlier in this conversation.",
            )
            text = wording[int(key("local-scope-wording", *sessions)[:2], 16) % len(wording)]
            family = key("local-conversation-pair", *sessions)
            history = joined(left, right, same_chat=False)
            pair = []
            for row, rival in ((left, right), (right, left)):
                cid = key(family, row["case_id"])
                necessary_elsewhere = sorted(set.intersection(
                    *(set(ids) for ids in rival["accepted_selections"])
                ))
                pair.append(row | {
                    "case_id": cid, "family": family, "source_dialogues": list(sessions),
                    "history": history, "question": row["question"] | {
                        "id": cid + "-q", "text": text, "reply_to": None,
                    },
                    "synthetic": True, "distinction": "local_chat_fact",
                    "verified_distractors": necessary_elsewhere,
                })
            selections.extend(pair)
            add_pair(links, *pair, "same_question_changed_conversation")
            used.update(sessions)
            if len(links) >= limit:
                return selections, links
    return selections, links


def run():
    receipt = read(OUTPUT / "source-receipt.json")
    for split, limit in (("fit", 192), ("development", 72)):
        source = OUTPUT / f"{split}.json"
        if digest(source) != receipt[f"{split}_sha256"]:
            raise ValueError("The audited source roster changed")
        rows, edges = compile_cases(read(source)["cases"], limit)
        stem = f"local-scope-{split}"
        signature = write_roster(stem, rows, edges)
        write_new(OUT / f"{stem}-receipt.json", {
            "sha256": signature, "verified_original_source_sha256": digest(source),
            "interventions": len(rows), "pairs": len(edges), "answering_calls": 0,
        })
        print(split, len(edges), flush=True)


if __name__ == "__main__":
    run()
