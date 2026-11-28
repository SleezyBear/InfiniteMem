"""Replaceable steps for lexical retrieval and assembly of original evidence."""

import json
import re
import sqlite3
from dataclasses import asdict, dataclass

from .store import Message

VERSION = "fts5-bm25-dialogue-v1"
STOP_WORDS = frozenset(
    "a an am are as at be by can could did do does for from had has have how i in is it "
    "me my of on our should that the their them there these they this to was we were "
    "what when where which who why will with would you your s t".split()
)


@dataclass(frozen=True)
class RetrievalConfig:
    candidate_cap: int = 12
    top_k: int = 2
    adjacency_radius: int = 1
    reply_limit: int = 2
    max_context_chars: int = 6000

    def __post_init__(self):
        if not 1 <= self.top_k <= self.candidate_cap:
            raise ValueError("Require 1 <= top_k <= candidate_cap.")
        if min(self.adjacency_radius, self.reply_limit) < 0 or self.max_context_chars < 1:
            raise ValueError("Expansion limits must be nonnegative and context budget positive.")


@dataclass(frozen=True)
class Source:
    sequence: int
    message: Message


@dataclass(frozen=True)
class Candidate:
    source: Source
    score: float


@dataclass(frozen=True)
class Expansion:
    source: Source
    reason: str


@dataclass(frozen=True)
class Bundle:
    seed: Source
    expansions: tuple[Expansion, ...]
    limited: tuple[str, ...]


@dataclass(frozen=True)
class Retrieval:
    terms: tuple[str, ...]
    candidates: list[Candidate]
    candidate_cap_reached: bool
    bundles: list[Bundle]
    empty_reason: str | None


@dataclass(frozen=True)
class Assembly:
    evidence: list[Message]
    context_json: str
    characters: int
    utf8_bytes: int
    omitted_ids: list[str]
    over_budget: bool
    budget_excluded_seeds: list[str]


def search_terms(question: str) -> tuple[str, ...]:
    words = re.findall(r"[^\W_]+", question.lower())
    return tuple(dict.fromkeys(word for word in words if word not in STOP_WORDS))


def generate_candidates(
    db: sqlite3.Connection, terms: tuple[str, ...], cap: int
) -> tuple[list[Candidate], bool]:
    if not terms:
        return [], False
    # SQL binding and literal FTS quoting protect two different grammars.
    clauses = ['"' + term.replace('"', '""') + '"' for term in terms]
    rows = db.execute(
        """
        SELECT m.sequence, m.id, m.conversation_id, m.timestamp, m.role, m.text, m.model,
               m.reply_to, bm25(message_search)
        FROM message_search JOIN messages AS m ON m.sequence = message_search.rowid
        WHERE message_search MATCH ?
        ORDER BY bm25(message_search), m.sequence
        LIMIT ?
        """,
        (" OR ".join(clauses), cap + 1),
    ).fetchall()
    candidates = [Candidate(Source(row[0], Message(*row[1:-1])), row[-1]) for row in rows[:cap]]
    return candidates, len(rows) > cap


def select_candidates(candidates: list[Candidate], top_k: int) -> list[Candidate]:
    return candidates[:top_k]


def _sources(db: sqlite3.Connection, where: str, params: tuple) -> list[Source]:
    rows = db.execute(
        "SELECT sequence, id, conversation_id, timestamp, role, text, model, reply_to "
        "FROM messages WHERE " + where,
        params,
    )
    return [Source(row[0], Message(*row[1:])) for row in rows]


def expand_dialogue(db: sqlite3.Connection, seed: Source, config: RetrievalConfig) -> Bundle:
    message = seed.message
    parents = _sources(db, "id = ?", (message.reply_to,)) if message.reply_to else []
    children = _sources(
        db, "reply_to = ? ORDER BY sequence LIMIT ?", (message.id, config.reply_limit + 1)
    )
    replies = parents + children
    expansions = [Expansion(source, "explicit_reply") for source in replies[: config.reply_limit]]
    limited = ["reply_limit"] if len(replies) > config.reply_limit else []
    for operator, direction, reason in (
        ("<", "DESC", "adjacency_before"),
        (">", "ASC", "adjacency_after"),
    ):
        neighbors = _sources(
            db,
            f"conversation_id = ? AND sequence {operator} ? ORDER BY sequence {direction} LIMIT ?",
            (message.conversation_id, seed.sequence, config.adjacency_radius + 1),
        )
        expansions.extend(
            Expansion(source, reason) for source in neighbors[: config.adjacency_radius]
        )
        if len(neighbors) > config.adjacency_radius:
            limited.append(reason)
    return Bundle(seed, tuple(expansions), tuple(limited))


def retrieve(db: sqlite3.Connection, question: Message, config: RetrievalConfig) -> Retrieval:
    if db.execute("SELECT 1 FROM messages WHERE id = ?", (question.id,)).fetchone():
        raise ValueError("The current question must remain outside the retrieval index.")
    terms = search_terms(question.text)
    candidates, capped = generate_candidates(db, terms, config.candidate_cap)
    selected = select_candidates(candidates, config.top_k)
    bundles = [expand_dialogue(db, candidate.source, config) for candidate in selected]
    empty_reason = None if candidates else "no_lexical_matches" if terms else "no_search_terms"
    return Retrieval(terms, candidates, capped, bundles, empty_reason)


def _serialize(question: Message, sources: dict[str, Source]) -> tuple[list[Message], str]:
    evidence = [source.message for source in sorted(sources.values(), key=lambda row: row.sequence)]
    payload = {"question": asdict(question), "evidence": [asdict(message) for message in evidence]}
    return evidence, json.dumps(payload, ensure_ascii=False, separators=(",", ":"))


def assemble(question: Message, bundles: list[Bundle], max_chars: int) -> Assembly:
    accepted: dict[str, Source] = {}
    attempted: dict[str, Source] = {}
    excluded_seeds = []
    evidence, payload = _serialize(question, accepted)
    for bundle in bundles:
        sources = (bundle.seed, *(expansion.source for expansion in bundle.expansions))
        additions = {source.message.id: source for source in sources}
        attempted.update(additions)
        proposed = accepted | additions
        new_evidence, new_payload = _serialize(question, proposed)
        if len(new_payload) > max_chars:
            excluded_seeds.append(bundle.seed.message.id)
            continue
        accepted, evidence, payload = proposed, new_evidence, new_payload
    omitted = list(attempted.keys() - accepted.keys())
    omitted.sort(key=lambda source_id: attempted[source_id].sequence)
    return Assembly(
        evidence,
        payload,
        len(payload),
        len(payload.encode("utf-8")),
        omitted,
        bool(excluded_seeds) or len(payload) > max_chars,
        excluded_seeds,
    )
