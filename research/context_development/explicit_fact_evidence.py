"""Offer firsthand constraints and family visits from an identified participant."""

import re
from collections import defaultdict

from .attribution import DIRECT_ADDRESS, actor_scores
from .episode_evidence import FIRSTHAND
from .temporal import question_interval, utterance_date

DIET_QUERY = re.compile(
    r"\b(?:allergic|allergies|food (?:intolerance|restrictions?)|dietary restrictions?)\b", re.I,
)
DIET_REPORT = re.compile(
    r"\b(?:i(?:'m| am) (?:allergic|intolerant) (?:to|of)|"
    r"i (?:have|developed) (?:an?|the) .{0,45} (?:allergy|intolerance)|"
    r"i (?:can(?:not|'t)|don't) (?:eat|have|tolerate) [^.!?]{1,90}"
    r"(?:-free|(?:,|;) so no| makes me sick| bad reaction))\b", re.I,
)
VISIT_QUERY = re.compile(r"\b(?:family members?|relatives?)\b.*\bvisit\w*\b", re.I)
VISIT_REPORT = re.compile(
    r"\bmy (?:parents?|mom|mum|dad|mother|father|grand\w+|siblings?|sister|brother|"
    r"aunt|uncle|cousins?|nephew|niece|son|daughter|children|kids)\b[^.!?]{0,80}"
    r"\b(?:visited me|came to (?:see|visit) me|stayed with me|came over|stopped by)\b", re.I,
)
UNCERTAIN = re.compile(
    r"\b(?:might|maybe|if|may|planning to|will|next (?:week|month|year))\b", re.I,
)


def fact_units(question, originals, selected):
    if DIET_QUERY.search(question):
        pattern = DIET_REPORT
    elif VISIT_QUERY.search(question):
        pattern = VISIT_REPORT
    else:
        return []
    originals = tuple(originals)
    candidates = []
    interval = question_interval(question)
    for message in originals:
        match = pattern.search(message.text)
        if not match or "?" in match[0] or UNCERTAIN.search(match[0]):
            continue
        if not FIRSTHAND.search(match[0]):
            continue
        when = utterance_date(message.timestamp)
        if interval is not None and not (when and interval[0] <= when <= interval[1]):
            continue
        candidates.append(message)
    actor = actor_scores(question, originals, candidates, first_person=True)
    confirmed = [m for m, binding in zip(candidates, actor, strict=True) if binding > 0]
    if not confirmed:
        return []
    if len({m.conversation_id for m in confirmed}) > 1:
        counterparts = defaultdict(set)
        for message in originals:
            for names in DIRECT_ADDRESS.findall(message.text):
                key = message.conversation_id, message.role
                counterparts[key].update(name.casefold() for name in names if name)
        supports = {m.conversation_id for m in confirmed if m.id in selected}
        bound = set().union(*(counterparts[m.conversation_id, m.role] for m in confirmed
                              if m.conversation_id in supports))
        confirmed = [m for m in confirmed if m.conversation_id in supports
                     or counterparts[m.conversation_id, m.role] & bound]
    ids = tuple(m.id for m in confirmed)
    return [(len(ids), ids)] if set(ids) - selected else []
