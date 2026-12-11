"""Build original evidence units for a question about an identified speaker."""

import re
from collections import defaultdict

from .attribution import ordinal_target_roles
from .evidence_state import EvidenceState

FIRSTHAND = re.compile(r"\b(?:i|my|we|our)\b", re.I)
ELLIPTICAL = re.compile(r"^\s*(?:yeah|yes|no|me too|same|true|exactly|(?:i|we) did)\b", re.I)
REPLY_ELLIPSIS = re.compile(rf"{ELLIPTICAL.pattern}|^\s*(?:i|we) do(?=\s*[,.;!?]|$)", re.I)
ANAPHOR = re.compile(r"\b(?:they|them|it|that|he|she)\b", re.I)
REASON = re.compile(r"\b(?:because|since|due to|so i|that's why|reason)\b", re.I)
LOCATION = re.compile(r"\b(?:in|at|near|outside)\s+[A-Z][\w'-]+")
WATCH = re.compile(r"\b(?:watch\w*|see|seen|view\w*)\b", re.I)
EVALUATION = re.compile(r"\b(?:like|love|hate|enjoy|okay|good|great|fan|prefer|better|bad)\b", re.I)
EXPERIENCE = re.compile(r"\b(?:i|we) (?:went|attended|visited|saw)\b", re.I)


def episode_units(frame, originals, semantic, *, reply_ellipsis=ELLIPTICAL):
    question = frame.question.text
    originals = tuple(originals)
    target_roles = ordinal_target_roles(question, originals)
    if not target_roles:
        return []
    sessions = defaultdict(list)
    for row in originals:
        sessions[row.conversation_id].append(row)
    features = []
    scores = semantic.cosines(question, frame.history)
    for session, turns in sessions.items():
        target = target_roles.get(session)
        if target is None:
            continue
        for offset, turn in enumerate(turns):
            i = frame.ids.get(turn.id)
            if i is None or turn.role != target or not FIRSTHAND.search(turn.text):
                continue
            previous = turns[offset - 1] if offset else turn
            anchor = frame.ids.get(previous.id)
            if anchor == i or previous.role == turn.role:
                anchor = None
            scope = [i]
            text = turn.text
            linked = (
                anchor is not None and reply_ellipsis.search(turn.text) and ANAPHOR.search(text)
            )
            if linked:
                scope.append(anchor)
            context = previous.text if anchor is not None else ""
            match = {
                "place": bool(LOCATION.search(text)),
                "experience": bool(EXPERIENCE.search(text)),
                "evaluation": bool(EVALUATION.search(text)),
                "watch_question": bool("?" in context and WATCH.search(context)),
                "reason": bool(REASON.search(text)),
                "antecedent": bool(linked),
                "speaker_similarity": float(scores[i]),
                "previous_similarity": float(scores[anchor]) if anchor is not None else 0.0,
            }
            features.append((frame.closure(scope), match, i, anchor))
    return features


def fit_episode(view, selected, added, count, limit):
    trial = selected | added
    if count(trial) <= limit:
        return trial
    dependencies = {j: view.frame.closure((j,)) for j in trial}
    removal = [frozenset(j for j, closure in dependencies.items() if i in closure)
               for i in sorted(selected - added)]
    removal = [group for group in removal if added.isdisjoint(group)]
    while removal:
        cut = min(removal, key=lambda group: (
            max(view.similarity[i] for i in group),
            len(group),
            -sum(view.frame.costs[i] for i in group),
            tuple(sorted(group)),
        ))
        trial -= cut
        if count(trial) <= limit:
            return trial
        removal = [remaining for group in removal if (remaining := group - cut)]
    return selected


def prefer_episode(frame, originals, semantic, selected, count, limit):
    query = frame.question.text.casefold()
    offered = episode_units(frame, originals, semantic)
    if not offered:
        return selected, {}
    scored = []
    for unit, features, original, anchor in offered:
        speaker = features["speaker_similarity"]
        previous = features["previous_similarity"]
        if query.startswith("why ") and features["reason"] and features["antecedent"]:
            scored.append((min(speaker, previous), unit))
        elif WATCH.search(query) and features["evaluation"] and features["watch_question"]:
            scored.append((speaker + previous, frame.closure(unit | {anchor})))
        elif re.search(r"\b(?:where|city|town|location)\b", query):
            if features["place"] and features["experience"]:
                scored.append((speaker, unit))
        elif len(unit) > 1 and original in selected and anchor not in selected:
            scored.append((speaker, unit))
    if not scored:
        return selected, {}
    score, unit = max(scored, key=lambda item: (item[0], sorted(item[1])))
    if unit <= selected or score < 0.20:
        return selected, {}
    view = EvidenceState(frame, semantic)
    repaired = fit_episode(view, selected, unit, count, limit)
    return repaired, {"episode_score": score, "episode_originals": list(sorted(unit))}
