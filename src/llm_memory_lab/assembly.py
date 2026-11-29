"""Explicit reply-aware assembly experiment for offline comparison."""

from collections import defaultdict
from time import perf_counter_ns

from .memory import Assembly, Bundle, Source, _serialize, assemble
from .store import Message

PROVENANCE_ASSEMBLER = "provenance-v1"


def available_sources(bundles: list[Bundle]) -> dict[str, Source]:
    return {
        source.message.id: source
        for bundle in bundles
        for source in (bundle.seed, *(link.source for link in bundle.expansions))
    }


def assemble_provenance(
    question: Message,
    bundles: list[Bundle],
    max_chars: int,
    *,
    baseline: Assembly | None = None,
    decisions: list[dict] | None = None,
    profile: dict | None = None,
) -> Assembly:
    """On actual bundle omissions, pack seed exchanges before optional context."""
    start = perf_counter_ns() if profile is not None else 0
    original = baseline if baseline is not None else assemble(question, bundles, max_chars)
    if profile is not None:
        profile["baseline_pass_ms"] = (perf_counter_ns() - start) / 1e6
        profile["fallback_serialization_ms"] = 0.0
    if original.characters > max_chars:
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

    priority = [("seed_exchange", bundle.seed.message.id) for bundle in bundles]
    for phase, graph in (("structural", False), ("graph", True)):
        priority.extend(
            (phase, link.source.message.id)
            for bundle in bundles
            for link in bundle.expansions
            if bool(link.evidence) == graph
        )
    visited = set()
    accepted = {}
    evidence, payload = _serialize(question, accepted)
    for phase, identity in priority:
        if identity in visited:
            continue
        pending = [identity]
        group = {}
        while pending:
            member = pending.pop()
            if member not in visited:
                visited.add(member)
                group[member] = sources[member]
                pending.extend(replies[member])
        start = perf_counter_ns() if profile is not None else 0
        proposed = accepted | group
        new_evidence, new_payload = _serialize(question, proposed)
        if profile is not None:
            profile["fallback_serialization_ms"] += (perf_counter_ns() - start) / 1e6
        fits = len(new_payload) <= max_chars
        if decisions is not None:
            decisions.append(
                {
                    "priority": phase,
                    "trigger": identity,
                    "group": sorted(group, key=lambda key: sources[key].sequence),
                    "previous_chars": len(payload),
                    "proposed_chars": len(new_payload),
                    "additional_chars": len(new_payload) - len(payload),
                    "reason": "fits" if fits else "whole_group_exceeds_remaining_budget",
                }
            )
        if fits:
            accepted, evidence, payload = proposed, new_evidence, new_payload
    omitted = sorted(sources.keys() - accepted.keys(), key=lambda key: sources[key].sequence)
    return Assembly(
        evidence,
        payload,
        len(payload),
        len(payload.encode("utf-8")),
        omitted,
        bool(omitted),
        [bundle.seed.message.id for bundle in bundles if bundle.seed.message.id not in accepted],
    )
