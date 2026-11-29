import sqlite3
import struct
from contextlib import closing
from types import SimpleNamespace

import pytest

from llm_memory_lab.derived import SpanVector
from llm_memory_lab.iteration8_runner import CachedModelBatches
from llm_memory_lab.iteration9_context import (
    ExchangeBatchCache,
    contextual_channels,
    exchanges,
    render,
)
from llm_memory_lab.iteration9_scoring import (
    add_context,
    fit_monotone,
    fusion_scores,
    independent,
    independent_curve,
    ranks,
    unified,
    unified_curve,
)
from llm_memory_lab.store import Message


def message(identity, thread, role, text, reply_to=None):
    return Message(identity, thread, "", role, text, reply_to=reply_to)


class Encoder:
    def encode(self, texts):
        return [[SpanVector(0, len(text), struct.pack("f", 0.8))] for text in texts]

    def cosine(self, query, vectors):
        return [struct.unpack("f", vector)[0] for vector in vectors]


def test_contextual_documents_keep_source_order_attribution_and_scope(tmp_path):
    messages = [
        message("a", "first", "user", "Tide Tower needs a new relay."),
        message("other", "second", "assistant", "This is a separate conversation."),
        message("b", "first", "assistant", "The seal should be blue.", "a"),
        message("c", "first", "assistant", "Another independent fact."),
    ]
    assert list(exchanges(messages)) == [(1, 3)]
    assert render(messages, (1, 3)) == (
        "user: Tide Tower needs a new relay.\nassistant: The seal should be blue."
    )
    index = tmp_path / "exchanges.sqlite3"
    query = message("q", "query", "user", "Where is the Tide Tower relay?")
    observed = contextual_channels(messages, query, Encoder(), database=index)
    assert observed["pairs"] == [(1, 3)] and observed["documents"] == 1
    assert observed["index_bytes"] == index.stat().st_size
    assert set(observed["bm25"]) == {1, 3}
    assert set(observed["semantic"]) == {1, 3}
    assert messages[2].text == "The seal should be blue."


def test_fusion_uses_available_channels_and_no_fixed_rank_cap():
    channels = {"bm25": {1: 1.0}, "anchors": {}, "semantic": dict.fromkeys(range(2, 50), 0.5)}
    calibration = {"bm25": [0.8] * 20, "anchors": [0.2] * 20, "semantic": [0.7] * 20}
    assert fusion_scores(channels, calibration, "calibrated-mean")[1] == 0.8
    assert len(unified(channels, calibration, "rank-max", 1.0)) == 49
    assert len(set(ranks(channels["semantic"]).values())) == 1
    assert set(independent(channels, 0.0, 0.0)) == set(range(1, 50))
    assert fit_monotone([[0, 8], [8, 0]]) == pytest.approx([0.5, 0.5])


def test_projected_scores_do_not_erase_individual_signals_and_curves_match():
    original = {"bm25": {1: 0.7}, "anchors": {}, "semantic": {1: 0.8, 2: 0.2}}
    context = {"bm25": {"2": [0.9, 1]}, "anchors": {}, "semantic": {"1": [0.1, 1]}}
    combined = add_context(original, context)
    assert combined["semantic"] == original["semantic"]
    assert 2 not in original["bm25"] and combined["bm25"][2] == 0.9
    grid = {"lexical": (0.5,), "semantic": (0.3,), "fusion": ("rank-max",), "rank": (1.0,)}
    groups = [{1}, {2}]
    assert dict(independent_curve(combined, groups, grid)) == {"0.5/0.3": (2, 2)}
    assert dict(unified_curve(combined, groups, {}, grid)) == {"rank-max/1": (2, 2)}


def test_persisted_exchange_batches_keep_exact_inputs_and_order(tmp_path, monkeypatch):
    calls = []

    def embed(_, items):
        calls.append([item.ids for item in items])
        return tuple(struct.pack("f", item.ids[0]) for item in items)

    def fake_model(instance):
        instance.signature = "pinned-test"
        instance.dimensions = 1

    monkeypatch.setattr(CachedModelBatches, "__init__", fake_model)
    monkeypatch.setattr(CachedModelBatches, "_embed", embed)
    batch = [SimpleNamespace(ids=[n], attention_mask=[1], type_ids=[0]) for n in (4, 7)]
    target = tmp_path / "compatible.sqlite3"
    with closing(sqlite3.connect(target)) as db:
        cached = ExchangeBatchCache(db)
        first = cached._embed(batch)
        db.commit()
    with closing(sqlite3.connect(target)) as db:
        cached = ExchangeBatchCache(db)
        assert cached._embed(batch) == first
        assert cached._embed(batch[::-1]) == first[::-1]
    assert len(calls) == 2
