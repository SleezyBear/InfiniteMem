from types import SimpleNamespace

import numpy as np
import pytest

torch = pytest.importorskip("torch")

from research.context_development.requirement_binding import (  # noqa: E402
    AVAILABLE,
    FACT,
    INACTIVE,
    PARTIAL,
    SUPPORT,
    UNAVAILABLE,
    WIDTH,
    binding_scores,
    initial_weights,
    originals_for,
)
from research.context_development.requirement_binding_index import (  # noqa: E402
    ContiguousTokens,
    OriginalRepresentations,
)
from research.context_development.requirement_binding_training import (  # noqa: E402
    TorchOps,
    annotated_loss,
    assignment,
    binding_decision_margin,
    known_loss,
)
from research.context_development.requirement_conditional_surplus import (  # noqa: E402
    conditional_surplus,
)
from research.context_development.requirement_supervision import (  # noqa: E402
    Annotation,
    Requirement,
    explicit_bindings,
)


def test_unreviewed_originals_have_no_direct_negative_gradient():
    probabilities = torch.tensor([0.4, 0.8, 0.6], requires_grad=True)
    known_loss(probabilities, {0}, {1}).backward()
    assert probabilities.grad[0] < 0
    assert probabilities.grad[1] > 0
    assert probabilities.grad[2] == 0


def test_conditional_surplus_requires_complete_admitted_originals():
    requirement = Requirement(("need",), AVAILABLE, frozenset({"fact"}), frozenset(),
                              frozenset())
    verified = Annotation((frozenset({"fact"}),), ((requirement,),), frozenset(),
                          True, False, "source_review")
    states = torch.zeros((2, 4))
    states[0, AVAILABLE] = 2
    states[1, INACTIVE] = 2
    states.requires_grad_()
    roles = torch.zeros((2, 3, 3))
    roles[0, 0, FACT] = 0.4
    roles[0, 1, FACT] = 0.8
    roles[1, 2, FACT] = 5
    roles.requires_grad_()
    positions = {"fact": 0, "extra": 1, "inactive": 2}
    loss = conditional_surplus(states, roles, verified, positions)
    assert loss > 0
    loss.backward()
    assert states.grad is None
    assert roles.grad[0, 1, FACT] > 0
    assert roles.grad[0, 0].abs().sum() == 0
    assert roles.grad[1].abs().sum() == 0
    withdrawn = roles.detach().clone()
    withdrawn[0, 0, FACT] = -1
    assert conditional_surplus(states, withdrawn, verified, positions) == 0
    incomplete = Annotation(verified.selections, verified.bindings, frozenset(),
                            False, False, "source_review")
    assert conditional_surplus(states, roles, incomplete, positions) == 0


def test_conditional_surplus_preserves_one_complete_tied_alternative():
    a = Requirement(("need",), AVAILABLE, frozenset({"a"}), frozenset(), frozenset())
    b = Requirement(("need",), AVAILABLE, frozenset({"b"}), frozenset(), frozenset())
    verified = Annotation((a.facts, b.facts), ((a,), (b,)), frozenset(),
                          True, False, "source_review")
    states = torch.zeros((1, 4))
    states[0, AVAILABLE] = 1
    roles = torch.zeros((1, 2, 3))
    roles[0, :, FACT] = 0.4
    roles.requires_grad_()
    positions = {"a": 0, "b": 1}
    conditional_surplus(states, roles, verified, positions).backward()
    assert roles.grad[0, 0].abs().sum() == 0
    assert roles.grad[0, 1, FACT] > 0
    second_only = roles.detach().clone()
    second_only[0, 0, FACT] = -1
    assert conditional_surplus(states, second_only, verified, positions) == 0


def test_relative_surplus_pushes_required_evidence_above_admitted_extra():
    need = Requirement(("need",), AVAILABLE, frozenset({"fact"}), frozenset(), frozenset())
    verified = Annotation((need.facts,), ((need,),), frozenset(), True, False, "source_review")
    states = torch.zeros((1, 4))
    states[0, AVAILABLE] = 1
    roles = torch.zeros((1, 2, 3))
    roles[0, 0, FACT] = 0.3
    roles[0, 1, FACT] = 0.6
    roles.requires_grad_()
    positions = {"fact": 0, "extra": 1}
    conditional_surplus(states, roles, verified, positions, relative=True).backward()
    assert roles.grad[0, 0, FACT] < 0
    assert roles.grad[0, 1, FACT] > 0


def test_compact_resident_source_and_append_parity(tmp_path, monkeypatch):
    graph, head, path = (tmp_path / name for name in ("encoder", "head", "derived.sqlite3"))
    graph.write_bytes(b"encoder")
    head.write_bytes(b"head")
    model = SimpleNamespace(weights={"tokens": np.ones((1, WIDTH), dtype="f")},
                            tokenizer=SimpleNamespace(window=512),
                            encoder=SimpleNamespace(lookup=None))

    def encode(_index, records):
        for original in records:
            yield np.full((2, WIDTH), len(original.text) / 10, dtype=np.float32)

    monkeypatch.setattr(OriginalRepresentations, "_encode_uncached", encode)
    initial = SimpleNamespace(id="old", timestamp="", role="user", text="old")
    updated = SimpleNamespace(id="old", timestamp="", role="user", text="updated")
    fresh = SimpleNamespace(id="new", timestamp="", role="user", text="fresh")
    index = OriginalRepresentations(path, model, graph, head, compact=True)
    index.extend([initial])
    reader = OriginalRepresentations(path, model, graph, head, compact=True, resident_bytes=4096)
    assert reader.resident.keys() == {"old"}
    np.testing.assert_array_equal(index.get([initial]), reader.get([initial]))
    before_append = reader.get([updated, fresh])
    assert not np.array_equal(reader.get([initial])[0], before_append[0])
    reader.extend([updated, fresh])
    assert reader.resident.keys() == {"old", "new"}
    np.testing.assert_array_equal(before_append, reader.get([updated, fresh]))
    np.testing.assert_array_equal(before_append, index.get([updated, fresh]))


def test_alternatives_remain_alternatives_after_slot_matching():
    a = Requirement(("reason",), AVAILABLE, frozenset({"answer"}), frozenset({"anchor"}),
                    frozenset({("anchor", "answer")}))
    b = Requirement(("reason",), AVAILABLE, frozenset({"duplicate"}), frozenset({"anchor"}),
                    frozenset({("anchor", "duplicate")}))
    annotation = Annotation(
        (frozenset({"answer", "anchor"}), frozenset({"duplicate", "anchor"})),
        ((a,), (b,)), frozenset(), True, False, "reviewed",
    )
    history = [SimpleNamespace(id=i) for i in ("answer", "duplicate", "anchor", "unjudged")]
    status = torch.tensor([[-8., 8., -8., -8.]])
    context = torch.zeros((1, 4, 48))
    model = SimpleNamespace(direct=False, head={"relation": torch.zeros(48)})
    one = torch.tensor([[[-8., 8., -8.], [8., -8., -8.], [-8., -8., 8.], [-8., 8., -8.]]])
    two = one.clone()
    two[:, 1, :] = one[:, 0, :]
    first, *_ = annotated_loss(model, (status, one, context), annotation, history)
    both, *_ = annotated_loss(model, (status, two, context), annotation, history)
    swapped, *_ = annotated_loss(
        model, (status, one[:, [1, 0, 2, 3]], context), annotation, history,
    )
    assert first < both
    torch.testing.assert_close(first, swapped)


def test_capacity_and_inactive_slots_are_explicit():
    np.testing.assert_equal(assignment(np.array([[1., 0.], [0., 1.]])), (1, 0))
    with pytest.raises(ValueError, match="capacity"):
        assignment(np.zeros((3, 2)))
    states = np.eye(4)[[INACTIVE, UNAVAILABLE, PARTIAL, AVAILABLE]]
    logits = np.eye(3)[np.array([[FACT, FACT, FACT], [SUPPORT, FACT, SUPPORT],
                                 [0, SUPPORT, 0], [FACT, SUPPORT, 0]])]
    originals = [SimpleNamespace(id=i) for i in ("fact", "anchor", "distractor")]
    selected, _ = originals_for(states, logits, originals)
    assert selected == ("fact", "anchor")


def test_union_training_sign_matches_both_live_categorical_decisions():
    rng = np.random.default_rng(359)
    state = rng.normal(size=(9, 4)).astype("f")
    role = rng.normal(size=(9, 30, 3)).astype("f")
    messages = [SimpleNamespace(id=str(i)) for i in range(role.shape[1])]
    prediction, _ = originals_for(state, role, messages)
    margin = binding_decision_margin(torch.tensor(state), torch.tensor(role)).numpy()
    assert prediction == tuple(m.id for m, score in zip(messages, margin, strict=True) if score > 0)
    states = np.tile(np.array([[0.5, 0.4, 0.3, 0.1]], dtype="f"), (9, 1))
    assert (binding_decision_margin(torch.tensor(states), torch.tensor(role)) < 0).all()


def test_invalid_explicit_relationship_does_not_enter_supervision():
    row = {
        "history": [{"id": "fact"}],
        "requirement_bindings": [[{
            "requirement": "fact", "availability": "available", "facts": ["fact"],
            "dependencies": [["unavailable", "fact"]],
        }]],
    }
    with pytest.raises(ValueError, match="both originals"):
        explicit_bindings(row, (frozenset({"fact"}),))


def test_torch_and_cpu_kernels_match_and_gradient_has_correct_direction():
    rng = np.random.default_rng(528)
    initial = {"tokens": rng.normal(size=(256, 48)).astype("f") / 16}
    initial |= {k: rng.normal(size=(48, 48)).astype("f") / 7
                for k in ("q", "k", "v", "own", "other")}
    weights = initial_weights(3, initial)
    tokens = rng.normal(size=(11, 48)).astype("f")
    owners = np.array([0, 0, 1, 1, 1, 2, 2, 3, 3])
    metadata = rng.normal(size=(4, 11)).astype("f")
    parents = np.array([-1, 0, -1, 1])
    tensors = {k: torch.tensor(v, requires_grad=True) for k, v in weights.items()}
    scores = binding_scores(torch.tensor(tokens), 2, torch.tensor(owners), torch.tensor(metadata),
                            torch.tensor(parents), tensors, TorchOps)
    reference = binding_scores(tokens, 2, owners, metadata, parents, weights)
    for result, expected in zip(scores, reference, strict=True):
        np.testing.assert_allclose(result.detach().numpy(), expected, atol=3e-6)
    reduced = binding_scores(tokens, 2, owners, metadata, parents, weights, ContiguousTokens)
    for result, expected in zip(reduced, reference, strict=True):
        np.testing.assert_allclose(result, expected, atol=3e-6)
    scores[1][1, 1, SUPPORT].backward()
    direction = tensors["slots"].grad.numpy()
    norm = np.linalg.norm(direction)
    assert norm > 0
    epsilon = 0.002
    plus = weights | {"slots": weights["slots"] + epsilon * direction / norm}
    minus = weights | {"slots": weights["slots"] - epsilon * direction / norm}
    lhs = binding_scores(tokens, 2, owners, metadata, parents, plus)[1][1, 1, SUPPORT]
    rhs = binding_scores(tokens, 2, owners, metadata, parents, minus)[1][1, 1, SUPPORT]
    assert (lhs - rhs) / (2 * epsilon) == pytest.approx(norm, abs=5e-4)
