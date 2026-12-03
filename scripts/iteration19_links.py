"""Offline relationship priority for the fixed-pool Iteration 19 comparison."""

import re
from dataclasses import dataclass

from iteration17_priority import GENERIC, interpret

from llm_memory_lab.assembly import assemble_provenance, available_sources
from llm_memory_lab.memory import search_terms

BUDGET = 6000
EXPLAINS = re.compile(r"\b(?:what did|what does|what do)\b[^?]*\b(?:mean|refer to)\b", re.I)
CONSEQUENCE = re.compile(
    r"\b(?:what happened after|what was the result|what changed after)\b", re.I
)
PERSON = re.compile(r"\bwhat (?:did we know|do we know|was known) about\b", re.I)


@dataclass(frozen=True)
class Link:
    anchor: str
    target: str
    kind: str


def requested_link(question):
    if EXPLAINS.search(question.text):
        return "explains"
    if CONSEQUENCE.search(question.text):
        return "consequence"
    if PERSON.search(question.text):
        return "person_fact"
    kind = interpret(question).kind
    return {
        "reason": "reason",
        "decision": "decision",
        "preference": "preference",
        "location": "location",
        "experience": "same_experience",
    }.get(kind)


def focus(question, bundles):
    pool = available_sources(bundles)
    if question.reply_to in pool:
        return question.reply_to
    terms = set(search_terms(question.text)) - GENERIC
    best, selected = 0, None
    for bundle in bundles:
        message = bundle.seed.message
        overlap = len(terms.intersection(search_terms(message.text)))
        if overlap > best:
            best, selected = overlap, message.id
        elif overlap == best:
            selected = None
    return selected


def suggestions(wanted, links, *, typed, anchor):
    """Consider direct relationships only, keeping a tie or unresolved reference open."""
    if wanted is None or anchor is None:
        return None, set()
    excluded = {link.target for link in links if link.anchor == anchor and link.kind == "distinct"}
    return anchor, {
        link.target
        for link in links
        if link.anchor == anchor
        and link.kind != "distinct"
        and (not typed or link.kind == wanted)
        and (not typed or link.target not in excluded)
    }


def broken(ids, required):
    return {(a, b) for a, b in required if a in ids and b not in ids}


def prioritize(question, bundles, first, baseline, measure, anchor, targets, required):
    """Change visitation priority on overflow. Whole messages and candidate scope are fixed."""
    sources = available_sources(bundles)
    admitted = targets & sources.keys()
    if not first.omitted_ids or not admitted:
        return baseline, False
    ranked = [("seed_exchange", bundle.seed.message.id) for bundle in bundles]
    for phase, graph in (("structural", False), ("graph", True)):
        ranked.extend(
            (phase, link.source.message.id)
            for bundle in bundles
            for link in bundle.expansions
            if bool(link.evidence) == graph
        )
    preferred = admitted | {anchor}
    priority = sorted(ranked, key=lambda row: (row[1] not in preferred, row[1] != anchor))
    experimental = assemble_provenance(
        question, bundles, BUDGET, baseline=first, measure=measure, fallback_priority=priority
    )
    if broken({m.id for m in experimental.evidence}, required) - broken(
        {m.id for m in baseline.evidence}, required
    ):
        return baseline, True
    return experimental, False
