"""Find spatial details linked by a clarification in the original dialogue."""

import re
from collections import defaultdict

from research.context_selection.engine import tokens

from .episode_evidence import FIRSTHAND
from .temporal import question_interval, utterance_date

WHERE = re.compile(r"^(?:where\b|(?:in )?(?:which|what) (?:country|city|place|region)\b)", re.I)
MEETING = re.compile(r"\b(?:meet|met|encounter\w*)\b", re.I)
BOOKING = re.compile(r"\b(?:book\w*|ticket\w*|flights?)\b", re.I)
BOOKED_PLACE = re.compile(r"\b(?:tickets?|flights?)\s+(?:to|for)\s+[A-Z][\w'-]+")
DESTINATION = re.compile(r"\b(?:visit|visiting|travel\w*|stay\w*|go)\s+(?:to\s+)?[A-Z][\w'-]+")
CLARIFICATION = re.compile(r"\b(?:only|else|other (?:places?|cities|countries)|also)\b", re.I)
PLACE_REPLY = re.compile(
    r"^\s*(?:it|that|we|i)\s+(?:happened|was|met|first met|got together)\s+"
    r"(?:at|in|near|outside)\s+\w+", re.I,
)


def location_units(question, originals, selected):
    """Offer the statement, its actual clarification, and the spatial detail as a unit."""
    if WHERE.search(question) is None:
        return []
    meeting, booking = MEETING.search(question), BOOKING.search(question)
    if not (meeting or booking):
        return []
    query = tokens(question)
    requested_date = question_interval(question)
    by_session = defaultdict(list)
    for message in originals:
        by_session[message.conversation_id].append(message)
    units = []
    for turns in by_session.values():
        for anchor, prompt, answer in zip(turns, turns[1:], turns[2:]):
            if (anchor.id not in selected or answer.id in selected
                    or anchor.role != answer.role or anchor.role == prompt.role
                    or "?" not in prompt.text or not FIRSTHAND.search(anchor.text)):
                continue
            shared = query & tokens(anchor.text)
            if meeting and len(shared) >= 2 and MEETING.search(anchor.text) and (
                MEETING.search(prompt.text) and PLACE_REPLY.search(answer.text)
            ):
                units.append((len(shared), (anchor.id, prompt.id, answer.id)))
            if (booking and shared and BOOKED_PLACE.search(anchor.text)
                    and CLARIFICATION.search(prompt.text) and DESTINATION.search(answer.text)):
                occurred = utterance_date(anchor.timestamp)
                if requested_date is None or occurred and requested_date[0] <= occurred <= (
                    requested_date[1]
                ):
                    units.append((len(shared), (anchor.id, prompt.id, answer.id)))
    return units
