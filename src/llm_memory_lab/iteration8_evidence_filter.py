"""Observable evidence features and experimental rules for offline replay."""

from collections import defaultdict
from dataclasses import dataclass

from .memory import search_terms

VERSION = "iteration8-final-evidence-probe-v1"


@dataclass(frozen=True)
class Rule:
    feature: str
    cutoff: float
    replies: bool = True

    @property
    def name(self):
        unit = "exchange" if self.replies else "source"
        return f"{self.feature}/{self.cutoff:g}/{unit}"


@dataclass(frozen=True)
class Features:
    rows: dict
    replies: dict


def tokenize_query(text):
    return frozenset(search_terms(text))


def observe(question, sources, admission, raw_bm25, raw_semantic, incoming, *, rule=None):
    """Use only the existing retrieval outputs and original source records."""
    strongest = -raw_bm25[0][1] if raw_bm25 else 0.0
    relative = {seq: -value / strongest if strongest else 1.0 for seq, value in raw_bm25}
    similarity = {-seq: value for value, seq, _, _ in raw_semantic}
    best_cosine = raw_semantic[0][0] if raw_semantic else 0.0
    selection = rule.feature if rule else None
    terms = tokenize_query(question.text) if selection in (None, "coverage") else frozenset()
    rows = {}
    replies = defaultdict(list)
    by_id = {source.message.id: seq for seq, source in sources.items()}
    for seq, source in sources.items():
        message = source.message
        parent = by_id.get(message.reply_to)
        if parent is not None and (rule is None or rule.replies):
            replies[seq].append(parent)
            replies[parent].append(seq)
        cosine = similarity.get(seq, -1.0)
        overlap = len(terms & tokenize_query(message.text)) / len(terms) if terms else 0.0
        paths = admission.get(seq, {})
        if selection == "either":
            rows[seq] = {"bm25": relative.get(seq, 0.0), "cosine": cosine}
        else:
            row = {
                "bm25": relative.get(seq, 0.0),
                "cosine": cosine,
                "near_best_cosine": cosine - best_cosine,
                "agreement": len(paths),
                "anchor": int("anchors" in paths),
                "direct": int(bool(paths)),
                "coverage": overlap,
                "incoming": incoming.get(seq, 0),
                "reply": int(parent is not None),
            }
            rows[seq] = row if selection is None else {selection: row[selection]}
    return Features(rows, dict(replies))


def retain(features, rule):
    """Keep qualifying source identities and available explicit reply partners."""
    if rule.feature == "either":
        chosen = {
            seq
            for seq, row in features.rows.items()
            if row["bm25"] >= rule.cutoff or row["cosine"] >= rule.cutoff
        }
    else:
        chosen = {seq for seq, row in features.rows.items() if row[rule.feature] >= rule.cutoff}
    if rule.replies:
        pending = list(chosen)
        while pending:
            for peer in features.replies.get(pending.pop(), ()):
                if peer not in chosen:
                    chosen.add(peer)
                    pending.append(peer)
    return chosen
