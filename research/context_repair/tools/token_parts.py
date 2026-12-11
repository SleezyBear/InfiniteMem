"""Reusable exact counts for question-independent message fragments."""

from collections import OrderedDict
from hashlib import sha256

from iteration29_run import encode
from tokenizers import __version__ as tokenizer_version


class TokenParts:
    def __init__(self, tokenizer, *, db=None, metadata=None, max_entries=32_768):
        self.tokenizer = tokenizer
        self.db = db
        self.max_entries = max_entries
        self.counts = OrderedDict()
        if db is not None:
            if metadata is None:
                raise ValueError("Persistent token parts require a verified tokenizer identity")
            self.namespace = sha256(
                encode(("qwen-json-middle-v1", tokenizer_version, metadata))
            ).digest()
            db.execute(
                """
                CREATE TABLE IF NOT EXISTS exact_token_parts (
                    tokenizer BLOB NOT NULL,
                    content BLOB NOT NULL,
                    tokens INTEGER NOT NULL CHECK (tokens > 0),
                    PRIMARY KEY (tokenizer, content)
                ) WITHOUT ROWID
                """
            )

    def count(self, source):
        key = sha256(source).digest()
        if key in self.counts:
            self.counts.move_to_end(key)
            return self.counts[key]
        row = None
        if self.db is not None:
            row = self.db.execute(
                "SELECT tokens FROM exact_token_parts WHERE tokenizer=? AND content=?",
                (self.namespace, key),
            ).fetchone()
        size = row[0] if row is not None else self.encode(source)
        if self.max_entries:
            self.counts[key] = size
            if len(self.counts) > self.max_entries:
                self.counts.popitem(last=False)
        return size

    def encode(self, source):
        return len(
            self.tokenizer.encode(" " + source.decode() + ",", add_special_tokens=False).ids
        )

    def counts_for_fragments(self, sources):
        """Read a bounded group of exact fragment counts with one SQLite statement."""
        if self.db is None:
            return {identity: self.count(source) for identity, source in sources.items()}
        keyed = {identity: sha256(source).digest() for identity, source in sources.items()}
        hashes = sorted(set(keyed.values()))
        if not hashes:
            return {}
        bind = ",".join("?" for _ in hashes)
        stored = dict(self.db.execute(
            f"SELECT content,tokens FROM exact_token_parts "
            f"WHERE tokenizer=? AND content IN ({bind})",
            (self.namespace, *hashes),
        ))
        return {
            identity: stored[key] if key in stored else self.count(sources[identity])
            for identity, key in keyed.items()
        }

    def index(self, messages):
        if self.db is None:
            raise ValueError("Indexing requires a persistent token store")

        def rows():
            for message in messages:
                source = encode(vars(message))
                yield self.namespace, sha256(source).digest(), self.count(source)

        with self.db:
            self.db.executemany("INSERT OR IGNORE INTO exact_token_parts VALUES (?, ?, ?)", rows())
