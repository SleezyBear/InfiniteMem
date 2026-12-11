import sqlite3
import sys
from contextlib import closing
from pathlib import Path
from types import SimpleNamespace

import pytest

from llm_memory_lab.memory import Source
from llm_memory_lab.store import Message

pytest.importorskip("tokenizers")
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from iteration64_packing import Meter, SegmentedMeter  # noqa: E402

from research.context_repair.tools.token_parts import TokenParts  # noqa: E402


class CountingTokenizer:
    def __init__(self):
        self.calls = 0

    def encode(self, value, *, add_special_tokens):
        assert not add_special_tokens
        self.calls += 1
        return SimpleNamespace(ids=range(len(value)))


def original(identity, text):
    return Message(identity, "conversation", "", "user", text)


def counts(tokenizer, parts, messages):
    pool = {m.id: Source(i, m) for i, m in enumerate(messages)}
    question = original("question", "Which original?")
    template = {"reasoning": "off", "system_prompt": "Use the originals."}
    segmented = SegmentedMeter(question, pool, tokenizer, template, middle_count=parts.count)
    reference = Meter(question, pool, tokenizer, template)
    return segmented.count(reversed(pool)), reference.count(pool)


def test_token_fragments_are_keyed_by_serialized_content(tmp_path):
    first = original("same-id", "original")
    second = original("same-id", 'different history with a quote " and an emoji 🚆')
    prefix, suffix = original("first", "Before"), original("last", "After")
    with closing(sqlite3.connect(tmp_path / "token-parts.sqlite3")) as db:
        parts = TokenParts(CountingTokenizer(), db=db, metadata="tokenizer-v1")
        parts.index([first])
        assert db.execute("SELECT COUNT(*) FROM exact_token_parts").fetchone() == (1,)

    with closing(sqlite3.connect(tmp_path / "token-parts.sqlite3")) as db:
        tokenizer = CountingTokenizer()
        parts = TokenParts(tokenizer, db=db, metadata="tokenizer-v1")
        actual, expected = counts(tokenizer, parts, [prefix, first, suffix])
        assert actual == expected
        assert tokenizer.calls == 3  # Two boundaries and the full reference.
        changed, expected = counts(tokenizer, parts, [prefix, second, suffix])
        assert changed == expected
        assert changed != actual
        assert tokenizer.calls == 7  # The new middle must be encoded.
        parts.index([second, second])
        assert db.execute("SELECT COUNT(*) FROM exact_token_parts").fetchone() == (2,)

        other = CountingTokenizer()
        other_parts = TokenParts(other, db=db, metadata="tokenizer-v2")
        actual, expected = counts(other, other_parts, [prefix, first, suffix])
        assert actual == expected
        assert other.calls == 4


def test_unfinished_index_can_be_retried_in_the_same_process():
    with closing(sqlite3.connect(":memory:")) as db:
        parts = TokenParts(CountingTokenizer(), db=db, metadata="tokenizer-v1")
        item = original("original", "Durable message")

        def interrupted():
            yield item
            raise RuntimeError("interruption")

        with pytest.raises(RuntimeError, match="interruption"):
            parts.index(interrupted())
        assert db.execute("SELECT COUNT(*) FROM exact_token_parts").fetchone() == (0,)
        parts.index([item])
        assert db.execute("SELECT COUNT(*) FROM exact_token_parts").fetchone() == (1,)
