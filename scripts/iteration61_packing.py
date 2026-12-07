"""Diagnostic conditional correction reservation over stock accepted offers."""

from collections import defaultdict

from llm_memory_lab.assembly import assemble_provenance
from llm_memory_lab.iteration12 import char_measure
from llm_memory_lab.memory import _serialize

CAP = 6000


def reply_components(pool):
    adjacent = defaultdict(list)
    for key, s in pool.items():
        parent = s.message.reply_to
        if parent in pool:
            adjacent[key].append(parent)
            adjacent[parent].append(key)
    components = {}
    for key in adjacent:
        if key in components:
            continue
        visited = set()
        queue = [key]
        while queue:
            member = queue.pop()
            if member not in visited:
                visited.add(member)
                queue.extend(adjacent[member])
        components.update(dict.fromkeys(visited, visited))
    return components


def baseline(question, bundles, pool):
    events = []
    measure = char_measure(question, pool)
    stock = assemble_provenance(question, bundles, CAP, measure=measure, decisions=events)
    # If all stock bundles fit there can be no new in-pool dependency to reserve.
    return stock, [e["group"] for e in events if e["reason"] == "fits"], measure


def reserve(question, pool, stock, accepted, measure, directed):
    """Reserve reviewed old→new units before optional stock material. No new path or search."""
    original = {m.id for m in stock.evidence}
    applicable = [unit for unit in directed if unit[0] in original and not set(unit) <= original]
    if not applicable:
        return original, "unchanged", []
    members = set().union(*map(set, applicable))
    if members - pool.keys():
        return original, "dependency_outside_pool", []
    replies = reply_components(pool)
    required = set().union(*(replies.get(k, {k}) for k in members))
    if measure(required) > CAP:
        return original, "dependency_exceeds_capacity", sorted(required)
    selected = set(required)
    for group in accepted:
        proposal = selected.union(group)
        if measure(proposal) <= CAP:
            selected = proposal
    _, payload = _serialize(question, {k: pool[k] for k in selected})
    if len(payload) != measure(selected):
        raise ValueError("Stock serialization accounting differs")
    return selected, "reserved", sorted(required, key=lambda k: pool[k].sequence)
