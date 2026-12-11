"""Run both stock budgets with identical scores and hydrate repair proposals."""

from collections import defaultdict
from functools import cached_property
from pathlib import Path
from time import perf_counter

import numpy as np
from iteration22_perf import compression
from iteration29_run import ANSWER, SETTINGS, encode
from iteration63_tokens import build as build_tokenizer
from iteration64_packing import Meter, SegmentedMeter, pack_tokens

from llm_memory_lab.assembly import assemble_provenance
from llm_memory_lab.experimental import semantic_source_scores
from llm_memory_lab.iteration12 import char_measure
from llm_memory_lab.memory import Source
from research.context_interaction.diagnostics.query_cache import QueryRuntime
from research.context_interaction.model import cards
from research.context_selection.data import read
from research.context_selection_phase2.live import fts, retrieve_rows, routes
from research.context_selection_phase2.model import CAP, DIM, Frame, facets, qmatrix

from .tools.token_parts import TokenParts

CAPACITY_RECEIPT = Path("outputs/iteration63/capacity-ledger.json")


class Capacity:
    def __init__(self):
        accounting = read(CAPACITY_RECEIPT)["token_accounting"]
        self.tokenizer, _, self.metadata = build_tokenizer()
        if encode(self.metadata) != encode(accounting["gguf"]):
            raise ValueError("Local Qwen tokenizer differs from the verified token accounting")
        self.limit = accounting["maximum_input_tokens"]
        self.reserve = accounting["reserved_output_tokens"]
        self.template = SETTINGS | {
            "model": accounting["model"]["instance"],
            "system_prompt": ANSWER,
            "input": "",
            "max_output_tokens": self.reserve,
        }
        if self.limit + self.reserve != accounting["configured_context"]:
            raise ValueError("Configured token allowance differs")

    @cached_property
    def token_parts(self):
        return TokenParts(self.tokenizer)

    def meter(self, question, messages, *, token_parts=None):
        parts = self.token_parts if token_parts is None else token_parts
        return SegmentedMeter(
            question, messages, self.tokenizer, self.template, middle_count=parts.count
        )

    def exact(self, question, pool, ids):
        return Meter(question, pool, self.tokenizer, self.template).count(ids)


def stocks(question, bundles, pool, capacity, *, token_parts=None):
    partial = assemble_provenance(question, bundles, CAP, measure=char_measure(question, pool))
    meter = (
        capacity.meter(question, pool) if token_parts is None
        else capacity.meter(question, pool, token_parts=token_parts)
    )
    full = pack_tokens(question, bundles, meter, capacity.limit)
    return [m.id for m in partial.evidence], [m.id for m in full.evidence]


def source_map(frame):
    return {m.id: Source(i, m) for i, m in enumerate(frame.history)}


def prepare_live(
    db, engine, question, constructor, calibration, capacity, *, matched=True, full_pool=False
):
    """Retain the inherited candidate frontier, with both stock contexts in view."""
    engine.refresh(db)
    began = perf_counter()
    lexical, anchors = fts(db, question)
    dense = {
        -s: score for score, s, _, _ in semantic_source_scores(db, question.text, engine.encoder)
    }
    bundles, pool, _ = compression(
        db, question, {"bm25": lexical, "anchors": anchors, "semantic": dense}, calibration
    )
    if matched == "token":
        full = pack_tokens(question, bundles, capacity.meter(question, pool), capacity.limit)
        base = []
        full = [m.id for m in full.evidence]
    elif matched:
        base, full = stocks(question, bundles, pool, capacity)
    else:
        partial = assemble_provenance(question, bundles, CAP, measure=char_measure(question, pool))
        base = full = [m.id for m in partial.evidence]
    stock_ms = (perf_counter() - began) * 1000
    ph = facets(question.text)
    qv = qmatrix(engine.encoder, [question.text, *ph])
    if not engine.packed.blocks:
        return (
            Frame(question, [], np.zeros((0, DIM)), qv, ph),
            None,
            base,
            full,
            {
                "stocks_ms": stock_ms,
                "routing_and_tokens_ms": (perf_counter() - began) * 1000 - stock_ms,
            },
        )
    seq, scan = engine.packed.align(qv)
    if full_pool:
        retained = retrieve_rows(db, seq, set(base) | set(full))
    else:
        routed = routes(seq, scan, engine.cost, lexical, constructor.frontier_budgets * CAP)
        routed.update(anchors)
        retained = retrieve_rows(db, sorted(routed), set(base) | set(full))
    early = {
        i - 1
        for i, m in retained.items()
        if i > 1 and i - 1 not in retained and len(m.text.split()) <= 5
    }
    retained.update(
        {
            i: m
            for i, m in retrieve_rows(db, sorted(early), ()).items()
            if i + 1 in retained and retained[i + 1].conversation_id == m.conversation_id
        }
    )
    index = sorted(retained)
    originals = [retained[i] for i in index]
    projected = engine.packed.align(qv, index) if index else {}
    vectors = np.asarray([projected[i] for i in index], dtype="f").reshape(-1, DIM)
    frame = Frame(question, originals, vectors, qv, ph)
    bank = cards(engine.encoder, question, originals, ("token",))["token"] if originals else None
    return (
        frame,
        bank,
        base,
        full,
        {
            "stocks_ms": stock_ms,
            "routing_and_tokens_ms": (perf_counter() - began) * 1000 - stock_ms,
        },
    )


class Runtime(QueryRuntime):
    def request(
        self,
        question,
        constructor,
        calibration,
        capacity,
        select,
        *,
        matched=True,
        full_pool=False,
    ):
        with self.store.snapshot() as db, self.encoder.request(question):
            frame, bank, base, full, timing = prepare_live(
                db,
                self,
                question,
                constructor,
                calibration,
                capacity,
                matched=matched,
                full_pool=full_pool,
            )
            result = select(frame, bank, base, full)
        self.db.commit()
        return result, timing


def sessions(cases, complete):
    grouped = defaultdict(list)
    for c in cases:
        if c["case_id"] not in complete:
            grouped[tuple(m["id"] for m in c["history"])].append(c)
    return grouped.values()
