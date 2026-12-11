"""Verify missing reply dependencies in the training-only human-dialogue source."""

import argparse
import re
from collections import Counter
from itertools import combinations

from research.context_interaction.data import original
from research.context_selection.data import digest, read

from .counterfactual_data import add_pair, key, write_new
from .counterfactual_scoped_supervision import OUTPUT, words
from .counterfactual_topical import SPEAKER, inputs
from .counterfactual_training import material_signature

QUESTION_START = re.compile(r"^(?:do|did|have|are|were|can|would|will) you\b", re.I)
QUESTION_SUFFIX = re.compile(r"(?:^|[.!?]\s+)([^.!?]{8,130}\?)\s*$")
SHORT = re.compile(
    r"(?:(?:yes|no|yep|yeah|nope)(?:[,]?\s+)?"
    r"(?:i\s+(?:do(?:n't)?|did(?:n't)?|have(?:n't)?|am(?: not)?|"
    r"can(?:'t)?|would(?:n't)?|will|won't))?|"
    r"i\s+(?:do(?:n't)?|did(?:n't)?|have(?:n't)?|am(?: not)?|"
    r"can(?:'t)?|would(?:n't)?|will|won't))",
    re.I,
)
BARE_CAUSE = re.compile(r"^(?:well,?\s+)?because\s+[^.!?]+[.!]?$", re.I)
WHY = re.compile(r"^why (?:do|did|have|are|were|would) you\b", re.I)


def question_at_end(text):
    match = QUESTION_SUFFIX.search(" ".join(text.split()))
    return match[1].strip() if match else None


def reply_kind(question, text):
    simplified = text.strip().rstrip(".!").replace("’", "'")
    if QUESTION_START.match(question) and SHORT.fullmatch(simplified):
        return "short_reply"
    if WHY.match(question) and BARE_CAUSE.fullmatch(text.strip()):
        return "stated_reason_reply"
    return None


def independently_verify(history, cue, asker, answerer, kind):
    matches, unresolved = [], 0
    for i in range(len(history) - 1):
        turn = history[i]
        tail = re.split(r"(?<=[.!?])\s+", " ".join(turn["text"].split()))[-1]
        if tail.casefold() != cue.casefold() or turn["role"] != asker:
            continue
        reply = history[i + 1]
        if reply["role"] != answerer or reply_kind(cue, reply["text"]) != kind:
            unresolved += 1
            continue
        matches.append((turn, reply))
    return matches if not unresolved else []


def build(history, family, session, counts):
    results, seen = [], set()
    for index, (question, reply) in enumerate(zip(history[:-1], history[1:], strict=True)):
        if question["role"] == reply["role"]:
            continue
        cue = question_at_end(question["text"])
        if cue is None or not 4 <= len(words(cue)) <= 22:
            continue
        kind = reply_kind(cue, reply["text"])
        if kind is None or cue.casefold() in seen:
            continue
        seen.add(cue.casefold())
        asker, answerer = question["role"], reply["role"]
        matches = independently_verify(history, cue, asker, answerer, kind)
        if len(matches) != 1 or (question, reply) != matches[0]:
            counts["ambiguous_exchange"] += 1
            continue
        # The user asks for the original exchange. A bare yes/no alone,
        # or a reason without the proposition, cannot supply that evidence.
        prompt = (
            f'Find the original exchange where the {SPEAKER[asker]} asks “{cue}”. '
            f'I need the original question and what the {SPEAKER[answerer]} said immediately after.'
        )
        identity = key("verified-natural-exchange", session, cue, str(index))
        case = {
            "case_id": identity, "family": family, "source_dialogues": [session],
            "source_service": "Topical-Chat human dialogue", "source_row": session,
            "question": {"id": identity + "-q", "conversation_id": session, "role": "user",
                         "timestamp": "", "text": prompt},
            "history": history, "accepted_selections": [[question["id"], reply["id"]]],
            "supporting_originals": [question["id"]], "required_facts": [reply["id"]],
            "verified_distractors": [], "status": "sufficient", "synthetic": False,
            "distinction": kind, "source_positions": [index, index + 1],
        }
        # Without the next turn, the source question still identifies the
        # targeted exchange. The requested response is genuinely unavailable.
        prefix_id = key(identity, "prefix")
        prefix = case | {
            "case_id": prefix_id, "question": case["question"] | {"id": prefix_id + "-q"},
            "history": history[:index + 1], "accepted_selections": [[question["id"]]],
            "required_facts": [], "status": "insufficient", "synthetic": True,
            "distinction": f"{kind}_missing_reply", "source_positions": [index],
        }
        results.append((case, prefix))
    return results


def main(*, sample=False):
    raw, sessions, excluded, source, registration = inputs()
    cases, pairs = [], []
    counts = Counter()
    prior = read(OUTPUT / "fit.json")["cases"]
    signatures = {material_signature(row) for row in prior}
    for session in sorted(sessions, key=key):
        article = raw[session]["article_url"]
        family = key("topical-article-v3", article)
        if article in excluded or int(family[:2], 16) < 35:
            continue
        history = original(raw, session)
        full_rows = []
        for full, prefix in build(history, family, session, counts):
            added = []
            for case in (full, prefix):
                signature = material_signature(case)
                if signature in signatures:
                    counts["redundant_evidence_selection"] += 1
                    continue
                signatures.add(signature)
                cases.append(case)
                added.append(case)
            if len(added) == 2:
                add_pair(pairs, full, prefix, "same_question_changed_history")
            if full in added:
                full_rows.append(full)
        for first, second in combinations(full_rows, 2):
            add_pair(pairs, first, second, "same_history_different_question")
    path = OUTPUT / "verified-exchange-fit.json"
    payload = {
        "source_sha256": source, "scale_registration_sha256": registration,
        "scoped_fit_sha256": digest(OUTPUT / "fit.json"),
        "cases": cases, "pairs": pairs, "audit": counts,
        "totals": Counter(r["distinction"] for r in cases),
        "families": len({r["family"] for r in cases}), "answering_calls": 0,
    }
    # Verify category samples before freezing the extension.
    if sample:
        for kind in sorted(payload["totals"]):
            rows = [r for r in cases if r["distinction"] == kind]
            for row in sorted(rows, key=lambda r: key("exchange-review", r["case_id"]))[:3]:
                print(kind, row["question"]["text"], [
                    row["history"][i]["text"] for i in row["source_positions"]
                ], flush=True)
    else:
        write_new(path, payload)
    print(payload["totals"], "across", payload["families"], "families", counts, flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sample", action="store_true")
    main(sample=parser.parse_args().sample)
