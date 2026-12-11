"""Conserve direct evidence and link explicit replies in factual memory requests."""

import re
from collections import defaultdict

from research.context_selection.engine import tokens

from .attribution import ORDINAL_SPEAKER, SELF_ACCOUNT
from .explicit_fact_evidence import fact_units
from .semantic_evidence import incorporate

SPEAKER_PREFIX = "human speaker: "
QUESTION_WORDS = {"what", "when", "where", "which", "who", "how", "why", "according", "can",
                  "could", "does", "do", "would"}
CONFIRMATION = re.compile(
    r"^(?:yes|no|exactly|correct|that['’]s correct|that is correct|there is not|"
    r"that['’]s right|that is right|i agree)\b", re.IGNORECASE,
)
NUMBER = re.compile(r"\d+(?:[.,]\d+)?\s*%?")


def uses_factual_recall(question):
    return not (SELF_ACCOUNT.search(question) or ORDINAL_SPEAKER.search(question))


def speaker_label(message):
    metadata = message.model or ""
    return metadata.removeprefix(SPEAKER_PREFIX) if metadata.startswith(SPEAKER_PREFIX) else ""


def user_label(turns):
    if not any(speaker_label(m) for m in turns):
        return ""
    first = next((m for m in turns if m.role == "user"), None)
    if first is None:
        return ""
    label, separator, _ = first.text.partition(": ")
    return label if separator else ""


def content(message, user_speaker):
    label = user_speaker if message.role == "user" else speaker_label(message)
    return message.text.removeprefix(f"{label}: ") if label else message.text


def linked_confirmations(question, originals, selected):
    """Bind a selected question to consecutive, attributable confirmations."""
    wanted = tokens(question) - QUESTION_WORDS
    sessions = defaultdict(list)
    for original in originals:
        sessions[original.conversation_id].append(original)
    offers = []
    for turns in sessions.values():
        user_speaker = user_label(turns)
        for i, anchor in enumerate(turns):
            if anchor.id not in selected or not anchor.text.rstrip().endswith("?"):
                continue
            topic = tokens(content(anchor, user_speaker))
            relevant = wanted & topic
            if not relevant:
                continue
            for reply in turns[i + 1:i + 3]:
                if ((anchor.role, anchor.model) == (reply.role, reply.model)
                        or reply.reply_to not in (None, anchor.id)):
                    break
                responded = content(reply, user_speaker).strip()
                echo_number = NUMBER.fullmatch(responded) and responded in anchor.text
                if not (CONFIRMATION.match(responded) or echo_number):
                    break
                echo = (tokens(responded) - QUESTION_WORDS) & topic
                if reply.id in selected or (len(relevant) == 1 and not echo):
                    continue
                offers.append((len(relevant) / len(wanted) + len(echo) / len(topic),
                               (anchor.id, reply.id)))
    return offers


def factual_units(question, originals, selected):
    established = fact_units(question, originals, selected)
    if established or not uses_factual_recall(question):
        return established
    return linked_confirmations(question, originals, selected)


def factual_exchange(view, incumbent, alternative, count, limit, removal, protected, binding):
    if not uses_factual_recall(view.frame.question.text):
        return incorporate(view, incumbent, alternative, count, limit, removal, protected, binding)
    selected = incumbent
    protected = protected | (incumbent & alternative)
    lexical = view.lexical @ view.lex_weight
    order = sorted(alternative - selected, key=lambda i: (-view.similarity[i], i))
    for offer in order[:4]:
        stronger = {i for i in selected if lexical[i] > lexical[offer]}
        selected = incorporate(view, selected, frozenset((offer,)), count, limit, removal,
                               protected | stronger, binding)
    return selected
