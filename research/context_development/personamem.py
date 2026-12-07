"""Build PersonaMem-v1 32k preference-evidence cases.

PersonaMem is a new MIT-licensed synthetic-persona memory benchmark.  The
32k variant is used; the 128k and 1M variants share the same personas and
questions and are not independent.  Five personas are development; the other
fifteen stay sealed until a frozen candidate is opened.  The offline evidence
label is the user turn most semantically related to the question and the
annotated correct response; the live selector never sees the response.
"""

import argparse
import ast
import csv
import json
from collections import defaultdict
from hashlib import sha256
from pathlib import Path

from research.context_development.semantic_features import SemanticFeatures
from research.context_selection.data import write

ROOT = Path("datasets/personamem")
OUT = Path("outputs/context-selection-development")
DEV_PERSONAS = 5
INDEPENDENT_CASES = 120


def key(value):
    return sha256(("personamem-split:" + value).encode()).hexdigest()


def load(limit_contexts=None):
    with (ROOT / "shared_contexts_32k.jsonl").open(encoding="utf-8") as f:
        contexts = {}
        for line in f:
            contexts.update(json.loads(line))
    with (ROOT / "questions_32k.csv").open(encoding="utf-8", errors="replace") as f:
        questions = list(csv.DictReader(f))
    return contexts, questions


def split(questions):
    personas = sorted({row["persona_id"] for row in questions}, key=key)
    return set(personas[:DEV_PERSONAS]), set(personas[DEV_PERSONAS:])


def correct_text(row):
    raw = row["all_options"]
    try:
        options = json.loads(raw)
    except json.JSONDecodeError:
        options = ast.literal_eval(raw)
    index = ord(row["correct_answer"].strip("()")) - ord("a")
    return options[index]


def messages_for(context_id, items, limit):
    result = []
    for index, item in enumerate(items[:limit]):
        text = (item.get("content") or "").strip()
        if not text:
            continue
        result.append(
            {
                "id": f"personamem:{context_id}:{index}",
                "conversation_id": f"personamem:{context_id}",
                "timestamp": "",
                "role": "user" if item.get("role") == "user" else "assistant",
                "text": text,
                "model": None if item.get("role") == "user" else "speaker:second",
                "reply_to": None,
            }
        )
    return result


def cases_for(split_name, persona_set, contexts, questions, semantic, limit=None):
    selected = [row for row in questions if row["persona_id"] in persona_set]
    if limit and len(selected) > limit:
        buckets = defaultdict(list)
        for row in selected:
            buckets[row["question_type"]].append(row)
        picked = []
        per = max(1, limit // max(1, len(buckets)))
        for kind in sorted(buckets):
            group = sorted(buckets[kind], key=lambda row: key(row["question_id"]))
            picked.extend(group[:per])
        remainder = sorted(
            (row for row in selected if row not in picked),
            key=lambda row: key(row["question_id"]),
        )
        picked.extend(remainder[: max(0, limit - len(picked))])
        selected = sorted(picked, key=lambda row: key(row["question_id"]))
    cases = []
    for row in selected:
        context_id = row["shared_context_id"]
        prefix = int(row["end_index_in_shared_context"])
        history = messages_for(context_id, contexts[context_id], prefix)
        if not history:
            continue
        question = row["user_question_or_message"]
        answer = correct_text(row)
        evidence_text = question + "\n" + answer
        users = [m for m in history if m["role"] == "user"]
        if not users:
            continue
        semantic.ensure([evidence_text, *(m["text"] for m in users)])
        qv = semantic.vector(evidence_text)
        scores = [(float(semantic.vector(m["text"]) @ qv), m["id"]) for m in users]
        scores.sort(key=lambda item: (-item[0], item[1]))
        if not scores or scores[0][0] < 0.20:
            continue
        # Use the best two user turns only when they are close; the live
        # selector sees neither the answer nor this ranking.
        evidence = [scores[0][1]]
        if len(scores) > 1 and scores[0][0] - scores[1][0] < 0.03:
            evidence.append(scores[1][1])
        case_id = f"personamem:{row['question_id']}"
        cases.append(
            {
                "case_id": case_id,
                "split": split_name,
                "family": row["persona_id"],
                "cohort": "personamem-32k",
                "history": history,
                "question": {
                    "id": case_id + "-q",
                    "conversation_id": history[-1]["conversation_id"],
                    "timestamp": "",
                    "role": "user",
                    "text": question,
                    "model": None,
                    "reply_to": None,
                },
                "groups": [evidence],
                "dependencies": {},
                "distractors": [],
                "background": "",
                "tags": ["personamem", row["question_type"], row["topic"]],
                "original_quote": answer,
                "target_session": history[-1]["conversation_id"],
                "source_sessions": [history[-1]["conversation_id"]],
                "evidence_score": scores[0][0],
            }
        )
    return cases


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("split", choices=("development", "independent"))
    parser.add_argument("--limit", type=int)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    contexts, questions = load()
    development, independent = split(questions)
    names = development if args.split == "development" else independent
    semantic = SemanticFeatures(OUT / "diagnostics" / "personamem-semantic.npz")
    cases = cases_for(args.split, names, contexts, questions, semantic, args.limit)
    semantic.save()
    output = args.output or OUT / f"personamem-{args.split}.json"
    write(output, cases)
    print(args.split, len(cases), "cases", len({c["family"] for c in cases}), "personas")


if __name__ == "__main__":
    main()
