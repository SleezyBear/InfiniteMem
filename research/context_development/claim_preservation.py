"""Veto an exchange that drops an incumbent original carrying an explicit claim."""

import re

from .episode_evidence import FIRSTHAND
from .semantic_evidence import explicit_support
from .temporal import question_interval, utterance_date

REACTION_QUERY = re.compile(r"\b(?:express(?:ed)?|feel|felt|reaction)\b", re.I)
REACTION_REPORT = re.compile(
    r"\b(?:disappoint\w*|frustrat\w*|upset|happy|sad|joy|pleased|satisfied|enjoy\w*|"
    r"loved|hated|regret\w*)\b", re.I,
)


def retains_claims(frame, incumbent, proposal):
    if incumbent <= proposal:
        return True
    # A name inferred from an address is useful for ranking a proposed addition.
    # It cannot overrule an explicit statement already present in the context.
    protected = explicit_support(frame, incumbent, (0,) * len(frame.history))
    if not protected <= proposal:
        return False
    if not REACTION_QUERY.search(frame.question.text):
        return True
    interval = question_interval(frame.question.text)
    for i in incumbent - proposal:
        original = frame.history[i]
        if not FIRSTHAND.search(original.text) or not REACTION_REPORT.search(original.text):
            continue
        stamp = utterance_date(original.timestamp)
        if interval is None or stamp and interval[0] <= stamp <= interval[1]:
            return False
    return True
