"""Experimental whole-bundle packing with an immediate mandatory-unit fallback."""

from iteration53_wire import BYTE_CAP, CAP, unit_parents


def pack(wire, bundles, baseline, *, immediate, audit=None):
    selected = set(baseline)
    if not wire.fits(selected):
        return selected
    parents = {}

    def closure(ids):
        added = set(ids) - selected
        for key in tuple(added):
            if key not in parents:
                parents[key] = unit_parents(key, wire.pool)
            if parents[key] is None:
                return None
            added.update(parents[key] - selected)
        return added

    def fits(cost):
        return cost[0] <= CAP and cost[1] <= BYTE_CAP

    seeds = []
    structural = []
    linked = []
    for bundle in bundles:
        key = bundle.seed.message.id
        seeds.append(key)
        neighbours = []
        for edge in bundle.expansions:
            other = edge.source.message.id
            neighbours.append(other)
            (linked if edge.evidence else structural).append(other)
        added = closure([key, *neighbours])
        cost = wire.measure(selected | added) if added else None
        if cost and fits(cost):
            selected.update(added)
        elif key not in selected and (immediate or audit is not None):
            unit = closure([key])
            unit_cost = wire.measure(selected | unit) if unit else None
            if audit is not None:
                audit[key] = {
                    "before": wire.measure(selected),
                    "bundle": cost,
                    "unit": unit_cost,
                    "fits": bool(unit_cost and fits(unit_cost)),
                    "bundle_members": [key, *neighbours],
                    "selected_before": sorted(selected) if unit_cost and fits(unit_cost) else [],
                }
            if immediate and unit_cost and fits(unit_cost):
                selected.update(unit)

    for key in dict.fromkeys([*seeds, *structural, *linked]):
        if key not in selected:
            added = closure([key])
            if audit is not None and key in audit:
                audit[key]["later_unit"] = wire.measure(selected | added) if added else None
            if added and wire.fits(selected | added):
                selected.update(added)
    return selected
