"""Opt-in research selector with speaker and occurrence evidence repairs."""

from time import perf_counter

from research.context_repair.runtime import source_map
from research.context_selection.engine import CAP

from .attribution import ORDINAL_SPEAKER
from .episode_evidence import prefer_episode
from .event_occurrences import OCCURRENCE, restore_event_records
from .live_selector import select_originals
from .retention import RetentionView


def repair_episode(frame, originals, semantic, stock, selected, count, limit):
    text = frame.question.text
    meta = {}
    if OCCURRENCE.search(text):
        selected, meta = restore_event_records(
            RetentionView(frame, semantic), stock, selected, count, limit,
        )
    if ORDINAL_SPEAKER.search(text):
        selected, trace = prefer_episode(frame, originals, semantic, selected, count, limit)
        meta |= trace
    return selected, meta


def select_with_repairs(engine, frame, bank, stock, capacity, semantic, heads, *,
                        matched_tokens=False, attributed, unbound, include_prepared=False):
    if not frame.history:
        return {"selected": [], "stock": stock, "meta": {}, "frame": frame, "model_ms": 0.0,
                "selected_chars": frame.price(frozenset()), "stock_chars": frame.price(frozenset())}
    output = select_originals(
        engine, frame, bank, stock, capacity, semantic, heads, matched_tokens=matched_tokens,
        attributed=attributed, unbound=unbound, first_person=True,
        include_prepared=include_prepared,
    )
    started = perf_counter()
    text = frame.question.text
    if not (OCCURRENCE.search(text) or ORDINAL_SPEAKER.search(text)):
        return output
    if matched_tokens:
        meter = engine.token_meter(frame.question, source_map(frame), capacity)

        def count(group):
            return meter.count(frame.history[i].id for i in group)

        limit = capacity.limit
    else:
        count, limit = frame.price, CAP
    originals = (m for group in frame.session_originals.values() for m in group)
    before = frozenset(frame.ids[m] for m in stock)
    selected = frozenset(frame.ids[m] for m in output["selected"])
    selected, meta = repair_episode(frame, originals, semantic, before, selected, count, limit)
    output["selected"] = [frame.history[i].id for i in sorted(selected)]
    output["selected_chars"] = frame.price(selected)
    output["meta"].update(meta)
    output["model_ms"] += (perf_counter() - started) * 1000
    return output
