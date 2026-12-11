"""Preserve separate firsthand reports when a question asks how often an event occurred."""

import re

from research.context_selection.engine import tokens

OCCURRENCE = re.compile(
    r"^how (?:many times|often) (?:did|has|have) (?P<speaker>I|[A-Z][a-z]+) "
    r"(?P<event>[^?.!,]+)", re.IGNORECASE,
)
QUALIFIER = re.compile(r"\b(?:with|because|before|after|during|this|last|since|until)\b", re.I)
ATTRIBUTED_TURN = re.compile(r"^([A-Z][\w'-]+):\s+")
FIRSTHAND = re.compile(r"\b(?:i|we|my|our|me|us)\b", re.IGNORECASE)


def event_scope(frame):
    match = OCCURRENCE.search(frame.question.text)
    if match is None:
        return set()
    speaker = match["speaker"].casefold()
    verbal_event = sorted(tokens(QUALIFIER.split(match["event"], maxsplit=1)[0]))
    if len(verbal_event) < 2:
        return set()

    def matches(word, source_words):
        variants = {word, word + "s", word + "d", word + "ed", word + "ing"}
        if len(word) > 3 and word.endswith("e"):
            variants.update((word[:-1] + "ing", word[:-1] + "ed"))
        return bool(variants & source_words)

    result = set()
    for i, source in enumerate(frame.history):
        owner = ATTRIBUTED_TURN.match(source.text)
        natural = owner is not None and owner[1].casefold() == speaker
        if not (natural or (speaker == "i" and source.role == "user")):
            continue
        content = source.text[owner.end():] if owner is not None else source.text
        words = tokens(content)
        if FIRSTHAND.search(content) and all(matches(word, words) for word in verbal_event):
            result.add(i)
    return result


def restore_event_records(view, stock, selected, count, limit):
    """Retain explicit records of the requested activity before generic same-topic additions."""
    frame = view.frame
    mentions = event_scope(frame)
    missing = (stock & mentions) - selected
    if not missing:
        return selected, {"restored_event_records": 0}
    required = frame.closure(mentions & (stock | selected))
    trial = selected | required
    while count(trial) > limit:
        alternatives = {
            i: result for i, result in view.replacements(trial).items()
            if i not in stock and required <= result and (trial - result).isdisjoint(stock)
        }
        if not alternatives:
            return stock, {
                "restored_event_records": len(missing), "used_stock_for_occurrences": True,
            }
        weakest = min(alternatives, key=lambda i: (view.similarity[i], i))
        trial = alternatives[weakest]
    return trial, {"restored_event_records": len(missing)}
