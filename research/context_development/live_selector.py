"""Research request adapter for intact-original context selection."""

from time import perf_counter

from research.context_repair.runtime import source_map
from research.context_selection.engine import CAP

from .retention import AttributedRetentionView, repack_with_attribution
from .unified import apply_case, prepare, preservation_policy


def select_originals(
    engine, frame, bank, stock, capacity, semantic, heads, *,
    matched_tokens=False, attributed=None, unbound=None, first_person=False,
    include_prepared=False,
):
    started = perf_counter()
    if matched_tokens:
        meter = engine.token_meter(frame.question, source_map(frame), capacity)

        def count(group):
            return meter.count(frame.history[i].id for i in group)

        limit = capacity.limit
    else:
        count, limit = frame.price, CAP
    prepared = prepare(frame, bank, stock, count, limit, semantic, heads, candidate_limit=128)
    policy = preservation_policy(prepared, matched_tokens=matched_tokens)
    chosen, meta = apply_case(prepared, heads, semantic, count, limit, **policy)
    if attributed is not None:
        sessions = frame.session_originals
        inventory = {key: [m.id for m in messages] for key, messages in sessions.items()}
        view = AttributedRetentionView(
            frame, semantic, inventory, (m for messages in sessions.values() for m in messages),
            first_person=first_person,
        )
        chosen, repacking = repack_with_attribution(
            view, prepared, chosen, heads, semantic, count, limit, attributed, unbound, policy,
        )
        meta |= repacking
    elapsed = (perf_counter() - started) * 1000
    output = {
        "selected": [frame.history[i].id for i in sorted(chosen)],
        "selected_chars": frame.price(set(chosen)),
        "stock_chars": frame.price({frame.ids[m] for m in stock}),
        "stock": stock,
        "meta": meta,
        "model_ms": elapsed,
        "frame": frame,
    }
    if include_prepared:
        output["fitted_protection"] = prepared, policy["protect_threshold"]
    return output
