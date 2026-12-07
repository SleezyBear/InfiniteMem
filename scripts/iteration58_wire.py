"""Lossless named fields with inline verified speakers and local provenance aliases."""

from itertools import groupby


def refined(question, originals, speakers):
    """Keep the history in its original order, including disjoint runs of a conversation."""
    conversations = {}
    turns = {m["id"]: i for i, m in enumerate(originals, 1)}
    referenced = {m["reply_to"] for m in originals if m["reply_to"] in turns}
    history = []
    for conversation, run in groupby(originals, key=lambda m: m["conversation_id"]):
        alias = conversations.setdefault(conversation, len(conversations) + 1)
        messages = []
        for source in run:
            mid = source["id"]
            message = {"role": source["role"]}
            if mid in speakers:
                message["verified speaker"] = speakers[mid]
            message["timestamp"] = source["timestamp"]
            message["text"] = source["text"]
            if mid in referenced:
                message["turn"] = turns[mid]
            if source["reply_to"] is not None:
                message["reply_to"] = turns.get(source["reply_to"], "outside context")
            messages.append(message)
        history.append({"conversation": alias, "messages": messages})
    return {"question": question, "history": history}


def check_refined(payload, originals, speakers):
    """Verify chronology, text, roles, attribution, provenance and all in-context links."""
    by_source = {}
    by_alias = {}
    turns = {}
    pending = []
    count = 0
    for group in payload["history"]:
        for msg in group["messages"]:
            original = originals[count]
            count += 1
            for field in ("role", "timestamp", "text"):
                if msg[field] != original[field]:
                    raise ValueError(f"Refined format changed {field}")
            name = msg.get("verified speaker")
            if name != speakers.get(original["id"]):
                raise ValueError("Attribution differs from verified source")
            identifier = original["conversation_id"]
            alias = group["conversation"]
            if (by_alias.setdefault(alias, identifier) != identifier
                    or by_source.setdefault(identifier, alias) != alias):
                raise ValueError("Conversation provenance changed")
            if "turn" in msg:
                turns[msg["turn"]] = original["id"]
            pending.append((msg.get("reply_to"), original["reply_to"]))
    if count != len(originals):
        raise ValueError("Refined format lost an original")
    visible_ids = {x["id"] for x in originals}
    for reference, target in pending:
        if target in visible_ids:
            valid = turns.get(reference) == target
        else:
            valid = reference == ("outside context" if target is not None else None)
        if not valid:
            raise ValueError("Reply provenance changed")
