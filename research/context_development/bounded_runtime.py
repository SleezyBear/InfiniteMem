"""Bound token-fragment RAM in the CPU-only research request path."""

from dataclasses import replace
from itertools import islice

from iteration29_run import encode
from iteration64_packing import SegmentedMeter

from llm_memory_lab.assembly import assemble_provenance
from llm_memory_lab.memory import assemble

from .engine import Runtime


class BoundedRuntime(Runtime):
    def __init__(self, path, *, packet_cache_bytes=0, token_capacity=None):
        super().__init__(path, packet_cache_bytes=packet_cache_bytes, token_capacity=token_capacity)
        if self.token_parts is not None:
            self.token_parts.max_entries = 4096


class FastStockRuntime(BoundedRuntime):
    def compression_stocks(self, question, bundles, pool, capacity, matched):
        if matched != "token":
            return super().compression_stocks(question, bundles, pool, capacity, matched)
        meter = self.token_meter(question, pool, capacity)
        question_cost = meter.count(())
        if question_cost > capacity.limit or not exceeds_capacity(meter, pool, capacity.limit):
            return super().compression_stocks(question, bundles, pool, capacity, matched)
        self.prepare_provenance_counts(meter, pool)
        # With a feasible empty request and an infeasible full union, the whole-bundle
        # pass necessarily omits an original. Provenance fallback starts empty and uses
        # only the fact of an omission, so it can run immediately with the original order.
        empty = assemble(question, [], capacity.limit, measure=meter.count)
        baseline = replace(empty, characters=question_cost, omitted_ids=list(pool))
        measure_additions = None
        if isinstance(meter, SegmentedMeter):
            budget = ProvenanceTokenBudget(meter, capacity.limit)
            measure_additions = budget.admit
        packed = assemble_provenance(question, bundles, capacity.limit, baseline=baseline,
                                     measure=meter.count, measure_additions=measure_additions)
        return [], [item.id for item in packed.evidence]

    def prepare_provenance_counts(self, meter, pool):
        """Read fragments on demand in the reference implementation."""


class BatchStockRuntime(FastStockRuntime):
    """Use the same durable token counts while batching the indexed fragment reads."""

    def prepare_provenance_counts(self, meter, pool):
        if (
            self.token_parts is None or not isinstance(meter, SegmentedMeter)
            or meter.middle_count != self.token_parts.count
        ):
            return
        remaining = (key for key in pool if ("middle", key) not in meter.parts)
        while chunk := list(islice(remaining, 256)):
            fragments = {key: encode(meter.case["messages"][key]) for key in chunk}
            indexed = self.token_parts.counts_for_fragments(fragments)
            meter.parts.update({("middle", key): size for key, size in indexed.items()})


class ProvenanceTokenBudget:
    """Increment the exact JSON fragment count as provenance accepts whole groups."""

    def __init__(self, meter, limit):
        self.meter = meter
        self.limit = limit
        self.accepted = 0
        self.middle = 0
        self.first = self.last = None
        self.first_delta = self.last_delta = 0

    def sequence(self, identity):
        return self.meter.pool[identity].sequence

    def admit(self, added):
        # The assembler supplies a disjoint group that has never been visited.
        # Interior groups leave both JSON boundary adjustments unchanged.
        position = self.sequence
        if len(added) == 1:
            first = last = next(iter(added))
            middle = self.middle + self.meter._part("middle", first)
        else:
            first = min(added, key=position)
            last = max(added, key=position)
            middle = self.middle + sum(self.meter._part("middle", key) for key in added)
        if self.accepted:
            if position(self.first) < position(first):
                first = self.first
            if position(self.last) > position(last):
                last = self.last
        size = self.accepted + len(added)
        first_delta, last_delta = self.first_delta, self.last_delta
        if size == 1:
            count = self.meter.count((first,))
        else:
            part = self.meter._part
            if self.accepted < 2 or first != self.first:
                first_delta = part("first", first) - part("middle", first)
            if self.accepted < 2 or last != self.last:
                last_delta = part("last", last) - part("middle", last)
            count = middle + first_delta + last_delta
        if count <= self.limit:
            self.accepted = size
            self.middle, self.first, self.last = middle, first, last
            self.first_delta, self.last_delta = first_delta, last_delta
        return count


def exceeds_capacity(meter, pool, limit):
    if not isinstance(meter, SegmentedMeter) or len(pool) < 3:
        return meter.count(pool) > limit
    first = min(pool, key=lambda key: pool[key].sequence)
    last = max(pool, key=lambda key: pool[key].sequence)
    seen = 0
    for identity in pool:
        if identity != first and identity != last:
            seen += meter._part("middle", identity)
            if seen > limit:
                return True
    # The first and last portions also contain the question and request framing.
    return meter.count(pool) > limit
