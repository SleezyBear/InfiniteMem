from types import SimpleNamespace

import numpy as np

from llm_memory_lab.store import Message
from research.context_development.packet_proposals import direct_visible_originals, packet_proposals
from research.context_selection_phase2.model import Frame


def test_packet_generator_offers_empty_and_joint_originals_with_exact_closure():
    def message(identity, conversation, reply=None):
        return Message(identity, conversation, "", "user", identity, None, reply)

    history = (
        message("parent", "first"),
        message("reply", "first", "parent"),
        message("later", "second"),
        message("unrouted", "second"),
    )
    frame = Frame(message("query", "now"), history, np.zeros((4, 384)),
                  np.zeros((2, 384)), ["query"])
    prepared = SimpleNamespace(
        frame=frame,
        options=[frozenset({1}), frozenset({2})],
        complete=[0.9, 0.8],
        witness=[0.9, 0.8],
        sem=[0.8, 0.9],
    )
    for name in ("complete", "witness", "sem"):
        setattr(prepared, name, np.asarray(getattr(prepared, name)))
    reference = frozenset({2})
    routed = frozenset({1, 2})
    arguments = (SimpleNamespace(frame=frame), reference, reference, reference, routed, len)

    offered = packet_proposals(*arguments, 3, prepared)
    assert frozenset() in offered
    assert frozenset({0, 1}) in offered
    assert frozenset({0, 1, 2}) in offered
    assert all(3 not in packet and frame.closure(packet) == packet for packet in offered)
    tighter = packet_proposals(*arguments, 2, prepared)
    assert frozenset({0, 1, 2}) not in tighter


def test_direct_visibility_keeps_existing_contexts_and_outside_reply_ancestors():
    def message(identity, reply=None):
        return Message(identity, "conversation", "", "user", identity, None, reply)

    history = (message("parent"), message("reply", "parent"),
               message("existing-parent"), message("existing-reply", "existing-parent"))
    frame = Frame(message("query"), history, np.zeros((4, 384)), np.zeros((2, 384)), ["query"])
    prepared = SimpleNamespace(
        frame=frame, options=[frozenset({0}), frozenset({1})],
        complete=np.asarray([0.9, 0.8]), witness=np.asarray([0.9, 0.8]), sem=np.asarray([0.8, 0.9]),
    )
    reference = frozenset({3})
    for routed in (frozenset({0, 1}), frozenset({1})):
        for limit in (1, 2, 4):
            arguments = (SimpleNamespace(frame=frame), routed, reference, reference, routed,
                         len, limit, prepared)
            offers = packet_proposals(*arguments)
            visible = set().union(reference, routed, *offers)
            expected = tuple(history[i] for i in sorted(visible))
            assert direct_visible_originals(*arguments) == expected
