"""One-step evidence-conditioned discovery over indexed original messages."""

import re
from collections import Counter, defaultdict
from math import log1p

import numpy as np

from research.context_selection.engine import tokens

from .temporal import agreement, event_dates, question_interval, utterance_date

ADDRESS = re.compile(
    r"\b(?:[Hh]ey|[Hh]i|[Hh]ello|[Tt]hanks|[Tt]hank you)[, ]+([A-Z][a-z]{2,})\b"
)


class HistoryIndex:
    def __init__(self, messages, vectors):
        self.messages = tuple(messages)
        self.vectors = np.asarray(vectors, dtype="f")
        self.positions = {m.id: i for i, m in enumerate(self.messages)}
        self.words = [tokens(m.text) for m in self.messages]
        self.sessions = defaultdict(list)
        self.session_positions = {}
        self.address = defaultdict(Counter)
        self.dates = []
        parsed = {}
        for i, message in enumerate(self.messages):
            session = self.sessions[message.conversation_id]
            self.session_positions[i] = len(session)
            session.append(i)
            if message.timestamp not in parsed:
                parsed[message.timestamp] = utterance_date(message.timestamp)
            self.dates.append(tuple(event_dates(message.text, parsed[message.timestamp])))
            for name in ADDRESS.findall(message.text):
                self.address[(message.conversation_id, name.casefold())][message.role] += 1
        frequency = Counter(word for words in self.words for word in words)
        self.idf = {word: log1p(len(self.messages) / count) for word, count in frequency.items()}

    def lexical(self, words):
        weights = {word: self.idf[word] for word in words if word in self.idf}
        total = sum(weights.values()) or 1.0
        return np.asarray(
            [sum(weights[word] for word in row & weights.keys()) / total for row in self.words],
            dtype="f",
        )

    def with_replies(self, ids):
        selected = set(ids)
        pending = list(selected)
        while pending:
            message = self.messages[self.positions[pending.pop()]]
            if message.reply_to in self.positions and message.reply_to not in selected:
                selected.add(message.reply_to)
                pending.append(message.reply_to)
        return sorted(selected, key=self.positions.__getitem__)

    def source_bindings(self, question, question_words):
        time = question_interval(question)
        date_scores = np.asarray([agreement(time, dates) for dates in self.dates], dtype="f")
        mentions = {
            word for word in question_words if any((session, word) in self.address
                                                   for session in self.sessions)
        }
        speaker = np.zeros(len(self.messages), dtype="f")
        if len(mentions) == 1:
            (name,) = mentions
            for i, message in enumerate(self.messages):
                choices = self.address.get((message.conversation_id, name))
                if choices and len(choices) == 1:
                    speaker[i] = -0.5 if message.role in choices else 0.5
        return date_scores, speaker

    def conditioned(self, seed, question_words, direct):
        source = self.messages[seed]
        conversation = self.sessions[source.conversation_id]
        center = self.session_positions[seed]
        related = self.words[seed] - question_words
        # A small set of rare terms keeps broad topic words from driving a second hop.
        cues = sorted(related, key=lambda word: (-self.idf[word], word))[:8]
        dense_bridge = self.vectors @ self.vectors[seed]
        scores = np.full(len(self.messages), -np.inf, dtype="f")
        for distance in (1, 2):
            for offset in (center - distance, center + distance):
                if 0 <= offset < len(conversation):
                    i = conversation[offset]
                    scores[i] = 0.30 * direct[i] + 0.45 * direct[seed] + 0.15 / distance
        if len(cues) >= 2:
            cue_set = set(cues)
            residual = question_words - self.words[seed]
            for i, words in enumerate(self.words):
                shared = words & cue_set
                # Cross-session discovery needs corroborating details plus an unmet
                # aspect of the question. An episode is neither merged nor traversed.
                if len(shared) >= 2 and residual & words:
                    bridge = sum(self.idf[word] for word in shared) / sum(
                        self.idf[word] for word in cues
                    )
                    scores[i] = max(
                        scores[i], 0.58 * direct[i] + 0.22 * dense_bridge[i] + 0.20 * bridge
                    )
        return scores

    def discover(self, question, query_vector, routed_ids, *, limit=64, conditioner=None):
        """Return equal-budget direct and conditioned pools for a discovery ablation."""
        routed = {self.positions[m] for m in routed_ids}
        if limit <= 0 or not self.messages:
            return {"semantic": (), "direct": (), "conditioned": ()}
        question_words = tokens(question)
        semantic = self.vectors @ query_vector
        direct = 0.72 * semantic + 0.28 * self.lexical(question_words)
        seed_order = sorted(routed, key=lambda i: (-direct[i], i))[:8]
        bridge = np.full(len(self.messages), -np.inf, dtype="f")
        for seed in seed_order:
            np.maximum(bridge, self.conditioned(seed, question_words, direct), out=bridge)

        def rank(scores, exclude):
            return [
                int(i) for i in np.argsort(-scores, kind="stable")
                if i not in exclude and np.isfinite(scores[i])
            ]

        semantic_order = rank(semantic, routed)
        direct_order = rank(direct, routed)
        # Reserve half of coverage for direct discovery and fill unused conditioned
        # slots with its remaining ranked candidates.
        primary = direct_order[:limit // 2]
        supplementary = rank(bridge, routed | set(primary))[:limit - len(primary)]
        conditioned = list(dict.fromkeys([*primary, *supplementary, *direct_order]))[:limit]
        result = {
            name: tuple(self.messages[i].id for i in indexes)
            for name, indexes in (
                ("semantic", semantic_order[:limit]),
                ("direct", direct_order[:limit]),
                ("conditioned", conditioned),
            )
        }
        date_scores, speaker = self.source_bindings(question, question_words)
        grounded = rank(
            semantic + 0.18 * date_scores + 0.12 * speaker, routed | set(primary)
        )
        result["grounded"] = tuple(
            self.messages[i].id for i in [*primary, *grounded][:limit]
        )
        if conditioner is not None:
            result["joint"] = result["grounded"]
        if conditioner is not None and seed_order:
            anchors = seed_order[:4]
            queries = conditioner(question, [self.messages[i] for i in anchors])
            augmented = self.vectors @ queries.T
            novel = augmented - 0.55 * (self.vectors @ self.vectors[anchors].T)
            joint = (0.45 * augmented + 0.55 * novel).max(axis=1)
            informed = rank(0.48 * semantic + 0.52 * joint, routed | set(primary))
            result["joint"] = tuple(
                self.messages[i].id for i in [*primary, *informed][:limit]
            )
        return result
