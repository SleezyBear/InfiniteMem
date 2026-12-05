"""Lossless experimental wire format and protected Compression extension."""

import json
from collections import defaultdict
from dataclasses import asdict

from iteration52_selection import SELF_REFERENCE, identity_witness, unit_parents

from llm_memory_lab.memory import _serialize
from llm_memory_lab.store import Message

CAP = 6000
BYTE_CAP = 7400
FIELDS = ["turn", "conversation", "timestamp index", "role", "text", "optional reply target"]


def compact(value):
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"))


def sizes(value):
    text = compact(value)
    return len(text), len(text.encode("utf-8"))


def payload_cost(question, sources):
    """Exact baseline partition. Punctuation includes JSON field names and quotes."""
    messages, payload = _serialize(question, sources)
    parts = defaultdict(int)
    for m in messages:
        parts["original_text"] += len(m.text)
        parts["text_escape_overhead"] += len(compact(m.text)) - len(m.text) - 2
        parts["identifiers"] += sum(len(compact(value)) - 2 for value in (m.id, m.conversation_id))
        parts["timestamp"] += len(compact(m.timestamp)) - 2
        parts["role"] += len(compact(m.role)) - 2
        parts["model"] += len(compact(m.model)) - (2 if m.model is not None else 0)
        parts["reply"] += len(compact(m.reply_to)) - (2 if m.reply_to is not None else 0)
    parts["question_object"] = len(compact(asdict(question)))
    parts["formatting"] = len(payload) - sum(parts.values())
    return dict(parts)


class Wire:
    def __init__(self, question, pool, speakers=None):
        self.question = question
        self.pool = pool
        self.conversations = {}
        self.timestamps = {}
        self.aliases = {key: source.sequence for key, source in pool.items()}
        self.rows = {}
        self.costs = {}
        self.origins = {}
        self.verified = speakers or {}
        for key, source in sorted(pool.items(), key=lambda item: item[1].sequence):
            msg = source.message
            conv = self.conversations.setdefault(msg.conversation_id, len(self.conversations))
            stamp = self.timestamps.setdefault(msg.timestamp, len(self.timestamps))
            row = [source.sequence, conv, stamp, msg.role, msg.text]
            if msg.reply_to is not None:
                row.append(self.aliases.get(msg.reply_to, "outside pool"))
            self.rows[key] = row
            self.costs[key] = sizes(row)
            self.origins[key] = [msg.id, msg.conversation_id, msg.model, msg.reply_to]
        self.timestamp_rows = {str(index): stamp for stamp, index in self.timestamps.items()}
        self.stamp_cost = {
            index: sizes({index: stamp}) for index, stamp in self.timestamp_rows.items()
        }
        self.shell = sizes(self.document([], {}, {}))

    def document(self, rows, stamps, names):
        result = {
            "question": self.question.text,
            "columns": FIELDS,
            "timestamps": stamps,
            "messages": rows,
        }
        if names:
            result["verified_speakers_by_turn"] = names
        return result

    def tables(self, keys, attributed):
        stamps = {str(self.rows[key][2]) for key in keys}
        names = defaultdict(list)
        if attributed:
            for key in keys:
                if key in self.verified:
                    names[self.verified[key]].append(self.aliases[key])
        return stamps, {name: sorted(turns) for name, turns in sorted(names.items())}

    def measure(self, keys, attributed=False):
        stamps, names = self.tables(keys, attributed)
        rows_cost = [self.costs[key] for key in keys]
        result = []
        name_cost = sizes({"verified_speakers_by_turn": names}) if names else (0, 0)
        for axis, fixed in enumerate(self.shell):
            size = fixed + sum(cost[axis] for cost in rows_cost) + max(0, len(keys) - 1)
            size += sum(self.stamp_cost[k][axis] - 2 for k in stamps) + max(0, len(stamps) - 1)
            if names:
                size += name_cost[axis] - 1
            result.append(size)
        return tuple(result)

    def fits(self, keys, attributed=False):
        chars, length = self.measure(keys, attributed)
        return chars <= CAP and length <= BYTE_CAP

    def render(self, keys, attributed=False):
        keys = sorted(keys, key=self.aliases.__getitem__)
        stamps, names = self.tables(keys, attributed)
        document = self.document(
            [self.rows[key] for key in keys],
            {k: self.timestamp_rows[k] for k in sorted(stamps)},
            names,
        )
        sidecar = {
            "question": asdict(self.question),
            "source_by_turn": {str(self.aliases[k]): self.origins[k] for k in keys},
        }
        return document, sidecar


def rehydrate(document, sidecar):
    """Restore original full Message records and sequence from the private trace map."""
    question = Message(**sidecar["question"])
    if question.text != document["question"]:
        raise ValueError("Question text changed")
    reconstructed = []
    for seq, _, stamp, role, original, *_ in document["messages"]:
        identity, conversation, model, parent = sidecar["source_by_turn"][str(seq)]
        reconstructed.append(
            Message(
                identity,
                conversation,
                document["timestamps"][str(stamp)],
                role,
                original,
                model,
                parent,
            )
        )
    return reconstructed


def extension(wire, bundles, baseline, attributed=False):
    """Use Compression's whole-bundle then seed/structural/graph fallback order."""
    selected = set(baseline)
    if not wire.fits(selected, attributed):
        return selected
    visited = set()
    parents = {}

    def offer(ids):
        added = set(ids) - selected
        for key in tuple(added):
            if key not in parents:
                parents[key] = unit_parents(key, wire.pool)
            ancestry = parents[key]
            if ancestry is None:
                return
            added.update(ancestry - selected)
        if added and wire.fits(selected | added, attributed):
            selected.update(added)

    for bundle in bundles:
        offer([bundle.seed.message.id, *(edge.source.message.id for edge in bundle.expansions)])
    order = [bundle.seed.message.id for bundle in bundles]
    for graph in (False, True):
        order.extend(
            edge.source.message.id
            for bundle in bundles
            for edge in bundle.expansions
            if bool(edge.evidence) == graph
        )
    for key in order:
        if key not in visited and key not in selected:
            offer([key])
            visited.add(key)
    return selected


def prioritize_units(wire, baseline, speakers, participants, attributed):
    """Offer Iteration 52's verified smallest units before optional extensions."""
    selected = set(baseline)
    witness = defaultdict(list)
    for key, source in wire.pool.items():
        message = source.message
        name = participants.get(message.conversation_id)
        if name and key in speakers and identity_witness(message, name):
            witness[message.conversation_id].append(key)
    decisions = []
    for key in sorted(baseline, key=wire.aliases.__getitem__):
        message = wire.pool[key].message
        ancestry = unit_parents(key, wire.pool)
        if ancestry is not None and ancestry - selected:
            if wire.fits(selected | ancestry, attributed):
                selected.update(ancestry)
                decisions.append(("reply", key, sorted(ancestry)))
        if (
            message.role != "user"
            or key not in speakers
            or not SELF_REFERENCE.search(message.text)
            or (attributed and key in wire.verified)
        ):
            continue
        candidates = [
            k for k in witness[message.conversation_id] if wire.aliases[k] < wire.aliases[key]
        ]
        if any(k in selected for k in candidates):
            continue
        options = []
        for other in candidates:
            parents = unit_parents(other, wire.pool)
            if parents is not None:
                group = (parents | {other}) - selected
                if wire.fits(selected | group, attributed):
                    options.append((wire.measure(selected | group, attributed), sorted(group)))
        if options:
            _, group = min(options)
            selected.update(group)
            decisions.append(("identity", key, group))
    return selected, decisions
