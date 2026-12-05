"""Offline explicit reference matching with one literal search."""

import re
from dataclasses import dataclass

from llm_memory_lab.memory import (
    RetrievalConfig,
    Source,
    expand_dialogue,
    literal_fts,
    query_matches,
    search_terms,
    surface_anchors,
)

CHANGE = re.compile(
    r"\b(?:update(?:d)? (?:on|about|to|the|my|our|its)|follow(?:ing)? up on|"
    r"reschedul\w*|postpon\w*|cancel\w*|renam\w*|formerly known as|"
    r"mov(?:e|ed|ing)|replac\w*|switch\w*|reassign\w*|"
    r"chang(?:e|ed|ing)|renewal|correct(?:ed|ing|ion)|"
    r"(?:case|work order|appointment|order|request) (?:is |was )?(?:now )?completed)\b",
    re.I,
)
ANAPHOR = re.compile(r"\b(?:this|that|it|their|the same|the old|the original)\b", re.I)
DESTINATION = re.compile(
    r"\b(?:switch\w*|mov(?:e|ed|ing)|renam\w*|chang(?:e|ed|ing)|"
    r"replac\w*|reschedul\w*|reassign\w*|migrat\w*)\b[^.!?;]*?\b(?:to|with)\b",
    re.I,
)
ID = re.compile(r"(?<!\w)#?[A-Z]{1,8}(?:[-_]\d+|\d{2,})(?:[-_][A-Z0-9]+)*(?!\w)")
TIME = r"(?:\d{1,2}(?::\d{2})?\s*(?:a\.?m\.?|p\.?m\.?))"
OLD_TIME = re.compile(
    rf"\b(?:from|originally(?: at)?|cancel(?:led|ed)? (?:the )?)\s+({TIME})"
    rf"|\b({TIME})\s+(?:registration|appointment|class|reservation|experiment)\b",
    re.I,
)
QUOTED = re.compile(r"""(?<!\w)['"“]([\w][\w .:/&-]+)['"”](?!\w)""")
SCOPE = {
    key: re.compile(rf"\b(?:{pattern})\b", re.I)
    for key, pattern in {
        "calendar": (
            r"appointment|reschedul\w*|registration|calendar|(?:qbr|business review)|"
            r"check.up|reservation|meeting|class|training session|\b1:1"
        ),
        "support_case": r"work order|case status|server diagnostic|support ticket",
        "named_project": r"project|campaign|summit|webinar|curriculum|integration",
        "order": r"delivery|shipment|recurring order|backorder|purchase order|kit",
        "commercial": r"forecast|projected (?:annual )?value|discount|contract renewal",
        "metric": r"metric|kpi|quota|objective|incentive|(?:success|performance) metric",
        "document": r"checklist|template|drive|repository|playbook|portal|files",
        "technical": r"product|function|staging environment|build version|software version",
        "assignment": r"sponsor\w*|technical lead|sales engineer|assigne\w*|vehicle",
        "membership": r"membership|subscription|provider|meal kit|insurance policy",
    }.items()
}
CONFIG = RetrievalConfig()
WORDS = re.compile(r"[^\W_]+", re.UNICODE)
EXCLUDED_NAMES = {"good news", "great news", "quick update", "from now", "of course"}


@dataclass(frozen=True)
class Reference:
    literals: tuple[str, ...]
    scopes: frozenset[str]


def phrase(text):
    return " ".join(WORDS.findall(text.casefold()))


def scopes(text):
    return frozenset(kind for kind, pattern in SCOPE.items() if pattern.search(text))


def extract(text):
    """Read the original side of a change, leaving destination values out of the lookup."""
    marker = DESTINATION.search(text)
    earlier = text[: marker.end()] if marker else text
    names = set(surface_anchors(earlier))
    names.update(match[1] for match in QUOTED.finditer(earlier))
    literals = {
        value
        for name in names
        if len(search_terms(name)) >= 2 and (value := phrase(name)) not in EXCLUDED_NAMES
    }
    literals.update(phrase(match[0]) for match in ID.finditer(earlier))
    literals.update(phrase(match[1] or match[2]) for match in OLD_TIME.finditer(earlier))
    return Reference(tuple(sorted(literals)), scopes(text))


def fits(original, reference):
    if not (reference.scopes & scopes(original)):
        return False
    normalized = f" {phrase(original)} "
    return any(f" {literal} " in normalized for literal in reference.literals)


def linked_predecessor(db, current):
    expansions = expand_dialogue(db, current, CONFIG).expansions
    return next(
        (x.source for x in expansions if x.source.sequence < current.sequence),
        None,
    )


def choose(candidates):
    if not candidates:
        return None, "no_candidate"
    if len({m.message.conversation_id for m in candidates}) != 1:
        return None, "competing_conversations"
    # An assistant's echo is useful evidence but should not replace a unique
    # original assertion. Distinct user assertions may be recurring events.
    originals = [m for m in candidates if m.message.role == "user"] or candidates
    by_text = {}
    for source in originals:
        by_text.setdefault(phrase(source.message.text), source)
    if len(by_text) != 1:
        return None, "competing_turns"
    return next(iter(by_text.values())), "linked"


def match_reference(db, sequence, message):
    """Return a decision before commit. The returned edge never enters this index."""
    if not CHANGE.search(message.text):
        return None, "no_explicit_change", False, 0
    current = extract(message.text)
    if not current.scopes:
        return None, "no_event_scope", False, 0
    prior = linked_predecessor(db, Source(sequence, message))
    carrier = None
    if prior and current.literals and message.reply_to == prior.message.id:
        if fits(prior.message.text, current):
            return None, "existing_reply", False, 0
    if prior and current.literals and fits(prior.message.text, current):
        if prior.message.role == "user" and not CHANGE.search(prior.message.text):
            return None, "existing_local_record", False, 0
    if not current.literals and prior and ANAPHOR.search(message.text):
        supported = extract(prior.message.text)
        if supported.literals and (current.scopes & supported.scopes):
            if prior.message.role == "user" and not CHANGE.search(prior.message.text):
                return None, "existing_local_record", False, 0
            current = Reference(supported.literals, current.scopes & supported.scopes)
            carrier = prior.sequence
    if not current.literals:
        return None, "no_old_literal", False, 0

    # Exactly one FTS query. No candidate is itself used as a search input.
    expression = " OR ".join(literal_fts(value) for value in current.literals)
    hits = query_matches(db, expression, -1, chronological=True)
    candidates = [
        hit.source
        for hit in hits
        if hit.source.sequence < sequence
        and hit.source.message.conversation_id != message.conversation_id
        and fits(hit.source.message.text, current)
    ]
    selected, reason = choose(candidates)
    if not selected:
        return None, reason, True, len(hits)
    return (
        {
            "older": selected.sequence,
            "newer": sequence,
            "carrier": carrier,
            "literals": current.literals,
            "scopes": sorted(current.scopes & scopes(selected.message.text)),
        },
        reason,
        True,
        len(hits),
    )
