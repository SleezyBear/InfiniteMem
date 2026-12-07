from types import SimpleNamespace

import numpy as np

from llm_memory_lab.store import Message
from research.context_evidence_set.model import Evidence, Model, pack
from research.context_evidence_set.train import actions
from research.context_interaction.model import Network, sigmoid
from research.context_selection_phase2.model import DIM, Frame


def test_finished_witness_stops_even_when_other_alternative_is_unselected():
    example = SimpleNamespace(
        complete=[frozenset({0, 1}), frozenset({2})], negative={3}, partial=[]
    )
    paths = {part: (missing, wrong, stop) for part, missing, wrong, stop in actions(example, True)}
    assert paths[frozenset()] == ({0, 1, 2}, {3}, False)
    assert paths[frozenset({0})] == ({1, 2}, {3}, False)
    assert paths[frozenset({2})] == (set(), {0, 1, 3}, True)


def test_batched_relation_features_match_training_features():
    question = Message("q", "now", "", "user", "When was the concert moved?")
    originals = [
        Message("a", "old", "2025-01-01", "assistant", "What time did the concert move to?"),
        Message("b", "old", "2025-01-02", "user", "It moved to 9 PM.", reply_to="a"),
        Message("c", "other", "2025-01-03", "user", "The concert is at the library."),
    ]
    rng = np.random.default_rng(29)
    frame = Frame(
        question,
        originals,
        rng.random((3, DIM), dtype="f"),
        rng.random((2, DIM), dtype="f"),
        ["concert"],
    )
    bank = rng.random((3, 2, 84), dtype="f")
    nodes = Network.create(rng.random((3, 252), dtype="f"), 3, 8)
    evidence = Evidence(frame, bank, Model(nodes, None, None))
    pairs = np.stack([evidence.pair(1, i) for i in range(3)])
    edges = Network.create(pairs, 5, 10)
    evidence.model.edges = edges
    expected = sigmoid(edges.forward(pairs)[0])
    np.testing.assert_allclose(expected, evidence.relationships(1), atol=2e-6)


def test_direct_evidence_packs_native_reply_before_optional_stock():
    class FixedAction:
        residual = False

        class step:
            @staticmethod
            def forward(_):
                return np.array([[0.1], [0.9], [0.2], [0.5]]), None

    frame = SimpleNamespace(
        ids={"question": 0, "answer": 1, "stock": 2},
        price=lambda items: sum([10, 10, 5981][i] for i in items),
    )
    evidence = SimpleNamespace(
        frame=frame,
        length=3,
        model=FixedAction(),
        units=[{0}, {0, 1}, {2}],
        actions=lambda *_, **__: None,
        roles=np.zeros((3, 3), dtype="f"),
    )
    core, final, selected = pack(evidence, ["stock"])
    assert core == final == {0, 1}
    assert selected == [1]
