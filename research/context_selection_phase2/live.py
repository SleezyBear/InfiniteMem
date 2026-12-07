"""Bounded coarse projection scan followed by lazy, source-faithful context construction."""

from time import perf_counter

import numpy as np

from llm_memory_lab.derived import DerivedIndexes
from llm_memory_lab.experimental import semantic_source_scores
from llm_memory_lab.iteration8_thresholds import fts_rows
from llm_memory_lab.memory import broad_expression, literal_fts, search_terms, surface_anchors
from llm_memory_lab.store import SOURCE_COLUMNS, Message, MessageStore
from research.context_selection.engine import CAP, DIM
from research.context_selection.live import stock

from .construct import choose
from .model import Frame, facets, qmatrix


class Packed:
    """Process-local read-through cache of normalized source vectors.

    SQLite remains authoritative. Append refresh is inside its guarded
    snapshot; any process restart reconstructs the derived projection.
    """

    def __init__(self):
        self.last = 0
        self.blocks = []

    def refresh(self, db):
        pending = db.execute(
            "SELECT source, vector FROM memory_vectors WHERE source>? ORDER BY source,start",
            (self.last,),
        )
        current = None
        average = None
        block = []

        def append_row():
            vector = average / max(float(np.linalg.norm(average)), 1e-8)
            scale = max(float(np.max(np.abs(vector))) / 127, 1e-9)
            block.append((current, np.rint(vector / scale).astype(np.int8), scale))

        def flush():
            if block:
                self.blocks.append(
                    (
                        np.asarray([v[0] for v in block], dtype=np.int32),
                        np.stack([v[1] for v in block]),
                        np.asarray([v[2] for v in block], dtype="f"),
                    )
                )
                block.clear()

        for seq, raw in pending:
            vec = np.frombuffer(raw, "<f4")
            if current == seq:
                average += vec
                continue
            if current is not None:
                append_row()
                if len(block) >= 1024:
                    flush()
            current, average = seq, vec.copy()
        if current is not None:
            append_row()
            flush()
            self.last = current

    def align(self, query, requested=()):
        sequences = []
        logits = []
        detailed = {}
        request = set(requested)
        for seq, rows, scale in self.blocks:
            if request:
                match = np.flatnonzero(np.isin(seq, list(request)))
                for j in match:
                    detailed[int(seq[j])] = rows[j].astype("f") * scale[j]
            else:
                sequences.append(seq)
                logits.append((rows.astype("f") @ query.T) * scale[:, None])
        if request:
            if detailed.keys() != request:
                raise ValueError("Thin projection cache missed an original")
            return detailed
        return np.concatenate(sequences), np.concatenate(logits, axis=0)


def fts(db, question):
    broad = [
        (seq, score)
        for seq, _, score in fts_rows(
            db, broad_expression(search_terms(question.text)), ranked=True
        )
    ]
    best = -broad[0][1] if broad else 1.0
    anchors = {}
    for phrase in surface_anchors(question.text):
        rows = fts_rows(db, literal_fts(phrase), ranked=False)
        first = next(rows, None)
        if first and next(rows, None) is None:
            anchors[first[0]] = 1.0
    return {seq: -score / best for seq, score in broad}, anchors


def retrieve_rows(db, seq, baseline_ids):
    selected = {}
    for k in range(0, len(seq), 500):
        part = seq[k : k + 500]
        marks = ",".join("?" for _ in part)
        selected.update(
            {
                r[0]: Message(*r[1:])
                for r in db.execute(
                    f"SELECT sequence,{SOURCE_COLUMNS} FROM messages WHERE sequence IN ({marks})",
                    part,
                )
            }
        )
    ids = {m.id for m in selected.values()}
    pending = set(baseline_ids) - ids
    pending.update(m.reply_to for m in selected.values() if m.reply_to and m.reply_to not in ids)
    while pending:
        group = sorted(pending)[:500]
        pending.difference_update(group)
        marks = ",".join("?" for _ in group)
        for r in db.execute(
            f"SELECT sequence,{SOURCE_COLUMNS} FROM messages WHERE id IN ({marks})",
            group,
        ):
            message = Message(*r[1:])
            selected[r[0]] = message
            ids.add(message.id)
            if message.reply_to and message.reply_to not in ids:
                pending.add(message.reply_to)
    return selected


def routes(sequences, scores, costs, lex, budget):
    """Inspect per-channel prefixes measured in original-context equivalents.

    This is an approximate coarse gate. It does not certify that sources
    below a route frontier are irrelevant. Audits compare against full search.
    """
    selected = set()
    streams = [np.argsort(-scores[:, j], kind="stable") for j in range(scores.shape[1])]
    lexical = np.asarray([lex.get(int(s), 0.0) for s in sequences])
    streams.append(np.argsort(-lexical, kind="stable"))
    for ranked in streams:
        spent = 0
        for i in ranked:
            seq = int(sequences[i])
            if spent >= budget:
                break
            spent += costs[seq]
            selected.add(seq)
    return selected


class Engine:
    def __init__(self, path, encoder):
        self.encoder = encoder
        self.store = MessageStore(path, DerivedIndexes(graph=True, encoder=encoder))
        self.packed = Packed()
        self.cost = {}
        with self.store.snapshot() as db:
            existing = db.execute(
                "SELECT 1 FROM sqlite_master WHERE name='memory_index_state'"
            ).fetchone()
        if not existing:
            self.store.rebuild_derived()

    def extend(self, messages):
        self.store.ingest(messages)
        with self.store.snapshot() as db:
            self.refresh(db)

    def refresh(self, db):
        for seq, size in db.execute(
            "SELECT sequence,length(text) FROM messages WHERE sequence>?", (self.packed.last,)
        ):
            self.cost[seq] = int(size) + 160
        self.packed.refresh(db)

    def compression(self, question, calibration):
        with self.store.snapshot() as db:
            lexical, anchor = fts(db, question)
            dense = {
                -seq: score
                for score, seq, _, _ in semantic_source_scores(db, question.text, self.encoder)
            }
            return stock(
                db, question, {"bm25": lexical, "anchors": anchor, "semantic": dense}, calibration
            )

    def query(self, question, model, incumbent=(), *, exhaustive=False):
        started = perf_counter()
        ph = facets(question.text)
        with self.store.snapshot() as db:
            self.refresh(db)
            qv = qmatrix(self.encoder, [question.text, *ph])
            encoder_ms = (perf_counter() - started) * 1000
            started = perf_counter()
            seq, scores = self.packed.align(qv)
            lexical, anchors = fts(db, question)
            if exhaustive:
                frontier = set(map(int, seq))
            else:
                frontier = routes(seq, scores, self.cost, lexical, model.frontier_budgets * CAP)
            frontier.update(anchors)
            coarse_ms = (perf_counter() - started) * 1000
            started = perf_counter()
            available = retrieve_rows(db, sorted(frontier), incumbent)
            # Hydrate untyped neighbouring antecedents, without assigning them
            # the meaning of an explicit reply edge.
            later = {
                i - 1
                for i, m in available.items()
                if len(m.text.split()) <= 5 and i > 1 and i - 1 not in available
            }
            previous = retrieve_rows(db, sorted(later), ())
            available.update(
                {
                    i: m
                    for i, m in previous.items()
                    if i + 1 in available and m.conversation_id == available[i + 1].conversation_id
                }
            )
            identities = sorted(available)
            projection = self.packed.align(qv, identities)
            history = [available[i] for i in identities]
            vectors = np.stack([projection[i] for i in identities]).reshape(-1, DIM)
            frame = Frame(question, history, vectors, qv, ph)
            hydration_ms = (perf_counter() - started) * 1000
            arms, offers, profile = choose(frame, model, incumbent)
        return (
            arms,
            offers,
            profile
            | {
                "encode_and_refresh_ms": encoder_ms,
                "coarse_scan_ms": coarse_ms,
                "hydration_ms": hydration_ms,
                "screened": len(seq),
                "exact_frontier": exhaustive,
                "all_sources_in_detailed_pass": len(available) == len(seq),
            },
        )
