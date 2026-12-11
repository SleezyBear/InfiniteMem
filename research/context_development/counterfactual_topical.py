"""Conservatively ground necessity examples in registered Topical-Chat originals."""

import argparse
import re
from collections import Counter, defaultdict
from itertools import combinations

from research.context_evidence_set.data import TOPICAL
from research.context_interaction.data import original
from research.context_selection.data import digest, read

from .counterfactual_data import DESTINATION, EXPOSED, OUT, add_pair, key, write_new

PREDICATES = {
    "like": "like", "love": "love", "prefer": "prefer", "enjoy": "enjoy",
    "dislike": "dislike", "hate": "hate", "watched": "had watched", "visited": "had visited",
    "played": "had played", "met": "had met", "saw": "had seen", "tried": "had tried",
    "grew up in": "grew up in", "used to watch": "used to watch", "used to play": "used to play",
    "used to live in": "used to live in", "live in": "live in", "work at": "work at",
    "bought": "had bought", "own": "own",
}
PREFERENCES = {"like", "love", "prefer", "enjoy", "dislike", "hate"}
VERBS = "|".join(map(re.escape, sorted(PREDICATES, key=lambda x: (-len(x), x))))
STATEMENT = re.compile(rf"(?:^|[.!?]\s+)I\s+(?:really\s+)?({VERBS})\s+([^.!?]{{3,125}})", re.I)
CAUSAL = re.compile(r"(?:^|[.!?]\s+)(I [^.!?;]{8,75}?) because ([^.!?;]{8,125})", re.I)
WHY = re.compile(r"^why do you (like|love|prefer|enjoy|dislike|hate) ([^?!.]{3,70})\?$", re.I)
BECAUSE = re.compile(r"^(?:(?:well|mostly)[, ]+)?(?:i do\s+)?because\s+([^.!?]{8,125})", re.I)
YESNO = re.compile(
    r"^(?:yes|yeah|yep|no|nope)(?:[, ]+i (?:have|haven't|do|don't|did|didn't))?[.!]?$", re.I,
)
ASKED_ACTIVITY = re.compile(r"^(do|did|have) you ([^?!.]{5,90})\?$", re.I)
LAST_QUESTION = re.compile(r"(?:^|[.!?]\s+)([^.!?]+\?)$")
AMBIGUOUS = re.compile(r"^(?:it|that|this|him|her|them|those|these|if|what|when|how|you)\b", re.I)
VAGUE_SCOPE = re.compile(r"\b(?:like|love|prefer|hate) (?:it|that|them|him|her|this)$", re.I)
SPEAKER = {"user": "first speaker", "assistant": "second speaker"}


def norm(text):
    return " ".join(re.findall(r"\w+", text.casefold()))


def phrase(value):
    cleaned = value.strip(" ,:;–—-")
    return cleaned if len(norm(cleaned).split()) >= 1 and not AMBIGUOUS.match(cleaned) else None


def well_formed(clause):
    return clause and not re.search(
        r"\b(if|maybe|probably|used to think|might|would)\b", clause, re.I,
    )


def events(history, audit):
    """Return only literal clauses or adjacent, explicitly role-bound responses."""
    found = []
    texts = [norm(m["text"]) for m in history]
    for i, message in enumerate(history):
        role = message["role"]
        text = message["text"].strip()
        if role not in SPEAKER:
            audit["unsupported_role"] += 1
            continue
        who = SPEAKER[role]
        if text.endswith("?") or len(text) < 7:
            matches = []
        else:
            matches = list(STATEMENT.finditer(text))
        for match in matches:
            verb = match[1].casefold()
            value = phrase(re.split(r"\b(?:because|but)\b", match[2], maxsplit=1, flags=re.I)[0])
            if not well_formed(value):
                audit["unclear_value"] += 1
                continue
            kind = "preference" if verb in PREFERENCES else "experience"
            prompt = (
                f"What did the {who} say about when or where they grew up?"
                if verb == "grew up in"
                else f"What did the {who} explicitly say they {PREDICATES[verb]}?"
            )
            found.append((f"{role}:predicate:{verb}", kind, i, None, value, prompt))
        for match in CAUSAL.finditer(text):
            claim, value = match[1].strip(), phrase(match[2])
            if not well_formed(claim) or not well_formed(value) or VAGUE_SCOPE.search(claim):
                audit["unclear_causal_clause"] += 1
                continue
            label = norm(claim)
            if len(label.split()) < 3:
                continue
            found.append((f"{role}:reason:{label}", "stated_reason", i, None, value,
                          f'Why did the {who} say, “{claim}”?'))
        if i == 0 or role == history[i - 1]["role"]:
            continue
        preceding = history[i - 1]["text"].strip()
        tail = LAST_QUESTION.search(preceding)
        if not tail:
            continue
        preceding = tail[1].strip()
        asked, answered = WHY.fullmatch(preceding), BECAUSE.match(text)
        if asked and answered and phrase(asked[2]) and phrase(answered[1]):
            value = answered[1].strip()
            anchor = norm(asked[2])
            if (f" {anchor} " in f" {texts[i]} " or len(anchor.split()) > 9):
                continue
            found.append((
                f"{role}:asked_reason:{norm(preceding)}", "reason_dependency", i, i - 1, value,
                f"Why did the {who} say they {asked[1].lower()} {asked[2]}?",
            ))
        asked, answered = ASKED_ACTIVITY.fullmatch(preceding), YESNO.fullmatch(text)
        if asked and answered and phrase(asked[2]) and len(norm(asked[2]).split()) <= 10:
            found.append((f"{role}:short_reply:{norm(preceding)}", "short_reply_dependency", i,
                          i - 1, text, f'How did the {who} answer the question, “{preceding}”?'))
    by_need = defaultdict(list)
    for item in found:
        by_need[item[0]].append(item)
    accepted = []
    for alternatives in by_need.values():
        item = alternatives[0]
        _, category, i, parent, value, _ = item
        if len(alternatives) != 1:
            audit["multiple_matching_statements"] += 1
        elif category != "short_reply_dependency" and any(
            f" {norm(value)} " in f" {other} " for j, other in enumerate(texts) if j != i
        ):
            audit["possible_duplicate_evidence"] += 1
        elif parent is not None and texts.count(texts[parent]) != 1:
            audit["multiple_matching_antecedents"] += 1
        else:
            accepted.append(item)
    return accepted


def item(family, session, history, requirements, prompt, category, *, synthetic=False):
    facts = [history[event[2]]["id"] for event in requirements]
    parents = [history[event[3]]["id"] for event in requirements if event[3] is not None]
    present = {m["id"] for m in history}
    evidence = sorted(set(facts + parents))
    if len(present) != len(history) or not set(evidence) <= present:
        raise ValueError("A verified Topical-Chat example lost or repeated an original")
    identity = key("topical-verified-v3", session, prompt, *[m["id"] for m in history])
    included = {event[2] for event in requirements}
    # Only the verified alternative-speaker assertions are marked as misleading.
    distractors = {
        m["id"] for i, m in enumerate(history)
        if i not in included and m["id"] not in evidence
        and any(m["role"] != history[e[2]]["role"] and STATEMENT.search(m["text"])
                and norm(e[4]) in norm(m["text"]) for e in requirements)
    }
    return {
        "case_id": identity,
        "question": {"id": identity + "-q", "conversation_id": session,
                     "timestamp": "", "role": "user", "text": prompt},
        "history": history, "accepted_selections": [evidence],
        "required_facts": sorted(set(facts)), "supporting_originals": sorted(set(parents)),
        "verified_distractors": sorted(distractors),
        "status": "sufficient" if evidence else "no_history_needed", "family": family,
        "source_service": "Topical-Chat human dialogue", "source_dialogues": [session],
        "source_row": f"topical:{session}:{category}", "synthetic": synthetic,
        "distinction": category,
        "literal_witnesses": [{"original_id": history[e[2]]["id"], "quote": e[4]}
                              for e in requirements],
    }


def compile_data(raw, sessions, exclusions, audit):
    rows = {"fit": [], "development": []}
    pairs = []
    by_article = defaultdict(list)
    for session in sessions:
        article = raw[session]["article_url"]
        if article not in exclusions:
            by_article[article].append(session)
    for article, articles in sorted(by_article.items(), key=lambda group: key(group[0])):
        family = key("topical-article-v3", article)
        split = "development" if int(family[:2], 16) < 35 else "fit"
        by_need = defaultdict(list)
        for session in sorted(articles, key=key):
            history = original(raw, session)
            verified = events(history, audit)
            local = []
            for event in verified:
                need, category, _, _, _, prompt = event
                example = item(family, session, history, [event], prompt, category)
                role, trigger, subject = need.split(":", 2)
                opposite = f"{'assistant' if role == 'user' else 'user'}:{trigger}:{subject}"
                example["verified_distractors"] = sorted(set(example["verified_distractors"]) | {
                    history[other[2]]["id"] for other in verified
                    if other[0] == opposite and norm(other[4]) != norm(event[4])
                })
                rows[split].append(example)
                local.append((event, example))
                by_need[need].append(example)
            if split == "development" or not local:
                continue
            for (_, a), (_, b) in zip(local[::2], local[1::2]):
                add_pair(pairs, a, b, "same_history_different_question")
            by_verb = defaultdict(dict)
            for event, single in local:
                parts = event[0].split(":", 2)
                if parts[1] == "predicate":
                    by_verb[parts[2]][parts[0]] = event, single
            for verb, roles in by_verb.items():
                if set(roles) != set(SPEAKER):
                    continue
                first, second = (roles[role] for role in SPEAKER)
                if norm(first[0][4]) == norm(second[0][4]):
                    continue
                both = item(family, session, history, [first[0], second[0]],
                            f'What did each speaker name in their “I {verb}” statement?',
                            "joint_speaker_evidence")
                rows[split].append(both)
                for _, single in (first, second):
                    add_pair(pairs, both, single, "same_history_changed_requirement")
                late = max(first[0][2], second[0][2])
                early_event = min((first[0], second[0]), key=lambda event: event[2])
                if late > early_event[2] and len(history[:late]) >= 2:
                    partial = item(family, session, history[:late], [early_event],
                                   both["question"]["text"], "incomplete_speaker_evidence",
                                   synthetic=True)
                    partial["status"] = "insufficient"
                    rows[split].append(partial)
                    add_pair(pairs, both, partial, "same_question_changed_history")
            joint_sets = set()
            joint_candidates = sorted(
                combinations(local, 2),
                key=lambda endpoints: key(*(r["case_id"] for _, r in endpoints)),
            )
            for (first, a), (second, b) in joint_candidates:
                joined = frozenset(a["accepted_selections"][0] + b["accepted_selections"][0])
                if first[2] == second[2] or joined in joint_sets:
                    continue
                # Two independently verified answers from separate originals
                # form a genuinely different request from either clause alone.
                joint_sets.add(joined)
                question = f'Answer both from the conversation. {first[5]} {second[5]}'
                combined = item(family, session, history, [first, second], question,
                                "collective_sufficiency", synthetic=True)
                rows[split].append(combined)
                for constituent in (a, b):
                    add_pair(pairs, combined, constituent, "same_history_changed_requirement")
                early, late = sorted((first, second), key=lambda event: event[2])
                if late[2] >= 2 and late[1] != "short_reply_dependency":
                    partial = item(family, session, history[:late[2]], [early], question,
                                   "collective_incomplete_history", synthetic=True)
                    partial["status"] = "insufficient"
                    rows[split].append(partial)
                    add_pair(pairs, combined, partial, "same_question_changed_history")
                if len(joint_sets) == 3:
                    break
            # One self-contained task per dialogue, with its answer supplied in the prompt.
            witness, dependent = local[0]
            if witness[1] not in ("short_reply_dependency", "reason_dependency"):
                prompt = f'Put this supplied detail in a one-item checklist: “{witness[4]}”.'
                current = item(family, session, history, [], prompt, "no_memory", synthetic=True)
                rows[split].append(current)
                add_pair(pairs, dependent, current, "same_history_new_intent")
        if split == "fit":
            for cluster in by_need.values():
                for a, b in zip(cluster[::2], cluster[1::2]):
                    left = norm(a["literal_witnesses"][0]["quote"])
                    right = norm(b["literal_witnesses"][0]["quote"])
                    if left != right:
                        add_pair(pairs, a, b, "same_question_different_history")
    return rows, pairs


def inputs(*, only_registered_sessions=False):
    pin = read(TOPICAL.parent / "topical-source.json")
    if digest(TOPICAL) != pin["sha256"]:
        raise ValueError("The pinned public Topical-Chat training release changed")
    raw = read(TOPICAL)
    registration = OUT / "scale/natural-25000.json"
    registered = read(registration)
    sessions = {mid.rsplit(":", 1)[0] for mid in registered["source_ids"] if mid.startswith("t_")}
    if not sessions or sessions - raw.keys():
        raise ValueError("The Topical-Chat sessions differ from the authorized scale registration")
    # The resource fixture excluded historical benchmark families when registered.
    # Additionally exclude any article used by either fixed diagnostic board.
    boards = (EXPOSED, DESTINATION / "sgd-natural-history-development.json")
    excluded = {
        raw[m["conversation_id"]]["article_url"]
        for path in boards for row in read(path)["cases"] for m in row["history"]
        if m["conversation_id"] in raw
    }
    if not only_registered_sessions:
        # The registered pool's source exclusions were by article. Expand
        # within those same articles without importing new article families.
        allowed_articles = {raw[session]["article_url"] for session in sessions}
        sessions = {session for session, dialogue in raw.items()
                    if dialogue["article_url"] in allowed_articles}
    return raw, sessions, excluded, pin["sha256"], digest(registration)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--commit", action="store_true")
    parser.add_argument("--only-registered-sessions", action="store_true")
    parser.add_argument("--review-sample", action="store_true")
    args = parser.parse_args()
    raw, sessions, excluded, source, registration = inputs(
        only_registered_sessions=args.only_registered_sessions,
    )
    audit = Counter()
    rows, pairs = compile_data(raw, sessions, excluded, audit)
    fit_families, dev_families = [{row["family"] for row in rows[split]}
                                  for split in ("fit", "development")]
    if fit_families & dev_families:
        raise ValueError("An article crossed the training and development boundary")
    receipt = {"source_sha256": source, "authorized_scale_registration_sha256": registration,
               "allowlisted_source_dialogues": len(sessions),
               "excluded_diagnostic_articles": len(excluded),
               "fit_families": len(fit_families), "development_families": len(dev_families),
               "verified_candidate_rows": {split: len(cases) for split, cases in rows.items()},
               "categories": {split: Counter(row["distinction"] for row in cases)
                              for split, cases in rows.items()},
               "counterfactual_pairs": Counter(p["type"] for p in pairs),
               "quarantine_counts": audit, "answering_calls": 0}
    if args.review_sample:
        for category in sorted(receipt["categories"]["fit"]):
            matching = (r for r in rows["fit"] if r["distinction"] == category)
            for sample in sorted(matching, key=lambda r: key(r["case_id"]))[:2]:
                originals = {m["id"]: m["text"] for m in sample["history"]}
                print(category, sample["question"]["text"],
                      [originals[mid] for mid in sample["accepted_selections"][0]], flush=True)
    if args.commit:
        directory = DESTINATION / "diverse-scale-v3"
        directory.mkdir(exist_ok=True)
        for split, values in rows.items():
            path = directory / f"topical-{split}.json"
            write_new(path, {"cases": values, "pairs": pairs if split == "fit" else []})
            receipt[f"{split}_sha256"] = digest(path)
        write_new(directory / "topical-receipt.json", receipt)
    print(receipt, flush=True)


if __name__ == "__main__":
    main()
