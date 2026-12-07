"""Direct selection on the existing routed originals and serialization."""

from time import perf_counter

import numpy as np

from research.context_interaction.diagnostics.query_cache import QueryRuntime
from research.context_interaction.model import cards
from research.context_selection_phase2.live import fts, retrieve_rows, routes
from research.context_selection_phase2.model import CAP, DIM, Frame, facets, qmatrix

from .model import Evidence, pack


def select(frame, bank, models, incumbent):
    outcomes = {}
    for name, model in models.items():
        started = perf_counter()
        evidence = Evidence(
            frame, bank, model, contextual=name not in {"nodes", "independent-actions"}
        )
        core, after, choices = pack(evidence, incumbent, variant=name)
        ids, payload = frame.render(after)
        outcomes[name] = {
            "ids": ids,
            "chars": len(payload),
            "core": [frame.history[i].id for i in sorted(core)],
            "sequence": [frame.history[i].id for i in choices],
            "decision_ms": (perf_counter() - started) * 1000,
        }
    return outcomes


class Runtime(QueryRuntime):
    def select_direct(self, question, constructor, incumbent, models):
        started = perf_counter()
        with self.store.snapshot() as db, self.encoder.request(question):
            self.refresh(db)
            ph = facets(question.text)
            qv = qmatrix(self.encoder, [question.text, *ph])
            if not self.packed.blocks:
                shell = Frame(question, [], np.zeros((0, DIM)), qv, ph).shell
                return (
                    {
                        m: {
                            "ids": [],
                            "chars": shell,
                            "core": [],
                            "sequence": [],
                            "decision_ms": 0.0,
                        }
                        for m in models
                    },
                    [],
                    {"route_ms": (perf_counter() - started) * 1000, "token_ms": 0.0},
                )
            seq, scan = self.packed.align(qv)
            bm25, anchors = fts(db, question)
            candidate_ids = routes(seq, scan, self.cost, bm25, constructor.frontier_budgets * CAP)
            candidate_ids.update(anchors)
            retained = retrieve_rows(db, sorted(candidate_ids), incumbent)
            prior = {
                i - 1
                for i, m in retained.items()
                if i > 1 and i - 1 not in retained and len(m.text.split()) <= 5
            }
            retained.update(
                {
                    i: m
                    for i, m in retrieve_rows(db, sorted(prior), ()).items()
                    if i + 1 in retained and retained[i + 1].conversation_id == m.conversation_id
                }
            )
            index = sorted(retained)
            originals = [retained[i] for i in index]
            projected = self.packed.align(qv, index) if index else {}
            vec = np.asarray([projected[i] for i in index], dtype="f").reshape(-1, DIM)
            frame = Frame(question, originals, vec, qv, ph)
            prep = perf_counter()
            if not index:
                return (
                    {
                        m: {
                            "ids": [],
                            "chars": frame.shell,
                            "core": [],
                            "sequence": [],
                            "decision_ms": 0.0,
                        }
                        for m in models
                    },
                    [],
                    {"route_ms": (prep - started) * 1000, "token_ms": 0.0},
                )
            bank = cards(self.encoder, question, originals, ("token",))["token"]
            represented = perf_counter()
            outcomes = select(frame, bank, models, incumbent)
        self.db.commit()
        return (
            outcomes,
            [m.id for m in originals],
            {
                "route_ms": (prep - started) * 1000,
                "token_ms": (represented - prep) * 1000,
            },
        )
