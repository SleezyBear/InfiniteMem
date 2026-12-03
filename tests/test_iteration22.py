"""Verify that the offline relevance experiment preserves original source scope."""

import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

pytest.importorskip("numpy")
pytest.importorskip("onnxruntime")
pytest.importorskip("tokenizers")

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from iteration22 import separation  # noqa: E402
from iteration22_cross import CrossEncoder  # noqa: E402
from iteration22_perf import exchanges  # noqa: E402

from llm_memory_lab.memory import Bundle, Expansion, Source  # noqa: E402
from llm_memory_lab.store import Message  # noqa: E402


def source(key, sequence, parent=None):
    return Source(sequence, Message(key, "history", "", "user", key, reply_to=parent))


def test_exchange_keeps_transitive_reply_chain_inside_the_same_pool():
    a = source("a", 1)
    b = source("b", 2, "a")
    c = source("c", 3, "b")
    x = source("x", 4)
    pool = {s.message.id: s for s in [a, b, c, x]}
    bundles = [
        Bundle(a, (Expansion(b, "explicit_reply"),), ()),
        Bundle(c, (Expansion(x, "provisional", {"kind": "edge"}),), ()),
    ]
    assert exchanges(bundles, pool) == [("a", "b", "c"), ("x",)]


def test_truncation_audit_exposes_original_later_tokens():
    def encode(text, **_):
        return SimpleNamespace(ids=list(map(int, text.split())))

    cross = CrossEncoder.__new__(CrossEncoder)
    cross.tokenizer = SimpleNamespace(
        encode=encode, encode_batch=lambda rows, **_: [encode(text) for text in rows]
    )
    cross.limit = 7
    cross.logits = lambda question, passages: [float(max(p)) for p in passages]
    texts = ["2 3 4 5 6 7 8"]
    rows, clipped_question = cross.score("1", texts, batch=2, window_audit=True)
    assert rows == [
        {
            "score": 4.0,
            "tokens": 7,
            "kept": 3,
            "best_window": 8.0,
            "extra_windows": 2,
        }
    ]
    assert clipped_question == 0
    assert texts == ["2 3 4 5 6 7 8"]


def test_pair_separation_measures_ties_and_reversals():
    results = separation(
        {"answer": 2, "tie": 2, "worse": 3, "better": 1},
        {"answer"},
        {"tie", "worse", "better", "unscored"},
    )
    assert results == {"pairs": 3, "correct": 1, "ties": 1, "reversed": 1}
