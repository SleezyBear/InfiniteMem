"""Conservative speaker cues from explicitly addressed or named originals."""

import re
from collections import defaultdict

import numpy as np

NAME = r"[A-Z][a-z]{2,}(?:[-'][A-Z][a-z]+)?"
DIRECT_ADDRESS = re.compile(
    rf"\b(?:[Hh]ey|[Hh]i|[Hh]ello|[Tt]hanks|[Tt]hank you)[, ]+({NAME})\b"
    rf"|,\s*({NAME})[!?]"
)
SELF_IDENTIFICATION = re.compile(rf"\b[Mm]y name is ({NAME})\b")
SUBJECT = re.compile(
    rf"\b({NAME})['’]s\b|\b(?:did|does|had|has|was|were|is|would) ({NAME})\b",
)
AUTHOR = re.compile(rf"\b(?:shared|suggested|written|recommended|mentioned|told) by ({NAME})\b")
PERSONAL = re.compile(
    r"\b(?:did I|do I|have I|had I|am I|was I|will I|were my|was my|is my|are my)\b"
    r"|\bI (?:said|like|prefer|chose|always|typically|usually|tried|used|make|booked)\b"
)
ORDINAL_SPEAKER = re.compile(r"\b(?:the )?(first|second) speaker\b", re.IGNORECASE)
SELF_ACCOUNT = re.compile(r"\b(?:i|my|me)\b", re.IGNORECASE)
PARALLEL_ACCOUNT = re.compile(r"\b(?:either|too|as well)\s*(?:[.!?]|$)", re.IGNORECASE)
REASON = re.compile(r"\b(?:because|since|due to)\b", re.IGNORECASE)


def ordinal_target_roles(question, originals):
    """Resolve one explicit speaker ordinal against each actual session order."""
    speakers = {speaker.casefold() for speaker in ORDINAL_SPEAKER.findall(question)}
    if len(speakers) != 1:
        return {}
    ordinal = 0 if "first" in speakers else 1
    roles = defaultdict(dict)
    for original in originals:
        roles[original.conversation_id][original.role] = None
    return {session: tuple(order)[ordinal] for session, order in roles.items() if len(order) == 2}


def competing_accounts(question, history, selected, novel, originals):
    """Find parallel first-person experiences from the other explicitly indexed speaker."""
    speakers = {m.casefold() for m in ORDINAL_SPEAKER.findall(question)}
    if len(speakers) != 1 or not question.casefold().startswith("why "):
        return set()
    ordinal = 0 if "first" in speakers else 1
    sessions = defaultdict(list)
    for original in originals:
        sessions[original.conversation_id].append(original)
    delivered = {history[i].id for i in selected}
    rejected = set()
    for index in novel:
        message = history[index]
        session = sessions[message.conversation_id]
        roles = list(dict.fromkeys(m.role for m in session))
        if len(roles) != 2 or message.role == roles[ordinal] or not any(
            SELF_ACCOUNT.search(sentence) and PARALLEL_ACCOUNT.search(sentence)
            for sentence in re.split(r"(?<=[.!?])\s+", message.text)
        ):
            continue
        offset = next(i for i, original in enumerate(session) if original.id == message.id)
        previous = session[offset - 1] if offset else None
        if (previous is not None and previous.id in delivered and previous.role == roles[ordinal]
                and SELF_ACCOUNT.search(previous.text) and REASON.search(previous.text)):
            rejected.add(index)
    return rejected


def actor_scores(question, originals, candidates, *, first_person=False):
    """Resolve an explicitly named question subject within each conversation."""
    matches = {name.casefold() for groups in SUBJECT.findall(question) for name in groups if name}
    if first_person:
        matches.update(name.casefold() for name in AUTHOR.findall(question))
        if not matches and PERSONAL.search(question):
            return np.asarray(
                [1.0 if message.role == "user" else -1.0 for message in candidates], dtype="f"
            )
    scores = np.zeros(len(candidates), dtype="f")
    if len(matches) != 1:
        return scores
    name = next(iter(matches))
    roles, self_claim, addressee = defaultdict(set), defaultdict(set), defaultdict(set)
    for message in originals:
        session = message.conversation_id
        roles[session].add(message.role)
        if any(found.casefold() == name for found in SELF_IDENTIFICATION.findall(message.text)):
            self_claim[session].add(message.role)
        for choices in DIRECT_ADDRESS.findall(message.text):
            if any(found.casefold() == name for found in choices):
                addressee[session].add(message.role)
    for i, message in enumerate(candidates):
        session = message.conversation_id
        possible = self_claim[session] | (roles[session] - addressee[session])
        if not addressee[session]:
            possible = self_claim[session]
        if len(possible) == 1:
            scores[i] = 1.0 if message.role in possible else -1.0
    return scores
