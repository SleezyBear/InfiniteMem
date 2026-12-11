"""Offer concrete past participation when the user asks for activity suggestions."""

import re
from collections import Counter
from math import log1p

from research.context_selection.engine import tokens

REQUEST = re.compile(r"\b(?:suggest\w*|recommend\w*|ideas)\b", re.I)
REQUESTER = re.compile(r"\b(?:i|me|my|we|our)\b", re.I)
EVENT = re.compile(
    r"\b(gather|competit|event|retreat|festival|workshop|meetup|class|group|club|forum)\w*\b", re.I,
)
PARTICIPATION = re.compile(
    r"\b(?:i|we)\s+(?:(?:also|recently|once|finally|previously|then)\s+)?"
    r"(?:organi[sz]ed|institutionalized|started|hosted|joined|entered|participated|"
    r"founded|ran|held|took part in)\b|\bme\s+to\s+(?:join|enter|participate)\b", re.I,
)
RECENT_REACTION = re.compile(
    r"\b(?:yesterday|today|last (?:night|week|time)|recently)\b", re.I,
)
REACTION = re.compile(
    r"\b(?:engaging|enjoy\w*|exciting|disappoint\w*|rewarding|tedious)\b", re.I,
)
PARTICIPATION_CHANGE = re.compile(
    r"\b(?:i|we)\s+(?:(?:also|recently|finally|previously|then)\s+)?"
    r"(?:left|quit|stopped attending|stepped away from|withdrew from)\b", re.I,
)
CURRENT_ALTERNATIVE = re.compile(r"\b(?:now|instead|these days|nowadays)\b", re.I)


def requested_activities(question):
    advice = REQUEST.search(question) and REQUESTER.search(question)
    reaction = (not question.rstrip().endswith("?") and RECENT_REACTION.search(question)
                and REACTION.search(question))
    if not (advice or reaction):
        return frozenset()
    return frozenset(m.casefold() for m in EVENT.findall(question))


def activity_units(question, routed, selected):
    categories = requested_activities(question)
    if not categories:
        return []
    vocabulary = tokens(question)
    occurrences = Counter(term for source in routed for term in tokens(source.text) & vocabulary)
    weights = {term: log1p(len(routed) / count) for term, count in occurrences.items()}
    offers = []
    advice = REQUEST.search(question) and REQUESTER.search(question)
    for source in routed:
        reported = PARTICIPATION.search(source.text) if advice else (
            PARTICIPATION_CHANGE.search(source.text) and CURRENT_ALTERNATIVE.search(source.text)
        )
        if source.role != "user" or not reported:
            continue
        described = {m.casefold() for m in EVENT.findall(source.text)}
        if not categories & described:
            continue
        overlap = vocabulary & tokens(source.text)
        if len(overlap) < 2:
            continue
        score = sum(weights[word] for word in overlap)
        offers.append((score, (source.id,)))
    if not offers or any(ids[0] in selected for _, ids in offers):
        return []
    return [max(offers, key=lambda offer: offer[0])]
