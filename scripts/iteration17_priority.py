"""Question-specific ordering of complete reply components for Iteration 17."""

import re
from collections import defaultdict
from dataclasses import dataclass

from llm_memory_lab.assembly import available_sources
from llm_memory_lab.memory import search_terms

REQUESTS = {
    "reason": r"\b(?:why|what (?:was |is |were )?(?:the )?(?:reason|cause)|what made)\b",
    "decision": r"\b(?:what|which)\b[^?]*\b(?:decid\w*|cho(?:ose|se)\w*|approv\w*|select\w*)\b",
    "location": r"\b(?:where|what (?:place|location)|which (?:place|location))\b",
    "preference": r"\b(?:what|which)\b[^?]*\b(?:prefer\w*|favou?rite|like\w*|enjoy\w*)\b",
    "experience": r"\b(?:(?:have|has|had)\b[^?]*\bever|(?:what|which)\b[^?]*\bexperience)\b",
}
FACTS = {
    "reason": r"\b(?:because|due to|so that|in order to|to avoid|the reason (?:was|is))\b",
    "decision": r"\b(?:decided|chose|approved|selected|agreed to|settled on|went with)\b",
    "location": r"\b(?:located|stored|kept|parked|left|moved|placed|sits?)\s+"
    r"(?:in|at|by|near|on|under|behind|to)\b"
    r"|^\s*(?:(?:it|they)\s+(?:is|are|was|were)\s+)?(?:in|at|near|under|behind)\s+",
    "preference": r"\b(?:prefer\w*|favou?rite|like|enjoy\w*|would rather)\b",
    "experience": r"\b(?:visited|tried|went to|been to|worked (?:at|with)|used to|lived in)\b",
}
REQUESTS = {name: re.compile(pattern, re.I) for name, pattern in REQUESTS.items()}
FACTS = {name: re.compile(pattern, re.I) for name, pattern in FACTS.items()}
GENERIC = frozenset(
    "why what where which that this it those they he she reason cause made place location"
    " experience remember earlier previously last time happened did does had have was were"
    " decid decided decide decision choose chose selected select approved approve"
    " favorite favourite prefer preferred preference like likes enjoy enjoyed ever".split()
)
DATE = re.compile(r"\b[0-9]{4}-[0-9]{2}-[0-9]{2}\b")
ROLE = re.compile(r"\b(?:what|why|where|which) did (i|you) (?:say|tell|write)\b", re.I)
NUM = r"[0-9]+(?:\.[0-9]+)?"
BINARY = re.compile(
    rf"\b{NUM}\s*[+*/-]\s*{NUM}\b"
    rf"|\b{NUM}\b[^?]*?\b(?:add|subtract|multiply|divide|plus|minus|times)\s+{NUM}\b"
    rf"|\b(?:sum|product|difference) of\s+{NUM}\s+and\s+{NUM}\b",
    re.I,
)
CALCULATE = re.compile(
    r"\b(?:calculate|compute|how many|how much|what (?:is|are) (?:the|[0-9])|what remains)\b",
    re.I,
)
HISTORY_CUE = re.compile(
    r"\b(?:earlier|previously|last time|histor(?:y|ical)|remember|as discussed|as above)\b", re.I
)


@dataclass(frozen=True)
class Request:
    kind: str
    terms: frozenset[str]
    date: str | None
    role: str | None
    supplied_arithmetic: bool


def interpret(question):
    text = question.text
    kinds = [name for name, pattern in REQUESTS.items() if pattern.search(text)]
    role = ROLE.search(text)
    date = DATE.search(text)
    return Request(
        kinds[0] if len(kinds) == 1 else "other",
        frozenset(
            term for term in search_terms(text) if term not in GENERIC and not term.isdigit()
        ),
        date[0] if date else None,
        {"i": "user", "you": "assistant"}[role[1].lower()] if role else None,
        bool(
            CALCULATE.search(text)
            and BINARY.search(DATE.sub(" ", text))
            and not HISTORY_CUE.search(text)
        ),
    )


def order(question, bundles, request):
    """Return old and experimental visitation order and roots promoted by the new cue."""
    roots = [("seed_exchange", bundle.seed.message.id) for bundle in bundles]
    for phase, graph in (("structural", False), ("graph", True)):
        roots.extend(
            (phase, link.source.message.id)
            for bundle in bundles
            for link in bundle.expansions
            if bool(link.evidence) == graph
        )
    if request.kind == "other":
        return roots, roots, set()

    sources = available_sources(bundles)
    links = defaultdict(list)
    for key, source in sources.items():
        parent = source.message.reply_to
        if parent in sources:
            links[key].append(parent)
            links[parent].append(key)

    seen, responsive = set(), set()
    for root in sources:
        if root in seen:
            continue
        component, pending = [], [root]
        while pending:
            key = pending.pop()
            if key in seen:
                continue
            seen.add(key)
            component.append(key)
            pending.extend(links[key])
        messages = [sources[key].message for key in component]
        scoped = question.reply_to in component or any(
            question.conversation_id
            and message.conversation_id == question.conversation_id
            or not request.terms.isdisjoint(search_terms(message.text + " " + message.role))
            for message in messages
        )
        if scoped and any(
            FACTS[request.kind].search(message.text)
            and (request.date is None or message.timestamp.startswith(request.date))
            and (request.role is None or request.role == message.role)
            for message in messages
        ):
            responsive.update(component)

    priority = [
        item
        for phase in ("seed_exchange", "structural", "graph")
        for promote in (True, False)
        for item in roots
        if item[0] == phase and (item[1] in responsive) == promote
    ]
    return roots, priority, responsive
