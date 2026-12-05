"""Experiment-only extractive selection using intact originals."""

from dataclasses import dataclass

from llm_memory_lab.iteration12 import char_measure
from llm_memory_lab.memory import Assembly, _serialize


@dataclass(frozen=True)
class Passage:
    ids: tuple[str, ...]
    text: str
    offsets: tuple[tuple[int, int], ...]

    def sources(self, prediction):
        return tuple(
            key
            for key, (start, stop) in zip(self.ids, self.offsets, strict=True)
            if prediction.end > start and prediction.start < stop
        )


def passage(ids, pool):
    parts, offsets = [], []
    end = 0
    for key in ids:
        original = pool[key].message
        header = f"{original.role}: "
        start = end + len(header)
        end = start + len(original.text)
        offsets.append((start, end))
        parts.append(header + original.text)
        end += 1
    return Passage(ids, "\n".join(parts), tuple(offsets))


@dataclass(frozen=True)
class Offer:
    ids: tuple[str, ...]
    span_ids: tuple[str, ...]
    text: str
    margin: float
    start: int
    end: int


def mapped_offers(passages, predictions):
    offers = []
    for context, span in zip(passages, predictions, strict=True):
        if span is None or span.margin <= 0:
            continue
        if not 0 <= span.start < span.end <= len(context.text):
            raise ValueError("Extracted offsets escape their original passage")
        ids = context.sources(span)
        offers.append(
            Offer(
                context.ids,
                ids,
                context.text[span.start : span.end],
                span.margin,
                span.start,
                span.end,
            )
        )
    return sorted(offers, key=lambda offer: -offer.margin)


def stock_options(bundles):
    options = [(b.seed.message.id,) for b in bundles]
    for graph in (False, True):
        options.extend(
            (edge.source.message.id,)
            for bundle in bundles
            for edge in bundle.expansions
            if bool(edge.evidence) == graph
        )
    return options


def pack(question, bundles, pool, relationships, options, budget):
    measure = char_measure(question, pool)
    units, owner = relationships
    accepted = set()
    for option in options:
        proposed = accepted | {key for item in option for key in units[owner[item]]}
        if proposed != accepted and measure(proposed) <= budget:
            accepted = proposed
    originals, payload = _serialize(question, {key: pool[key] for key in accepted})
    omitted = sorted(pool.keys() - accepted, key=lambda key: pool[key].sequence)
    return Assembly(
        originals,
        payload,
        len(payload),
        len(payload.encode("utf-8")),
        omitted,
        bool(omitted),
        [b.seed.message.id for b in bundles if b.seed.message.id not in accepted],
    )


def independent(question, bundles, pool, links, offers, budget):
    return pack(
        question, bundles, pool, links, (offer.ids for offer in offers if offer.span_ids), budget
    )


def complementary(question, bundles, pool, links, baseline, offers, budget):
    usable = [offer for offer in offers if offer.span_ids]
    if not usable:
        return baseline, "no_span"
    if not baseline.omitted_ids:
        return baseline, "no_packing_omission"
    top = usable[0]
    if any(other.span_ids != top.span_ids for other in usable if other.margin == top.margin):
        return baseline, "tied_originals"
    if set(top.span_ids) <= {m.id for m in baseline.evidence}:
        return baseline, "best_span_already_present"
    units, owner = links
    required = {key for item in top.ids for key in units[owner[item]]}
    if char_measure(question, pool)(required) > budget:
        return baseline, "winner_does_not_fit"
    return (
        pack(question, bundles, pool, links, [top.ids, *stock_options(bundles)], budget),
        "promoted_omitted_span",
    )
