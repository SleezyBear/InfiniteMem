"""Offline direct-competition assessment for the Iteration 24 experiment."""

from collections import defaultdict
from math import inf

from iteration22_perf import BUDGET
from iteration23 import group_ids

from llm_memory_lab.memory import search_terms


def bands(decisions, fused, measure):
    tiers = defaultdict(lambda: ([], []))
    for i, row in enumerate(decisions):
        score = max((fused[key] for key in row["group"] if key in fused), default=None)
        if score is None:
            continue
        if row["reason"] == "fits":
            tiers[row["priority"], score][0].append(i)
        elif measure(row["group"]) <= BUDGET:
            tiers[row["priority"], score][1].append(i)
    return [(kept, rejected) for kept, rejected in tiers.values() if kept and rejected]


def channel_choice(incumbent, challenger, channels):
    comparisons = [
        values[challenger] - values[incumbent]
        for values in channels
        if incumbent in values and challenger in values
    ]
    return bool(comparisons) and min(comparisons) >= 0 and max(comparisons) > 0


def direct_pairs(decisions, tier, selected, question, sources, channels, measure):
    """Find actual one-component replacements, preserving every other selected component."""
    query = set(search_terms(question.text))
    endpoints = {i for left, right in tier for i in left + right}
    words = {
        i: query.intersection(
            term
            for key in decisions[i]["group"]
            for term in search_terms(sources[key].message.text)
        )
        for i in endpoints
    }
    shell = measure(())
    fixed = {}
    for accepted, _ in tier:
        for old in accepted:
            kept = selected - set(decisions[old]["group"])
            fixed[old] = measure(kept), bool(kept)
    pairs = []
    for accepted, rejected in tier:
        # Fixed document markup is independent of selection except separators.
        for new in rejected:
            fresh = set(decisions[new]["group"])
            fresh_size = measure(fresh) - shell
            smaller_change = inf
            contenders = []
            for old in accepted:
                if not words[old] & words[new]:
                    continue
                if not channel_choice(
                    decisions[old]["trigger"], decisions[new]["trigger"], channels
                ):
                    continue
                kept_size, has_kept = fixed[old]
                removed_cost = measure(decisions[old]["group"]) - shell
                if removed_cost > smaller_change or kept_size + fresh_size + has_kept > BUDGET:
                    continue
                if removed_cost < smaller_change:
                    smaller_change = removed_cost
                    contenders.clear()
                contenders.append((old, new))
            pairs.extend(contenders)
    return pairs


def corroborated_exchanges(decisions, pairs, grades, selected, measure):
    approved = []
    for old, new in pairs:
        incumbent = decisions[old]["group"]
        challenger = decisions[new]["group"]
        margin = max(grades[k] for k in challenger) - max(grades[k] for k in incumbent)
        if margin > 0:
            approved.append((margin, old, new))
    swapped, used = set(), set()
    for _, old, new in sorted(approved, key=lambda row: (-row[0], row[2], row[1])):
        if old in used or new in used:
            continue
        prior = set(decisions[old]["group"])
        proposed = (selected - prior) | set(decisions[new]["group"])
        if measure(proposed) <= BUDGET:
            selected = proposed
            used.update((old, new))
            swapped.add((old, new))
    return selected, sorted(swapped)


def select_groups(groups, decisions, tier, pairs, policy):
    if policy == "B":
        return groups
    if policy == "A":
        return []
    if policy == "C":
        endpoints = {i for left, right in tier for i in left + right}
    else:
        endpoints = {i for pair in pairs for i in pair}
    targets = group_ids(decisions, endpoints)
    return [group for group in groups if not targets.isdisjoint(group)]
