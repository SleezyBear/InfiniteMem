"""Offer additional originals using explicit participant metadata and local continuity."""

import re
from collections import Counter, defaultdict

import numpy as np

from research.context_selection.engine import tokens
from research.context_selection_phase2.model import facets

from .discovery import HistoryIndex
from .event_occurrences import ATTRIBUTED_TURN


class BoundHistory(HistoryIndex):
    def __init__(self, originals, vectors):
        super().__init__(originals, vectors)
        self.speakers = {}
        for session in self.sessions.values():
            bindings = defaultdict(Counter)
            for index in session:
                original = self.messages[index]
                label = ATTRIBUTED_TURN.match(original.text)
                if label:
                    bindings[original.role][label[1].casefold()] += 1
            names = {role: observed.most_common(1)[0][0] for role, observed in bindings.items()
                     if len(observed) == 1 and sum(observed.values()) >= 2}
            if len(set(names.values())) >= 2:
                for index in session:
                    name = names.get(self.messages[index].role)
                    if name is not None:
                        self.speakers[index] = name

    def discover(self, question, query_vector, routed_ids, *, limit=64, conditioner=None):
        choices = super().discover(
            question, query_vector, routed_ids, limit=limit, conditioner=conditioner,
        )
        named = tokens(question) & set(self.speakers.values())
        if len(named) != 1 or limit <= 0:
            return choices | {"speaker_conditioned": choices["conditioned"]}
        (speaker,) = named
        direct = self.vectors @ query_vector
        words = tokens(question) - named
        lexical = self.lexical(words)
        scores = 0.72 * direct + 0.28 * lexical
        unbound = set(routed_ids) | set(choices["direct"][:limit // 2])
        relevant = [i for i, name in self.speakers.items()
                    if name == speaker and self.messages[i].id not in unbound]
        ranked = sorted(relevant, key=lambda i: (-scores[i], i))
        proposed = [self.messages[i].id for i in ranked]
        bound = dict.fromkeys([*choices["direct"][:limit // 2], *proposed, *choices["conditioned"]])
        return choices | {"speaker_conditioned": tuple(bound)[:limit]}

    def cover_facets(self, question, query_vector, routed, embed, *, limit=64):
        parts = [part for part in facets(question) if len(tokens(part)) >= 2][:4]
        routed = set(routed)
        q = self.vectors @ query_vector
        chosen = [self.messages[i].id for i in np.argsort(-q, kind="stable")
                  if self.messages[i].id not in routed]
        if len(parts) < 2:
            return tuple(chosen[:limit])
        rank = np.argsort(-(0.42 * q[:, None] + 0.58 * self.vectors @ embed(parts).T), axis=0)
        selected = dict.fromkeys(chosen[:limit // 2])
        for row in rank:
            for index in row:
                identity = self.messages[index].id
                if identity not in routed:
                    selected[identity] = None
            if len(selected) >= limit:
                break
        return tuple(selected)[:limit]

    def separate_speaker_from_content(self, question, routed, embed, *, limit=64):
        speaker_words = tokens(question) & set(self.speakers.values())
        if len(speaker_words) != 1 or limit <= 0:
            return ()
        (speaker,) = speaker_words
        request = re.sub(rf"\b{re.escape(speaker)}(?:['’]s)?\b", "", question, flags=re.I)
        content = [ATTRIBUTED_TURN.sub("", row.text) for row in self.messages]
        similarity = embed(content) @ embed([request])[0]
        ranks = (similarity + np.asarray([0.08 if self.speakers.get(i) == speaker else 0.0
                                          for i in range(len(content))], dtype="f"))
        return tuple(self.messages[i].id for i in np.argsort(-ranks, kind="stable")
                     if self.messages[i].id not in routed)[:limit]
