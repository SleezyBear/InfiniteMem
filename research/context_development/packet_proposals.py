"""Assemble intact evidence packets from the existing routed originals."""

from collections import defaultdict
from itertools import combinations, product

from .semantic_selector import TOP_K
from .unified import option_units, proposal_priority


def fitted_anchors(frame, prepared, routed):
    source = prepared.frame
    orders = (
        prepared.witness,
        prepared.complete,
        proposal_priority(prepared.witness, prepared.complete, prepared.sem),
    )
    anchors = {}
    for scores in orders:
        by_original = {}
        for unit, score in zip(prepared.options, scores, strict=True):
            for position in unit:
                index = frame.ids.get(source.history[position].id)
                if index in routed:
                    by_original[index] = max(by_original.get(index, 0.0), float(score))
        for index in sorted(by_original, key=lambda i: (-by_original[i], i))[:TOP_K]:
            anchors[index] = None
    return tuple(anchors)


def session_units(frame, prepared, atoms):
    """Retain the original question/turn units before the fitted stock subtraction."""
    sessions = getattr(prepared.frame, "session_originals", None)
    source_sessions = (
        {session: [message.id for message in messages] for session, messages in sessions.items()}
        if sessions is not None else None
    )
    paired = defaultdict(list)
    for unit in option_units(frame, source_sessions=source_sessions):
        if len(unit) == 2 and all(i in atoms for i in unit):
            first, second = sorted(unit)
            if frame.history[first].conversation_id == frame.history[second].conversation_id:
                paired[second].append(unit)
    return paired


def packet_proposals(view, incumbent, reference, stock, routed, count, limit, prepared):
    """Offer empty, direct and joint contexts using fixed-width existing rank anchors."""
    frame = view.frame
    proposals = {}
    rejected = set()

    def offer(packet, origin):
        if packet in proposals:
            return True
        if packet in rejected:
            return False
        if count(packet) > limit:
            rejected.add(packet)
            return False
        proposals[packet] = origin
        return True

    offer(frozenset(), "empty")
    for packet in (reference, incumbent, stock):
        offer(frame.closure(packet), "existing")
    atoms = {i: frame.closure((i,)) for i in sorted(routed)}
    for unit in atoms.values():
        offer(unit, "direct")

    # Retain the actual fitted joint units, plus bounded chronological windows
    # within each routed conversation. Each unit keeps its native replies.
    for unit in prepared.options:
        projected = [frame.ids.get(prepared.frame.history[i].id) for i in unit]
        if all(i in routed for i in projected):
            offer(frame.closure(projected), "fitted-unit")
    by_session = defaultdict(list)
    for index in atoms:
        by_session[frame.history[index].conversation_id].append(index)
    for indices in by_session.values():
        for start in range(len(indices)):
            joint = atoms[indices[start]]
            window = indices[start:start + TOP_K]
            for index in window[1:]:
                joint |= atoms[index]
                if not offer(joint, "session-window"):
                    break
            if len(window) > 2:
                for gap in range(1, len(window) - 1):
                    offer(frame.closure(window[:gap] + window[gap + 1:]), "session-window-with-gap")
    paired = session_units(frame, prepared, atoms)
    for indices in by_session.values():
        links = [unit for index in indices for unit in paired[index]]
        for link in links:
            for index in indices:
                offer(link | atoms[index], "session-linked-combination")
        for left, right in combinations(links, 2):
            offer(left | right, "session-linked-combination")
        by_role = defaultdict(list)
        for index in indices:
            by_role[frame.history[index].role].append(index)
        for turns in by_role.values():
            for start in range(len(turns)):
                options = [(atoms[i], *paired[i]) for i in turns[start:start + TOP_K]]
                if len(options) < 3:
                    continue
                for choices in combinations(options, 3):
                    for units in product(*choices):
                        offer(frozenset().union(*units), "speaker-turn-combination")

    # At least one member of cross-session offers comes from existing fitted
    # ranks. This bounds the join by routed sources times a fixed anchor width.
    anchors = fitted_anchors(frame, prepared, routed)
    for anchor in anchors:
        for unit in atoms.values():
            offer(atoms[anchor] | unit, "anchored-pair")
    for width in range(3, TOP_K + 1):
        for unit in combinations(anchors, width):
            offer(frozenset().union(*(atoms[i] for i in unit)), "fitted-combination")

    # The existing fitted path sometimes finds the right evidence alongside
    # additional originals. Use its already bounded result as another seed.
    retained = sorted(reference & routed)
    for left, right in combinations(retained, 2):
        offer(atoms[left] | atoms[right], "retained-pair")
    if len(retained) >= 3:
        similarities = frame.vec[retained] @ frame.vec[retained].T
        for row, original in enumerate(retained):
            order = sorted(
                (column for column in range(len(retained)) if column != row),
                key=lambda column: (-float(similarities[row, column]), column),
            )
            neighbors = [retained[column] for column in order[:TOP_K]]
            for size in range(2, TOP_K):
                for partners in combinations(neighbors, size):
                    unit = atoms[original].union(*(atoms[i] for i in partners))
                    offer(unit, "retained-neighborhood")
    return proposals


def direct_visible_originals(view, incumbent, reference, stock, routed, count, limit, prepared):
    """Get the direct selector's ordered inputs without scoring a packet menu."""
    frame = view.frame
    visible = set().union(reference, routed)
    for existing in (reference, incumbent, stock):
        closed = frame.closure(existing)
        if not closed <= visible and count(closed) <= limit:
            visible.update(closed)

    # Any other packet is a union of routed originals and their reply
    # ancestors. When feasible singleton closures already account for all
    # ancestors, larger packets cannot make any other original visible.
    possible = frame.closure(routed)
    if not possible <= visible:
        for index in sorted(routed):
            closed = frame.closure((index,))
            if not closed <= visible and count(closed) <= limit:
                visible.update(closed)
    if not possible <= visible:
        # A rejected singleton's ancestors can still occur in a different
        # feasible packet. Keep the reference search for unsettled cases.
        proposals = packet_proposals(
            view, incumbent, reference, stock, routed, count, limit, prepared,
        )
        visible = set().union(reference, routed, *proposals)
    return tuple(frame.history[index] for index in sorted(visible))
