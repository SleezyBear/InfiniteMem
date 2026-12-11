"""Spend unused semantic exchange slots against the actual selected context."""

from itertools import zip_longest

import numpy as np

from .episode_evidence import fit_episode
from .semantic_evidence import incorporate
from .semantic_selector import TOP_K
from .unified import candidate_matrix
from .window_discovery import connected_routed_windows


def repack(view, selected, original, count, limit, removal, protected, binding):
    """Try a different exact cut when the fitted head protects the first one."""
    frame = view.frame
    protected = protected | {original} | {
        i for i in selected if (
            view.similarity[i] > view.similarity[original] or
            (binding[original] < 0 and binding[i] > 0)
        )
    }
    required = frame.closure(protected)
    while True:
        trial = fit_episode(view, selected, required, count, limit)
        cuts = sorted(selected - trial)
        if not cuts:
            return trial
        rows = np.stack([view.row(i, selected, trial) for i in cuts])
        risk = removal.network.forward(rows)[0][:, 0]
        blocked = {i for i, value in zip(cuts, risk, strict=True) if value > -np.log(2.0)}
        if not blocked:
            return trial
        required |= frame.closure(blocked)


def repack_with_fitted_retention(view, selected, original, count, limit, removal, protected,
                                 binding, fitted):
    """Check disputed cuts against the fitted complete-set score in the same context."""
    prepared, threshold, semantic, head = fitted
    frame = view.frame
    source = prepared.frame
    incoming = source.ids[frame.history[original].id]
    while True:
        trial = repack(view, selected, original, count, limit, removal, protected, binding)
        disputed = {
            i: j for i in sorted(selected - trial)
            if (j := source.ids.get(frame.history[i].id)) is not None
            and prepared.risk.get(j, 0) >= threshold
        }
        if not disputed:
            return trial
        shared = frozenset(source.ids[m] for i in selected & trial
                           if (m := frame.history[i].id) in source.ids)
        options = [frozenset({i}) for i in (incoming, *disputed.values())]
        features = candidate_matrix(prepared.scope, shared, options, semantic)
        logits = head.forward(features)[0][:, 0]
        blocked = {i for i, score in zip(disputed, logits[1:], strict=True) if score >= logits[0]}
        if not blocked:
            return trial
        protected |= frame.closure(blocked)


def complete(view, incumbent, revised, routed, count, limit, removal, protected, binding, *,
             proposal_mode="residual", originals=(), fitted=None):
    """Try routed alternatives that a separately packed semantic context left out."""
    slots = TOP_K - len(revised - incumbent)
    if slots <= 0:
        return revised

    selected = revised
    protected = view.frame.closure(protected | (revised - incumbent))
    ranked = view.proposal_order(routed - selected, selected)
    anchored = {}
    if proposal_mode == "attributed-feasible":
        # A rejected offer has spent no exchange slot. Test known speaker matches
        # against the live packer before moving on to the usual residual shortlist.
        bound = (i for i in ranked if binding[i] > 0)
        candidates = dict.fromkeys((*bound, *ranked[:TOP_K]))
    elif proposal_mode == "attributed":
        candidates = sorted(ranked, key=lambda i: -binding[i])[:TOP_K]
    elif proposal_mode in {"connected", "connected-repack", "fitted-retention"}:
        attributed = sorted(ranked, key=lambda i: -binding[i])
        anchored = connected_routed_windows(view, originals, selected, routed)
        linked = sorted(anchored, key=lambda i: (-anchored[i][0], i))
        candidates = list(dict.fromkeys(
            i for pair in zip_longest(linked, attributed) for i in pair if i is not None
        ))[:TOP_K]
    elif proposal_mode == "residual":
        candidates = ranked[:TOP_K]
    else:
        raise ValueError(f"Invalid routed semantic proposal mode: {proposal_mode}")
    for original in candidates:
        anchors = anchored.get(original, (0.0, frozenset()))[1] & selected
        if proposal_mode == "fitted-retention":
            trial = repack_with_fitted_retention(
                view, selected, original, count, limit, removal, protected | anchors,
                binding, fitted,
            )
        elif proposal_mode == "connected-repack":
            trial = repack(view, selected, original, count, limit, removal, protected | anchors,
                           binding)
        else:
            trial = incorporate(view, selected, {original}, count, limit, removal,
                                protected | anchors, binding)
        if trial == selected:
            continue
        cuts = sorted(selected - trial)
        if cuts and proposal_mode not in {"connected-repack", "fitted-retention"}:
            rows = np.stack([view.row(i, selected, trial) for i in cuts])
            risk = removal.network.forward(rows)[0][:, 0]
            # Match the established conservative continuation retention requirement.
            if np.any(risk > -np.log(2.0)):
                continue
        protected |= view.frame.closure((trial - selected) | anchors)
        selected = trial
        slots -= 1
        if slots == 0:
            break
    return selected
