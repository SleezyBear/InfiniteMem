"""Build natural-conversation cases from the licensed LoCoMo release.

The ten conversations are split by sample id before any question content is
read: the first three are development, the remaining seven are reserved for a
single independent evaluation after the candidate and sample manifest are
frozen.  Questions use the annotated evidence dialogue ids; a context is
complete only when every annotated evidence message is present, which makes
this a collective-sufficiency test rather than a single-keyword lookup.
"""

import argparse
import hashlib
import json
from collections import defaultdict
from pathlib import Path

from research.context_selection.data import write

SOURCE = Path("datasets/locomo/locomo10.json")
OUT = Path("outputs/context-selection-development")
DEV = 3
INDEPENDENT_CASES = 120


def key(value):
    return hashlib.sha256(("locomo-split:" + value).encode()).hexdigest()


def load():
    return json.loads(SOURCE.read_text(encoding="utf-8"))


def samples(data):
    ordered = sorted(data, key=lambda c: c["sample_id"])
    development = [c["sample_id"] for c in ordered[:DEV]]
    independent = [c["sample_id"] for c in ordered[DEV:]]
    return development, independent


def messages(sample):
    conversation = sample["conversation"]
    sample_id = sample["sample_id"]
    result = []
    sessions = sorted(
        (
            (int(k.split("_")[1]), k)
            for k in conversation
            if k.startswith("session_") and isinstance(conversation[k], list)
        )
    )
    for number, session_key in sessions:
        date = conversation.get(f"{session_key}_date_time", "")
        for turn in conversation[session_key]:
            dia = turn.get("dia_id")
            if not dia:
                continue
            text = (turn.get("text") or "").strip()
            caption = (turn.get("blip_caption") or "").strip()
            if caption:
                text = f"{text} [image: {caption}]".strip()
            if not text:
                continue
            speaker = turn.get("speaker")
            first = speaker == conversation.get("speaker_a")
            result.append(
                {
                    "id": f"locomo:{sample_id}:{dia}",
                    "conversation_id": f"locomo:{sample_id}:{session_key}",
                    "timestamp": date,
                    "role": "user" if first else "assistant",
                    "text": text,
                    "model": None if first else "speaker:second",
                    "reply_to": None,
                }
            )
    return result


def cases_for(conversation, split):
    history = messages(conversation)
    originals = {m["id"]: m for m in history}
    candidates = []
    for index, qa in enumerate(conversation.get("qa", ())):
        evidence = [f"locomo:{conversation['sample_id']}:{dia}" for dia in qa.get("evidence", ())]
        evidence = [e for e in evidence if e in originals]
        if not evidence:
            continue
        category = qa.get("category")
        case_id = f"locomo:{conversation['sample_id']}:q{index}"
        candidates.append(
            {
                "case_id": case_id,
                "split": split,
                "family": conversation["sample_id"],
                "cohort": "locomo-qa",
                "history": history,
                "question": {
                    "id": case_id + "-q",
                    "conversation_id": history[-1]["conversation_id"],
                    "timestamp": "",
                    "role": "user",
                    "text": qa["question"],
                    "model": None,
                    "reply_to": None,
                },
                "groups": [[item] for item in evidence],
                "distractors": [],
                "background": "",
                "tags": ["locomo", f"category-{category}"],
                "original_quote": qa.get("answer"),
                "target_session": history[-1]["conversation_id"],
                "source_sessions": sorted({m["conversation_id"] for m in history}),
                "locomo_category": category,
            }
        )
    return candidates


def sample_cases(cases, limit):
    """Deterministic category-stratified sample; selection ignores content."""
    if not limit or len(cases) <= limit:
        return sorted(cases, key=lambda c: key(c["case_id"]))
    buckets = defaultdict(list)
    for case in cases:
        buckets[case.get("locomo_category")].append(case)
    picked = []
    per = max(1, limit // max(1, len(buckets)))
    for category in sorted(buckets, key=str):
        group = sorted(buckets[category], key=lambda c: key(c["case_id"]))
        picked.extend(group[:per])
    remainder = sorted((c for c in cases if c not in picked), key=lambda c: key(c["case_id"]))
    picked.extend(remainder[: max(0, limit - len(picked))])
    return sorted(picked, key=lambda c: key(c["case_id"]))


def manifest(data, selected):
    development, independent = samples(data)
    return {
        "source": str(SOURCE),
        "license": "CC-BY-NC-4.0",
        "split": {
            "development": development,
            "independent": independent,
        },
        "independent_case_limit": INDEPENDENT_CASES,
        "selected": {
            split: sorted({case["case_id"] for case in cases}) for split, cases in selected.items()
        },
        "answering_calls": 0,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("split", choices=("development", "independent"))
    parser.add_argument("--limit", type=int)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--manifest", type=Path)
    args = parser.parse_args()
    data = load()
    development, independent = samples(data)
    names = development if args.split == "development" else independent
    limit = args.limit
    if args.split == "independent" and limit is None:
        limit = INDEPENDENT_CASES
    selected = []
    for conversation in data:
        if conversation["sample_id"] in names:
            selected.extend(cases_for(conversation, args.split))
    selected = sample_cases(selected, limit)
    output = args.output or OUT / f"locomo-{args.split}.json"
    write(output, selected)
    if args.manifest:
        existing = {}
        if args.manifest.exists():
            existing = json.loads(args.manifest.read_text(encoding="utf-8"))
        payload = manifest(data, {args.split: selected})
        if existing:
            payload["selected"] = existing.get("selected", {}) | payload["selected"]
        write(args.manifest, payload)
    print(args.split, len(selected), "cases", output, flush=True)


if __name__ == "__main__":
    main()
