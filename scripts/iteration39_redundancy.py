"""Offline Compression fallback with conservative redundancy priority."""

import re

from llm_memory_lab.assembly import assemble_provenance, available_sources

_COURTESY = frozenset(
    {
        "any time",
        "goodbye",
        "have a good day",
        "happy to help",
        "hello",
        "hi",
        "i'm here to help",
        "it was a pleasure to help",
        "my pleasure",
        "see you later",
        "thanks",
        "thanks again",
        "thank you",
        "you're very welcome",
        "you're welcome",
    }
)
_ECHO = re.compile(r"""(?:you said|you wrote): ["“](.+)["”][.!]?""", re.DOTALL | re.IGNORECASE)


def _courtesy(text):
    clauses = re.split(r"[.!?]+", text.casefold().replace("’", "'"))
    return all(clause.strip() in _COURTESY for clause in clauses if clause.strip()) and any(
        clause.strip() for clause in clauses
    )


def redundancy(baseline, sources, protected):
    """Return only deferrals with an unambiguous local basis."""
    selected = {message.id: message for message in baseline}
    by_sequence = {sources[key].sequence: message for key, message in selected.items()}
    deferred = {}
    for sequence, message in sorted(by_sequence.items()):
        key = message.id
        if key in protected:
            continue
        if message.role == "assistant" and _courtesy(message.text):
            deferred[key] = ("courtesy", None)
            continue
        previous = by_sequence.get(sequence - 1)
        if (
            previous is None
            or previous.id in deferred
            or previous.conversation_id != message.conversation_id
            or previous.timestamp != message.timestamp
        ):
            continue
        if (
            message.role == previous.role
            and message.role in {"assistant", "user"}
            and message.model == previous.model
            and message.text.strip() == previous.text.strip()
            and message.text.strip()
        ):
            deferred[key] = ("consecutive_verbatim_repeat", previous.id)
        elif message.role == "assistant" and previous.role == "user":
            echo = _ECHO.fullmatch(message.text.strip())
            if echo and echo[1] == previous.text.strip():
                deferred[key] = ("attributed_verbatim_echo", previous.id)
    return deferred


def assemble_redundancy(question, bundles, budget, *, baseline, first, measure):
    """Keep distinct accepted material first, then use stock order and deferred turns."""
    if not baseline.omitted_ids:
        return baseline, {}
    sources = available_sources(bundles)
    protected = set()
    for key, source in sources.items():
        if (parent := source.message.reply_to) in sources:
            protected.update((key, parent))
    for bundle in bundles:
        for edge in bundle.expansions:
            if edge.evidence:
                protected.update((bundle.seed.message.id, edge.source.message.id))
    deferred = redundancy(baseline.evidence, sources, protected)
    if not deferred:
        return baseline, {}

    accepted = {message.id for message in baseline.evidence}
    priority = [
        ("existing_context", message.id)
        for message in baseline.evidence
        if message.id not in deferred
    ]
    priority.extend(
        ("seed_exchange", bundle.seed.message.id)
        for bundle in bundles
        if bundle.seed.message.id not in accepted
    )
    for graph in (False, True):
        priority.extend(
            ("graph" if graph else "structural", edge.source.message.id)
            for bundle in bundles
            for edge in bundle.expansions
            if bool(edge.evidence) == graph and edge.source.message.id not in accepted
        )
    priority.extend(("deferred", key) for key in deferred)
    result = assemble_provenance(
        question, bundles, budget, baseline=first, measure=measure, fallback_priority=priority
    )
    delivered = {message.id for message in result.evidence}
    if not accepted - deferred.keys() <= delivered:
        raise ValueError("Redundancy experiment displaced a protected baseline original.")
    return result, deferred
