"""Apply the continuation head to original turns from the same request's sessions."""

from time import perf_counter

from research.context_repair.runtime import source_map
from research.context_selection.engine import CAP
from research.context_selection_phase2.live import retrieve_rows
from research.context_selection_phase2.model import Frame

from .continuation_evidence import adjacent_turns, select_with_semantic
from .experienced_activity import activity_units
from .explicit_fact_evidence import fact_units
from .live_episode_selector import select_with_repairs
from .location_evidence import location_units
from .packet_proposals import direct_visible_originals
from .retention import RetentionView
from .semantic_selector import select_case as semantic_select

FITTED_SEMANTIC_MODES = {"fitted-retention", "fitted-reconciliation"}


def budget(engine, frame, capacity, matched_tokens):
    if not matched_tokens:
        return frame.price, CAP
    meter = engine.token_meter(frame.question, source_map(frame), capacity)

    def count(group):
        return meter.count(frame.history[i].id for i in group)

    return count, capacity.limit


def deliver_direct_route(engine, output, capacity, matched_tokens, selector, started):
    frame = output["frame"]
    count, limit = budget(engine, frame, capacity, matched_tokens)
    revised = selector(frame, count, limit)
    if frame.closure(revised) != revised or count(revised) > limit:
        raise ValueError("The direct selector returned an invalid original context")
    output["selected"] = [frame.history[i].id for i in sorted(revised)]
    output["selected_chars"] = frame.price(revised)
    output["meta"]["direct_routed_shortcut"] = True
    output["model_ms"] += (perf_counter() - started) * 1000
    return output


def apply_continuation(engine, output, capacity, semantic, model, removal, *, matched_tokens=False,
                       snapshot=None, alternative=None, attributed=None,
                       complete_routed_semantic=False, routed_semantic_mode="residual", heads=None,
                       packet_selector=None, direct_routed_selector=None, route_additions=None):
    frame = output["frame"]
    fitted_protection = output.pop("fitted_protection", None)
    if not frame.history or (not output["selected"] and packet_selector is None):
        return output
    started = perf_counter()
    # Authorized routing additions (route_additions.py). Every legacy stage below runs on
    # exactly the unchanged route; the additions only widen the trained selector's input.
    extension = set()
    if route_additions:
        if snapshot is None:
            with engine.store.snapshot() as db:
                extension = route_additions.extension(db, frame.question, frame.history)
        else:
            extension = route_additions.extension(snapshot, frame.question, frame.history)
        output["meta"]["route_additions"] = len(extension)
    originals = tuple(m for session in frame.session_originals.values() for m in session)
    delivered = set(output["selected"])
    arcs = adjacent_turns(originals, delivered)
    scopes = location_units(frame.question.text, originals, delivered) + fact_units(
        frame.question.text, originals, delivered,
    )
    routed_ids = frame.ids
    region = set(frame.ids) | {adjacent for _, adjacent, _ in arcs}
    region.update(i for _, unit in scopes for i in unit)
    if (
        direct_routed_selector is not None and len(region) == len(frame.ids)
        and all(m.reply_to is None or m.reply_to in frame.ids for m in frame.history)
    ):
        # The snapshot read would reproduce this ordered frame. Every legacy
        # offer uses that same routed history, so its union is already known.
        if extension:
            prepared = fitted_protection[0] if fitted_protection else None
            return select_with_additions(
                engine, output, frame, {m.id for m in frame.history}, set(output["selected"]),
                set(output["selected"]), set(output["stock"]), extension, snapshot, semantic,
                capacity, matched_tokens, packet_selector, prepared, removal, started)
        return deliver_direct_route(engine, output, capacity, matched_tokens,
                                    direct_routed_selector, started)
    activity = activity_units(frame.question.text, frame.history, delivered)
    if alternative is None:
        count, limit = budget(engine, frame, capacity, matched_tokens)
        alternative = semantic_select(frame, semantic, output["stock"], count, limit)
    alternative_ids = {frame.history[i].id for i in alternative}
    if packet_selector is None and not (arcs or scopes or activity or alternative_ids - delivered):
        return output
    if snapshot is None:
        with engine.store.snapshot() as db:
            located = retrieve_rows(db, (), region)
    else:
        located = retrieve_rows(snapshot, (), region)
    history = [located[sequence] for sequence in sorted(located)]
    route_frame = frame
    frame = Frame(frame.question, history, semantic.matrix([m.text for m in history]),
                  semantic.matrix([frame.question.text, *frame.ph]), frame.ph)
    count, limit = budget(engine, frame, capacity, matched_tokens)
    incumbent = frozenset(frame.ids[i] for i in output["selected"])
    choices = [(frame.ids[a], frame.ids[b], direction)
               for a, b, direction in arcs if b in frame.ids]
    view = RetentionView(frame, semantic)
    candidate = frozenset(frame.ids[i] for i in alternative_ids)
    stock = frozenset(frame.ids[i] for i in output["stock"])
    routed = (frozenset(frame.ids[i] for i in routed_ids)
              if complete_routed_semantic else None)
    fitted = None
    if routed is not None and routed_semantic_mode in FITTED_SEMANTIC_MODES:
        if fitted_protection is None or heads is None:
            raise ValueError("Fitted semantic retention requires the live fitted selection state")
        fitted = (*fitted_protection, semantic, heads.complete.network)
    selected, revised = select_with_semantic(
        view, incumbent, choices, count, limit, model, removal, candidate, originals, stock,
        scopes=scopes, activity=activity, attributed=attributed, semantic=semantic,
        routed_semantic=routed, routed_semantic_mode=routed_semantic_mode, fitted=fitted,
        heads=heads, direct_inputs_only=direct_routed_selector is not None,
    )
    if extension and packet_selector is not None:
        # The unchanged route's selector input, computed exactly as before, is kept whole;
        # the additions join it on an extended frame.
        if revised is None:
            legacy = {m.id for m in route_frame.history}
            reference = incumbent
        else:
            legacy = {m.id for m in direct_visible_originals(
                view, incumbent, revised, stock, routed, count, limit, fitted[0])}
            reference = revised
        return select_with_additions(
            engine, output, frame, legacy, {frame.history[i].id for i in incumbent},
            {frame.history[i].id for i in reference}, set(output["stock"]), extension,
            snapshot, semantic, capacity, matched_tokens, packet_selector, fitted[0], removal,
            started)
    if revised is None:
        return deliver_direct_route(engine, output, capacity, matched_tokens,
                                    direct_routed_selector, started)
    if packet_selector is not None:
        revised = packet_selector(
            view, incumbent, revised, stock, routed, count, limit, fitted[0], removal,
        )
        if frame.closure(revised) != revised or count(revised) > limit:
            raise ValueError("The packet selector returned an invalid original context")
    output["meta"]["continuation_additions"] = len(selected - incumbent)
    output["meta"]["semantic_evidence_additions"] = len(revised - selected)
    output["meta"]["continuation_removals"] = [frame.history[i].id
                                               for i in sorted(incumbent - selected)]
    output["meta"]["semantic_evidence_removals"] = [frame.history[i].id
                                                    for i in sorted(selected - revised)]
    selected = revised
    original_ids = [frame.history[i].id for i in sorted(selected)]
    output["selected"] = original_ids
    output["selected_chars"] = frame.price(selected)
    output["frame"] = frame
    output["model_ms"] += (perf_counter() - started) * 1000
    return output


def select_with_additions(engine, output, frame, legacy, incumbent, reference, stock, extension,
                          snapshot, semantic, capacity, matched_tokens, packet_selector, prepared,
                          removal, started):
    """Run the trained selector on the unchanged selector input plus the routing additions.

    ``legacy`` holds the ids the unchanged route would have shown the selector; they and the
    additions become the routed set of an extended frame (reply ancestors are fetched with
    them), so nothing the unchanged route made available is lost. The legacy reference,
    incumbent and stock keep their roles.
    """
    region = {m.id for m in frame.history} | legacy | extension
    if snapshot is None:
        with engine.store.snapshot() as db:
            located = retrieve_rows(db, (), region)
    else:
        located = retrieve_rows(snapshot, (), region)
    history = [located[sequence] for sequence in sorted(located)]
    wide = Frame(frame.question, history, semantic.matrix([m.text for m in history]),
                 semantic.matrix([frame.question.text, *frame.ph]), frame.ph)
    count, limit = budget(engine, wide, capacity, matched_tokens)

    def index(ids):
        return frozenset(wide.ids[i] for i in ids if i in wide.ids)

    revised = packet_selector(
        RetentionView(wide, semantic), index(incumbent), index(reference), index(stock),
        index(legacy | extension), count, limit, prepared, removal,
    )
    if wide.closure(revised) != revised or count(revised) > limit:
        raise ValueError("The packet selector returned an invalid original context")
    output["meta"]["route_extension_selector"] = True
    output["selected"] = [wide.history[i].id for i in sorted(revised)]
    output["selected_chars"] = wide.price(revised)
    output["frame"] = wide
    output["model_ms"] += (perf_counter() - started) * 1000
    return output


def request_with_continuation(engine, question, constructor, calibration, capacity, semantic,
                              heads, attributed, unbound, continuation, *, matched_tokens=False,
                              complete_routed_semantic=False, routed_semantic_mode="residual",
                              packet_selector=None, direct_routed_selector=None,
                              route_additions=None):
    if packet_selector is not None and (
        not complete_routed_semantic or routed_semantic_mode not in FITTED_SEMANTIC_MODES
    ):
        raise ValueError("The packet selector requires the existing fitted routed proposals")
    if direct_routed_selector is not None and packet_selector is None:
        raise ValueError("The direct shortcut needs the original selector for expanded regions")

    def choose(frame, bank, base, full):
        stock = full if matched_tokens else base
        return select_with_repairs(
            engine, frame, bank, stock, capacity, semantic, heads, matched_tokens=matched_tokens,
            attributed=attributed, unbound=unbound,
            include_prepared=(
                complete_routed_semantic and routed_semantic_mode in FITTED_SEMANTIC_MODES
            ),
        )

    def finalize(snapshot, output):
        return apply_continuation(
            engine, output, capacity, semantic, continuation, unbound,
            matched_tokens=matched_tokens, snapshot=snapshot, attributed=attributed,
            complete_routed_semantic=complete_routed_semantic,
            routed_semantic_mode=routed_semantic_mode, heads=heads, packet_selector=packet_selector,
            direct_routed_selector=direct_routed_selector, route_additions=route_additions,
        )

    return engine.request(
        question, constructor, calibration, capacity, choose,
        matched="token" if matched_tokens else False, bind_sessions=True, finalize=finalize,
    )
