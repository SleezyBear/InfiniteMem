"""Research runtime with exact stock retrieval and short-circuit graph expansion."""

import sqlite3
from collections import OrderedDict, defaultdict, deque
from dataclasses import replace
from time import perf_counter

import numpy as np

from llm_memory_lab.assembly import assemble_provenance, available_sources
from llm_memory_lab.experimental import (
    EXTRA_LIMIT,
    _get_sources,
    _graph_choices,
    semantic_source_scores,
)
from llm_memory_lab.iteration8_thresholds import expand
from llm_memory_lab.iteration11_rules import compression_boundaries, original_admission
from llm_memory_lab.iteration12 import char_measure
from llm_memory_lab.memory import Bundle, Expansion, RetrievalConfig, assemble
from research.context_interaction.diagnostics.query_cache import QueryMemory, QueryRuntime
from research.context_interaction.model import cards
from research.context_interaction.tokens import key, unpack
from research.context_repair.runtime import stocks
from research.context_selection.engine import CAP, DIM
from research.context_selection_phase2.live import fts, retrieve_rows, routes
from research.context_selection_phase2.model import Frame, facets, qmatrix
from research.context_selector.live import SelectorEngine

SOURCE_BATCH = 256


class CachedPackets(QueryMemory):
    """Read compact indexed packets in disk order and bound private resident storage."""

    def __init__(self, db, storage_budget):
        super().__init__(db)
        self.storage_budget = storage_budget
        self.packet_bytes = 0
        self.indexed_packets = OrderedDict()
        for signature, payload in self.db.execute(
            "SELECT id, packet FROM token_packets ORDER BY rowid"
        ):
            size = self.packet_size(signature, payload)
            if size > self.storage_budget - self.packet_bytes:
                break
            self.remember(signature, payload)

    @staticmethod
    def packet_size(signature, payload):
        # Include the key, bytes object and OrderedDict entry overhead.
        return len(signature) + len(payload) + 210

    def remember(self, signature, payload):
        size = self.packet_size(signature, payload)
        if size > self.storage_budget:
            return
        while size > self.storage_budget - self.packet_bytes:
            k, evicted = self.indexed_packets.popitem(last=False)
            self.packet_bytes -= self.packet_size(k, evicted)
        self.indexed_packets[signature] = payload
        self.packet_bytes += size

    def packets(self, texts):
        observed, absent = {}, []
        for text in dict.fromkeys(texts):
            signature = key(text)
            if text in self.transient or signature not in self.indexed_packets:
                absent.append(text)
                continue
            observed[text] = unpack(self.indexed_packets[signature])
            self.indexed_packets.move_to_end(signature)
        if absent:
            for text, packet in zip(absent, super().packets(absent), strict=True):
                observed[text] = packet
                if text not in self.transient:
                    self.remember(key(text), packet[0].tobytes() + packet[1].tobytes())
        return [observed[t] for t in texts]


def batched_structure(db, ordered):
    """Build the existing reply and adjacency units over one ordered metadata scan."""
    config = RetrievalConfig()
    needed = set(ordered)
    recent = defaultdict(lambda: deque(maxlen=config.adjacency_radius + 1))
    prior, future, replies, parent = {}, defaultdict(list), defaultdict(list), {}
    cursor = db.execute(
        """
        SELECT m.sequence, m.conversation_id, p.sequence
        FROM messages AS m LEFT JOIN messages AS p ON p.id = m.reply_to
        ORDER BY m.sequence
        """
    )
    for seq, conversation, previous in cursor:
        recent_here = recent[conversation]
        for earlier in recent_here:
            if earlier in needed:
                future[earlier].append(seq)
        if seq in needed:
            parent[seq] = previous
            prior[seq] = tuple(reversed(recent_here))
        if previous in needed and len(replies[previous]) <= config.reply_limit:
            replies[previous].append(seq)
        recent_here.append(seq)
    used = needed.copy()
    plan = {}
    for seq in ordered:
        direct = replies.get(seq, [])
        if parent[seq] is not None:
            direct = [parent[seq], *direct]
        lists = (
            (direct, "explicit_reply", "reply_limit", config.reply_limit),
            (prior[seq], "adjacency_before", "adjacency_before", config.adjacency_radius),
            (future.get(seq, ()), "adjacency_after", "adjacency_after", config.adjacency_radius),
        )
        descriptors, limited = [], []
        for choices, reason, limitation, limit in lists:
            used.update(choices[:limit])
            descriptors.extend((index, reason) for index in choices[:limit])
            if len(choices) > limit:
                limited.append(limitation)
        plan[seq] = descriptors, limited
    pool = {}
    keys = sorted(used)
    for i in range(0, len(keys), SOURCE_BATCH):
        pool.update(_get_sources(db, keys[i : i + SOURCE_BATCH]))
    return [
        Bundle(
            pool[i],
            tuple(Expansion(pool[j], reason) for j, reason in plan[i][0]),
            tuple(plan[i][1]),
        )
        for i in ordered
    ]


def expand_ordered(db, ordered):
    # Compression consumes bundle membership. The original saturation flag
    # can change after the last permissible addition, but membership cannot.
    if len(ordered) >= SOURCE_BATCH:
        bundles = batched_structure(db, ordered)
    else:
        bundles, _ = expand(db, ordered, False, {})
    seen = {b.seed.sequence for b in bundles}
    seen.update(e.source.sequence for b in bundles for e in b.expansions)
    remaining = EXTRA_LIMIT
    for i, bundle in enumerate(bundles):
        additions = []
        for proposal in _graph_choices(db, bundle.seed):
            if proposal.source.sequence in seen:
                continue
            additions.append(proposal)
            seen.add(proposal.source.sequence)
            remaining -= 1
            if remaining == 0:
                break
        if additions:
            bundles[i] = replace(bundle, expansions=(*bundle.expansions, *additions))
        if remaining == 0:
            break
    return bundles


def candidates(db, question, encoder, cal, stats):
    began = perf_counter()
    lexical, anchors = fts(db, question)
    called = perf_counter()
    dense = {-seq: score for score, seq, _, _ in semantic_source_scores(db, question.text, encoder)}
    encoded = perf_counter()
    channels = {"bm25": lexical, "anchors": anchors, "semantic": dense}
    scores, ranked = original_admission(channels, cal)
    prefix = compression_boundaries(channels, scores, ranked)["compression"]
    admitted = perf_counter()
    bundles = expand_ordered(db, ranked[:prefix])
    stats.update(
        lexical_ms=(called - began) * 1000,
        semantic_ms=(encoded - called) * 1000,
        admission_ms=(admitted - encoded) * 1000,
        expansions_ms=(perf_counter() - admitted) * 1000,
        seeds=prefix,
    )
    return bundles, available_sources(bundles), lexical, anchors


def character_stock(question, bundles, pool):
    measure = char_measure(question, pool)
    baseline = None
    if measure(pool) > CAP:
        # Every original has a positive encoded cost. When the union cannot
        # fit, the stock bundle pass must omit at least one original and the
        # stock code always runs provenance fallback from an empty context.
        empty = assemble(question, [], CAP, measure=measure)
        baseline = replace(empty, omitted_ids=list(pool))
    return assemble_provenance(question, bundles, CAP, measure=measure, baseline=baseline)


class Runtime(QueryRuntime):
    def __init__(self, path, *, packet_cache_bytes=0):
        if not packet_cache_bytes:
            super().__init__(path)
            return
        self.tokens_path = path.with_suffix(".tokens.sqlite3")
        self.db = sqlite3.connect(self.tokens_path)
        try:
            SelectorEngine.__init__(self, path, CachedPackets(self.db, packet_cache_bytes))
        except BaseException:
            self.db.close()
            raise

    def request(self, question, constructor, calibration, capacity, select, *, matched=True):
        with self.store.snapshot() as db, self.encoder.request(question):
            self.refresh(db)
            stats = {}
            began = perf_counter()
            bundles, pool, lexical, anchors = candidates(
                db, question, self.encoder, calibration, stats
            )
            if matched:
                stock, full = stocks(question, bundles, pool, capacity)
            else:
                assembled = character_stock(question, bundles, pool)
                stock = full = [m.id for m in assembled.evidence]
            stocks_done = perf_counter()
            ph = facets(question.text)
            query = qmatrix(self.encoder, [question.text, *ph])
            query_ready = perf_counter()
            history, index = [], []
            if self.packed.blocks:
                seq, similarity = self.packed.align(query)
                frontier = routes(
                    seq, similarity, self.cost, lexical, constructor.frontier_budgets * CAP
                )
                frontier.update(anchors)
                retained = retrieve_rows(db, sorted(frontier), set(stock) | set(full))
                related = {
                    i - 1
                    for i, m in retained.items()
                    if i > 1 and i - 1 not in retained and len(m.text.split()) <= 5
                }
                retained.update(
                    {
                        i: m
                        for i, m in retrieve_rows(db, sorted(related), ()).items()
                        if i + 1 in retained
                        and retained[i + 1].conversation_id == m.conversation_id
                    }
                )
                index = sorted(retained)
                history = [retained[i] for i in index]
            vectors = self.packed.align(query, index) if index else {}
            vec = np.asarray([vectors[i] for i in index], dtype="f").reshape(-1, DIM)
            frame = Frame(question, history, vec, query, ph)
            hydrated = perf_counter()
            bank = cards(self.encoder, question, history, ("token",))["token"] if history else None
            took = perf_counter()
            result = select(frame, bank, stock, full)
        self.db.commit()
        return result, stats | {
            "stocks_ms": (stocks_done - began) * 1000,
            "routing_and_tokens_ms": (took - stocks_done) * 1000,
            "selector_query_ms": (query_ready - stocks_done) * 1000,
            "route_and_source_read_ms": (hydrated - query_ready) * 1000,
            "token_cards_ms": (took - hydrated) * 1000,
        }
