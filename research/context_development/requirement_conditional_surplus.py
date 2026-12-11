"""Teach exclusion only when a verified complete context is already supplied."""

import torch
from torch.nn import functional as F

from .requirement_binding import AVAILABLE, EXCLUDE, FACT, PARTIAL, SUPPORT


def conditional_surplus(state, roles, annotation, positions, *, relative=False):
    """Penalize extra bindings without a negative label on an unknown alternative."""
    if roles is None or not annotation.complete or not annotation.bindings:
        return state.new_zeros(())
    states = state.detach().argmax(-1)
    active = (states == AVAILABLE) | (states == PARTIAL)
    facts_or_support = roles[..., [FACT, SUPPORT]].amax(dim=-1) - roles[..., EXCLUDE]
    votes = active[:, None] & (facts_or_support.detach() > 0)
    delivered = votes.any(dim=0)
    best = []
    for accepted in annotation.selections:
        if not accepted:
            continue
        required = [positions[mid] for mid in sorted(accepted)]
        if not delivered[required].all():
            continue
        relevant_slots = votes[:, required].any(dim=1)
        surplus = votes & relevant_slots[:, None]
        surplus[:, required] = False
        predicted_extra = surplus.any(dim=0)
        if not predicted_extra.any():
            return state.new_zeros(())
        # A redundant original must stop being selected by every contributing slot.
        # The activation branch receives no gradient from this term.
        selected_scores = facts_or_support[relevant_slots]
        strongest, responsible = selected_scores[:, predicted_extra].max(dim=0)
        if relative:
            # Teach the slot to separate the true binding from the extra one.
            # This gives the same update a positive signal for required evidence.
            required_votes = votes[relevant_slots][:, required]
            needed = selected_scores[:, required].masked_fill(~required_votes, torch.inf).amin(-1)
            strongest = strongest - needed[responsible]
        best.append(F.softplus(strongest).mean())
    if not best:
        return state.new_zeros(())
    # A tie preserves one complete alternative instead of penalizing its
    # counterparts in both directions at the same time.
    costs = torch.stack(best)
    return costs[costs.detach().argmin()]
