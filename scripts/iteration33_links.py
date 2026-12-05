"""Prefix-only cross-conversation link experiment using existing search paths."""

import re
from collections import Counter, defaultdict
from dataclasses import dataclass
from time import perf_counter

from llm_memory_lab.derived import SpanVector
from llm_memory_lab.experimental import _graph_choices, semantic_source_scores
from llm_memory_lab.iteration8_thresholds import fts_rows
from llm_memory_lab.memory import (
    RetrievalConfig,
    Source,
    broad_expression,
    expand_dialogue,
    search_terms,
    surface_anchors,
)

DETAIL = re.compile(
    r"(?<!\w)(?:\d{1,2}:\d{2}(?:\s*[ap]m)?|\d{1,2}\s*[ap]m|\d{2,}(?:\.\d+)?)(?!\w)", re.I
)
CONFIG = RetrievalConfig()


def literals(text):
    referents = {("referent", phrase) for phrase in surface_anchors(text)}
    details = {("detail", " ".join(match[0].casefold().split())) for match in DETAIL.finditer(text)}
    return referents | details


@dataclass(frozen=True)
class Lead:
    episode: str
    witness: int
    literal: tuple[str, str]


class StoredSpans:
    """Serve the query side of the existing semantic scan from stored bytes."""

    def __init__(self, encoder, spans):
        self.encoder = encoder
        self.spans = spans
        self.comparisons = 0

    def encode(self, texts):
        return [self.spans]

    def cosine(self, query, vectors):
        self.comparisons += len(vectors)
        return self.encoder.cosine(query, vectors)


def unique_best(scores):
    if not scores:
        return None
    best = max(scores.values())
    leaders = [episode for episode, score in scores.items() if score == best]
    return leaders[0] if len(leaders) == 1 else None


class ConnectionReplay:
    """One update and one frozen search plan at a time. Inferred edges are output only."""

    def __init__(self, encoder):
        self.encoder = encoder
        self.episodes = {}
        self.anchors = {}
        self.owners = defaultdict(dict)
        self.searches = {}

    def register(self, sequence, msg):
        self.episodes[sequence] = msg.conversation_id
        anchors = self.anchors[sequence] = literals(msg.text)
        for anchor in anchors:
            # One earliest witness per literal and episode is enough to judge uniqueness.
            self.owners[anchor].setdefault(msg.conversation_id, sequence)

    def matching_literals(self, sequence, episode):
        return {
            anchor: witness
            for anchor in self.anchors[sequence]
            if len(others := self.owners[anchor].keys() - {episode}) == 1
            for witness in [self.owners[anchor][next(iter(others))]]
        }

    def search(self, db, sequence, msg, witnessed, operations):
        lexical = {}
        for seq, episode, score in fts_rows(
            db, broad_expression(search_terms(msg.text)), ranked=True
        ):
            operations["bm25_rows"] += 1
            if episode != msg.conversation_id:
                lexical.setdefault(episode, -score)
        # No reason to scan vectors if words cannot name a single earlier experience.
        text_episode = unique_best(lexical)
        if text_episode is None or not any(
            self.episodes[s] == text_episode for s in witnessed.values()
        ):
            return ()

        spans = db.execute(
            "SELECT start,end,vector FROM memory_vectors WHERE source=? ORDER BY start",
            (sequence,),
        )
        stored = StoredSpans(self.encoder, [SpanVector(*row) for row in spans])
        semantic = {}
        for score, neg_seq, _, _ in semantic_source_scores(db, msg.text, stored):
            episode = self.episodes[-neg_seq]
            if episode != msg.conversation_id:
                semantic[episode] = max(score, semantic.get(episode, -float("inf")))
        operations["semantic_searches"] += 1
        operations["vector_dot_products"] += stored.comparisons
        if unique_best(semantic) != text_episode:
            return ()
        return tuple(
            Lead(text_episode, older, literal)
            for literal, older in sorted(witnessed.items())
            if self.episodes[older] == text_episode
        )

    def update(self, db, sequence, msg):
        started = perf_counter()
        self.register(sequence, msg)
        operations = Counter()
        # Only original one-hop relatives already present in this update. The
        # other probes ran once, at their own update, against their own prefix.
        source = Source(sequence, msg)
        eligible = self.matching_literals(sequence, msg.conversation_id)
        if not eligible:
            return None, "no_unique_literal", operations, (perf_counter() - started) * 1000
        related = {
            edge.source.sequence
            for edge in (
                *expand_dialogue(db, source, CONFIG).expansions,
                *_graph_choices(db, source),
            )
            if edge.source.sequence < sequence
            and edge.source.message.conversation_id == msg.conversation_id
        }
        operations["planned_probes"] = 1 + len(related)
        operations["bm25_searches"] = 1
        leads = self.search(db, sequence, msg, eligible, operations)
        self.searches[sequence] = leads
        old = [
            (probe, lead)
            for probe in sorted(related)
            for lead in self.searches.get(probe, ())
            if self.matching_literals(probe, msg.conversation_id).get(lead.literal) == lead.witness
        ]
        operations["reused_probes"] = sum(probe in self.searches for probe in related)
        matches = [
            (lead, probe, previous)
            for lead in leads
            for probe, previous in old
            if lead.episode == previous.episode
            and lead.witness != previous.witness
            and lead.literal[0] != previous.literal[0]
            and set(search_terms(lead.literal[1])).isdisjoint(search_terms(previous.literal[1]))
        ]
        conflicting = bool(leads and any(lead.episode != leads[0].episode for _, lead in old))
        result = None
        reason = "conflicting_experiences" if conflicting else "no_independent_corroboration"
        if not leads:
            reason = "search_did_not_converge"
        if matches and not conflicting:
            # An existing original witness is the edge endpoint; retain the
            # other two original source IDs for the corroboration audit.
            lead, probe, previous = matches[0]
            result = {
                "older": lead.witness,
                "newer": sequence,
                "evidence": [lead.witness, sequence, previous.witness, probe],
                "literals": [lead.literal, previous.literal],
                "episode": lead.episode,
            }
            reason = "confirmed"
        return result, reason, operations, (perf_counter() - started) * 1000
