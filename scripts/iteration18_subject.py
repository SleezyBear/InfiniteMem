"""Conservative clause and reply subject diagnostic. No retrieval or packing decisions."""

import re
from dataclasses import dataclass

from iteration17_priority import DATE, FACTS, ROLE, interpret

REQUEST = re.compile(
    r"\b(?:why|where|(?:what|which)(?: [^?]+?)?)\s+"
    r"(?:did|do|does|is|was|are|were)\s+([^?]+)",
    re.I,
)
EVENT = re.compile(r"\b(during|before|after)\s+(?:the\s+)?([^,.;?!]+)", re.I)
SPLIT = re.compile(r"[.!?;\n]+|,\s*(?:and\s+)?|\s+(?:but|whereas|while)\s+", re.I)
FOCUS = re.compile(r"^(?:we are talking about|the subject is|this is about)\s+(.+)$", re.I)
UNCLEAR = re.compile(r"\b(?:and|or|said|says|told|asked|wrote|think|believe|if|not|never)\b", re.I)
TOKENS = re.compile(r"[^\W_]+(?:['’-][^\W_]+)*", re.UNICODE)
PRONOUNS = {"i", "we", "you", "he", "she", "they", "it", "this", "that"}
ARTICLE = {"the", "a", "an"}
POSSESSIVES = {"my", "our", "your", "his", "her", "their"}
MOVE = r"(?:move[ds]?|park(?:ed|s)?|store[ds]?|keep[s]?|kept|place[ds]?|leave[s]?|left)"
PREDICATE = {
    "reason": MOVE + r"|(?:stop(?:ped|s)?|chang(?:e|ed|es)|cancel(?:led|ed|s)?|switch(?:ed|es)?)",
    "decision": r"decid(?:e|ed|es)|cho(?:ose|se|oses)|approv(?:e|ed|es)|select(?:ed|s)?",
    "location": MOVE + r"|(?:is|was|are|were|work(?:s|ed)?|locat(?:e|ed|es))",
    "preference": r"prefer(?:s|red)?|lik(?:e|es|ed)|enjoy(?:s|ed)?|would rather",
    "experience": r"visit(?:s|ed)?|tri(?:ed|es)|try|went|live[ds]?|work(?:ed|s)?|been",
}
PREDICATE = {
    name: re.compile(r"\b(?:" + pattern + r")\b", re.I) for name, pattern in PREDICATE.items()
}
COPULA = re.compile(r"\s+(?:is|was|are|were|did)\s*$", re.I)
ATTACHMENT = re.compile(r"^(?:because|due to|so that|in|at|near|under|behind)\b", re.I)
UNSUPPORTED = re.compile(r"\b(?:not|never|if|would have)\b", re.I)


@dataclass(frozen=True)
class Subject:
    words: tuple[str, ...]
    proper: bool


def subject(text):
    text = text.strip(" :")
    if not text or UNCLEAR.search(text):
        return None
    words = TOKENS.findall(text)
    if not words or " ".join(words) != " ".join(text.split()):
        return None
    if words[0].casefold() in ARTICLE:
        words = words[1:]
    if not words:
        return None
    return Subject(tuple(w.casefold() for w in words), all(w[0].isupper() for w in words))


def clauses(text):
    return [part.strip() for part in SPLIT.split(text) if part.strip()]


def scopes(text):
    dates = set(DATE.findall(text))
    event = EVENT.search(text)
    return dates, (event[1].casefold(), *event[2].casefold().split()) if event else ()


def head(text, kind):
    predicate = PREDICATE[kind].search(text)
    return subject(COPULA.sub("", text[: predicate.start()])) if predicate else None


def parent_for(message, sources, upper=None):
    parent = sources.get(message.reply_to)
    if parent and parent.message.conversation_id == message.conversation_id:
        if upper is None or parent.sequence < upper:
            return parent.message
    return None


def focus(message, kind):
    values = set()
    for clause in clauses(message.text):
        detail = FOCUS.fullmatch(clause)
        candidate = subject(detail[1]) if detail else head(clause, kind)
        if candidate and not (len(candidate.words) == 1 and candidate.words[0] in PRONOUNS):
            values.add(candidate)
    return next(iter(values)) if len(values) == 1 else None


def relation(target, candidate, message, question):
    if candidate is None:
        return "unknown"
    if candidate.words == target.words:
        if candidate.words == ("i",) or candidate.words[0] in {"my", "our"}:
            return (
                "match"
                if question.conversation_id == message.conversation_id
                and question.role == message.role
                else "unknown"
            )
        return "match"
    if len(candidate.words) == 1 and candidate.words[0] in PRONOUNS:
        return "unknown"
    if (target.proper and candidate.proper) or (
        target.words[-1] == candidate.words[-1]
        and target.words[0] not in POSSESSIVES
        and candidate.words[0] not in POSSESSIVES
    ):
        # Shorter mentions can be coreferent with a more specific phrase.
        if set(target.words) < set(candidate.words) or set(candidate.words) < set(target.words):
            return "unknown"
        return "other"
    return "unknown"


def assess(question, sources, *, replies):
    """Return per-message relation and a separate set of observed supporting anchors."""
    request = interpret(question)
    results = dict.fromkeys(sources, "unknown")
    support = set()
    if request.kind == "other":
        return results, support
    match = REQUEST.search(question.text)
    if not match:
        return results, support
    body = re.split(r"\b(?:during|on|before|after)\b", match[1], maxsplit=1, flags=re.I)[0].strip()
    predicate = PREDICATE[request.kind].search(body)
    if predicate and body[predicate.end() :].strip(" ."):
        return results, support
    target = head(body, request.kind) or subject(body)
    if target is None:
        return results, support
    if len(target.words) == 1 and target.words[0] in PRONOUNS - {"i"}:
        linked = parent_for(question, sources) if replies else None
        target = focus(linked, request.kind) if linked else None
        if target is None:
            return results, support
        question_anchor = linked.id
    else:
        question_anchor = None

    dates, event = scopes(question.text)
    if len(dates) > 1:
        return results, support
    for identity, source in sources.items():
        message = source.message
        states = []
        anchors = set()
        for clause in clauses(message.text):
            if not FACTS[request.kind].search(clause) or UNSUPPORTED.search(clause):
                continue
            candidate = head(clause, request.kind)
            parent = None
            if replies and (
                (candidate is None and ATTACHMENT.match(clause))
                or (
                    candidate
                    and len(candidate.words) == 1
                    and candidate.words[0] in PRONOUNS - {"i"}
                )
            ):
                parent = parent_for(message, sources, source.sequence)
                candidate = focus(parent, request.kind) if parent else None
            state = relation(target, candidate, message, question)
            if state == "match":
                observed, observed_event = scopes(clause)
                if parent:
                    parent_dates, parent_event = scopes(parent.text)
                    observed |= parent_dates
                    observed_event = observed_event or parent_event
                if not observed and ROLE.search(question.text) and DATE.match(message.timestamp):
                    observed.add(message.timestamp[:10])
                if len(observed) > 1 and dates:
                    states.append("unknown")
                    continue
                if dates:
                    state = (
                        "unknown"
                        if not observed
                        else "other"
                        if dates.isdisjoint(observed)
                        else state
                    )
                if state == "match" and event != observed_event and event:
                    state = "other" if observed_event else "unknown"
                if state == "match":
                    if parent:
                        anchors.add(parent.id)
                    if question_anchor:
                        anchors.add(question_anchor)
            states.append(state)
        if "match" in states:
            results[identity] = "match"
            support.update(anchors)
        elif states and all(state == "other" for state in states):
            results[identity] = "other"
    return results, support
