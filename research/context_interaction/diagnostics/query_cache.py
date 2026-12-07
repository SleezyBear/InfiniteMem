"""Keep query packets transient while retaining durable indexed originals."""

import sqlite3
from collections import OrderedDict
from contextlib import contextmanager
from pathlib import Path

from research.context_selection_phase2.model import facets
from research.context_selector.live import SelectorEngine

from ..live import Runtime
from ..model import query_words
from ..tokens import TokenMemory, key, unpack


class QueryMemory(TokenMemory):
    def __init__(self, db):
        super().__init__(db)
        self.transient = set()
        self.queries = OrderedDict()

    def encode(self, texts):
        missing = [s for s in dict.fromkeys(texts) if s not in self.cache]
        if missing:
            vectors = self.encoder.encode(missing)
            self.cache.update(zip(missing, vectors, strict=True))
            durable = []
            for text, packet in zip(missing, self.encoder.packets, strict=True):
                if text in self.transient:
                    self.queries[text] = packet
                else:
                    durable.append((key(text), packet))
            if durable:
                self.db.executemany("INSERT OR IGNORE INTO token_packets VALUES (?,?)", durable)
        result = [self.cache[s] for s in texts]
        for s in texts:
            self.cache.move_to_end(s)
        while len(self.cache) > 1024:
            evicted, _ = self.cache.popitem(last=False)
            self.queries.pop(evicted, None)
        return result

    def packets(self, texts):
        transient = [t for t in dict.fromkeys(texts) if t in self.transient]
        persistent = [t for t in dict.fromkeys(texts) if t not in self.transient]
        observed = dict(zip(persistent, super().packets(persistent), strict=True))
        missing = []
        for s in transient:
            if s not in self.queries:
                row = self.db.execute(
                    "SELECT packet FROM token_packets WHERE id=?", (key(s),)
                ).fetchone()
                if row is not None:
                    self.queries[s] = row[0]
                else:
                    self.cache.pop(s, None)
                    missing.append(s)
        if missing:
            self.encode(sorted(missing, key=len))
        for s in transient:
            observed[s] = unpack(self.queries[s])
        return [observed[t] for t in texts]

    @contextmanager
    def request(self, question):
        before = self.transient
        self.transient = set(query_words(question.text)) | set(facets(question.text))
        try:
            yield
        finally:
            self.transient = before


class QueryRuntime(Runtime):
    def __init__(self, path):
        path = Path(path)
        self.tokens_path = path.with_suffix(".tokens.sqlite3")
        self.db = sqlite3.connect(self.tokens_path)
        SelectorEngine.__init__(self, path, QueryMemory(self.db))

    def compression(self, question, calibration):
        with self.encoder.request(question):
            return super().compression(question, calibration)

    def select_interactions(self, question, constructor, legacy, incumbent, models):
        with self.encoder.request(question):
            return super().select_interactions(question, constructor, legacy, incumbent, models)
