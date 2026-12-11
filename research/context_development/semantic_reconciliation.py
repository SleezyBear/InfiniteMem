"""Reconcile fitted proposals against the exact context that will be delivered."""

import numpy as np

from research.context_interaction.model import sigmoid

from .attribution import ordinal_target_roles
from .semantic_selector import TOP_K
from .unified import candidate_matrix, normalized_relevance, proposal_priority


def nominations(view, selected, routed, prepared):
    """Keep the strongest routed originals from both fitted proposal ranks."""
    frame = view.frame
    source = prepared.frame
    eligible = routed - selected
    proposed = set()
    priority = proposal_priority(prepared.witness, prepared.complete, prepared.sem)
    for scores in (prepared.complete, priority):
        by_original = {}
        for unit, score in zip(prepared.options, scores, strict=True):
            for i in unit:
                projected = frame.ids.get(source.history[i].id)
                if projected in eligible:
                    by_original[projected] = max(by_original.get(projected, 0), float(score))
        order = sorted(by_original, key=lambda i: (-by_original[i], i))
        proposed.update(order[:TOP_K])
    return proposed


def bind_ordinal(frame, originals, binding):
    roles = ordinal_target_roles(frame.question.text, originals)
    if not roles:
        return binding
    return np.asarray([
        (1.0 if message.role == roles[message.conversation_id] else -1.0)
        if message.conversation_id in roles else binding[i]
        for i, message in enumerate(frame.history)
    ], dtype="f")


def cut_options(view, selected, protected):
    yield selected
    for retained in view.replacements(selected).values():
        if len(selected - retained) == 1 and protected <= retained:
            yield retained


def admissible_exchanges(view, selected, routed, count, limit, removal, protected, binding,
                         prepared, semantic, heads, projected, *, additions):
    frame = view.frame
    units = {frame.closure((i,)) - selected for i in nominations(view, selected, routed, prepared)}
    cuts = (selected,) if additions else tuple(
        cut for cut in cut_options(view, selected, protected) if cut != selected
    )
    for unit in sorted(units, key=lambda ids: (len(ids), tuple(sorted(ids)))):
        if not unit <= projected.keys():
            continue
        incoming = frozenset(projected[i] for i in unit)
        dependencies = frame.closure(unit)
        opposite_speaker = any(binding[i] < 0 for i in unit)
        for retained in cuts:
            outgoing = selected - retained
            if not outgoing <= projected.keys() or outgoing & dependencies:
                continue
            if opposite_speaker and any(binding[i] > 0 for i in outgoing):
                continue
            packet = retained | unit
            if count(packet) > limit:
                continue
            if outgoing:
                rows = np.stack([view.row(i, selected, packet) for i in sorted(outgoing)])
                risk = removal.network.forward(rows)[0][:, 0]
                if np.any(risk > -np.log(2.0)):
                    continue
            shared = frozenset(projected[i] for i in retained if i in projected)
            compared = [incoming]
            if outgoing:
                compared.append(frozenset(projected[i] for i in outgoing))
            matrix = candidate_matrix(prepared.scope, shared, compared, semantic)
            margins = []
            for head in (heads.witness, heads.complete):
                logits = head.network.forward(matrix)[0][:, 0]
                margins.append(float(logits[0] - logits[1] if outgoing else logits[0]))
            margin = min(margins)
            if margin > 0:
                yield packet, incoming, margin, not outgoing


def reconcile(view, selected, routed, count, limit, removal, protected, binding, fitted, heads):
    """Take a fitting addition before considering a single learned exchange."""
    prepared, _, semantic, _ = fitted
    source = prepared.frame.ids
    frame = view.frame
    projected = {i: source[m.id] for i, m in enumerate(frame.history) if m.id in source}
    initial = selected
    for _ in range(2):
        protected = (protected | (selected - initial)) & selected
        candidates = list(admissible_exchanges(
            view, selected, routed, count, limit, removal, protected, binding,
            prepared, semantic, heads, projected, additions=True,
        ))
        if not candidates:
            candidates = list(admissible_exchanges(
                view, selected, routed, count, limit, removal, protected, binding,
                prepared, semantic, heads, projected, additions=False,
            ))
        if not candidates:
            break
        units = list(dict.fromkeys(option[1] for option in candidates))
        common = frozenset(projected[i] for i in selected if i in projected)
        matrix = candidate_matrix(prepared.scope, common, units, semantic)
        witness = sigmoid(heads.witness.network.forward(matrix)[0])[:, 0]
        complete = sigmoid(heads.complete.network.forward(matrix)[0])[:, 0]
        scores = proposal_priority(witness, complete, normalized_relevance(matrix))
        priority = dict(zip(units, scores, strict=True))
        selected, _, _, append_only = max(
            candidates, key=lambda option: (priority[option[1]], option[2]),
        )
        if not append_only:
            break
    return selected
