"""Use learned final-layer readouts with the existing candidate construction."""

from time import perf_counter

import numpy as np

from research.context_selection_phase2.live import fts, retrieve_rows, routes
from research.context_selection_phase2.model import CAP, DIM, Frame, facets, qmatrix
from research.context_selector.live import SelectorEngine
from research.context_selector.selector import features, index_for, inventory, recombine

from .encoder import READOUT, IndexedReadout, TappedMiniLM
from .rank import Projection, SetInput, normalize, query_views


def select_sets(frame, constructor, legacy, incumbent):
    offered, score, fixed, incumbent, timing = inventory(frame, constructor, incumbent)
    recombine(frame, score, incumbent, legacy.role, offered)
    sets = list(offered)
    return sets, offered, score, fixed, incumbent, timing


def render(frame, offered, choices, index, values, break_count):
    selected = choices[index]
    keys, payload = frame.render(selected)
    return {
        "ids": keys,
        "payload": payload,
        "chars": len(payload),
        "offer": offered[selected],
        "score_delta": float(values[index] - values[0]),
        "missing_native_parents": int(break_count),
    }


class Runtime(SelectorEngine):
    def __init__(self, path, models, projection=None):
        self.projection = projection or Projection.load()
        self.models = models
        self.window_modes = [k for k, m in models.items() if m.mode != "pooled"]

        def readouts(state):
            if not self.window_modes:
                return np.zeros((len(state), 0, 2, READOUT), dtype=np.float32)
            return np.stack(
                [models[k].readout(self.projection, state) for k in self.window_modes], axis=1
            )

        super().__init__(path, IndexedReadout(TappedMiniLM(), readouts))

    def prepare(self, question, constructor, incumbent):
        ph = facets(question.text)
        cue = query_views(question.text)
        with self.store.snapshot() as db:
            self.refresh(db)
            if not self.packed.blocks:
                return None, None, None
            qv = qmatrix(self.encoder, [question.text, *ph])
            seq, coarse = self.packed.align(qv)
            lexical, anchors = fts(db, question)
            candidate = routes(seq, coarse, self.cost, lexical, constructor.frontier_budgets * CAP)
            candidate.update(anchors)
            sources = retrieve_rows(db, sorted(candidate), incumbent)
            previous = {
                i - 1
                for i, m in sources.items()
                if i > 1 and i - 1 not in sources and len(m.text.split()) <= 5
            }
            before = retrieve_rows(db, sorted(previous), ())
            sources.update(
                {
                    i: m
                    for i, m in before.items()
                    if i + 1 in sources and sources[i + 1].conversation_id == m.conversation_id
                }
            )
            order = sorted(sources)
            vectors = self.packed.align(qv, order)
            history = [sources[k] for k in order]
            view = np.stack([vectors[k] for k in order]).reshape(-1, DIM)
            frame = Frame(question, history, view, qv, ph)
        pools = {}
        if self.window_modes:
            collected = [m.text for m in frame.history]
            combined = self.encoder.views([*collected, *cue])
            for i, name in enumerate(self.window_modes):
                pools[name] = (combined[: len(history), i], combined[len(history) :, i, 0])
        if "pooled" in self.models:
            original_source = normalize(view @ self.projection.readout)
            original_queries = normalize(qmatrix(self.encoder, cue) @ self.projection.readout)
            pools["pooled"] = (np.repeat(original_source[:, None, :], 2, axis=1), original_queries)
        return frame, pools, {"projected_source_rows": len(seq), "detailed_sources": len(history)}

    def compare(self, question, constructor, legacy, incumbent, *, include_legacy):
        start = perf_counter()
        frame, reps, meta = self.prepare(question, constructor, incumbent)
        if frame is None:
            empty = Frame(question, [], np.zeros((0, DIM)), np.zeros((1, DIM)), [question.text])
            ids, payload = empty.render(())
            outcome = {"ids": ids, "payload": payload, "chars": len(payload), "offer": "empty"}
            names = [*self.models, "previous"] if include_legacy else list(self.models)
            return {name: outcome for name in names}, [frozenset()], {}
        prepared = perf_counter()
        decisions, offers, scores, fixed, stock, timing = select_sets(
            frame, constructor, legacy, incumbent
        )
        inputs = SetInput.build(question, frame.history, decisions)
        built = perf_counter()
        result = {}
        for name, model in self.models.items():
            v, q = reps[name]
            values, _ = model.score(v, q, inputs)
            legal = inputs.broken <= inputs.broken[0]
            index = int(np.argmax(np.where(legal, values, -np.inf)))
            result[name] = render(frame, offers, decisions, index, values, inputs.broken[index])
        if include_legacy:
            x, b = features(
                frame, constructor, scores, fixed, stock, decisions, legacy.role, legacy.mode
            )
            best, values, _ = index_for(x, b, legacy)
            result["previous"] = render(frame, offers, decisions, best, values, inputs.broken[best])
        choices = [frozenset(frame.history[i].id for i in option) for option in decisions]
        return (
            result,
            choices,
            meta
            | timing
            | {
                "encoding_and_projection_ms": (prepared - start) * 1000,
                "constructor_and_set_metadata_ms": (built - prepared) * 1000,
                "selection_ms": (perf_counter() - built) * 1000,
                "offer_count": len(choices),
            },
        )
