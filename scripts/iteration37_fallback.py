"""Experimental local-exchange offer for Compression's fallback."""

from collections import defaultdict

from llm_memory_lab.assembly import available_sources
from llm_memory_lab.memory import Assembly, _serialize, assemble

ADJACENCY = frozenset(("adjacency_before", "adjacency_after"))


def reply_closure(start, replies, remaining):
    pending = list(start)
    group = set()
    while pending:
        identity = pending.pop()
        if identity in remaining and identity not in group:
            group.add(identity)
            pending.extend(replies[identity])
    return group


def assemble_local_exchanges(question, bundles, budget, *, baseline=None, measure=None):
    """Offer the existing local exchange at its seed, then retain the seed-only try."""
    original = (
        baseline if baseline is not None else assemble(question, bundles, budget, measure=measure)
    )
    if original.characters > budget:
        raise ValueError("The question alone exceeds the assembly budget.")
    if not original.omitted_ids:
        return original

    sources = available_sources(bundles)
    replies = defaultdict(list)
    for identity, source in sources.items():
        parent = source.message.reply_to
        if parent in sources:
            replies[identity].append(parent)
            replies[parent].append(identity)

    accepted = set()
    remaining = set(sources)
    if measure is None:

        def measure(keys):
            return len(_serialize(question, {key: sources[key] for key in keys})[1])

    def offer(identity, adjacent=()):
        if identity not in remaining:
            return
        mandatory = reply_closure([identity], replies, remaining)
        exchange = mandatory | reply_closure(adjacent, replies, remaining)
        if exchange != mandatory and measure(accepted | exchange) <= budget:
            accepted.update(exchange)
            remaining.difference_update(exchange)
            return
        if measure(accepted | mandatory) <= budget:
            accepted.update(mandatory)
        remaining.difference_update(mandatory)

    for bundle in bundles:
        seed = bundle.seed.message
        offer(
            seed.id,
            (
                edge.source.message.id
                for edge in bundle.expansions
                if edge.reason in ADJACENCY
                and edge.source.message.conversation_id == seed.conversation_id
            ),
        )
    for graph in (False, True):
        for bundle in bundles:
            for edge in bundle.expansions:
                if bool(edge.evidence) == graph:
                    offer(edge.source.message.id)

    evidence, payload = _serialize(question, {key: sources[key] for key in accepted})
    omitted = sorted(sources.keys() - accepted, key=lambda key: sources[key].sequence)
    return Assembly(
        evidence,
        payload,
        len(payload),
        len(payload.encode("utf-8")),
        omitted,
        bool(omitted),
        [bundle.seed.message.id for bundle in bundles if bundle.seed.message.id not in accepted],
    )
