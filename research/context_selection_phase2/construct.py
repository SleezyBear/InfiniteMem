"""Evidence-set proposals formed from complementary originals and source dependencies."""

from collections import defaultdict
from time import perf_counter

import numpy as np

from research.context_selection.engine import CAP, tokens

from .model import residual_input, set_features


def build(frame, model, incumbent_ids=(), *, residual=True):
    started = perf_counter()
    n = len(frame.history)
    if not n:
        raise ValueError("No source candidates")
    scores = np.stack([model.evidence.predict(frame.unary(j))[:, 0] for j in range(len(frame.ph))])
    episodes = defaultdict(list)
    for i, m in enumerate(frame.history):
        episodes[m.conversation_id].append(i)
    # A lexical scope requirement is scored on the whole observed episode so
    # a terse follow-up can inherit context from a source without inheriting
    # evidence from a different dialogue.
    event_fit = {}
    for conv, group in episodes.items():
        words = set().union(*(frame.source_words[i] for i in group))
        event_fit[conv] = len(frame.query_anchors & words) / max(1, len(frame.query_anchors))
    prior = np.asarray([event_fit[m.conversation_id] for m in frame.history], dtype="f")
    focus = scores + 0.19 * frame.dense + 0.15 * prior
    peak_score = focus.max(axis=0)
    incumbent = frozenset(frame.ids[k] for k in incumbent_ids)
    if frame.price(incumbent) > CAP:
        raise ValueError("Stock incumbent failed exact serialization budget")
    proposals = {incumbent: "stock"}
    reserve = set()
    if incumbent:
        keys = sorted(incumbent)
        for j in range(len(frame.ph)):
            reserve.add(max(keys, key=lambda i: (focus[j, i], -i)))
    fixed = frame.closure(reserve)

    def offer(ids, kind):
        group = frame.closure(ids)
        if frame.price(group) <= CAP:
            proposals.setdefault(group, kind)

    def insert(anchor, kind):
        wanted = frame.closure(anchor)
        if frame.price(wanted) > CAP:
            return
        offer(wanted, kind)
        # Preserve inferred per-slot stock witnesses while re-offering other
        # stock units. No judgement or evidence labels enter this search.
        kept = wanted | fixed
        if frame.price(kept) <= CAP:
            for i in stock_order:
                if i not in kept:
                    proposal = kept | units[i]
                    if frame.price(proposal) <= CAP:
                        kept = proposal
            offer(kept, kind + "_stock")

    units = [frame.closure([i]) for i in range(n)]
    grounded = [
        frame.closure([i, i - 1])
        if i
        and frame.history[i - 1].conversation_id == m.conversation_id
        and frame.history[i - 1].role != m.role
        and "?" in frame.history[i - 1].text
        and len(tokens(m.text)) <= 3
        else units[i]
        for i, m in enumerate(frame.history)
    ]
    stock_order = sorted(incumbent, key=lambda i: (-peak_score[i], i))
    local_order = {conv: np.asarray(group, dtype=int) for conv, group in episodes.items()}
    feature_ms = (perf_counter() - started) * 1000
    started = perf_counter()
    for i, m in enumerate(frame.history):
        if frame.price(units[i]) > CAP:
            continue
        insert(units[i], "whole_original")
        if grounded[i] != units[i]:
            insert(grounded[i], "locally_grounded")
        candidate = set(units[i])
        location = local_order[m.conversation_id]
        for j in np.argsort(focus[:, i]):
            need = focus[j].copy()
            if residual:
                target = residual_input(frame, j, [i]) @ model.residual
                norm = max(np.linalg.norm(target), 1e-8)
                need += 0.28 * (frame.proj @ (target / norm))
            need[location] += 0.12
            # A shared lexical reference is a route for consideration only.
            # It never creates a stored relationship or overrides the source.
            if len(frame.ph) == 1:
                positions = [
                    k
                    for k in (i - 1, i + 1)
                    if 0 <= k < n and frame.history[k].conversation_id == m.conversation_id
                ]
                for k in positions:
                    insert(units[i] | units[k], "source_neighbour")
                break
            rank = np.argsort(-need, kind="stable")
            for k in rank:
                if k in candidate or k == i:
                    continue
                new = candidate | units[k]
                if frame.price(new) <= CAP:
                    candidate = new
                    offer(candidate, "missing_facet_step")
                    offer(candidate | grounded[i] | grounded[k], "grounded_missing_facet")
                    break
        if candidate != units[i]:
            insert(candidate, "complementary_bundle")
            enriched = set().union(*(grounded[k] for k in candidate))
            if enriched != candidate:
                insert(enriched, "grounded_complementary_bundle")
    for j in range(len(frame.ph)):
        packed = set()
        for index in np.argsort(-focus[j], kind="stable"):
            group = packed | units[index]
            if frame.price(group) <= CAP:
                packed = group
        offer(packed, "facet_fallback")
    # Consider a complete episode under the existing budget, with an
    # evidence-ordered subset for naturally larger episodes.
    for positions in local_order.values():
        packed = set()
        for i in sorted(positions, key=lambda k: (-peak_score[k], k)):
            group = packed | grounded[i]
            if frame.price(group) <= CAP:
                packed = group
        if packed:
            offer(packed, "intact_episode_witnesses")
    search_ms = (perf_counter() - started) * 1000
    return (
        proposals,
        scores,
        focus,
        fixed,
        incumbent,
        {
            "detailed_candidates": n,
            "proposal_count": len(proposals),
            "facet_scoring_ms": feature_ms,
            "construction_ms": search_ms,
        },
    )


def choose(frame, model, incumbent_ids=(), *, residual=True):
    proposals, scores, focus, fixed, incumbent, profile = build(
        frame, model, incumbent_ids, residual=residual
    )
    started = perf_counter()
    open_sets = list(proposals)
    cache = {}
    features = np.stack([set_features(frame, group, scores, model, cache) for group in open_sets])
    confidence = model.coverage.logits(features)[:, 0]
    promising = focus.max(axis=0)
    # The lowest grounded slot matters most. A strong unrelated turn cannot
    # compensate for completely dropping one requested facet.
    strength = []
    for group in open_sets:
        if group:
            rows = focus[:, sorted(group)]
            minima = rows.max(axis=1)
            strength.append(2 * minima.min() + minima.mean())
        else:
            strength.append(-4.0)
    values = confidence + np.asarray(strength)
    stock_score = values[0]
    supervised = max(range(len(values)), key=lambda i: (values[i], -frame.price(open_sets[i])))
    chosen = max(
        (i for i, group in enumerate(open_sets) if fixed <= group),
        key=lambda i: (values[i], -frame.price(open_sets[i])),
    )
    if values[chosen] <= stock_score + model.margin:
        chosen = 0
    keep = max(
        (i for i, group in enumerate(open_sets) if incumbent <= group),
        key=lambda i: (values[i], -frame.price(open_sets[i])),
    )
    if values[keep] <= stock_score + model.margin:
        keep = 0
    outputs = {}
    for name, index in (("free", supervised), ("guarded", chosen), ("retain_all", keep)):
        selected = open_sets[index]
        ids, text = frame.render(selected)
        outputs[name] = {
            "ids": ids,
            "payload": text,
            "chars": len(text),
            "decision": proposals[selected],
            "score": float(values[index]),
        }

    def ids(group):
        return [frame.history[i].id for i in sorted(group)]

    return (
        outputs,
        [ids(group) for group in open_sets],
        profile
        | {
            "relations_scored": len(cache),
            "judgment_ms": (perf_counter() - started) * 1000,
            "facets": frame.ph,
            "protected": ids(fixed),
            "highest_source_score": float(promising.max()),
        },
    )
