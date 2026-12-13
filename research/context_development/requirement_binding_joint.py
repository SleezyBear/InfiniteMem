"""Request-conditioned requirement binding: the request shares every encoder window.

The earlier requirement-binding implementation encoded the request and each original
independently, so the adapted backbone layers could never condition an original's token
states on what the request asks. The authorized direct-selection lineage encoded
``[CLS] request [SEP] originals... [SEP]`` windows. This module restores that joint input
for the same backbone, the same adapted layers and the same binding head and decoder.
Only the inputs to the existing encoder change; no parameter is added.

Window construction depends only on the request and the routed originals, never on labels.
"""

import json
from pathlib import Path

import numpy as np

from .requirement_binding import BindingTokens, EncodedBinding

PREFIX_LIMIT = 192
# A checkpoint trained with conversation-relation records carries this file beside its head.
RENDERING = "rendering.json"


def relation_marks(question, history):
    """Each original's conversation relative to the request, from conversation ids only.

    The request's own conversation is named as such; other conversations are numbered in
    routed order; the original the request explicitly replies to is marked. These are the
    stored ``conversation_id`` and ``reply_to`` fields. Nothing here depends on labels.
    """
    others, marks = {}, []
    for message in history:
        if message.conversation_id == question.conversation_id:
            mark = "this conversation"
        else:
            mark = f"conversation {others.setdefault(message.conversation_id, len(others) + 1)}"
        if question.reply_to is not None and message.id == question.reply_to:
            # The request is an explicit reply to this original (production reply metadata).
            mark += ", replied to"
        marks.append(mark)
    return marks


class JointTokens(BindingTokens):
    """Pack whole original records after a shared request prefix in each window."""

    def prompt(self, question):
        text = f"[Q] {question.timestamp} {question.role}\n{question.text}"
        return self.tokenizer.encode(text, add_special_tokens=False).ids

    relation = False

    def original(self, message, mark=None):
        lead = f"[D] {mark} | " if mark else "[D] "
        text = f"{lead}{message.timestamp} {message.role}\n{message.text}"
        return self.tokenizer.encode(text, add_special_tokens=False).ids

    def windows(self, question, history):
        """Yield (ids, owners) with owner -1 for boundaries, 0 for request, i + 1 for original i.

        The first window keeps the request tokens; later windows repeat a bounded request
        prefix purely as conditioning context.
        """
        prompt = self.prompt(question)
        prefix = prompt[:PREFIX_LIMIT]
        room = self.window - len(prefix) - 3
        marks = relation_marks(question, history) if self.relation else [None] * len(history)
        records = [(i + 1, self.original(m, mark))
                   for i, (m, mark) in enumerate(zip(history, marks, strict=True))]
        windows, current, owners = [], [], []
        for owner, ids in records:
            while ids:
                space = room - len(current)
                if space <= 0:
                    windows.append((current, owners))
                    current, owners = [], []
                    continue
                # Start a long original in a fresh window instead of splitting it early.
                if len(ids) > space and current and len(ids) <= room:
                    windows.append((current, owners))
                    current, owners = [], []
                    continue
                piece, ids = ids[:space], ids[space:]
                current.extend(piece)
                owners.extend([owner] * len(piece))
        if current or not windows:
            windows.append((current, owners))
        for index, (ids, groups) in enumerate(windows):
            yield ([self.start, *prefix, self.end, *ids, self.end],
                   [-1, *([0 if index == 0 else -1] * len(prefix)), -1, *groups, -1])

    def batches(self, windows, *, batch_size=8):
        by_length = {}
        for index, (ids, groups) in enumerate(windows):
            by_length.setdefault((len(ids) + 31) // 32, []).append((index, ids, groups))
        for batch in by_length.values():
            for start in range(0, len(batch), batch_size):
                items = batch[start:start + batch_size]
                length = max(len(ids) for _, ids, _ in items)
                tokens = np.full((len(items), length), self.pad, dtype="int64")
                mask = np.zeros_like(tokens)
                order = []
                for row, (index, ids, groups) in enumerate(items):
                    tokens[row, :len(ids)] = ids
                    mask[row, :len(ids)] = 1
                    order.append((index, np.asarray(groups, dtype=np.int64)))
                yield {"input_ids": tokens, "attention_mask": mask}, order


def joined(parts, concatenate, select=lambda values, mask: values[mask]):
    """Order kept tokens as request first, then each original's pieces in routed order."""
    request, states, owners = [], [], []
    for values, groups in parts:
        request.append(select(values, groups == 0))
        history = groups > 0
        states.append(select(values, history))
        owners.append(groups[history] - 1)
    owners = np.concatenate(owners)
    # Stable ordering keeps the pieces of a long original in window order.
    order = np.argsort(owners, kind="stable")
    prompt, history = concatenate(request), concatenate(states)
    return concatenate([prompt, select(history, order)]), len(prompt), owners[order]


class EncodedJointBinding(EncodedBinding):
    """CPU inference with the exported encoder and request-conditioned windows."""

    def __init__(self, artifact, head, *, threads=2):
        super().__init__(artifact, head, threads=threads)
        self.tokenizer = JointTokens.load()
        rendering = Path(head).with_name(RENDERING)
        if rendering.exists():
            self.tokenizer.relation = json.loads(rendering.read_text())["conversation_relation"]

    def encode(self, question, history):
        windows = list(self.tokenizer.windows(question, history))
        parts = [None] * len(windows)
        for inputs, order in self.tokenizer.batches(windows):
            hidden = self.encoder.run_hidden(inputs)
            for row, (index, groups) in enumerate(order):
                values = np.tanh(hidden[row, :len(groups)] @ self.weights["tokens"])
                parts[index] = (values, groups)
        return joined(parts, np.concatenate)
