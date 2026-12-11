"""Propose attributed question and reply evidence on exposed conversational histories."""

import re
from collections import Counter

from research.context_selection.engine import tokens

from .episode_evidence import ANAPHOR, ELLIPTICAL, FIRSTHAND, LOCATION, REASON, fit_episode
from .event_occurrences import ATTRIBUTED_TURN
from .retention import RetentionView

SUBJECT_QUESTION = re.compile(
    r"\b(?:did|does|has|had|was|were|is|would|could) ([A-Z][a-z][\w'-]*)\b"
    r"|\b([A-Z][a-z][\w-]*)['’]s\b",
)
FIND_LOCATION = re.compile(r"^where\b|\bwhich (?:city|town|country|place)\b", re.I)


def remove_prefix(text):
    return ATTRIBUTED_TURN.sub("", text, count=1)


def named_repair(frame, originals, semantic, selected, count, limit):
    request = frame.question.text
    mentions = {name.casefold() for group in SUBJECT_QUESTION.findall(request)
                for name in group if name}
    why = request.casefold().startswith("why ")
    where = FIND_LOCATION.search(request) is not None
    if len(mentions) != 1 or not (why or where):
        return selected, {}
    (name,) = mentions
    request_body = re.sub(rf"\b{re.escape(name)}(?:['’]s)?\b", "", request, flags=re.I)
    text = tuple(remove_prefix(m.text) for m in frame.history)
    score = semantic.matrix(text) @ semantic.vector(request_body)
    query_words = tokens(request_body)
    choices = []
    previous = {}
    names = Counter(
        (message.conversation_id, message.role)
        for message in originals
        if (label := ATTRIBUTED_TURN.match(message.text)) is not None
        and label[1].casefold() == name
    )
    for message in originals:
        prior = previous.get(message.conversation_id)
        previous[message.conversation_id] = message
        label = ATTRIBUTED_TURN.match(message.text)
        i = frame.ids.get(message.id)
        if (label is None or label[1].casefold() != name or i is None
                or names[(message.conversation_id, message.role)] < 2):
            continue
        adjacent = (frame.ids.get(prior.id)
                    if prior is not None and prior.role != message.role else None)
        if not FIRSTHAND.search(text[i]):
            continue
        own = len(tokens(text[i]) & query_words)
        if why and REASON.search(text[i]) and own:
            unit = {i}
            value = score[i]
            if adjacent is not None and ELLIPTICAL.search(text[i]) and ANAPHOR.search(text[i]):
                unit.add(adjacent)
                value = (value + score[adjacent]) / 2
            choices.append((value, frame.closure(unit)))
        elif where and LOCATION.search(text[i]) and own:
            choices.append((score[i], frame.closure({i})))
    if not choices:
        return selected, {}
    choices.sort(key=lambda item: (-item[0], tuple(sorted(item[1]))))
    strongest, unit = choices[0]
    if unit <= selected or strongest < 0.30:
        return selected, {}
    view = RetentionView(frame, semantic)
    updated = fit_episode(view, selected, unit, count, limit)
    return updated, {"named_episode_similarity": float(strongest)}
