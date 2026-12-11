from pathlib import Path
from types import SimpleNamespace

import pytest

from llm_memory_lab.store import Message

np = pytest.importorskip("numpy")

from research.context_development.attribution import actor_scores  # noqa: E402
from research.context_development.episode_evidence import (  # noqa: E402
    REPLY_ELLIPSIS,
    episode_units,
)
from research.context_development.semantic_features import (  # noqa: E402
    LiveSemanticFeatures,
    MappedSemanticFeatures,
    PooledEncoder,
    write_memory_map,
)
from research.context_development.semantic_reconciliation import bind_ordinal  # noqa: E402
from research.context_development.temporal import (  # noqa: E402
    agreement,
    event_dates,
    question_interval,
    utterance_date,
)
from research.context_development.unified import option_units  # noqa: E402


def test_native_units_require_real_adjacency_and_complete_bounded_sessions():
    history = [
        Message("question", "thread", "", "user", "Which appointment?"),
        Message("different", "thread", "", "assistant", "The review is on Tuesday.", "model"),
    ]
    frame = SimpleNamespace(
        history=history,
        ids={m.id: i for i, m in enumerate(history)},
        closure=frozenset,
    )
    assert frozenset((0, 1)) in option_units(frame)
    separated = {"thread": ["question", "omitted", "different"]}
    assert option_units(frame, source_sessions=separated) == [frozenset((0,)), frozenset((1,))]
    assert frozenset((0, 1)) in option_units(
        frame, source_sessions={"thread": ["question", "different"]}
    )


def test_an_original_can_refer_to_an_event_before_the_message_timestamp():
    search = question_interval("Where were they in the last week of August 2023?")
    instant = utterance_date("6:31 pm on 2 September, 2023")
    matching = tuple(event_dates("I came back three weeks after I left, 3 days ago.", instant))
    later = tuple(event_dates("I am making plans today.", instant))
    assert agreement(search, matching) > agreement(search, later)
    assert question_interval("Where were they in February 30, 2023?") is None


def test_live_semantic_cache_keeps_the_index_fixed_and_bounds_new_originals(tmp_path):
    cached = tmp_path / "semantic.npz"
    values = np.zeros((1, 384), dtype="f")
    values[0, 0] = 1
    np.savez(cached, texts=["indexed original"], vectors=values)
    encoder = SimpleNamespace(tokenizer=None, session=None, np=np, pad=0)
    semantic = LiveSemanticFeatures(cached, encoder, dynamic_limit=1)
    indexed = semantic.vectors
    row = np.roll(values[0], 1)
    semantic.model = SimpleNamespace(encode=lambda texts: [
        [SimpleNamespace(vector=row.tobytes())] for _ in texts
    ])

    result = semantic.matrix(iter(["question", "indexed original", "appended original"]))
    assert np.array_equal(result, np.stack((row, values[0], row)))
    assert list(semantic.dynamic) == ["appended original"]
    assert semantic.vectors is indexed
    assert semantic.index == {"indexed original": 0}


def test_mapped_semantic_cache_preserves_exact_vectors(tmp_path):
    source = tmp_path / "semantic.npz"
    target = tmp_path / "mapped"
    vectors = np.random.default_rng(42).normal(size=(3, 384)).astype("f")
    names = ["one", "two", "three"]
    np.savez(source, texts=names, vectors=vectors)
    write_memory_map(source, target)
    encoder = SimpleNamespace(tokenizer=None, session=None, np=np, pad=0)
    semantic = MappedSemanticFeatures(target, encoder)
    assert isinstance(semantic.vectors, np.memmap)
    assert np.array_equal(semantic.matrix(reversed(names)), vectors[::-1])


def test_per_span_cache_is_independent_of_previous_requests(tmp_path, monkeypatch):
    def tokenize(text):
        return SimpleNamespace(overflowing=[], text=text)

    def encode_batch(self, encodings):
        return [
            np.eye(384, dtype="f")[len(span.text) + len(encodings)].tobytes()
            for span in encodings
        ]

    monkeypatch.setattr(PooledEncoder, "_embed", encode_batch)
    encoder = SimpleNamespace(
        tokenizer=SimpleNamespace(encode=tokenize), session=None, np=np, pad=0,
    )
    cold = LiveSemanticFeatures(tmp_path / "cold.npz", encoder, canonical_spans=True)
    warm = LiveSemanticFeatures(tmp_path / "warm.npz", encoder, canonical_spans=True)
    warm.matrix(["earlier question", "first original"])
    evidence = ["current question", "first original", "newly appended original"]

    assert np.array_equal(cold.matrix(evidence), warm.matrix(evidence))
    assert warm.dynamic.keys() >= set(evidence)


def test_named_participant_binding_stays_local_to_an_attributed_session():
    messages = [
        Message("greeting", "main", "", "user", "Hey Max!"),
        Message("answer", "main", "", "assistant", "I chose the green bike.", "model"),
        Message("other", "other", "", "assistant", "I picked yellow.", "model"),
    ]
    query = "Which bike did Max choose?"
    assert actor_scores(query, messages, messages).tolist() == [-1.0, 1.0, 0.0]
    assert actor_scores("Which bike was chosen?", messages, messages).tolist() == [0.0, 0.0, 0.0]


def test_ordinal_binding_keeps_the_question_for_an_elliptical_reply():
    messages = [
        Message("earlier", "thread", "", "user", "I collect books."),
        Message("prompt", "thread", "", "assistant", "Do you like Le Guin?", "model"),
        Message("answer", "thread", "", "user", "I do. I think she writes well."),
    ]
    frame = SimpleNamespace(
        question=Message("query", "active", "", "user", "Who did the first speaker like?"),
        history=messages,
        ids={message.id: i for i, message in enumerate(messages)},
        closure=frozenset,
    )
    semantic = SimpleNamespace(cosines=lambda _, history: [0.0] * len(history))
    binding = bind_ordinal(frame, messages, np.zeros(len(messages), dtype="f"))
    units = episode_units(frame, messages, semantic, reply_ellipsis=REPLY_ELLIPSIS)

    assert binding.tolist() == [1.0, -1.0, 1.0]
    assert any(unit == {1, 2} and features["antecedent"] for unit, features, _, _ in units)


def test_fixture_oracle_requires_a_complete_alternative(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "scripts"))
    from research.context_development.fixture_eval import oracle

    frame = SimpleNamespace(ids={"direct": 0, "other": 1}, costs=[4, 5], closure=frozenset)
    strictly_required = {"groups": [["direct"], ["missing_support"]]}
    assert oracle(strictly_required, frame, None, {0}, len, 2) == ([0], {"sufficient": False})

    approved_alternatives = {"alternatives": [["direct", "missing_support"], ["other"]]}
    assert oracle(approved_alternatives, frame, None, {0}, len, 2) == (
        [0, 1],
        {"sufficient": True},
    )
