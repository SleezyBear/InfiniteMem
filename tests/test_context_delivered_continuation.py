from collections import Counter
from types import SimpleNamespace

from research.context_development import evaluate_delivered_head as evaluate
from research.context_development import fit_delivered_continuation as training
from research.context_development import fit_routed_completion as routed


def test_targets_use_full_packed_evidence_and_keep_unreviewed_changes_unlabeled(monkeypatch):
    def proposed_result(view, incumbent, offers, count, limit, model, removal, *, protected):
        assert protected == frozenset()
        _, candidate, _ = offers[0]
        return {
            1: frozenset({0, 1}),
            2: frozenset({0, 1, 2}),
            3: frozenset({0, 3}),
        }[candidate]

    monkeypatch.setattr(training, "select", proposed_result)
    monkeypatch.setattr(training, "comparison", lambda view, initial, a, b, direction: b)
    names = ("anchor", "statement", "reply", "unreviewed")
    frame = SimpleNamespace(
        history=[SimpleNamespace(id=name) for name in names],
        ids={name: i for i, name in enumerate(names)},
        closure=frozenset,
    )
    rows = [
        ({}, {"id": "query", "stock": ["anchor"]}, SimpleNamespace(frame=frame),
         frozenset({0}), [(0, 1, 1), (0, 2, 1), (0, 3, 1)], [frozenset({1, 2})],
         len, 3, [], [], (), None),
    ]
    counts = Counter()
    assert list(training.delivered_targets(rows, None, counts)) == [
        ("query", 1, False), ("query", 2, True),
    ]
    assert counts == {"complete_context_added": 1, "no_complete_context_added": 1,
                      "unreviewed_changed_contexts_excluded": 1}


def test_routed_training_covers_nonadjacent_evidence_and_sufficient_contexts(monkeypatch):
    names = ("stock", "support", "offered")
    frame = SimpleNamespace(ids={name: i for i, name in enumerate(names)}, closure=frozenset,
                            history=[SimpleNamespace(id=name) for name in names])
    view = SimpleNamespace(frame=frame, row=lambda i, *_: i)
    monkeypatch.setattr(routed, "pack_original", lambda _view, kept, i, *_: kept | {i})
    row = {"id": "query", "stock": ["stock"], "pool": list(frame.ids)}
    common = (view, frozenset({0}), [(0, 2, 1)])
    rows = [({}, row, *common, [goal], len, 3, [], [], (), None)
            for goal in (frozenset({0, 1}), frozenset({0}))]
    counts = Counter()
    assert list(routed.completion_targets(rows, None, counts)) == [
        ("query", 1, True), ("query", 1, False), ("query", 2, False),
    ]
    assert counts == {"complete_context_added": 1, "positive_outside_adjacent_candidates": 1,
                      "unreviewed_changed_contexts_excluded": 1, "already_complete_no_edit": 2}


def test_routed_selection_ranks_only_current_routed_candidates_before_exact_packing(monkeypatch):
    frame = SimpleNamespace(ids={"kept": 0, "new": 1, "adjacent": 2}, closure=frozenset)
    view = SimpleNamespace(frame=frame, row=lambda i, *_: i)
    incumbent = frozenset({0})
    model = SimpleNamespace(network=SimpleNamespace(forward=lambda x: (x[:, None],)))

    def pack(_view, kept, original, protected, count, limit, _removal):
        assert original == 1 and protected == incumbent
        result = kept | {original}
        return result if count(result) <= limit else kept

    monkeypatch.setattr(evaluate, "pack_original", pack)
    kwargs = {"protected": incumbent}
    args = (("kept", "new"), view, incumbent, [(0, 2, 1)], len)
    assert evaluate.select_routed(*args, 2, model, **kwargs) == {0, 1}
    assert evaluate.select_routed(*args, 1, model, **kwargs) == {0}
