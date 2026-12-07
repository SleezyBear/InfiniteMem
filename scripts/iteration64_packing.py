"""Run the stock whole-bundle and fallback ordering with an exact Qwen meter."""
from dataclasses import replace

from iteration29_run import encode
from iteration45_run import prompt
from iteration63_tokens import formatted

from llm_memory_lab.assembly import assemble_provenance
from llm_memory_lab.memory import assemble

_PART_CACHE = {}


class Meter:
    def __init__(self, question, pool, tokenizer, template):
        self.pool = pool
        self.tokenizer = tokenizer
        self.template = template
        self.case = {"question": vars(question),
                     "messages": {k: vars(v.message) for k, v in pool.items()}}
        self.calls = 0

    def chronological(self, ids):
        return sorted(ids, key=lambda k: self.pool[k].sequence)

    def request(self, ids):
        return self.template | {"input": prompt(self.case, self.chronological(ids))}

    def count(self, ids):
        self.calls += 1
        return len(self.tokenizer.encode(
            formatted(self.request(ids)), add_special_tokens=False
        ).ids)


class SegmentedMeter(Meter):
    """Cache exact Qwen counts at the stock JSON history-object boundaries."""

    def __init__(self, question, pool, tokenizer, template):
        super().__init__(question, pool, tokenizer, template)
        head, self.tail = formatted(self.request(())).split('"history": []', 1)
        self.head = head + '"history": ['
        self.tail = ']' + self.tail
        self.parts = {}

    def _part(self, kind, key):
        cache_key = kind, key
        if kind == "middle":
            global_key = ("middle", key)
            if global_key in _PART_CACHE:
                return _PART_CACHE[global_key]
        if cache_key not in self.parts:
            source = encode(self.case["messages"][key]).decode()
            if kind == "first":
                part = self.head + source + ","
            elif kind == "last":
                part = " " + source + self.tail
            else:
                part = " " + source + ","
            self.parts[cache_key] = len(
                self.tokenizer.encode(part, add_special_tokens=False).ids
            )
            if kind == "middle":
                _PART_CACHE[global_key] = self.parts[cache_key]
        return self.parts[cache_key]

    def count(self, ids):
        ordered = self.chronological(ids)
        if len(ordered) < 2:
            return super().count(ordered)
        self.calls += 1
        # The installed Qwen split isolates the structural punctuation before
        # the next space. No BPE merge can cross the comma-to-space cuts.
        return (
            self._part("first", ordered[0])
            + sum(self._part("middle", k) for k in ordered[1:-1])
            + self._part("last", ordered[-1])
        )


def pack_tokens(question, bundles, meter, cap):
    """Reuse both unchanged stock phases. Adapt their phase boundary to the token unit."""
    initial = assemble(question, bundles, cap, measure=meter.count)
    if not initial.omitted_ids:
        return initial
    # The stock helper's initial guard uses Assembly.characters even when a custom
    # meter is supplied. Pass a token-valued temporary baseline for that guard only.
    initial_ids = [m.id for m in initial.evidence]
    guard = replace(initial, characters=meter.count(initial_ids))
    return assemble_provenance(question, bundles, cap, baseline=guard, measure=meter.count)
