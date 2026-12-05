"""Experimental direct-first packing for the fixed Compression pool."""

from iteration53_wire import BYTE_CAP, CAP, unit_parents


def direct_first(wire, bundles, baseline, attributed=False, audit=False):
    selected = set(baseline)
    events = []
    parents = {}
    ordered = [b.seed.message.id for b in bundles]
    if not wire.fits(selected, attributed):
        return selected, events

    def offer(phase, key):
        if key in selected:
            return
        if key not in parents:
            parents[key] = unit_parents(key, wire.pool)
        support = parents[key]
        offered = ({key} | support) - selected if support is not None else set()
        proposed = wire.measure(selected | offered, attributed)
        accepts = support is not None and proposed[0] <= CAP and proposed[1] <= BYTE_CAP
        if audit:
            events.append(
                {
                    "phase": phase,
                    "trigger": key,
                    "before": wire.measure(selected, attributed),
                    "proposed": proposed,
                    "added": sorted(offered) if accepts else [],
                    "unit": sorted(offered),
                    "result": "accepted"
                    if accepts
                    else "no_valid_parent"
                    if support is None
                    else "capacity",
                }
            )
        if accepts:
            selected.update(offered)

    for key in ordered:
        offer("direct", key)
    visited = set(ordered)
    for phase, graph in (("structural", False), ("graph", True)):
        for bundle in bundles:
            for edge in bundle.expansions:
                key = edge.source.message.id
                if bool(edge.evidence) == graph and key not in visited:
                    visited.add(key)
                    offer(phase, key)
    return selected, events
