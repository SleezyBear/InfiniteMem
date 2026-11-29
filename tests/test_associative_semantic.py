import json
import sqlite3
from contextlib import closing
from dataclasses import asdict
from math import sqrt
from struct import pack, unpack

import pytest

from llm_memory_lab.breadth import BREADTH_CONFIGS
from llm_memory_lab.derived import DerivedIndexError, DerivedIndexes, SpanVector
from llm_memory_lab.experimental import _additive_seeds, _protect_broad, retrieve_for_policy
from llm_memory_lab.external import _stable_trace
from llm_memory_lab.external_data import longmem_history
from llm_memory_lab.lifecycle import CompletionUnknown, answer
from llm_memory_lab.lm_studio import Completion
from llm_memory_lab.memory import (
    COMBINED_POLICY,
    GRAPH_POLICY,
    PROTECTED_POLICY,
    SEMANTIC_POLICY,
    Bundle,
    Candidate,
    RetrievalConfig,
    Source,
    assemble,
    retrieve,
)
from llm_memory_lab.replay import replay_fixture, retrieve_trace
from llm_memory_lab.store import MemoryBlocked, Message, MessageStore


class FakeEncoder:
    signature = "deterministic-test-v1"
    dimensions = 2

    def __init__(self):
        self.encoded = []
        self.fail = False

    def encode(self, texts):
        self.encoded.extend(texts)
        if self.fail:
            raise ValueError("fake encoding failed")
        return [[SpanVector(0, len(text), pack("<ff", *self._vector(text)))] for text in texts]

    @staticmethod
    def _vector(text):
        pair = (1, 0.1) if any(word in text for word in ("slabs", "outdoor")) else (0.1, 1)
        norm = sqrt(sum(value * value for value in pair))
        return tuple(value / norm for value in pair)

    @staticmethod
    def cosine(query, vectors):
        x, y = unpack("<ff", query)
        return [x * a + y * b for a, b in (unpack("<ff", vector) for vector in vectors)]


def record(source_id, text, conversation="thread"):
    return Message(source_id, conversation, "2032-01-01T00:00:00Z", "user", text)


def store_with_indexes(tmp_path, *, encoder=None, graph=True):
    index = DerivedIndexes(graph=graph, encoder=encoder)
    store = MessageStore(tmp_path / "index.sqlite3", index)
    store.rebuild_derived()
    return store


@pytest.mark.parametrize(
    "name,limit",
    [
        ("bm25-1", 1),
        ("fts5-bm25-dialogue-v1", 2),
        ("bm25-3", 3),
        ("bm25-4", 4),
        ("bm25-6", 6),
        ("graph-6", 6),
    ],
)
def test_offline_breadth_caps_keep_deterministic_broad_order(tmp_path, name, limit):
    store = store_with_indexes(tmp_path)
    sources = [record(str(i), "sapphire", str(i)) for i in range(5)]
    store.ingest(sources)
    config = BREADTH_CONFIGS[name]
    for _ in range(2):
        row, _ = retrieve_trace(store, record("q", "sapphire"), config)
        assert row["selected_ids"] == [s.id for s in sources[:limit]]
        assert row["candidate_paths"][0]["cap"] == 12
        assert all(paths == ["broad"] for paths in row["seed_provenance"].values())


def test_additive_skips_duplicates_without_deeper_path_search(tmp_path):
    store = store_with_indexes(tmp_path)
    store.ingest(
        [record("a", "sapphire"), record("b", "sapphire"), record("c", "pine"), record("d", "oak")]
    )
    with store.snapshot() as db:
        broad = retrieve(db, record("q", "sapphire"), RetrievalConfig())
        first = broad.bundles[0]
        extras = retrieve(db, record("q", "pine oak"), RetrievalConfig()).bundles
        for key in ("additive-1", "additive-2"):
            result = _additive_seeds(db, broad, [first, extras[0]], BREADTH_CONFIGS[key], None)
            assert [bundle.seed.message.id for bundle in result] == ["a", "b", "c"]
        second = BREADTH_CONFIGS["additive-2"]
        assert [b.seed.message.id for b in _additive_seeds(db, broad, extras, second, None)] == [
            "a",
            "b",
            "c",
            "d",
        ]
        one = retrieve(db, record("q", "pine"), RetrievalConfig())
        assert _additive_seeds(db, one, extras, second, None) == extras
        empty = retrieve(db, record("q", "unmatched"), RetrievalConfig())
        assert _additive_seeds(db, empty, extras, second, None) == extras


def test_additive_retains_broad_and_reports_whole_bundle_packing(tmp_path):
    store = store_with_indexes(tmp_path, encoder=FakeEncoder())
    store.ingest(
        [
            record("a", "sapphire " + "a " * 1050, "thread-a"),
            record("b", "sapphire " + "b " * 2000, "thread-b"),
            record("c", "outdoor", "thread-c"),
        ]
    )
    question = record("current", "sapphire", "new")
    case = BREADTH_CONFIGS["additive-2"]
    with store.snapshot() as db:
        tables = ("messages", "memory_edges", "memory_vectors")
        before = {t: db.execute(f"SELECT * FROM {t}").fetchall() for t in tables}
    trace, packed = retrieve_trace(store, question, case)
    assert trace["selected_ids"][:2] == trace["additive_broad_ids"]
    assert len(trace["selected_ids"]) == len(set(trace["selected_ids"])) <= 4
    assert all(
        trace["selection_reasons"][source] == "preserved_broad"
        for source in trace["additive_broad_ids"]
    )
    assert packed.characters <= 6000
    assert trace["limits"]["budget_omitted_ids"]
    assert question.id not in trace["included_ids"]
    old, _ = retrieve_trace(
        store, record("q", "unmatched"), RetrievalConfig(policy=COMBINED_POLICY)
    )
    new, _ = retrieve_trace(store, record("q", "unmatched"), case)
    assert (old["selected_ids"], old["context_json"]) == (new["selected_ids"], new["context_json"])
    with store.snapshot() as db:
        assert all(db.execute(f"SELECT * FROM {t}").fetchall() == before[t] for t in tables)
    store._start_answer(question)
    with pytest.raises(MemoryBlocked):
        retrieve_trace(store, record("later", "sapphire"), case)


def test_protection_reserves_one_slot_and_preserves_existing_order(tmp_path):
    store = store_with_indexes(tmp_path, encoder=FakeEncoder())
    sources = [record("lexical", "sapphire"), record("anchor", "pine"), record("semantic", "oak")]
    store.ingest(sources)
    config = RetrievalConfig(policy=PROTECTED_POLICY)
    with pytest.raises(ValueError, match="at most two seeds"):
        RetrievalConfig(policy=PROTECTED_POLICY, top_k=3)
    with pytest.raises(ValueError, match="6,000 characters"):
        RetrievalConfig(policy=PROTECTED_POLICY, max_context_chars=6001)
    with store.snapshot() as db:
        broad = retrieve(db, record("q", "sapphire"), RetrievalConfig())
        lex, anchor, semantic = (Bundle(Source(i, msg), (), ()) for i, msg in enumerate(sources, 1))
        chosen, provenance = _protect_broad(db, broad, [anchor, semantic], ("semantic",), config)
        assert chosen == [broad.bundles[0], anchor]
        assert not provenance
        prior = [semantic, lex]
        assert _protect_broad(db, broad, prior, ("semantic",), config) == (prior, ("semantic",))
        empty = retrieve(db, record("q", "unmatched"), RetrievalConfig())
        assert _protect_broad(db, empty, prior, ("semantic",), config) == (prior, ("semantic",))
        assert broad.candidates[0] == Candidate(lex.seed, broad.candidates[0].score)


def test_protected_live_trace_is_deterministic_and_read_only(tmp_path):
    store = store_with_indexes(tmp_path, encoder=FakeEncoder())
    store.ingest(
        [
            record("semantic", "The outdoor idea needs daylight."),
            record("lexical", "Slabs can be stored in the shed."),
            record("later", "It needs ventilation."),
            record("neighbor", "I left the doors open."),
        ]
    )
    question = record("current", "slabs", "new")
    config = RetrievalConfig(policy=PROTECTED_POLICY, max_context_chars=600)
    with store.snapshot() as db:
        prior = {
            table: db.execute(f"SELECT * FROM {table}").fetchall()
            for table in ("messages", "memory_edges", "memory_vectors")
        }
        result = retrieve_for_policy(db, question, config, store.derived)
        seed_ids = [bundle.seed.message.id for bundle in result.bundles]
        assert seed_ids[0] == "lexical"
        assert len(seed_ids) == len(set(seed_ids)) <= 2
        assert sum(item.evidence is not None for b in result.bundles for item in b.expansions) <= 1
        assert assemble(question, result.bundles, config.max_context_chars).characters <= 600
    first, _ = retrieve_trace(store, question, config)
    second, _ = retrieve_trace(store, question, config)
    first.pop("timings_ms")
    second.pop("timings_ms")
    assert first == second
    assert first["protected_broad_id"] == "lexical"
    assert "broad" in first["seed_provenance"]["lexical"]
    assert question.id not in first["included_ids"]
    no_lexical = record("other", "outsides")
    old, _ = retrieve_trace(store, no_lexical, RetrievalConfig(policy=COMBINED_POLICY))
    protected, _ = retrieve_trace(store, no_lexical, RetrievalConfig(policy=PROTECTED_POLICY))
    assert old["selected_ids"] == protected["selected_ids"]
    assert old["context_json"] == protected["context_json"]
    with store.snapshot() as db:
        for table, rows in prior.items():
            assert db.execute(f"SELECT * FROM {table}").fetchall() == rows
        with pytest.raises(ValueError, match="current question"):
            retrieve_for_policy(db, store.messages("thread")[0], config, store.derived)


@pytest.mark.parametrize(
    "settings", [RetrievalConfig(policy=PROTECTED_POLICY), BREADTH_CONFIGS["additive-2"]]
)
def test_experimental_retrieval_is_invariant_under_external_relabeling(tmp_path, settings):
    first = {
        "question_id": "example",
        "question_type": "synthetic",
        "question": "Where are the slabs?",
        "question_date": "2024/04/02 (Tue) 11:00",
        "haystack_dates": ["2024/04/01 (Mon) 11:00"],
        "haystack_session_ids": ["marked_session"],
        "haystack_sessions": [
            [
                {"role": "user", "content": "The outdoor idea needs light.", "has_answer": False},
                {"role": "user", "content": "I stored the slabs indoors.", "has_answer": True},
            ]
        ],
        "answer_session_ids": ["marked_session"],
        "answer": "Indoors.",
    }
    adapted = longmem_history(first, 0, "development")
    first["answer_session_ids"] = []
    first["answer"] = "Unrelated annotation."
    first["haystack_sessions"][0][1]["has_answer"] = False
    relabeled = longmem_history(first, 0, "development")
    assert adapted.cases[0].labels != relabeled.cases[0].labels
    assert adapted.messages == relabeled.messages
    store = store_with_indexes(tmp_path, encoder=FakeEncoder())
    store.ingest(adapted.messages)
    a, _ = retrieve_trace(store, adapted.cases[0].question, settings)
    b, _ = retrieve_trace(store, relabeled.cases[0].question, settings)
    assert _stable_trace(a) == _stable_trace(b)


def test_graph_preserves_ambiguous_candidates_and_traverses_one_hop(tmp_path):
    store = store_with_indexes(tmp_path)
    sources = [
        record("first", "I considered the Quartz coupler."),
        record("folder", "I put the invoice away."),
        record("appointment", "My next check is on Friday."),
        record("reason", "It cracks in a hot room."),
    ]
    store.ingest(sources[:3])
    question = record("q", "What was the issue with the Quartz coupler?", "new")
    config = RetrievalConfig(policy=GRAPH_POLICY)
    with store.snapshot() as db:
        assert not retrieve_for_policy(db, question, config, store.derived).extra_limit_saturated
    store.append(sources[3])
    with store.snapshot() as db:
        assert db.execute("PRAGMA foreign_key_check").fetchall() == []
        original_edges = db.execute("SELECT * FROM memory_edges ORDER BY newer,older").fetchall()
        first = retrieve_for_policy(db, question, config, store.derived)
        repeated = retrieve_for_policy(db, question, config, store.derived)
    assert [edge[:2] for edge in original_edges] == [(4, 1), (4, 2), (4, 3)]
    assert first.bundles == repeated.bundles
    expansion = first.bundles[0].expansions[-1]
    assert expansion.source.message == sources[3]
    assert expansion.evidence["interpretation"] == "provisional"
    assert expansion.evidence["cue"] == {"source": "reason", "start": 0, "end": 2, "text": "It"}
    reopened = MessageStore(store.path, DerivedIndexes(graph=True))
    with reopened.snapshot() as db:
        reopened.derived.verify(db)
        assert retrieve_for_policy(db, question, config, reopened.derived).bundles == first.bundles
    store.rebuild_derived()
    with store.snapshot() as db:
        assert db.execute("SELECT * FROM memory_edges ORDER BY newer,older").fetchall() == (
            original_edges
        )
    assert store.messages("thread") == sources


def test_duplicate_conflict_and_failed_vector_batch_leave_sources_and_indexes_intact(tmp_path):
    encoder = FakeEncoder()
    store = store_with_indexes(tmp_path, encoder=encoder)
    original = record("a", "Original slabs")
    store.ingest([original, original])
    store.ingest([original])
    assert encoder.encoded == [original.text]
    with pytest.raises(ValueError, match="Conflicting immutable source ID"):
        store.ingest([record("b", "A new record"), record("a", "Altered original")])
    encoder.fail = True
    with pytest.raises(ValueError, match="fake encoding failed"):
        store.append(record("b", "It needs work."))
    assert store.messages("thread") == [original]
    with store.snapshot() as db:
        store.derived.verify(db)
        assert db.execute("SELECT count(*) FROM memory_vectors").fetchone() == (1,)
        assert db.execute("SELECT count(*) FROM memory_edges").fetchone() == (0,)
    with pytest.raises(sqlite3.Error, match="memory_index_profile"):
        MessageStore(store.path).append(record("b", "Cannot use an unconfigured writer."))
    encoder.fail = False
    store.rebuild_derived()
    assert store.messages("thread") == [original]


def test_detects_missing_incompatible_and_incomplete_indexes(tmp_path):
    index = DerivedIndexes(encoder=FakeEncoder())
    store = MessageStore(tmp_path / "vectors.sqlite3", index)
    with store.snapshot() as db, pytest.raises(DerivedIndexError, match="missing or incompatible"):
        index.verify(db)
    store.rebuild_derived()
    store.ingest([record("a", "Original slabs")])
    replacement = FakeEncoder()
    replacement.signature = "changed-preprocessing"
    newer = MessageStore(store.path, DerivedIndexes(encoder=replacement))
    with newer.snapshot() as db, pytest.raises(DerivedIndexError, match="missing or incompatible"):
        newer.derived.verify(db)
    with closing(sqlite3.connect(store.path)) as db, db:
        db.execute("DELETE FROM memory_vectors")
    with store.snapshot() as db, pytest.raises(DerivedIndexError, match="stale or incomplete"):
        store.derived.verify(db)
    store.rebuild_derived()
    with store.snapshot() as db:
        store.derived.verify(db)


def test_inference_guard_blocks_indexing_rebuilding_and_query_encoding(tmp_path):
    encoder = FakeEncoder()
    store = store_with_indexes(tmp_path, encoder=encoder)
    first = record("first", "Prior information.")
    store.ingest([first])
    active = record("active", "It needs attention.")
    config = RetrievalConfig(policy=COMBINED_POLICY)

    class Backend:
        def complete(self, _messages):
            with pytest.raises(MemoryBlocked):
                store.ingest([record("bad", "No uncommitted source.")])
            with pytest.raises(MemoryBlocked):
                store.rebuild_derived()
            with pytest.raises(MemoryBlocked), store.snapshot() as db:
                retrieve_for_policy(db, record("query", "Outdoor work?"), config, store.derived)
            raise TimeoutError

    with pytest.raises(CompletionUnknown):
        answer(store, Backend(), active, [])
    assert encoder.encoded == [first.text, active.text]
    assert store.messages("thread") == [first, active]
    with pytest.raises(MemoryBlocked):
        store.rebuild_derived()
    with pytest.raises(MemoryBlocked), store.snapshot():
        pytest.fail("An uncertain completion must keep semantic retrieval locked.")


def test_completed_assistant_output_is_indexed_before_next_lookup(tmp_path):
    encoder = FakeEncoder()
    store = store_with_indexes(tmp_path, encoder=encoder)
    question = record("first", "What should I know about the pavement?")

    class Backend:
        def complete(self, _messages):
            assert encoder.encoded == [question.text]
            return Completion("fake-backend", "stop", "It has cracked slabs.")

    answer(store, Backend(), question, [])
    saved = store.messages(question.conversation_id)
    assert saved[1].text == "It has cracked slabs."
    assert saved[1].model == "fake-backend"
    assert encoder.encoded == [question.text, saved[1].text]
    with store.snapshot() as db:
        store.derived.verify(db)
        assert db.execute("SELECT newer, older FROM memory_edges").fetchall() == [(2, 1)]
        assert db.execute("SELECT source FROM memory_vectors ORDER BY source").fetchall() == [
            (1,),
            (2,),
        ]


def test_semantic_replay_ignores_future_and_eval_labels(tmp_path):
    ordinary = [
        record("a", "Tree roots pushed up the patio slabs."),
        record("b", "The clock will be fixed."),
        record("q", "Which outdoor repair did I need?", "today"),
    ]
    future = record("future", "Which outdoor repair did I need?")
    fixture = tmp_path / "semantic.json"
    config = RetrievalConfig(policy=SEMANTIC_POLICY)

    def replay(records, expected):
        fixture.write_text(
            json.dumps(
                {
                    "transcript": [asdict(item) for item in records],
                    "queries": [
                        {"id": "p", "at": "q", "groups": [{"id": "g", "any_of": [expected]}]}
                    ],
                }
            ),
            encoding="utf-8",
        )
        return replay_fixture(fixture, config, encoder=FakeEncoder())[0]

    earlier = replay(ordinary, "a")
    with_future = replay([*ordinary, future], "b")
    for key in ("candidates", "candidate_paths", "selected_ids", "context_json", "expansion_links"):
        assert earlier[key] == with_future[key]
    assert earlier["candidate_paths"][-1]["candidates"][0]["id"] == "a"
    assert earlier["selection_reasons"]["a"] == "semantic_slot"
    assert "future" not in earlier["context_json"]
