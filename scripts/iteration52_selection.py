"""Offline provenance-only packing experiment. No evaluator inputs or retrieval calls."""

import json
import re
from collections import defaultdict

from iteration29_run import encode

from llm_memory_lab.memory import _serialize

SELF_REFERENCE = re.compile(r"\b(?:i|me|my|mine|myself)\b", re.IGNORECASE)


def identity_witness(message, participant):
    """Recognize an explicit naming act for an already verified participant."""
    name = re.escape(participant)
    if message.role == "user":
        pattern = rf"\bmy name is {name}(?=$|[\s,.!?])"
    elif message.role == "assistant":
        pattern = rf"(?:\b(?:hi|hello|hey|meet you)\s+|,\s*){name}(?=$|[,.!?])"
    else:
        return False
    return bool(re.search(pattern, message.text, flags=re.IGNORECASE))


def names_for(sources, speakers):
    """Never give a role-wide identity to an unverified or conflicting source."""
    roles = defaultdict(set)
    for key, source in sources.items():
        msg = source.message
        if msg.role in {"user", "assistant"}:
            roles[msg.conversation_id, msg.role].add(speakers.get(key))
    names = {}
    for (conversation, role), choices in sorted(roles.items()):
        if len(choices) == 1 and None not in choices:
            names.setdefault(conversation, {})[role] = next(iter(choices))
    return names


def render(question, sources, names):
    evidence, payload = _serialize(question, sources)
    prompt = {"question": question.text, "history": [vars(msg) for msg in evidence]}
    if names:
        payload = (
            payload[:-1]
            + ',"source_speakers":'
            + json.dumps(names, ensure_ascii=False, separators=(",", ":"))
            + "}"
        )
        prompt["source_speakers"] = names
    return evidence, len(payload), encode(prompt).decode()


def enrich(question, selected, speakers, cap, prompt_bytes):
    """Metadata may use spare space. It must never evict selected originals."""
    names = names_for(selected, speakers)
    _, chars, prompt = render(question, selected, names)
    if chars > cap or len(prompt.encode()) > prompt_bytes:
        return {}, bool(names)
    return names, False


def unit_parents(key, pool):
    """Only stored parent pointers count. A chain can end outside the fixed pool."""
    chain = set()
    while key in pool:
        message = pool[key].message
        parent = message.reply_to
        if parent is None:
            break
        if (
            parent == key
            or parent in chain
            or parent not in pool
            or pool[parent].message.conversation_id != message.conversation_id
            or pool[parent].sequence >= pool[key].sequence
        ):
            return None
        chain.add(parent)
        key = parent
    return chain


def pack_units(question, pool, baseline, speakers, participants, names, cap, prompt_bytes):
    """Keep the original selection and offer smallest verified additions atomically."""
    has_metadata = {key for key, roles in names.items() if "user" in roles}
    selected = dict(baseline)
    witnesses = defaultdict(list)
    for key, source in pool.items():
        msg = source.message
        participant = participants.get(msg.conversation_id)
        if (
            participant
            and msg.conversation_id not in has_metadata
            and key in speakers
            and identity_witness(msg, participant)
        ):
            witnesses[msg.conversation_id].append(key)

    decisions = []
    for key, source in baseline.items():
        msg = source.message
        parents = unit_parents(key, pool)
        if parents is None:
            decisions.append((key, "reply", "unavailable", []))
            continue
        if parents - selected.keys():
            proposed = selected | {k: pool[k] for k in parents}
            _, chars, prompt = render(question, proposed, names)
            fits = chars <= cap and len(prompt.encode()) <= prompt_bytes
            decisions.append((key, "reply", "placed" if fits else "space", sorted(parents)))
            if fits:
                selected = proposed
        if msg.role != "user" or key not in speakers or not SELF_REFERENCE.search(msg.text):
            continue
        earlier = [k for k in witnesses[msg.conversation_id] if pool[k].sequence < source.sequence]
        if not earlier or any(k in selected for k in earlier):
            continue
        options = []
        for witness in earlier:
            required = unit_parents(witness, pool)
            if required is None:
                continue
            addition = (required | {witness}) - selected.keys()
            proposed = selected | {k: pool[k] for k in addition}
            _, chars, prompt = render(question, proposed, names)
            if len(prompt.encode()) <= prompt_bytes:
                options.append((chars, pool[witness].sequence, sorted(addition)))
        if not options:
            decisions.append((key, "identity", "unavailable", []))
            continue
        chars, _, additions = min(options)
        fits = chars <= cap
        decisions.append((key, "identity", "placed" if fits else "space", additions))
        if fits:
            selected.update((k, pool[k]) for k in additions)
    return selected, decisions
