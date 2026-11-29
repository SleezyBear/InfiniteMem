"""Replaceable steps for lexical retrieval and assembly of original evidence."""

import json
import re
import sqlite3
from dataclasses import asdict, dataclass
from itertools import groupby
from time import perf_counter_ns

from .store import Message

VERSION = "fts5-bm25-dialogue-v1"
ANCHOR_VERSION = "fts5-bm25-surface-anchor-v1"
GRAPH_POLICY = "associative-v1"
SEMANTIC_POLICY = "semantic-v1"
COMBINED_POLICY = "combined-v1"
PROTECTED_POLICY = "combined-bm25-protected-v1"
BROAD_GRAPH_EXPERIMENT = "broad-graph-breadth-v1"
ADDITIVE_EXPERIMENT = "combined-additive-breadth-v1"
OFFLINE_BREADTH = (BROAD_GRAPH_EXPERIMENT, ADDITIVE_EXPERIMENT)
ADJACENCY_CONTROL = "anchors-adjacency-control-v1"
SEMANTIC_CONTROL = "semantic-adjacency-control-v1"
POLICIES = (
    VERSION,
    ANCHOR_VERSION,
    GRAPH_POLICY,
    SEMANTIC_POLICY,
    COMBINED_POLICY,
    ADJACENCY_CONTROL,
    SEMANTIC_CONTROL,
    PROTECTED_POLICY,
)
GRAPH_POLICIES = (GRAPH_POLICY, COMBINED_POLICY, PROTECTED_POLICY, *OFFLINE_BREADTH)
SEMANTIC_POLICIES = (
    SEMANTIC_POLICY,
    COMBINED_POLICY,
    SEMANTIC_CONTROL,
    PROTECTED_POLICY,
    ADDITIVE_EXPERIMENT,
)
ANCHOR_LIMIT = 2
ANCHOR_CANDIDATE_CAP = 4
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
    policy: str = VERSION

    def __post_init__(self):
        if not 1 <= self.top_k <= self.candidate_cap:
            raise ValueError("Require 1 <= top_k <= candidate_cap.")
        if min(self.adjacency_radius, self.reply_limit) < 0 or self.max_context_chars < 1:
            raise ValueError("Expansion limits must be nonnegative and context budget positive.")
        if self.policy not in (*POLICIES, *OFFLINE_BREADTH):
            raise ValueError("Unknown retrieval policy.")
        if self.policy == PROTECTED_POLICY and (self.top_k > 2 or self.max_context_chars > 6000):
            raise ValueError("Protected Combined allows at most two seeds and 6,000 characters.")
        if self.policy in OFFLINE_BREADTH and (
            self.top_k not in ((3, 4) if self.policy == ADDITIVE_EXPERIMENT else (2, 3, 4, 6))
            or (self.candidate_cap, self.adjacency_radius, self.reply_limit, self.max_context_chars)
            != (12, 1, 2, 6000)
        ):
            raise ValueError("Use a declared offline breadth configuration.")


@dataclass(frozen=True)
class Source:
    sequence: int
    message: Message


@dataclass(frozen=True)
class Candidate:
    source: Source
    score: float | None
    span: tuple[int, int] | None = None


@dataclass(frozen=True)
class CandidatePath:
    name: str
    expression: str
    cap: int
    candidates: list[Candidate]
    saturated: bool


@dataclass(frozen=True)
class Expansion:
    source: Source
    reason: str
    evidence: dict | None = None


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
    anchor_paths: list[CandidatePath]
    anchor_state: str
    anchor_limit_saturated: bool
    anchor_seed_id: str | None
    broad_work_ms: float
    anchor_work_ms: float | None
    semantic_path: CandidatePath | None = None
    semantic_seed_ids: tuple[str, ...] = ()
    semantic_work_ms: float | None = None
    graph_work_ms: float | None = None
    extra_limit_saturated: bool = False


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


def literal_fts(text: str) -> str:
    return '"' + text.replace('"', '""') + '"'


def broad_expression(terms: tuple[str, ...]) -> str:
    return " OR ".join(map(literal_fts, terms))


def generate_candidates(
    db: sqlite3.Connection, terms: tuple[str, ...], cap: int
) -> tuple[list[Candidate], bool]:
    # SQL binding and literal FTS quoting protect two different grammars.
    matches = query_matches(db, broad_expression(terms), cap + 1)
    return matches[:cap], len(matches) > cap


def query_matches(
    db: sqlite3.Connection, expression: str, limit: int, *, chronological: bool = False
) -> list[Candidate]:
    if not expression:
        return []
    ordering = "message_search.rowid" if chronological else "bm25(message_search), m.sequence"
    score = "NULL" if chronological else "bm25(message_search)"
    rows = db.execute(
        f"""
        SELECT m.sequence, m.id, m.conversation_id, m.timestamp, m.role, m.text, m.model,
               m.reply_to, {score}
        FROM message_search JOIN messages AS m ON m.sequence = message_search.rowid
        WHERE message_search MATCH ?
        ORDER BY {ordering}
        LIMIT ?
        """,
        (expression, limit),
    ).fetchall()
    return [Candidate(Source(row[0], Message(*row[1:-1])), row[-1]) for row in rows]


def select_candidates(candidates: list[Candidate], top_k: int) -> list[Candidate]:
    return candidates[:top_k]


def surface_anchors(question: str) -> list[str]:
    """Propose contiguous capitalized words, keeping multiword spans intact."""
    tokens = re.finditer(r"[^\W_]+|[^\w\s]|[\r\n_]", question)
    anchors = []
    for capitalized, group in groupby(tokens, key=lambda match: match.group()[0].isupper()):
        if not capitalized:
            continue
        run = list(group)
        parts = [match.group() for match in run]
        before = question[: run[0].start()].rstrip()
        if len(parts) == 1 and (len(parts[0]) < 3 or not before or before[-1] in ".!?"):
            continue
        anchors.append(" ".join(parts).lower())
    return list(dict.fromkeys(anchors))


def _anchor_candidates(
    db: sqlite3.Connection, question: str
) -> tuple[list[CandidatePath], str, bool]:
    anchors = surface_anchors(question)
    paths = []
    for index, anchor in enumerate(anchors[:ANCHOR_LIMIT], start=1):
        expression = literal_fts(anchor)
        matches = query_matches(db, expression, ANCHOR_CANDIDATE_CAP + 1, chronological=True)
        paths.append(
            CandidatePath(
                f"anchor_{index}",
                expression,
                ANCHOR_CANDIDATE_CAP,
                matches[:ANCHOR_CANDIDATE_CAP],
                len(matches) > ANCHOR_CANDIDATE_CAP,
            )
        )
    state = "no_surface_anchor"
    if paths:
        state = "matched" if any(path.candidates for path in paths) else "no_anchor_matches"
    return paths, state, len(anchors) > ANCHOR_LIMIT


def _merge_seeds(
    broad: list[Candidate], anchors: list[CandidatePath], allowance: int
) -> tuple[list[Candidate], str | None]:
    anchor = next((path.candidates[0] for path in anchors if path.candidates), None)
    if anchor is None:
        return select_candidates(broad, allowance), None
    selected = broad[: allowance - 1]
    anchor_id = anchor.source.message.id
    if any(candidate.source.message.id == anchor_id for candidate in selected):
        return select_candidates(broad, allowance), None
    return [*selected, anchor], anchor_id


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


def retrieve(
    db: sqlite3.Connection,
    question: Message,
    config: RetrievalConfig,
    *,
    profile: dict | None = None,
) -> Retrieval:
    if config.policy not in (VERSION, ANCHOR_VERSION):
        raise ValueError("Use retrieve_for_policy to run experimental retrieval.")
    if db.execute("SELECT 1 FROM messages WHERE id = ?", (question.id,)).fetchone():
        raise ValueError("The current question must remain outside the retrieval index.")
    start = perf_counter_ns()
    terms = search_terms(question.text)
    candidates, capped = generate_candidates(db, terms, config.candidate_cap)
    broad_work_ms = (perf_counter_ns() - start) / 1_000_000
    anchor_paths, anchor_state, anchor_limit_saturated, anchor_work_ms = [], "disabled", False, None
    if config.policy == ANCHOR_VERSION:
        start = perf_counter_ns()
        anchor_paths, anchor_state, anchor_limit_saturated = _anchor_candidates(db, question.text)
        anchor_work_ms = (perf_counter_ns() - start) / 1_000_000
    decision_start = perf_counter_ns() if profile is not None else 0
    selected, anchor_id = _merge_seeds(candidates, anchor_paths, config.top_k)
    if profile is not None:
        expansion_start = perf_counter_ns()
        profile["seed_selection_ms"] = (expansion_start - decision_start) / 1e6
    bundles = [expand_dialogue(db, candidate.source, config) for candidate in selected]
    if profile is not None:
        profile["structural_expansion_ms"] = (perf_counter_ns() - expansion_start) / 1e6
    empty_reason = None if selected else "no_lexical_matches" if terms else "no_search_terms"
    return Retrieval(
        terms,
        candidates,
        capped,
        bundles,
        empty_reason,
        anchor_paths,
        anchor_state,
        anchor_limit_saturated,
        anchor_id,
        broad_work_ms,
        anchor_work_ms,
    )


def _serialize(question: Message, sources: dict[str, Source]) -> tuple[list[Message], str]:
    evidence = [source.message for source in sorted(sources.values(), key=lambda row: row.sequence)]
    payload = {"question": asdict(question), "evidence": [asdict(message) for message in evidence]}
    return evidence, json.dumps(payload, ensure_ascii=False, separators=(",", ":"))


def assemble(
    question: Message, bundles: list[Bundle], max_chars: int, *, measure=None, retained=None
) -> Assembly:
    accepted: dict[str, Source] = {}
    attempted: dict[str, Source] = {}
    excluded_seeds = []
    evidence, payload = _serialize(question, accepted)
    for bundle in bundles:
        sources = (bundle.seed, *(expansion.source for expansion in bundle.expansions))
        additions = {
            source.message.id: source
            for source in sources
            if retained is None or source.message.id in retained
        }
        if not additions:
            continue
        attempted.update(additions)
        proposed = accepted | additions
        if measure is None:
            new_evidence, new_payload = _serialize(question, proposed)
            size = len(new_payload)
        else:
            size = measure(proposed)
        if size > max_chars:
            excluded_seeds.append(bundle.seed.message.id)
            continue
        accepted = proposed
        if measure is None:
            evidence, payload = new_evidence, new_payload
    if measure is not None:
        evidence, payload = _serialize(question, accepted)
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
