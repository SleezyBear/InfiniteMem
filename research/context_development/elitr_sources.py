"""Source-only adapter for the author-released ELITR-Bench QA and original meetings."""

import json
import re
from collections import Counter, defaultdict, deque
from hashlib import sha256
from pathlib import PurePosixPath
from zipfile import ZipFile

from llm_memory_lab.memory import Source, _serialize
from llm_memory_lab.store import Message

from .validate_qaconv import normalized

SPLITS = ("dev", "test2")
SPEAKER = re.compile(r"^\s*\((PERSON\d+)\)[ \t]*(.*)$")
VIEWED_EXAMPLE = normalized(
    "What is challenging about testing the demo system at the students firm fair?"
)


def dialogue_acts(transcript, family):
    lines = transcript.splitlines()
    first = next((m[1] for line in lines if (m := SPEAKER.fullmatch(line))), None)
    speaker = None
    utterances = []
    for number, line in enumerate(lines, 1):
        if not line.strip():
            continue
        marked = SPEAKER.fullmatch(line)
        if marked:
            speaker, line = marked.groups()
        if not line.strip():
            continue
        owner = speaker or "unattributed"
        utterances.append({
            "id": f"{family}:L{number}", "conversation_id": family, "timestamp": "",
            "role": "user" if first is None or speaker == first else "assistant",
            "text": f"{owner}: {line}", "model": None if first is None or speaker == first
            else f"human speaker: {owner}", "reply_to": None,
        })
    return utterances


def only(items, description):
    if len(items) != 1:
        raise ValueError(f"Expected one {description}; found {len(items)}")
    return items[0]


def author_questions(archive):
    for split in SPLITS:
        basename = f"elitr-bench-qa_{split}.json"
        member = only([n for n in archive.namelist() if PurePosixPath(n).name == basename],
                      basename)
        split_data = json.loads(archive.read(member, pwd=b"utter").decode("utf-8-sig"))
        if split_data["split"] != split:
            raise ValueError(f"Author split does not match {basename}")
        for meeting in split_data["meetings"]:
            yield split, PurePosixPath(meeting["id"]).stem, meeting["questions"]


def author_transcript(archive, meeting, split):
    regular = [
        n for n in archive.namelist()
        if not n.endswith("/") and PurePosixPath(n).parent.name == meeting
        and split in PurePosixPath(n).parent.parts
        and PurePosixPath(n).name.startswith("transcript_MAN")
        and PurePosixPath(n).suffix == ".txt"
    ]
    if len(regular) != 1:
        return None
    member = regular[0]
    return member, archive.read(member).decode("utf-8-sig")


def outside_both_allowances(history, capacity):
    messages = [Message(**row) for row in history]
    sources = {m.id: Source(i, m) for i, m in enumerate(messages, 1)}
    query = Message("elitr:size-probe", messages[0].conversation_id, "", "user", "")
    return len(_serialize(query, sources)[1]) > 6000 and (
        capacity.exact(query, sources, sources) > capacity.limit
    )


def balanced_order(candidates):
    """Read the author's several-passage stratum first and rotate meetings within each stratum."""
    strata = defaultdict(lambda: defaultdict(list))
    for candidate in candidates:
        key = candidate["answer_position"] != "S"
        strata[key][candidate["family"]].append(candidate)
    for key in sorted(strata):
        queues = [
            deque(sorted(strata[key][family], key=lambda c: sha256(c["case_id"].encode()).digest()))
            for family in sorted(strata[key], key=lambda value: sha256(value.encode()).digest())
        ]
        while any(queues):
            for queue in queues:
                if queue:
                    yield queue.popleft()


def source_review(question_bundle, transcript_bundle, capacity):
    """Discover stable source identities and question order before policy scoring."""
    candidates, histories, totals = [], {}, Counter()
    with ZipFile(question_bundle) as questions, ZipFile(transcript_bundle) as transcripts:
        for split, meeting, entries in author_questions(questions):
            family = f"elitr:{meeting}"
            totals["author_questions"] += len(entries)
            published = author_transcript(transcripts, meeting, split)
            if published is None:
                totals["unresolved_original_transcript"] += len(entries)
                continue
            member, original = published
            history = dialogue_acts(original, family)
            if not history or not outside_both_allowances(history, capacity):
                totals["history_within_an_allowance"] += len(entries)
                continue
            if family in histories:
                raise ValueError(f"Source meeting repeated across splits: {meeting}")
            histories[family] = {"member": member, "originals": history, "split": split}
            for row in entries:
                q = row["question"].strip()
                answer = row["groundtruth-answer"].strip()
                if not normalized(q) or not normalized(answer):
                    totals["empty_question_or_answer"] += 1
                    continue
                if normalized(q) == VIEWED_EXAMPLE:
                    totals["previously_viewed_examples"] += 1
                    continue
                position = row["answer-position"].strip().upper()
                if position not in {"B", "M", "E", "S"}:
                    raise ValueError(f"Unknown author answer position: {position}")
                candidates.append({
                    "case_id": f"{family}:{row['id']}", "family": family,
                    "question": q, "answer": answer, "answer_position": position,
                    "source_split": split, "question_type": row["question-type"],
                })
    if len({c["case_id"] for c in candidates}) != len(candidates):
        raise ValueError("Duplicate authored question IDs")
    totals["eligible_for_review"] = len(candidates)
    totals["histories"] = len(histories)
    return list(balanced_order(candidates)), histories, totals


def reviewed_cases(candidates, histories, reviews, target=120):
    """Materialize the next eligible source-reviewed items in the registered order."""
    cases, used = [], set()
    original_ids = {family: {m["id"] for m in history["originals"]}
                    for family, history in histories.items()}
    for item in candidates:
        prompt = normalized(item["question"])
        if prompt in used:
            continue
        identity, family = item["case_id"], item["family"]
        annotated = reviews.get(identity)
        if not annotated or not annotated.get("reason", "").strip():
            raise ValueError(f"Missing source-only review for {identity}")
        groups = annotated["groups"]
        if not groups:
            continue
        if any(not group or not set(group) <= original_ids[family] for group in groups):
            raise ValueError(f"Invalid source obligation for {identity}")
        cases.append({
            "case_id": identity, "family": family, "history": histories[family]["originals"],
            "alternatives": groups, "category": item["answer_position"],
            "source_split": item["source_split"],
            "question": {"id": identity, "conversation_id": family, "timestamp": "",
                         "role": "user", "text": item["question"]},
        })
        used.add(prompt)
        if len(cases) == target:
            return cases
    raise ValueError(f"Only {len(cases)} original-evidence reviews qualify for {target} cases")
