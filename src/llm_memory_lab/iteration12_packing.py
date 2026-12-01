"""Offline fallbacks that keep the provenance of primary and rescued seeds."""

from .assembly import assemble_provenance

RULES = ("tiered", "incumbent")


def grounded_priority(bundles):
    return [("seed_exchange", b.seed.message.id) for b in bundles] + [
        ("structural", edge.source.message.id)
        for b in bundles
        for edge in b.expansions
        if not edge.evidence
    ]


def pack_rescue(question, bundles, budget, primary_count, rule, *, incumbent=None, **kwargs):
    """Change fallback priority on a rescue pass, keeping reply components atomic."""
    if primary_count == len(bundles):
        return assemble_provenance(question, bundles, budget, **kwargs)
    primary = grounded_priority(bundles[:primary_count])
    rescued = grounded_priority(bundles[primary_count:])
    graph = [
        ("graph", edge.source.message.id)
        for bundle in bundles
        for edge in bundle.expansions
        if edge.evidence
    ]
    priority = primary + rescued + graph
    if rule == "incumbent":
        kept = {message.id for message in incumbent.evidence}
        priority = [
            ("incumbent", identity) for _, identity in primary if identity in kept
        ] + priority
    return assemble_provenance(question, bundles, budget, fallback_priority=priority, **kwargs)
