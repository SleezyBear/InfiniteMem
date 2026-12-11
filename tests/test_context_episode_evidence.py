from types import SimpleNamespace

import numpy as np

from llm_memory_lab.store import Message
from research.context_development.episode_evidence import episode_units, fit_episode


def turns():
    return (
        Message("q", "older", "", "assistant", "Did you watch that film?", "m"),
        Message("a", "older", "", "user", "Yeah, I really liked it."),
        Message("q2", "newer", "", "assistant", "Did you watch that movie?", "m"),
        Message("gap", "newer", "", "assistant", "Tell me about your weekend.", "m"),
        Message("a2", "newer", "", "user", "Yeah, I thought it was fun."),
    )


def test_episode_binding_uses_real_speaker_order_and_does_not_bridge_a_routing_gap():
    originals = turns()
    routed = tuple(m for m in originals if m.id != "gap")
    frame = SimpleNamespace(
        question=SimpleNamespace(text="Which film did the second speaker enjoy?"), history=routed,
        ids={m.id: i for i, m in enumerate(routed)}, closure=frozenset,
    )
    semantic = SimpleNamespace(cosines=lambda q, history: np.ones(len(history)))
    offered = {i: unit for unit, _, i, _ in episode_units(frame, originals, semantic)}
    assert offered == {1: {0, 1}, 3: {3}}


def test_episode_packing_keeps_explanatory_original_and_its_native_antecedent():
    def closure(ids):
        result = frozenset(ids)
        return result | {1} if 2 in result else result

    frame = SimpleNamespace(closure=closure, costs=(1, 1, 1, 1))
    view = SimpleNamespace(frame=frame, similarity=(0.1, 0.0, 0.9, 0.2))
    assert fit_episode(view, frozenset({0, 1, 2}), {3}, len, 3) == {1, 2, 3}
