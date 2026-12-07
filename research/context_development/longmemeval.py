"""Build LongMemEval development cases with turn-level source evidence.

LongMemEval is used as a development population only; the project has used it
in earlier retrieval work, so it is never treated as untouched independent
validation.  Witness groups come from the answer sessions and their
`has_answer` turn flags.
"""

import argparse
import json
from collections import defaultdict
from hashlib import sha256
from pathlib import Path

from research.context_selection.data import write

SOURCE = Path("datasets/longmemeval/longmemeval_s_cleaned.json")
OUT = Path("outputs/context-selection-development")
LIMIT = 80


def key(value):
    return sha256(("longmemeval-dev:" + value).encode()).hexdigest()


def samples(data, limit=LIMIT):
    buckets = defaultdict(list)
    for row in data:
        buckets[row["question_type"]].append(row)
    picked = []
    per = max(1, limit // max(1, len(buckets)))
    for kind in sorted(buckets):
        group = sorted(buckets[kind], key=lambda row: key(row["question_id"]))
        picked.extend(group[:per])
    remainder = sorted(
        (row for row in data if row not in picked), key=lambda row: key(row["question_id"])
    )
    picked.extend(remainder[: max(0, limit - len(picked))])
    return sorted(picked, key=lambda row: key(row["question_id"]))


def cases_for(row, split="development"):
    qid = row["question_id"]
    history = []
    answer_ids = set(row.get("answer_session_ids", ()))
    answer_turns = []
    for index, (session, date) in enumerate(
        zip(row["haystack_sessions"], row["haystack_dates"], strict=True)
    ):
        session_id = f"longmemeval:{qid}:s{index}"
        hits = []
        for turn_index, turn in enumerate(session):
            text = (turn.get("content") or "").strip()
            if not text:
                continue
            message_id = f"{session_id}:t{turn_index}"
            history.append(
                {
                    "id": message_id,
                    "conversation_id": session_id,
                    "timestamp": date,
                    "role": "user" if turn.get("role") == "user" else "assistant",
                    "text": text,
                    "model": None if turn.get("role") == "user" else "speaker:second",
                    "reply_to": None,
                }
            )
            if turn.get("has_answer"):
                hits.append(message_id)
        session_source = row["haystack_session_ids"][index]
        if session_source in answer_ids:
            if not hits:
                hits = [m["id"] for m in history if m["conversation_id"] == session_id][-1:]
            answer_turns.extend(hits)
    if not answer_turns:
        return None
    primary = answer_turns[0]
    dependencies = {primary: answer_turns[1:]}
    question = {
        "id": f"longmemeval:{qid}-q",
        "conversation_id": history[-1]["conversation_id"] if history else "",
        "timestamp": row.get("question_date", ""),
        "role": "user",
        "text": row["question"],
        "model": None,
        "reply_to": None,
    }
    return {
        "case_id": f"longmemeval:{qid}",
        "split": split,
        "family": qid,
        "cohort": "longmemeval",
        "history": history,
        "question": question,
        "groups": [[primary]],
        "dependencies": dependencies,
        "distractors": [],
        "background": "",
        "tags": ["longmemeval", row["question_type"]],
        "original_quote": row.get("answer", ""),
        "target_session": question["conversation_id"],
        "source_sessions": sorted({m["conversation_id"] for m in history}),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--limit", type=int, default=LIMIT)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    data = json.loads(SOURCE.read_text(encoding="utf-8"))
    cases = []
    for row in samples(data, args.limit):
        case = cases_for(row)
        if case is not None:
            cases.append(case)
    output = args.output or OUT / "longmemeval-development.json"
    write(output, cases)
    print(len(cases), "cases", output)


if __name__ == "__main__":
    main()
