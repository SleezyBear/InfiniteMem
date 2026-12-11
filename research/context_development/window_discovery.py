"""Search intact contiguous evidence windows near semantically grounded originals."""

from collections import Counter, defaultdict
from math import log1p

import numpy as np

from research.context_selection.engine import tokens

from .discovery import HistoryIndex


def score_window(average, best, lexical):
    return 0.52 * average + 0.26 * best + 0.22 * lexical


def connected_routed_windows(view, originals, selected, routed):
    """Rank originals in actual contiguous windows anchored in the delivered context."""
    frame = view.frame
    candidates = routed - selected
    allowed = routed | selected
    sessions = defaultdict(list)
    word_counts = Counter()
    for message in originals:
        position = frame.ids.get(message.id)
        sessions[message.conversation_id].append(position)
        words = frame.source_words[position] if position is not None else tokens(message.text)
        word_counts.update(words & view.question_words)
    weights = {word: log1p(len(originals) / frequency)
               for word, frequency in word_counts.items()}
    weight_total = sum(weights.values()) or 1.0
    ranked = {}
    for session in sessions.values():
        for width in (2, 3):
            for start in range(len(session) - width + 1):
                window = session[start:start + width]
                members = frozenset(window)
                if not members <= allowed:
                    continue
                anchors, additions = members & selected, members & candidates
                if not anchors or not additions or len({view.roles[i] for i in window}) < 2:
                    continue
                similarities = view.similarity[window]
                vocabulary = frozenset().union(*(frame.source_words[i] for i in window))
                lexical = sum(weights[word] for word in sorted(vocabulary & weights.keys()))
                score = score_window(float(similarities.mean()), float(similarities.max()),
                                     lexical / weight_total)
                for original in additions:
                    if original not in ranked or score > ranked[original][0]:
                        ranked[original] = score, anchors
    return ranked


class WindowHistory(HistoryIndex):
    def __init__(self, originals, vectors):
        super().__init__(originals, vectors)
        windows = []
        words = []
        for session in self.sessions.values():
            for start in range(len(session)):
                for width in (2, 3):
                    indices = session[start:start + width]
                    if len(indices) != width or len({self.messages[i].role for i in indices}) < 2:
                        continue
                    windows.append(indices)
                    words.append(frozenset().union(*(self.words[i] for i in indices)))
        self.windows = windows
        self.window_words = words
        self.averages = np.asarray(
            [np.mean(self.vectors[group], axis=0) for group in windows], dtype="f",
        ).reshape(-1, self.vectors.shape[1])

    def discover(self, question, query_vector, ids, *, limit=64, conditioner=None):
        pools = super().discover(question, query_vector, ids, limit=limit, conditioner=conditioner)
        if not self.windows or limit <= 0:
            return pools | {"windowed": pools["semantic"]}
        offered = dict.fromkeys(pools["semantic"][:limit // 2])
        routed = set(ids)
        wanted = {word: self.idf[word] for word in tokens(question) if word in self.idf}
        all_weight = sum(wanted.values()) or 1.0
        scores = self.averages @ query_vector
        direct = self.vectors @ query_vector
        for j, group in enumerate(self.windows):
            unique = sum(wanted[word] for word in self.window_words[j] & wanted.keys()) / all_weight
            best = max(direct[i] for i in group)
            scores[j] = score_window(scores[j], best, unique)
        for j in np.argsort(-scores, kind="stable"):
            sources = [self.messages[i].id for i in self.windows[j]]
            novel = [identity for identity in sources
                     if identity not in routed and identity not in offered]
            if len(offered) + len(novel) <= limit:
                offered.update(dict.fromkeys(novel))
            if len(offered) == limit:
                break
        return pools | {"windowed": tuple(offered)}
