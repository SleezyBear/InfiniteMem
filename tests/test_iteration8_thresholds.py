import struct
from dataclasses import replace

import pytest

from llm_memory_lab.assembly import assemble_provenance, available_sources
from llm_memory_lab.derived import SpanVector
from llm_memory_lab.experimental import _semantic
from llm_memory_lab.iteration8_runner import open_store
from llm_memory_lab.iteration8_threshold_eval import Labels, evaluate_policies, serialized_cost
from llm_memory_lab.iteration8_threshold_report import context_classes, interval
from llm_memory_lab.iteration8_thresholds import (
    Candidates,
    enumerate_candidates,
    expand,
    merge,
    path_admissions,
)
from llm_memory_lab.memory import RetrievalConfig, _serialize, assemble
from llm_memory_lab.store import Message, MessageStore


class Encoder:
    signature = "checkpoint2-test"
    dimensions = 1

    def encode(self, texts):
        return [
            [SpanVector(0, len(text), struct.pack("<f", 0.75 if "sem" in text else 0.1))]
            for text in texts
        ]

    def cosine(self, query, vectors):
        return [struct.unpack("<f", value)[0] for value in vectors]


def message(key, text, thread=None, **details):
    return Message(key, thread or key, "2031-01-01T00:00:00Z", "user", text, **details)


def test_independent_end_to_end_paths_unbounded_and_preserve_all_provenance(tmp_path):
    messages = [message(str(i), "Tide Tower pier sem") for i in range(20)]
    messages.append(message("semantic-only", "sem"))
    q = message("q", "Please find Tide Tower pier?")
    with open_store(tmp_path, Encoder(), len(messages)) as store:
        store.ingest(messages)
        with store.snapshot() as db:
            candidates = enumerate_candidates(store, db, q)
            lexical = path_admissions("bm25", 0.0, candidates)
            anchors = path_admissions("anchors", "all", candidates)
            semantic = path_admissions("semantic", 0.6, candidates)
            combined = merge({"bm25": lexical, "anchors": anchors, "semantic": semantic})
            assert len(lexical) == len(anchors) == 20
            assert len(combined) == len(semantic) == 21
            assert combined[21].keys() == {"semantic"}
            assert combined[1].keys() == {"bm25", "anchors", "semantic"}
            assert combined == merge({"bm25": lexical, "anchors": anchors, "semantic": semantic})
            legacy = _semantic(db, q.text, store.derived.encoder)
            assert [c.source.sequence for c in legacy.candidates] == [
                -seq for _, seq, _, _ in candidates.semantic[:8]
            ]
            limited = enumerate_candidates(store, db, q, diagnostic_limit=4)
            assert set(limited.censored) == {"bm25", "semantic", "anchor:0"}
            assert not candidates.censored


def test_path_boundaries_include_exact_scores_and_keep_anchor_phrases():
    candidates = Candidates(
        [(1, -4), (2, -2), (3, -1)],
        [
            ("alpha", [(1, "thread", None), (2, "thread", None)]),
            ("alpha beta", [(1, "thread", None)]),
        ],
        [(0.3, -3, 0, 4), (0.2, -2, -4, 8)],
        {},
    )
    assert set(path_admissions("bm25", 0.5, candidates)) == {1, 2}
    assert set(path_admissions("semantic", 0.3, candidates)) == {3}
    assert path_admissions("anchors", "episode", candidates)[1] == [
        ["alpha", 1],
        ["alpha beta", 1],
    ]
    assert path_admissions("anchors", "unique", candidates) == {1: [["alpha beta", 1]]}


def test_weak_reply_comes_via_expansion_and_annotations_do_not_change_context(tmp_path):
    original = replace(
        message("proposal", 'A café said "please wait".\n', "thread"),
        role="assistant",
        model="assistant-test",
    )
    reply = message("endorsement", "Tide Tower pier should wait.", "thread", reply_to="proposal")
    distractors = [message(f"n{i}", "Tide Tower pier description " * 30) for i in range(20)]
    source = [original, reply, *distractors]
    q = message("q", "Did we choose Tide Tower pier?")
    rule = {"bm25": 0.0, "anchors": "unique", "semantic": 0.6}
    with open_store(tmp_path, Encoder(), len(source)) as store:
        store.ingest(source)
        with store.snapshot() as db:
            before = db.execute("SELECT * FROM memory_edges ORDER BY newer, older").fetchall()
            candidates = enumerate_candidates(store, db, q)
            lexical = path_admissions("bm25", 0.0, candidates)
            assert 1 not in lexical and 2 in lexical
            bundles, _ = expand(db, lexical, True, {})
            assert any(
                e.source.message == original and e.reason == "explicit_reply"
                for b in bundles
                if b.seed.message == reply
                for e in b.expansions
            )
            found = {"bm25": set(lexical), "semantic": set(), "anchors": set()}
            annotated = Labels([["proposal"]], frozenset(x.id for x in distractors))
            outcomes, details, _, _ = evaluate_policies(
                db, q, source, annotated, candidates, found, rule
            )
            _, unlabelled, _, _ = evaluate_policies(
                db, q, source, Labels([]), candidates, found, rule
            )
            assert details == unlabelled
            assert all(o["packed"]["chars"] <= 6000 for o in outcomes.values())
            bodies = {b.seed.message.id: b.seed for b in bundles}
            exact = _serialize(q, bodies)[1]
            assert serialized_cost(q, bodies) == (len(exact), len(exact.encode("utf-8")))
            measured_before, measured_after = [], []

            def measure(context):
                return serialized_cost(q, context)[0]

            assert measure(available_sources(bundles)) > 6000
            assert assemble(q, bundles, 6000) == assemble(q, bundles, 6000, measure=measure)
            assert assemble_provenance(
                q, bundles, 6000, decisions=measured_before
            ) == assemble_provenance(q, bundles, 6000, decisions=measured_after, measure=measure)
            assert measured_before == measured_after
            assert (
                db.execute("SELECT * FROM memory_edges ORDER BY newer, older").fetchall() == before
            )
        with pytest.raises(ValueError, match="retrieval-only"):
            store._start_answer(q)
        assert store.messages("thread") == [original, reply]
    standard = MessageStore(tmp_path / "standard.sqlite3")
    with standard.snapshot() as db, pytest.raises(ValueError, match="offline"):
        enumerate_candidates(standard, db, q)
    assert RetrievalConfig().top_k == 2


def test_paired_uncertainty_uses_cluster_totals():
    result = interval({"first": [3, 3], "second": [-1, 1]})
    assert result["mean"] == 0.5
    assert result["clusters"] == 2
    assert result["ci95"] == [-1.0, 1.0]


def test_context_diagnostics_count_source_alternatives_and_dependencies():
    outcome = {
        "packed": {"sources": 3, "hits": [0], "irrelevant": 0},
        "unrestricted": {"sources": 4, "hits": [0, 1], "irrelevant": 0},
    }
    trace = {
        "packed": [1, 2, 3],
        "admission": {"1": {}},
        "links": [[1, 2, "", None], [1, 3, "", None], [3, 4, "", None]],
    }
    stats = context_classes(outcome, ({1, 2, 4}, {3}, [(3, 4)], True), trace)
    assert stats == {
        "packed_optional": 1,
        "packed_unlabelled": 0,
        "packed_broken_dependencies": 1,
        "unrestricted_optional": 1,
        "unrestricted_unlabelled": 0,
        "unrestricted_broken_dependencies": 0,
    }
