"""Run the trained selector on Phase 2's shared index and projection scan."""

from time import perf_counter

import numpy as np

from research.context_selection_phase2.live import Engine, fts, retrieve_rows, routes
from research.context_selection_phase2.model import CAP, DIM, Frame, facets, qmatrix

from .selector import choose


class SelectorEngine(Engine):
    def select(self, question, constructor, model, incumbent=()):
        began = perf_counter()
        with self.store.snapshot() as db:
            self.refresh(db)
            if not self.packed.blocks:
                ph = [question.text]
                empty = Frame(question, [], np.zeros((0, DIM)), np.zeros((2, DIM)), ph)
                return choose(empty, constructor, model, incumbent)
            ph = facets(question.text)
            qv = qmatrix(self.encoder, [question.text, *ph])
            embedded = perf_counter()
            seq, scores = self.packed.align(qv)
            lexical, anchors = fts(db, question)
            frontier = routes(seq, scores, self.cost, lexical, constructor.frontier_budgets * CAP)
            frontier.update(anchors)
            candidates = retrieve_rows(db, sorted(frontier), incumbent)
            # Local context is available for adjudication. Only native reply
            # links are enforced as hard source predecessors.
            earlier = {
                i - 1
                for i, m in candidates.items()
                if i > 1 and i - 1 not in candidates and len(m.text.split()) <= 5
            }
            prior = retrieve_rows(db, sorted(earlier), ())
            candidates.update(
                {
                    i: m
                    for i, m in prior.items()
                    if i + 1 in candidates
                    and candidates[i + 1].conversation_id == m.conversation_id
                }
            )
            order = sorted(candidates)
            history = [candidates[i] for i in order]
            vectors = self.packed.align(qv, order)
            vec = np.stack([vectors[i] for i in order]).reshape(-1, DIM)
            frame = Frame(question, history, vec, qv, ph)
            hydrated = perf_counter()
            result, proposals, trace = choose(frame, constructor, model, incumbent)
            proposal_ids = [frozenset(frame.history[k].id for k in s) for s in proposals]
        return (
            result,
            proposal_ids,
            trace
            | {
                "projection_inputs": len(seq),
                "materialized_originals": len(history),
                "query_encoding_ms": (embedded - began) * 1000,
                "routing_and_hydration_ms": (hydrated - embedded) * 1000,
            },
        )
