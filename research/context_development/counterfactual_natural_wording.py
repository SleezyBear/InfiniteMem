"""Pair naturally phrased requests with the same independently verified originals."""

import re
from collections import Counter

from research.context_selection.data import digest, read

from .counterfactual_data import key, write_new
from .counterfactual_request_scope_data import OUT, write_roster
from .counterfactual_verified_scale import OUTPUT

# Expanding a literal quote into a conversational question changes its scope.
# Reject histories where another statement by that speaker could fit the
# expanded meaning. These are offline annotation screens for fitting data.
COMPETING = {
    "like": r"lik\w*|lov\w*|enjoy\w*|prefer\w*|favou?rit\w*|big fan|fond of",
    "love": r"lik\w*|lov\w*|enjoy\w*|prefer\w*|favou?rit\w*|big fan|fond of",
    "prefer": r"lik\w*|lov\w*|enjoy\w*|prefer\w*|favou?rit\w*|rather|over",
    "enjoy": r"lik\w*|lov\w*|enjoy\w*|prefer\w*|favou?rit\w*|big fan|fond of",
    "watched": r"watch\w*|saw|seen|view\w*|used to|tuned in",
    "visited": r"visit\w*|been to|went to|travel\w*|stayed in|stopped by",
    "bought": r"buy\w*|bought|own\w*|purchas\w*|paid|ordered|got",
    "met": r"meet\w*|met|encounter\w*|ran into|introduced",
    "tried": r"tried|try\w*|sampl\w*|experiment\w*|tested|attempt\w*",
}
PAST = {
    "like": "liked", "love": "loved", "prefer": "preferred", "enjoy": "enjoyed",
    "watched": "watched", "visited": "visited", "bought": "bought", "met": "met",
    "tried": "tried",
}
AMBIGUOUS_ANSWER = re.compile(
    r"\b(?:that|this|it|they|him|her|them|his|those|these)\b|"
    r"^(?:some|a (?:bit|few)|several|the (?:TV series|show|film|movie)|if|because)\b", re.I,
)
# These author-reviewed draft paraphrases would lose the target entirely or
# require an additional antecedent. Preserve the drafts outside the fit roster.
REJECTED_DRAFTS = {
    "fb58177e32", "4f418f75c6", "b30135a072", "dd8c73f168", "eb215c3144",
    "9bb6dac6cd", "df330c733e", "048bab308e", "d9f00bab44", "4aba841617",
    "a4218c7853", "d2f133f8a1",
}


def compile_pairs(rows, limit):
    cases, pairs, counts = [], [], Counter()
    used = set()
    for row in sorted(rows, key=lambda item: key("natural-wording-review-order", item["case_id"])):
        if (row["status"] != "sufficient" or row["synthetic"] or len(row["source_proof"]) != 1
                or len(row["source_dialogues"]) != 1):
            continue
        source, = row["source_dialogues"]
        if source in used:
            continue
        proof, = row["source_proof"]
        verb = proof["opening"].casefold().removeprefix("i ")
        if verb not in PAST or proof["mode"] != "all":
            continue
        answer = proof["completion"]
        if AMBIGUOUS_ANSWER.search(answer) or not 2 <= len(answer.split()) <= 12:
            counts["unclear_object"] += 1
            continue
        options = [set(choice) for choice in row["accepted_selections"]]
        originals = set.union(*options)
        ambiguous = re.compile(rf"\b(?:{COMPETING[verb]})\b", re.I)
        if any(ambiguous.search(m["text"]) for m in row["history"]
               if m["role"] == proof["speaker"] and m["id"] not in originals):
            counts["another_related_statement"] += 1
            continue
        past = PAST[verb]
        person = "you say you" if proof["speaker"] == "assistant" else "I say I"
        shared = "you said you" if proof["speaker"] == "assistant" else "I said I"
        phrasings = (
            f"What did {person} {past} earlier?",
            f"Can you remind me what {shared} {past}?",
            f"I forgot what {shared} {past}. Do you remember?",
        )
        family = key("naturally-worded-pair", row["case_id"])
        prompt = phrasings[int(family[:4], 16) % len(phrasings)]
        left_id, right_id = key(family, "scoped"), key(family, "reworded")
        if right_id[:10] in REJECTED_DRAFTS:
            counts["reviewed_dependency_or_scope_change"] += 1
            continue
        left = row | {"case_id": left_id, "family": family,
                      "question": row["question"] | {"id": left_id + "-q"}}
        right = row | {"case_id": right_id, "family": family, "synthetic": True,
                       "question": row["question"] | {"id": right_id + "-q", "text": prompt}}
        stable = sorted(set.intersection(*options))
        if not stable:
            counts["no_individually_necessary_original"] += 1
            continue
        cases.extend((left, right))
        pairs.append({"left": left_id, "right": right_id, "type": "same_evidence_new_wording",
                      "became_necessary": [], "became_unnecessary": [], "aligned": [],
                      "stable_necessary": stable, "present_in_both": stable})
        used.add(source)
        counts[f"accepted_{verb}"] += 1
        if len(pairs) == limit:
            break
    return cases, pairs, counts


def run():
    pin = read(OUTPUT / "source-receipt.json")
    prior_development = (
        OUT / "independent-natural-development.json", OUT / "local-scope-development.json",
        OUT.parent / "fresh-open-development.json", OUTPUT / "authored-development.json",
    )
    used = {sid for path in prior_development for row in read(path)["cases"]
            for sid in row["source_dialogues"]}
    for split, limit in (("fit", 600), ("development", 120)):
        source = OUTPUT / f"{split}.json"
        if digest(source) != pin[f"{split}_sha256"]:
            raise ValueError("The audited wording source changed")
        source_rows = read(source)["cases"]
        if split == "development":
            source_rows = [row for row in source_rows if used.isdisjoint(row["source_dialogues"])]
        rows, edges, counts = compile_pairs(source_rows, limit)
        stem = f"natural-wording-controlled-{split}"
        checksum = write_roster(stem, rows, edges)
        write_new(OUT / f"{stem}-receipt.json", {
            "sha256": checksum, "source_sha256": digest(source), "counts": counts,
            "paired_views": len(rows), "source_conversations": len(edges), "answering_calls": 0,
        })
        print(split, len(edges), counts, flush=True)


if __name__ == "__main__":
    run()
