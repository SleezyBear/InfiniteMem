"""Pinned external datasets and the boundary between source turns and annotations."""

import json
import re
from collections import defaultdict
from dataclasses import dataclass
from datetime import datetime
from hashlib import file_digest, sha256
from pathlib import Path
from time import perf_counter_ns
from typing import Iterator, Protocol

from .store import Message, MessageStore

SPLIT_VERSION = "external-v1-20261129"
LOCOMO_CATEGORIES = {
    1: "multi-hop",
    2: "temporal",
    3: "open-domain",
    4: "single-hop",
    5: "adversarial",
}
PARTITIONS = ("development", "reserved")
SESSION = re.compile(r"session_(\d+)\Z")
DIALOGUE_ID = re.compile(r"D\d+:\d+\Z")
VISUAL_TERMS = re.compile(r"\b(?:photos?|photographs?|pictures?|images?|pictured|colou?r)\b", re.I)
VISIBLE_ONLY = re.compile(
    r"\b(?:what (?:is|was) (?:shown|pictured|visible)|what colou?r|look(?:s|ed)? like)\b", re.I
)
MEDIA_PLACEHOLDER = re.compile(r"\s*(?:\[?(?:image|photo|picture)\]?|<image>)?\s*\Z", re.I)


class ExternalStore(MessageStore):
    """Offline source schema for named peers and assistants of unreported model identity."""

    _ROLE_CHECK = "role IN ('user', 'assistant') OR role GLOB 'speaker:?*'"
    _MODEL_CHECK = "role = 'assistant' OR model IS NULL"

    def _start_answer(self, user_message: Message) -> None:
        raise ValueError("External benchmark stores are for retrieval-only evaluation.")


@dataclass(frozen=True)
class OriginalTurn:
    session_id: str
    session_position: int
    turn_position: int
    dialogue_id: str | None = None


@dataclass(frozen=True)
class Labels:
    original_question: str
    category: str
    category_id: int | None = None
    answer: object = None
    cohort: str = "text"
    abstention: bool = False
    adversarial: bool = False
    turn_ids: frozenset[str] = frozenset()
    session_ids: frozenset[str] = frozenset()
    turn_uncertain: bool = False
    session_unresolved: tuple[str, ...] = ()
    unresolved: tuple[str, ...] = ()
    malformed: tuple[str, ...] = ()
    ambiguous: tuple[str, ...] = ()
    raw_evidence: tuple[str, ...] = ()


@dataclass(frozen=True)
class Case:
    question: Message
    labels: Labels


@dataclass
class History:
    key: str
    partition: str
    messages: list[Message]
    original_turns: dict[str, OriginalTurn]
    cases: list[Case]
    audit: dict
    parsing_ms: float = 0
    adaptation_ms: float = 0


class Adapter(Protocol):
    parsing_ms: float

    def plan(self) -> dict: ...

    def histories(self, plan: dict, partition: str) -> Iterator[History]: ...


def opaque(*fields: str | int) -> str:
    return sha256(json.dumps(fields, separators=(",", ":")).encode()).hexdigest()[:32]


def stable_rank(key: str) -> str:
    return opaque(SPLIT_VERSION, key)


def timed_rows(path: Path):
    rows = stream_json_array(path)
    while True:
        start = perf_counter_ns()
        try:
            row = next(rows)
        except StopIteration:
            return
        yield row, (perf_counter_ns() - start) / 1e6


def stream_json_array(path: Path) -> Iterator[dict]:
    """Decode one array element at a time, without a dataset-sized allocation."""
    decoder = json.JSONDecoder()
    with path.open(encoding="utf-8-sig") as source:
        text = ""
        cursor = 0
        eof = False

        def fill():
            nonlocal text, cursor, eof
            part = source.read(1 << 20)
            text, cursor, eof = text[cursor:] + part, 0, not part

        def next_nonspace() -> str:
            nonlocal cursor
            while True:
                while cursor < len(text) and text[cursor] in " \n\r\t":
                    cursor += 1
                if cursor < len(text) or eof:
                    return text[cursor : cursor + 1]
                fill()

        if next_nonspace() != "[":
            raise ValueError("Expected a JSON array.")
        cursor += 1
        if next_nonspace() != "]":
            while True:
                while True:
                    try:
                        row, cursor = decoder.raw_decode(text, cursor)
                        break
                    except json.JSONDecodeError:
                        if eof:
                            raise
                        fill()
                if not isinstance(row, dict):
                    raise ValueError("Expected a JSON object in the array.")
                yield row
                sep = next_nonspace()
                if sep == "]":
                    break
                if sep != ",":
                    raise ValueError("Expected a JSON array delimiter.")
                cursor += 1
                next_nonspace()
        cursor += 1
        if next_nonspace():
            raise ValueError("Unexpected data after the JSON array.")


def pinned_file(dataset: str, name: str) -> tuple[Path, dict]:
    manifest = json.loads(Path("docs/datasets.manifest.json").read_text(encoding="utf-8"))
    entry = next(
        (
            file
            for row in manifest["datasets"]
            if row["id"] == dataset
            for file in row["files"]
            if Path(file["path"]).name == name and file["status"] == "downloaded"
        ),
        None,
    )
    if entry is None:
        raise ValueError(f"No acquired pin for {dataset}/{name}.")
    path = Path(entry["path"])
    if not path.is_file() or path.stat().st_size != entry["bytes"]:
        raise ValueError(f"Wrong size or missing local dataset {path}.")
    with path.open("rb") as source:
        if file_digest(source, "sha256").hexdigest() != entry["sha256"]:
            raise ValueError(f"Checksum mismatch for {path}.")
    return path, {key: entry[key] for key in ("path", "url", "source_revision", "sha256", "bytes")}


def longmem_plan(rows: Iterator[dict]) -> dict:
    groups = defaultdict(list)
    for row in rows:
        identity = row["question_id"]
        groups[identity.removesuffix("_abs")].append(
            (identity, row["question_type"], identity.endswith("_abs"))
        )
    strata = defaultdict(list)
    for key, members in groups.items():
        strata[tuple(sorted({m[1] for m in members}))].append(key)
    development = set()
    for keys in strata.values():
        # Assign whole related ID groups, with about one fifth of each category to development.
        ordered = sorted(keys, key=stable_rank)
        count = max(1, min(len(keys) - 1, round(len(keys) / 5))) if len(keys) > 1 else 0
        development.update(ordered[:count])
    plan = {}
    for group, members in groups.items():
        split = "development" if group in development else "reserved"
        for identity, category, abstention in members:
            if identity in plan:
                raise ValueError("Duplicate LongMemEval question ID.")
            plan[identity] = {"partition": split, "category": category, "abstention": abstention}
    return plan


def _long_date(value: str):
    try:
        return datetime.strptime(value, "%Y/%m/%d (%a) %H:%M")
    except (TypeError, ValueError):
        return None


def longmem_history(row: dict, position: int, partition: str) -> History:
    root = opaque("longmem", position)
    dates, session_ids, sessions = (
        row["haystack_dates"],
        row["haystack_session_ids"],
        row["haystack_sessions"],
    )
    if len(dates) != len(sessions) or len(session_ids) != len(sessions):
        raise ValueError("Misaligned LongMemEval history arrays.")
    instants = list(map(_long_date, dates))
    qtime = _long_date(row["question_date"])
    ordered = list(range(len(sessions)))
    if all(t is not None for t in instants):
        ordered.sort(key=instants.__getitem__)
    messages = []
    original = {}
    turns = set()
    available_sessions = set()
    future_turns = 0
    future_sessions = []
    for index in ordered:
        stamp = instants[index]
        sid = session_ids[index]
        if stamp and qtime and stamp > qtime:
            marked = sum(t.get("has_answer") is True for t in sessions[index])
            future_turns += marked
            future_sessions.append(
                {
                    "session_id": sid,
                    "position": index,
                    "date": dates[index],
                    "turns": len(sessions[index]),
                    "annotated_turns": marked,
                }
            )
            continue
        available_sessions.add(sid)
        thread = opaque(root, "session", index)
        for turn, item in enumerate(sessions[index]):
            mid = opaque(thread, turn)
            messages.append(Message(mid, thread, dates[index] or "", item["role"], item["content"]))
            original[mid] = OriginalTurn(sid, index, turn)
            if item.get("has_answer") is True:
                turns.add(mid)
    expected_sessions = frozenset(row["answer_session_ids"])
    labels = Labels(
        row["question_id"],
        row["question_type"],
        answer=row.get("answer"),
        abstention=row["question_id"].endswith("_abs"),
        turn_ids=frozenset(turns),
        session_ids=expected_sessions,
        turn_uncertain=bool(future_turns),
        session_unresolved=tuple(sorted(expected_sessions - available_sessions)),
    )
    return History(
        root,
        partition,
        messages,
        original,
        [
            Case(
                Message(
                    opaque(root, "query"), root, row["question_date"] or "", "user", row["question"]
                ),
                labels,
            )
        ],
        {
            "sessions_in_release": len(sessions),
            "repeated_session_occurrences": len(session_ids) - len(set(session_ids)),
            "future_sessions_excluded": len(future_sessions),
            "future_occurrences": future_sessions,
            "future_annotated_turns": future_turns,
            "unknown_session_dates": sum(t is None for t in instants),
            "unknown_question_date": int(qtime is None),
            "session_order_resequenced": int(ordered != list(range(len(sessions)))),
            "original_turns_in_release": sum(map(len, sessions)),
        },
    )


class LongMemEval:
    def __init__(self, path: Path, oracle: Path):
        self.path, self.oracle = path, oracle

    def plan(self) -> dict:
        self.question_signatures = {}
        self.question_dates = {}

        def questions():
            for row in stream_json_array(self.oracle):
                self.question_signatures[row["question_id"]] = self._signature(row)
                self.question_dates[row["question_id"]] = row.get("question_date")
                yield row

        plan = longmem_plan(questions())
        if len(plan) != 500:
            raise ValueError("The pinned Oracle must have 500 distinct questions.")
        return plan

    @staticmethod
    def _signature(row: dict) -> str:
        return opaque(row["question"], row["question_type"])

    def histories(self, plan: dict, partition: str) -> Iterator[History]:
        self.parsing_ms = 0.0
        yield from self._histories(plan, partition)

    def scheduled_histories(self, plan: dict, partition: str, first: set[str]) -> Iterator[History]:
        self.parsing_ms = 0.0
        yield from self._histories(plan, partition, first, True)
        yield from self._histories(plan, partition, first, False)

    def _histories(self, plan, partition, priority=frozenset(), first=False):
        seen = set()
        for ordinal, (row, parsing_ms) in enumerate(timed_rows(self.path)):
            self.parsing_ms += parsing_ms
            identity = row["question_id"]
            if identity in seen or self.question_signatures.get(identity) != self._signature(row):
                raise ValueError(
                    "LongMemEval variant differs from the pinned Oracle question plan."
                )
            seen.add(identity)
            split = plan[identity]["partition"]
            if (partition == "all" or partition == split) and ((identity in priority) == first):
                start = perf_counter_ns()
                history = longmem_history(row, ordinal, split)
                history.audit["question_date_differs_from_oracle"] = int(
                    row.get("question_date") != self.question_dates[identity]
                )
                history.parsing_ms = parsing_ms
                history.adaptation_ms = (perf_counter_ns() - start) / 1e6
                yield history
        if seen != plan.keys():
            raise ValueError("LongMemEval variant is missing paired questions.")


def _refs(raw: list) -> tuple[set[str], tuple[str, ...]]:
    refs = set()
    malformed = []
    for group in raw:
        tokens = re.split(r"[;,\s]+", group.strip()) if isinstance(group, str) else []
        if not tokens:
            malformed.append(str(group))
        for token in tokens:
            if DIALOGUE_ID.fullmatch(token):
                refs.add(token)
            else:
                malformed.append(token)
    return refs, tuple(malformed)


def _media(text: str, evidence: list[tuple[bool, str]]) -> str:
    if not evidence:
        return "unclassified"
    if not any(has_media for has_media, _ in evidence):
        return "text"
    if VISIBLE_ONLY.search(text) and all(
        has_media and MEDIA_PLACEHOLDER.fullmatch(source) for has_media, source in evidence
    ):
        return "visual_required"
    if (
        not VISUAL_TERMS.search(text)
        and not VISIBLE_ONLY.search(text)
        and all(not MEDIA_PLACEHOLDER.fullmatch(source) for _, source in evidence)
    ):
        return "media_text_possible"
    return "media_uncertain"


def locomo_history(row: dict, ordinal: int, partition: str) -> History:
    root = opaque("locomo", ordinal)
    conversation = row["conversation"]
    sessions = sorted(
        ((int(match[1]), key) for key in conversation if (match := SESSION.fullmatch(key))),
    )
    original = {}
    messages = []
    ids = defaultdict(list)
    media = {}
    for session_index, key in sessions:
        thread = opaque(root, "session", session_index)
        for turn, item in enumerate(conversation[key]):
            mid = opaque(thread, turn)
            text = item["text"]
            messages.append(
                Message(
                    mid,
                    thread,
                    conversation.get(f"{key}_date_time") or "",
                    f"speaker:{item['speaker']}",
                    text,
                )
            )
            reference = item["dia_id"]
            original[mid] = OriginalTurn(key, session_index, turn, reference)
            ids[reference].append(mid)
            media[mid] = (bool(item.get("img_url") or item.get("blip_caption")), text)
    cases = []
    for index, item in enumerate(row["qa"]):
        refs, malformed = _refs(item.get("evidence", []))
        missing = tuple(sorted(ref for ref in refs if ref not in ids))
        ambiguous = tuple(sorted(ref for ref in refs if len(ids.get(ref, [])) > 1))
        turn_ids = frozenset(ids[ref][0] for ref in refs - set(missing) - set(ambiguous))
        labels = Labels(
            f"{ordinal}:{index}",
            LOCOMO_CATEGORIES[item["category"]],
            item["category"],
            item.get("answer", item.get("adversarial_answer")),
            _media(item["question"], [media[mid] for mid in turn_ids]),
            adversarial=item["category"] == 5,
            turn_ids=turn_ids,
            unresolved=missing,
            malformed=malformed,
            ambiguous=ambiguous,
            raw_evidence=tuple(map(str, item.get("evidence", []))),
        )
        cases.append(
            Case(Message(opaque(root, "query", index), root, "", "user", item["question"]), labels)
        )
    return History(
        root,
        partition,
        messages,
        original,
        cases,
        {
            "sessions_in_release": len(sessions),
            "conversation_number": ordinal + 1,
            "media_turns": sum(flag for flag, _ in media.values()),
            "source_conversation_id": row.get("sample_id"),
        },
    )


class LoCoMo:
    def __init__(self, path: Path):
        self.path = path

    def plan(self) -> dict:
        counts = {str(i): len(row["qa"]) for i, row in enumerate(stream_json_array(self.path))}
        if len(counts) != 10 or sum(counts.values()) != 1986:
            raise ValueError("Unexpected size for pinned LoCoMo10.")
        dev = set(sorted(counts, key=stable_rank)[:3])
        return {
            key: {"partition": "development" if key in dev else "reserved", "question_count": count}
            for key, count in counts.items()
        }

    def histories(self, plan: dict, partition: str) -> Iterator[History]:
        self.parsing_ms = 0.0
        for index, (row, parsing_ms) in enumerate(timed_rows(self.path)):
            self.parsing_ms += parsing_ms
            split = plan[str(index)]["partition"]
            if partition == "all" or partition == split:
                start = perf_counter_ns()
                history = locomo_history(row, index, split)
                history.parsing_ms = parsing_ms
                history.adaptation_ms = (perf_counter_ns() - start) / 1e6
                yield history
