"""Offline index of original source-backed reply and adjacent turn pairs."""

import sqlite3
from array import array
from contextlib import closing
from hashlib import sha256
from itertools import islice
from time import perf_counter, process_time

from .experimental import semantic_source_scores
from .iteration8_runner import CachedModelBatches
from .iteration8_threshold_eval import telemetry
from .memory import broad_expression, literal_fts, search_terms, surface_anchors


class ExchangeBatchCache(CachedModelBatches):
    """Persist exact compatible encoder batches for interrupted offline preparation."""

    def __init__(self, db):
        super().__init__()
        self.db = db
        self.db.execute("CREATE TABLE IF NOT EXISTS vectors(key BLOB PRIMARY KEY, data BLOB)")

    def _embed(self, encodings):
        pin = sha256(self.signature.encode("utf-8"))
        for encoded in encodings:
            pin.update(len(encoded.ids).to_bytes(4, "little"))
            pin.update(array("i", encoded.ids).tobytes())
            pin.update(bytes(encoded.attention_mask))
            pin.update(bytes(encoded.type_ids))
        key = pin.digest()
        stored = self.db.execute("SELECT data FROM vectors WHERE key=?", (key,)).fetchone()
        if stored is None:
            computed = super()._embed(encodings)
            self.db.execute("INSERT INTO vectors VALUES (?,?)", (key, b"".join(computed)))
            return computed
        blob = stored[0]
        width = 4 * self.dimensions
        if len(blob) != width * len(encodings):
            raise ValueError("Incompatible saved exchange vectors.")
        return tuple(blob[offset : offset + width] for offset in range(0, len(blob), width))


def exchanges(messages):
    previous = {}
    by_id = {}
    for seq, message in enumerate(messages, 1):
        thread = message.conversation_id
        parent = by_id.get(message.reply_to)
        prior = previous.get(thread)
        if parent is not None and parent[1].conversation_id == thread:
            yield parent[0], seq
        if (
            prior is not None
            and prior != parent
            and {prior[1].role, message.role} == {"user", "assistant"}
        ):
            yield prior[0], seq
        previous[thread] = seq, message
        by_id[message.id] = seq, message


def render(messages, pair):
    return "\n".join(f"{messages[seq - 1].role}: {messages[seq - 1].text}" for seq in pair)


def contextual_channels(messages, question, encoder, *, database=":memory:"):
    """Keep exchange search separate from the original FTS and graph corpora."""
    start, cpu = perf_counter(), process_time()
    pairs = list(exchanges(messages))
    with closing(sqlite3.connect(database)) as db:
        db.executescript("""
            CREATE VIRTUAL TABLE exchange_search USING fts5(body);
            CREATE TABLE members(pair INTEGER PRIMARY KEY, older INTEGER, newer INTEGER);
            CREATE TABLE memory_vectors(source INTEGER, start INTEGER, end INTEGER,
                                        vector BLOB, PRIMARY KEY(source,start)) WITHOUT ROWID;
        """)
        rows = iter(enumerate(pairs, 1))
        vectors = 0
        while batch := list(islice(rows, 32)):
            text = [render(messages, pair) for _, pair in batch]
            db.executemany("INSERT INTO members VALUES (?,?,?)", [(n, *p) for n, p in batch])
            db.executemany(
                "INSERT INTO exchange_search(rowid,body) VALUES (?,?)",
                ((n, body) for (n, _), body in zip(batch, text, strict=True)),
            )
            for (n, _), spans in zip(batch, encoder.encode(text), strict=True):
                db.executemany(
                    "INSERT INTO memory_vectors VALUES (?,?,?,?)",
                    ((n, span.start, span.end, span.vector) for span in spans),
                )
                vectors += len(spans)
        db.commit()
        preparation = telemetry(start, cpu)
        size = (
            db.execute("PRAGMA page_count").fetchone()[0]
            * db.execute("PRAGMA page_size").fetchone()[0]
        )
        lexical, semantic, anchors = {}, {}, {}
        start, cpu = perf_counter(), process_time()
        expression = broad_expression(search_terms(question.text))
        if expression:
            raw = db.execute(
                """SELECT rowid,bm25(exchange_search) FROM exchange_search
                   WHERE exchange_search MATCH ? ORDER BY 2,1""",
                (expression,),
            )
            strongest = None
            for n, score in raw:
                if strongest is None:
                    strongest = -score
                strength = -score / strongest if strongest else 1.0
                for seq in pairs[n - 1]:
                    lexical.setdefault(seq, (strength, n))
        for phrase in surface_anchors(question.text):
            cursor = db.execute(
                "SELECT rowid FROM exchange_search WHERE exchange_search MATCH ? ORDER BY rowid",
                (literal_fts(phrase),),
            )
            found = list(cursor)
            if len(found) == 1:
                n = found[0][0]
                for seq in pairs[n - 1]:
                    anchors.setdefault(seq, []).append((phrase, n))
        if pairs:
            for score, identity, _, _ in semantic_source_scores(db, question.text, encoder):
                n = -identity
                for seq in pairs[n - 1]:
                    if seq not in semantic or score > semantic[seq][0]:
                        semantic[seq] = (score, n)
        retrieval = telemetry(start, cpu)
    return {
        "pairs": pairs,
        "bm25": lexical,
        "semantic": semantic,
        "anchors": anchors,
        "preparation": preparation,
        "retrieval": retrieval,
        "index_bytes": size,
        "documents": len(pairs),
        "spans": vectors,
    }
