from types import SimpleNamespace

import numpy as np

from llm_memory_lab.store import Message, MessageStore
from research.context_development import semantic_completion
from research.context_development.verify_semantic_completion import store_archived_originals
from research.context_development.window_discovery import connected_routed_windows
from research.context_selection.engine import tokens


def test_routed_completion_tries_omitted_original_and_keeps_existing_additions(monkeypatch):
    incumbent = frozenset({0, 1})
    revised = frozenset({0, 1, 3})
    frame = SimpleNamespace(closure=frozenset)
    view = SimpleNamespace(frame=frame, proposal_order=lambda eligible, _: sorted(eligible))
    view.row = lambda *args: [0.0]
    network = SimpleNamespace(forward=lambda rows: (np.full((len(rows), 1), -1),))
    risk = SimpleNamespace(network=network)

    def exchange(_, selected, alternative, count, limit, model, protection, binding):
        assert alternative == {2}
        assert protection == {0, 3}
        return selected - {1} | alternative

    monkeypatch.setattr(semantic_completion, "incorporate", exchange)
    completed = semantic_completion.complete(
        view, incumbent, revised, {0, 1, 2, 3}, len, 3, risk, {0}, None,
    )
    assert completed == {0, 2, 3}


def test_routed_completion_requires_existing_retention_odds(monkeypatch):
    selected = frozenset({0})
    frame = SimpleNamespace(closure=frozenset)
    view = SimpleNamespace(frame=frame, proposal_order=lambda eligible, _: sorted(eligible))
    view.row = lambda *args: [0.0]
    network = SimpleNamespace(forward=lambda rows: (np.zeros((len(rows), 1)),))
    risk = SimpleNamespace(network=network)
    monkeypatch.setattr(semantic_completion, "incorporate", lambda *args: frozenset({1}))
    assert semantic_completion.complete(
        view, selected, selected, {0, 1}, len, 1, risk, frozenset(), None,
    ) == selected


def test_connected_windows_use_original_turn_order():
    originals = (
        Message("first", "session", "", "user", "I planned a coast trip."),
        Message("middle", "session", "", "assistant", "When is your coast trip?"),
        Message("last", "session", "", "user", "It starts on Monday."),
    )

    def view_for(retained):
        frame = SimpleNamespace(
            ids={message.id: i for i, message in enumerate(retained)},
            source_words=[tokens(message.text) for message in retained],
        )
        return SimpleNamespace(
            frame=frame, question_words=tokens("When is the coast trip?"),
            roles=np.asarray([message.role == "user" for message in retained]),
            similarity=np.ones(len(retained)),
        )

    assert connected_routed_windows(view_for(originals[::2]), originals, {0}, {0, 1}) == {}
    connected = connected_routed_windows(view_for(originals), originals, {0}, {0, 1, 2})
    assert connected[2][1] == {0}


def test_repack_keeps_the_cut_the_fitted_head_protects():
    frame = SimpleNamespace(closure=frozenset, costs=[1, 1, 1])
    view = SimpleNamespace(frame=frame, similarity=[0.1, 0.2, 0.8])
    view.row = lambda original, *_: [0.5 if original == 0 else -1.0]
    network = SimpleNamespace(forward=lambda rows: (rows,))
    removal = SimpleNamespace(network=network)
    assert semantic_completion.repack(
        view, frozenset({0, 1}), 2, len, 2, removal, frozenset(), [0, 0, 0],
    ) == {0, 2}


def test_fitted_retention_compares_disputed_cut_against_actual_shared_context(monkeypatch):
    history = tuple(SimpleNamespace(id=str(i)) for i in range(3))
    frame = SimpleNamespace(closure=frozenset, costs=[1, 1, 1], history=history,
                            ids={m.id: i for i, m in enumerate(history)})
    view = SimpleNamespace(frame=frame, similarity=[0.1, 0.2, 0.8])
    view.row = lambda *args: [-1.0]
    removal = SimpleNamespace(network=SimpleNamespace(forward=lambda rows: (rows,)))
    prepared = SimpleNamespace(frame=frame, risk={0: 0.9}, scope=object())
    head = SimpleNamespace(forward=lambda rows: (np.asarray([[0.0], [1.0]]),))

    def features(scope, shared, options, semantic):
        assert scope is prepared.scope
        assert shared == {1}
        assert options == [{2}, {0}]
        return np.empty((2, 0))

    monkeypatch.setattr(semantic_completion, "candidate_matrix", features)
    result = semantic_completion.repack_with_fitted_retention(
        view, frozenset({0, 1}), 2, len, 2, removal, frozenset(), [0, 0, 0],
        (prepared, 0.50, None, head),
    )
    assert result == {0, 2}


def test_legacy_replay_round_trips_original_author_metadata(tmp_path):
    original = Message("original", "session", "", "user", "Is Monday still available?")
    reply = Message("reply", "session", "", "assistant", "Yes.", reply_to=original.id)
    path = tmp_path / "legacy-replay.sqlite3"
    store_archived_originals(path, (original, reply))
    assert MessageStore(path).messages("session") == [original, reply]
