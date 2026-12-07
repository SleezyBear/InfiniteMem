"""Build family-separated HaluMem naturalistic memory-selection cases.

HaluMem is used for evaluation only (CC BY-NC-ND).  Five users are development;
the remaining users stay sealed until a candidate is frozen.  Evidence memory
points are mapped to the best source dialogue turn in the same user history
using lexical containment; questions whose evidence cannot be mapped are
dropped rather than guessed.
"""

import argparse
import json
import re
from collections import defaultdict
from hashlib import sha256
from pathlib import Path

from research.context_selection.data import write

SOURCE = Path("datasets/halumem/HaluMem-Medium.jsonl")
OUT = Path("outputs/context-selection-development")
DEV_USERS = 5
INDEPENDENT_CASES = 120


def key(value):
    return sha256(("halumem-split:" + value).encode()).hexdigest()


def tokens(text):
    return set(re.findall(r"[a-z0-9']+", text.casefold()))


def load():
    with SOURCE.open(encoding="utf-8") as f:
        return [json.loads(line) for line in f]


def split_users(data):
    ordered = sorted(data, key=lambda row: key(row["uuid"]))
    return [row["uuid"] for row in ordered[:DEV_USERS]], [
        row["uuid"] for row in ordered[DEV_USERS:]
    ]


def sessions(user):
    result = []
    for index, session in enumerate(user["sessions"]):
        messages = []
        for turn_index, turn in enumerate(session.get("dialogue", ())):
            text = (turn.get("content") or "").strip()
            if not text:
                continue
            messages.append(
                {
                    "id": f"halumem:{user['uuid']}:s{index}:t{turn_index}",
                    "conversation_id": f"halumem:{user['uuid']}:s{index}",
                    "timestamp": turn.get("timestamp") or session.get("start_time", ""),
                    "role": "user" if turn.get("role") == "user" else "assistant",
                    "text": text,
                    "model": None if turn.get("role") == "user" else "speaker:second",
                    "reply_to": None,
                }
            )
        result.append((index, session, messages))
    return result


def map_evidence(evidence, messages, answer):
    """Return the single best source turn for a memory point, or None."""
    wanted = tokens(evidence.get("memory_content", ""))
    if not wanted:
        return None
    best = None
    for message in messages:
        have = tokens(message["text"])
        overlap = len(wanted & have) / max(1, len(wanted))
        answer_overlap = len(tokens(str(answer)) & have) / max(1, len(tokens(str(answer))))
        score = overlap + 0.5 * answer_overlap
        if best is None or score > best[0]:
            best = (score, message)
    if best is None or best[0] < 0.5:
        return None
    return best[1]


def map_alternatives(evidence, messages, answer):
    """Return user-preferring alternative source turns for one memory point."""
    wanted = tokens(evidence.get("memory_content", ""))
    if not wanted:
        return []
    scored = []
    for message in messages:
        have = tokens(message["text"])
        overlap = len(wanted & have) / max(1, len(wanted))
        answer_overlap = len(tokens(str(answer)) & have) / max(1, len(tokens(str(answer))))
        score = overlap + 0.5 * answer_overlap
        if score >= 0.5:
            scored.append((score + (0.05 if message["role"] == "user" else 0.0), message["id"]))
    scored.sort(key=lambda item: (-item[0], item[1]))
    return [mid for _, mid in scored[:3]]


def cases_for(user, split, max_session=None, alternatives=False):
    ordered = sessions(user)
    history = []
    candidates = []
    for session_index, session, messages in ordered:
        if max_session is not None and session_index > max_session:
            break
        history.extend(messages)
        for question_index, question in enumerate(session.get("questions", ())):
            evidence = question.get("evidence") or ()
            if not evidence:
                continue
            groups = []
            for item in evidence:
                if alternatives:
                    choices = map_alternatives(item, history, question.get("answer", ""))
                    if not choices:
                        break
                    groups.append(choices)
                else:
                    message = map_evidence(item, history, question.get("answer", ""))
                    if message is None:
                        break
                    groups.append([message["id"]])
            if len(groups) != len(evidence):
                continue
            dependencies = {}
            case_id = (
                f"halumem:{user['uuid']}:s{session_index}:q{question_index}:"
                f"{question.get('question', '')[:24]}"
            )
            candidates.append(
                {
                    "case_id": case_id,
                    "split": split,
                    "family": user["uuid"],
                    "cohort": "halumem",
                    "history": list(history),
                    "question": {
                        "id": case_id + "-q",
                        "conversation_id": messages[0]["conversation_id"] if messages else "",
                        "timestamp": session.get("start_time", ""),
                        "role": "user",
                        "text": question["question"],
                        "model": None,
                        "reply_to": None,
                    },
                    "groups": groups,
                    "dependencies": dependencies,
                    "distractors": [],
                    "background": "",
                    "tags": ["halumem", question.get("question_type", "unknown")],
                    "original_quote": question.get("answer", ""),
                    "target_session": messages[0]["conversation_id"] if messages else "",
                    "source_sessions": sorted({m["conversation_id"] for m in history}),
                }
            )
    return candidates


def sample(cases, limit):
    if not limit or len(cases) <= limit:
        return sorted(cases, key=lambda c: key(c["case_id"]))
    buckets = defaultdict(list)
    for case in cases:
        buckets[case["tags"][-1]].append(case)
    picked = []
    per = max(1, limit // max(1, len(buckets)))
    for tag in sorted(buckets):
        group = sorted(buckets[tag], key=lambda c: key(c["case_id"]))
        picked.extend(group[:per])
    remainder = sorted((c for c in cases if c not in picked), key=lambda c: key(c["case_id"]))
    picked.extend(remainder[: max(0, limit - len(picked))])
    return sorted(picked, key=lambda c: key(c["case_id"]))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("split", choices=("development", "independent"))
    parser.add_argument("--limit", type=int)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--max-session", type=int)
    parser.add_argument("--alternatives", action="store_true")
    args = parser.parse_args()
    data = load()
    dev, independent = split_users(data)
    names = set(dev if args.split == "development" else independent)
    cases = []
    for user in data:
        if user["uuid"] in names:
            cases.extend(cases_for(user, args.split, args.max_session, args.alternatives))
    limit = args.limit
    if args.split == "independent" and limit is None:
        limit = INDEPENDENT_CASES
    selected = sample(cases, limit)
    output = args.output or OUT / f"halumem-{args.split}.json"
    write(output, selected)
    print(args.split, len(selected), "cases", len({c["family"] for c in selected}), "users")


if __name__ == "__main__":
    main()
