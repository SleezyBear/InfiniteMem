"""Evaluate question-token evidence on unchanged constructor offers."""

import sqlite3
from pathlib import Path
from time import perf_counter

import numpy as np

from research.context_representation.live import render, select_sets
from research.context_selection_phase2.live import fts, retrieve_rows, routes
from research.context_selection_phase2.model import CAP, DIM, Frame, facets, qmatrix
from research.context_selector.live import SelectorEngine

from .model import cards
from .tokens import TokenMemory


def choose(frame, memory, constructor, legacy, incumbent, models):
    begin = perf_counter()
    offers, offered, _, _, _, trace = select_sets(frame, constructor, legacy, incumbent)
    built = perf_counter()
    data = cards(
        memory, frame.question, frame.history, tuple(dict.fromkeys(m.mode for m in models.values()))
    )
    represented = perf_counter()
    answers = {}
    for name, model in models.items():
        g, f, values, _, broken = model.choose(data[model.mode], frame.history, offers)
        answers[name] = render(frame, offered, offers, g, values[:, 0], broken[g])
        if name == "token-relative":
            answers["token-free"] = render(frame, offered, offers, f, values[:, 0], broken[f])
    indices = [frozenset(frame.history[i].id for i in choice) for choice in offers]
    return (
        answers,
        indices,
        trace
        | {
            "construction_ms": (built - begin) * 1000,
            "interaction_ms": (represented - built) * 1000,
            "selection_ms": (perf_counter() - represented) * 1000,
            "offer_count": len(offers),
        },
    )


class Runtime(SelectorEngine):
    def __init__(self, path):
        path = Path(path)
        self.tokens_path = path.with_suffix(".tokens.sqlite3")
        self.db = sqlite3.connect(self.tokens_path)
        super().__init__(path, TokenMemory(self.db))

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.db.close()

    def extend(self, messages):
        super().extend(messages)
        self.db.commit()

    def select_interactions(self, question, constructor, legacy, incumbent, models):
        started = perf_counter()
        with self.store.snapshot() as db:
            self.refresh(db)
            if not self.packed.blocks:
                empty = Frame(question, [], np.zeros((0, DIM)), np.zeros((1, DIM)), [question.text])
                ids, text = empty.render(())
                output = {"ids": ids, "payload": text, "chars": len(text), "offer": "empty"}
                variants = list(models) + (["token-free"] if "token-relative" in models else [])
                return {m: output for m in variants}, [frozenset()], {}
            ph = facets(question.text)
            qv = qmatrix(self.encoder, [question.text, *ph])
            seq, scan = self.packed.align(qv)
            bm25, anchors = fts(db, question)
            routes_found = routes(seq, scan, self.cost, bm25, constructor.frontier_budgets * CAP)
            routes_found.update(anchors)
            retained = retrieve_rows(db, sorted(routes_found), incumbent)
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
            order = sorted(retained)
            acquired = self.packed.align(qv, order)
            originals = [retained[i] for i in order]
            vec = np.stack([acquired[i] for i in order]).reshape(-1, DIM)
            frame = Frame(question, originals, vec, qv, ph)
            setup = perf_counter() - started
            given, offers, trace = choose(
                frame, self.encoder, constructor, legacy, incumbent, models
            )
        self.db.commit()
        return (
            given,
            offers,
            trace
            | {
                "projected_sources": len(seq),
                "hydrated_originals": len(originals),
                "query_and_routing_ms": setup * 1000,
            },
        )
