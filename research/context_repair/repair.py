"""Apply frozen marginal evidence predictions without removing stock originals."""

from dataclasses import dataclass
from time import perf_counter

import numpy as np

from research.context_evidence_set.model import Evidence, pack
from research.context_selection_phase2.construct import build


def source_key(message):
    return (
        message.conversation_id,
        message.role,
        message.model,
        message.timestamp,
        message.reply_to,
        message.text,
    )


@dataclass
class Proposed:
    evidence: Evidence
    originals: frozenset
    direct_core: frozenset
    constructor_sets: tuple
    trace: dict


def propose(frame, bank, constructor, model, stock):
    begin = perf_counter()
    options, _, _, _, _, trace = build(frame, constructor, stock)
    option_sets = tuple(options)
    evidence = Evidence(frame, bank, model)
    core, _, _ = pack(evidence, stock)
    return Proposed(
        evidence,
        frozenset(core.union(*option_sets)),
        core,
        option_sets,
        trace | {"proposal_and_frozen_selector_ms": (perf_counter() - begin) * 1000},
    )


def contributions(evidence, selected):
    """Identify what already has a source and what would add a new contribution."""
    frame = evidence.frame
    n = len(frame.history)
    direct = evidence.roles[:, 0] > evidence.roles[:, 2]
    reasons = [set() for _ in range(n)]
    existing = sorted(selected)
    if not existing:
        for i in np.flatnonzero(direct):
            reasons[i].add("first_evidence")
        return reasons

    # Require a candidate to improve both lexical coverage and a semantic
    # measure for the same clause, or two semantic measures with undiminished
    # lexical coverage. These comparisons use original query interaction cards.
    evidence_cues = evidence.cues
    av = evidence_cues[existing]
    witness = np.argmax(av[:, :, 0] + av[:, :, 2], axis=0)
    incumbent = av[witness, np.arange(av.shape[1])]
    gain = evidence_cues - incumbent
    new_cue = ((gain[:, :, 2] > 0) & (gain[:, :, 0] > 0)) | (
        (gain[:, :, 0] > 0) & (gain[:, :, 1] > 0) & (gain[:, :, 2] >= 0)
    )
    for i in np.flatnonzero(direct & new_cue.any(axis=1)):
        reasons[i].add("question_clause")

    for i, parent in enumerate(evidence.parents):
        if i in selected and parent is not None and parent not in selected:
            reasons[parent].add("native_antecedent")
        if parent in selected and direct[i]:
            reasons[i].add("native_continuation")

    # Pair predictions require a grounding fact from the question and a
    # shared reference in the source. A separate experience may still be a
    # valid answer via its own question evidence. A predicted link is never stored.
    equivalent = np.zeros(n, dtype=bool)
    cues = frame.query_anchors
    for j in existing:
        if not direct[j]:
            continue
        words = frame.source_words[j] & cues
        if not words:
            continue
        p = evidence.relationships(j)
        shared = np.asarray([bool(words & s) for s in frame.source_words])
        same = np.asarray(
            [m.conversation_id == frame.history[j].conversation_id for m in frame.history]
        )
        related = shared & same
        equivalent |= related & (p[:, 2] > 0.5) & (p[:, 2] > p[:, 1])
        for i in np.flatnonzero(
            related & direct & (p[:, 1] > 0.5) & (p[:, 1] > p[:, 2]) & (p[:, 1] > p[:, 3])
        ):
            # Lexical novelty alone does not establish a distinct fact. The
            # frozen action score also has to support the original.
            if (frame.source_words[i] - frame.source_words[j]) & cues:
                reasons[i].add("grounded_complement")
        if not frame.past or frame.current:
            # Supersession is directed new->old. Chronology and source
            # update language are required before its probability is used.
            for i in np.flatnonzero(related & direct & (evidence.indices > j)):
                if not frame.tags[i][-1] or frame.history[i].role != frame.history[j].role:
                    continue
                relation = evidence.model.edges.forward(evidence.pair(i, j)[None, :])[0][0]
                if relation[4] > 0 and relation[4] > max(relation[2], relation[3]):
                    reasons[i].add("grounded_update")
    for i in np.flatnonzero(equivalent):
        reasons[i].difference_update(("question_clause", "grounded_complement"))
    return reasons


def repair(proposals, base, count, limit, *, contextual=True):
    started = perf_counter()
    evidence = proposals.evidence
    frame = evidence.frame
    current = frozenset(frame.ids[k] for k in base)
    used = count(current)
    if used > limit:
        raise ValueError("Compression exceeds the requested repair capacity")
    captured = {source_key(frame.history[i]) for i in current}
    pending = proposals.originals - current
    decisions = []
    initial = None
    while pending:
        logits = evidence.model.step.forward(
            evidence.actions(current, residual=evidence.model.residual)
        )[0][:, 0]
        stop = logits[-1]
        reasons = contributions(evidence, current) if contextual else None
        if initial is None:
            initial = {
                "above_stop": [frame.history[i].id for i in sorted(pending) if logits[i] > stop],
                "justified": [
                    frame.history[i].id
                    for i in sorted(pending)
                    if logits[i] > stop and (reasons is None or reasons[i])
                ],
                "rank": [
                    frame.history[i].id for i in sorted(pending, key=lambda i: (-logits[i], i))
                ],
                "stop": float(stop),
            }
        candidates = (
            i
            for i in pending
            if logits[i] > stop
            and (reasons is None or reasons[i])
            and source_key(frame.history[i]) not in captured
        )
        for i in sorted(candidates, key=lambda i: (-logits[i], i)):
            extra = evidence.units[i] - current
            option = current | extra
            total = count(option)
            if total > limit:
                continue
            decisions.append(
                {
                    "source": frame.history[i].id,
                    "added": [frame.history[j].id for j in sorted(extra)],
                    "marginal_cost": total - used,
                    "reasons": sorted(reasons[i]) if reasons is not None else ["beats_frozen_stop"],
                    "action_minus_stop": float(logits[i] - stop),
                }
            )
            current, used = option, total
            captured.update(source_key(frame.history[j]) for j in extra)
            pending -= extra
            break
        else:
            break
    return {
        "ids": [frame.history[i].id for i in sorted(current)],
        "cost": used,
        "trace": decisions,
        "initial": initial,
        "repair_ms": (perf_counter() - started) * 1000,
    }
