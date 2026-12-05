"""Offline budgeted coverage over the unchanged Compression pool."""

import re
from collections import defaultdict
from math import fsum

from llm_memory_lab.iteration8_threshold_eval import source_cost
from llm_memory_lab.memory import Assembly, _serialize, search_terms

LITERALS = re.compile(r'\b\d+(?:[.:/]\d+)*\b|"[^"\r\n]+"')
LOCAL = frozenset(("adjacency_before", "adjacency_after"))


def reply_units(pool):
    """Use the same explicit reply components as the provenance fallback."""
    edges = defaultdict(list)
    for key, source in pool.items():
        parent = source.message.reply_to
        if parent in pool:
            edges[key].append(parent)
            edges[parent].append(key)
    units, owner = {}, {}
    for key in pool:
        if key in owner:
            continue
        pending, members = [key], []
        while pending:
            member = pending.pop()
            if member not in owner:
                owner[member] = key
                members.append(member)
                pending.extend(edges[member])
        units[key] = members
    return units, owner


def merge(features, additions):
    for atom, strength in additions.items():
        features[atom] = max(features.get(atom, 0.0), strength)


def marginal(covered, features):
    return fsum(max(0.0, strength - covered.get(atom, 0.0)) for atom, strength in features.items())


def original_features(question, pool, seeds, channels, fused, anchors):
    terms = set(search_terms(question.text))
    by_sequence = defaultdict(list)
    for phrase, matches in anchors:
        if len(matches) == 1:
            by_sequence[matches[0][0]].append(phrase)
    features = {}
    for key, source in pool.items():
        msg, seq = source.message, source.sequence
        lexical = channels["bm25"].get(seq, 0.0)
        semantic = max(0.0, channels["semantic"].get(seq, 0.0))
        strength = max(fused.get(seq, 0.0), lexical, semantic)
        shared = terms.intersection(search_terms(msg.text))
        scope = msg.conversation_id, msg.timestamp
        facets = {("term", term): strength for term in sorted(shared)}
        facets.update({("anchor", phrase): 1.0 for phrase in by_sequence[seq]})
        if key in seeds:
            facets["provenance", *scope] = strength
        if shared or by_sequence[seq]:
            for value in sorted(set(LITERALS.findall(msg.text))):
                facets["literal", *scope, value.casefold()] = strength
        features[key] = facets
    return features


def offers(bundles, pool, owner, fused, channels):
    """Offer intact reply units and their already-linked local companions."""
    result = {frozenset([unit]): {} for unit in owner.values()}
    for bundle in bundles:
        seed = bundle.seed.message
        for edge in bundle.expansions:
            other = edge.source.message
            if edge.reason not in LOCAL or other.conversation_id != seed.conversation_id:
                continue
            members = frozenset((owner[seed.id], owner[other.id]))
            # Credit local support only when both endpoints will reach the context.
            strength = min(
                fused.get(bundle.seed.sequence, 0.0),
                max(0.0, channels["semantic"].get(pool[other.id].sequence, 0.0)),
            )
            if strength:
                facet = ("local_support", seed.conversation_id, seed.timestamp)
                joint = result.setdefault(members, {})
                joint[facet] = max(joint.get(facet, 0.0), strength)
    return result


def coverage_selection(question, bundles, pool, channels, fused, anchors, baseline, budget):
    """Choose by marginal collective coverage per character, with the baseline as a choice."""
    if not pool:
        return baseline, {"offers": 0, "objective_delta": 0.0, "choice": "empty_pool"}
    units, owner = reply_units(pool)
    seeds = {b.seed.message.id for b in bundles}
    per_source = original_features(question, pool, seeds, channels, fused, anchors)
    unit_facets, unit_cost = {}, {}
    for unit, originals in units.items():
        combined = {}
        for key in originals:
            merge(combined, per_source[key])
        unit_facets[unit] = combined
        unit_cost[unit] = sum(source_cost(pool[key].message)[0] + 1 for key in originals)
    candidates = offers(bundles, pool, owner, fused, channels)
    linked = defaultdict(list)
    for members, joint in candidates.items():
        if joint:
            for unit in members:
                linked[unit].append((members, joint))

    def contributions(selected, additions):
        features = {}
        together = selected | additions
        for unit in additions:
            merge(features, unit_facets[unit])
            for required, joint in linked[unit]:
                if required <= together:
                    merge(features, joint)
        return features

    shell = len(_serialize(question, {})[1])
    capacity = budget - shell + 1
    prepared = [
        (
            members,
            contributions(set(), members),
            min(pool[key].sequence for unit in members for key in units[unit]),
        )
        for members in candidates
    ]
    selected, covered = set(), {}
    remaining = capacity
    while remaining > 0:
        best, best_key = None, (0.0, 0.0, 0, 0)
        for members, features, sequence in prepared:
            added = members - selected
            if not added:
                continue
            cost = sum(unit_cost[key] for key in added)
            if cost > remaining:
                continue
            actual = contributions(selected, added) if selected else features
            gain = marginal(covered, actual)
            rank = (gain / cost, gain, -cost, -sequence)
            if rank > best_key and gain > 0:
                best, best_key = (added, cost), rank
        if best is None:
            break
        added, cost = best
        merge(covered, contributions(selected, added))
        selected.update(added)
        remaining -= cost

    baseline_ids = {m.id for m in baseline.evidence}
    baseline_features = {}
    for key in sorted(baseline_ids):
        merge(baseline_features, per_source[key])
    baseline_units = {owner[key] for key in baseline_ids if set(units[owner[key]]) <= baseline_ids}
    for members, joint in candidates.items():
        if members <= baseline_units:
            merge(baseline_features, joint)
    ids = {key for unit in selected for key in units[unit]}
    evidence, payload = _serialize(question, {key: pool[key] for key in ids})
    original_value, selected_value = fsum(baseline_features.values()), fsum(covered.values())
    use_joint = (selected_value, -len(payload)) > (original_value, -baseline.characters)
    details = {
        "offers": len(candidates),
        "objective_delta": selected_value - original_value,
        "choice": "joint" if use_joint else "compression",
    }
    if not use_joint:
        return baseline, details
    omitted = sorted(pool.keys() - ids, key=lambda key: pool[key].sequence)
    return Assembly(
        evidence,
        payload,
        len(payload),
        len(payload.encode("utf-8")),
        omitted,
        bool(omitted),
        [b.seed.message.id for b in bundles if b.seed.message.id not in ids],
    ), details
