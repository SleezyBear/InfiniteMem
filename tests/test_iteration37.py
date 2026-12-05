"""Regression coverage for the opt-in fallback experiment."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from iteration37_fallback import assemble_local_exchanges  # noqa: E402

from llm_memory_lab.assembly import assemble_provenance  # noqa: E402
from llm_memory_lab.memory import Bundle, Expansion, Source, _serialize  # noqa: E402
from llm_memory_lab.store import Message  # noqa: E402


def source(seq, text, *, episode="main", reply_to=None):
    return Source(seq, Message(str(seq), episode, "", "user", text, reply_to=reply_to))


def bundle(seed, *edges):
    return Bundle(seed, edges, ())


def cost(question, *sources):
    return len(_serialize(question, {source.message.id: source for source in sources})[1])


def test_seed_local_exchange_is_offered_before_lower_seed():
    seed = source(1, "The meeting was postponed.")
    neighbor = source(2, "It was the Tuesday finance review.")
    lower = source(3, "A different meeting was planned.", episode="separate")
    question = source(4, "Which meeting?").message
    bundles = [
        bundle(seed, Expansion(neighbor, "adjacency_after")),
        bundle(lower),
        bundle(neighbor),
    ]
    budget = max(cost(question, seed, neighbor), cost(question, seed, lower))
    stock = assemble_provenance(question, bundles, budget)
    changed = assemble_local_exchanges(question, bundles, budget)
    assert stock.evidence == [seed.message, lower.message]
    assert changed.evidence == [seed.message, neighbor.message]


def test_oversized_exchange_keeps_seed_and_mandatory_reply():
    parent = source(1, "Which appointment?")
    seed = source(2, "The one at noon.", reply_to="1")
    adjacent = source(3, "Unrelated conversation " * 200)
    question = source(4, "What time is the appointment?").message
    bundles = [
        bundle(seed, Expansion(adjacent, "adjacency_after"), Expansion(parent, "explicit_reply"))
    ]
    budget = cost(question, parent, seed)
    assert assemble_local_exchanges(question, bundles, budget).evidence == [
        parent.message,
        seed.message,
    ]
    assert not assemble_local_exchanges(question, bundles, budget - 1).evidence


def test_failed_exchange_leaves_a_smaller_optional_neighbor_available():
    small = source(1, "Small optional neighbor")
    seed = source(2, "Existing seed")
    big = source(3, "Long optional neighbor " * 200)
    question = source(4, "What do you remember?").message
    bundles = [
        bundle(seed, Expansion(small, "adjacency_before"), Expansion(big, "adjacency_after"))
    ]
    assert assemble_local_exchanges(question, bundles, cost(question, small, seed)).evidence == [
        small.message,
        seed.message,
    ]


def test_graph_only_context_keeps_stock_priority():
    seed = source(1, "First ranked seed")
    graph = source(2, "A provisional continuation.")
    lower = source(3, "Second ranked seed", episode="separate")
    question = source(4, "What do you remember?").message
    bundles = [
        bundle(seed, Expansion(graph, "possible_continuation", {"provisional": True})),
        bundle(lower),
    ]
    budget = max(cost(question, seed, graph), cost(question, seed, lower))
    assert assemble_local_exchanges(question, bundles, budget) == assemble_provenance(
        question, bundles, budget
    )
