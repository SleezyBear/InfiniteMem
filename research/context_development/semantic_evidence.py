"""Keep a semantic alternative only when it supports a safe evidence exchange."""

import re

import numpy as np

from .attribution import AUTHOR, SELF_ACCOUNT, SUBJECT, actor_scores
from .episode_evidence import FIRSTHAND, LOCATION, fit_episode
from .location_evidence import WHERE

PREFERENCE_QUERY = re.compile(r"\b(?:favou?rites?|preferences?|prefer)\b", re.I)
PREFERENCE_REPORT = re.compile(
    r"\b(?:my favou?rite\b|pick(?:ing)? a favou?rite\b|favou?rite (?:is|was|would be)\b|"
    r"(?:i|we) (?:really |usually |would )?prefer\b)", re.I,
)
CAUSE_QUERY = re.compile(
    r"^why\b|^how\b.*\b(?:get into|start\w*|decid\w*|switch\w*|adopt\w*)\b", re.I,
)
CAUSE_REPORT = re.compile(
    r"\b(?:because|due to|which is why|got (?:me|us) into|introduced (?:me|us) to|"
    r"inspired (?:me|us) to|made (?:me|us) want)\b", re.I,
)


def explicit_support(frame, incumbent, binding):
    text = frame.question.text
    if PREFERENCE_QUERY.search(text):
        pattern = PREFERENCE_REPORT
    elif WHERE.search(text):
        pattern = LOCATION
    elif CAUSE_QUERY.search(text):
        pattern = CAUSE_REPORT
    else:
        return frozenset()
    return frame.closure(i for i in incumbent if binding[i] >= 0
                         and FIRSTHAND.search(frame.history[i].text)
                         and pattern.search(frame.history[i].text))


def evidence_speakers(frame, originals):
    request = frame.question.text
    if SELF_ACCOUNT.search(request) and not (SUBJECT.search(request) or AUTHOR.search(request)):
        return np.asarray([1 if m.role == "user" else -1 for m in frame.history])
    return actor_scores(request, originals, frame.history, first_person=True)


def incorporate(view, incumbent, alternative, count, limit, removal, protected, binding):
    selected = incumbent
    order = sorted(alternative - selected, key=lambda i: (-view.similarity[i], i))
    if not order:
        return selected
    frame = view.frame
    for original in order[:4]:
        required = frame.closure(protected | {original})
        proposed = fit_episode(view, selected, required, count, limit)
        removed = selected - proposed
        if any(view.similarity[cut] > view.similarity[original] for cut in removed):
            continue
        if binding[original] < 0 and any(binding[cut] > 0 for cut in removed):
            continue
        if removed:
            rows = np.stack([view.row(i, selected, proposed) for i in sorted(removed)])
            if np.any(removal.network.forward(rows)[0][:, 0] >= 0):
                continue
        selected = proposed
    return selected
