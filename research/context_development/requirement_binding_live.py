"""Opt-in binding delivery through the unchanged research routing and assembly."""

from time import perf_counter

from .requirement_binding import INACTIVE


class BindingCapacityFailure(ValueError):
    def __init__(self, originals, cost, allowance, routed=()):
        self.originals = originals
        self.cost = cost
        self.allowance = allowance
        self.routed = routed
        super().__init__(f"Required original union costs {cost} against allowance {allowance}")


def live_binding(runtime, question, settings, capacity, semantic, model, *, matched_tokens,
                 route_additions=None):
    """Select after the established live route, preserving its staged fallback."""
    from .live_continuation import request_with_continuation
    from .packet_proposals import direct_visible_originals

    constructor, calibration, heads, weights = settings
    result = {}

    def pick(frame, history, count, limit):
        started = perf_counter()
        originals, states = model.select(question, history)
        result["binding_wall_ms"] = (perf_counter() - started) * 1000
        if hasattr(model, "last_timing"):
            result["binding_stages"] = model.last_timing
        result["routed"] = tuple(m.id for m in history)
        result["active_slots"] = None if states is None else int((states != INACTIVE).sum())
        result["raw_union"] = originals
        closure = frame.closure(frame.ids[mid] for mid in originals)
        price = count(closure)
        if price > limit:
            raise BindingCapacityFailure(originals, price, limit, result["routed"])
        result["exact_cost"] = price
        return closure

    def direct(frame, count, limit):
        return pick(frame, frame.history, count, limit)

    def expanded(view, incumbent, reference, stock, routed, count, limit, prepared, removal):
        del removal
        visible = direct_visible_originals(
            view, incumbent, reference, stock, routed, count, limit, prepared,
        )
        return pick(view.frame, visible, count, limit)

    started = perf_counter()
    output, stages = request_with_continuation(
        runtime, question, constructor, calibration, capacity, semantic, heads, *weights,
        matched_tokens=matched_tokens, complete_routed_semantic=True,
        routed_semantic_mode="fitted-reconciliation", packet_selector=expanded,
        direct_routed_selector=direct, route_additions=route_additions,
    )
    return result | {
        "delivered": tuple(output["selected"]), "compression": tuple(output["stock"]),
        "wall_ms": (perf_counter() - started) * 1000, "stages": stages,
        "route_additions": output.get("meta", {}).get("route_additions", 0),
        "answering_calls": 0,
    }
