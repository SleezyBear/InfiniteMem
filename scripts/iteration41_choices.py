"""Generate offline selection alternatives using only runtime-observable signals."""

import re
from collections import defaultdict
from dataclasses import asdict
from itertools import chain

from iteration41_prepare import stable_id

from llm_memory_lab.iteration8_threshold_eval import source_cost
from llm_memory_lab.memory import Source, _serialize
from llm_memory_lab.store import Message

CAP = 6000
_WORD = re.compile(r"\b\w+\b", re.UNICODE)


def words(text):
    return frozenset(_WORD.findall(text.casefold()))


class SelectionContext:
    def __init__(self, case):
        self.case = case
        self.question = Message(**case["question"])
        self.pool = case["pool"]
        self.baseline = frozenset(case["baseline"])
        self.messages = {m["id"]: Message(**m) for m in case["turns"]}
        self.sequence = {m["id"]: i for i, m in enumerate(case["turns"], 1)}
        self.cost = {k: source_cost(self.messages[k])[0] for k in self.pool}
        self.shell = len(_serialize(self.question, {})[1])
        self.tokens = {k: words(self.messages[k].text) for k in self.pool}
        self.question_tokens = words(self.question.text)
        self.reply_components = self._reply_components()
        self.rank = {}
        for seed, edges in case["bundles"]:
            self.rank.setdefault(seed, len(self.rank))
        for seed, edges in case["bundles"]:
            del seed
            for key, _ in edges:
                self.rank.setdefault(key, len(self.rank))
        self.rank = {**self.sequence, **self.rank}

    def _reply_components(self):
        parent = {key: key for key in self.pool}

        def root(key):
            while parent[key] != key:
                key = parent[key]
            return key

        for key in self.pool:
            upstream = self.messages[key].reply_to
            if upstream in self.pool:
                parent[root(key)] = root(upstream)
        groups = defaultdict(set)
        for key in self.pool:
            groups[root(key)].add(key)
        return {key: frozenset(group) for group in groups.values() for key in group}

    def ordered(self, keys):
        return sorted(keys, key=self.sequence.__getitem__)

    def size(self, keys):
        return self.shell + sum(self.cost[k] for k in keys) + max(0, len(keys) - 1)

    def sources(self, keys):
        return {k: Source(self.sequence[k], self.messages[k]) for k in keys}

    def context(self, keys):
        evidence, payload = _serialize(self.question, self.sources(keys))
        if len(payload) != self.size(keys):
            raise ValueError("Original serialization size mismatch")
        return [asdict(message) for message in evidence], stable_id(payload)

    def closured(self, keys):
        return frozenset(chain.from_iterable(self.reply_components[k] for k in keys))

    def useful_order(self, keys):
        return sorted(keys, key=lambda k: (self.rank[k], self.sequence[k]))

    def feature(self, key, retained):
        item = self.messages[key]
        source_words = self.tokens[key]
        others = [self.tokens[k] for k in retained]
        overlap = max(
            (len(source_words & terms) / max(1, len(source_words | terms)) for terms in others),
            default=0,
        )
        return self.pool[key] | {
            "stock_order": self.rank[key],
            "serialized_source_chars": self.cost[key],
            "question_word_overlap": len(source_words & self.question_tokens),
            "max_retained_word_jaccard": overlap,
            "verbatim_retained_in_same_conversation": any(
                item.text == self.messages[k].text
                and item.conversation_id == self.messages[k].conversation_id
                for k in retained
            ),
            "nearest_retained_same_conversation_turns": min(
                (
                    abs(self.sequence[key] - self.sequence[k])
                    for k in retained
                    if item.conversation_id == self.messages[k].conversation_id
                ),
                default=None,
            ),
            "speaker": item.role,
            "timestamp": item.timestamp or None,
            "explicit_group_size": len(self.reply_components[key]),
        }


def make_room(ctx, offer, drop_groups):
    added = offer - ctx.baseline
    after = set(ctx.baseline | added)
    for group in drop_groups:
        if ctx.size(after) <= CAP:
            break
        if not group & offer:
            after.difference_update(group)
    if ctx.size(after) <= CAP:
        return frozenset(after)
    return None


def operational_choices(ctx):
    """Enumerate a small offline review panel, with no annotations as inputs."""
    baseline = ctx.baseline
    yield "keep", baseline
    if not baseline:
        return
    old_groups = list(
        dict.fromkeys(ctx.reply_components[k] & baseline for k in ctx.useful_order(baseline))
    )
    omitted = ctx.pool.keys() - baseline
    if not omitted:
        # The baseline has already found space for the entire pool. Review one
        # nontrivial group removal and the distinct choice of abstaining.
        yield "retention", baseline - old_groups[-1]
        if len(old_groups) > 1:
            yield "abstain", frozenset()
        return

    tail_first = list(reversed(old_groups))
    smallest_first = sorted(tail_first, key=lambda g: sum(ctx.cost[k] for k in g))
    seeds = [ctx.closured([k]) for k in ctx.useful_order(omitted)]
    exchanges = [
        ctx.closured({seed, *(k for k, why in edges if why.startswith("adjacency_"))})
        for seed, edges in ctx.case["bundles"]
        if seed in omitted or any(k in omitted for k, _ in edges)
    ]
    # Sample distinct opportunities for annotation. These are not retrieval caps.
    seen = {baseline}
    for label, options, drop_order in [
        ("stock_single", seeds, tail_first),
        ("stock_exchange", exchanges, tail_first),
        ("small_victim_single", seeds, smallest_first),
        ("small_victim_exchange", exchanges, smallest_first),
    ]:
        count = 0
        for offer in options:
            after = make_room(ctx, offer, drop_order)
            if after is None or after in seen:
                continue
            seen.add(after)
            yield label, after
            count += 1
            if count == 2:
                break


def feature_row(ctx, after):
    added = after - ctx.baseline
    removed = ctx.baseline - after
    retained = ctx.baseline & after
    pair_id = stable_id(ctx.case["case_id"], ctx.ordered(added), ctx.ordered(removed))
    return {
        "pair_id": pair_id,
        "case_id": ctx.case["case_id"],
        "added_ids": ctx.ordered(added),
        "removed_ids": ctx.ordered(removed),
        "retained_ids": ctx.ordered(retained),
        "before_chars": ctx.size(ctx.baseline),
        "after_chars": ctx.size(after),
        "added": [ctx.feature(k, retained) for k in ctx.ordered(added)],
        "removed": [ctx.feature(k, retained) for k in ctx.ordered(removed)],
    }
