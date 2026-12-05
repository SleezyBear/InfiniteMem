"""Instrument the frozen compact extension; never supply evaluation labels to packing."""

from collections import Counter, defaultdict

from iteration53_wire import BYTE_CAP, CAP, extension, unit_parents

from llm_memory_lab.iteration10 import require


def packing_trace(wire, bundles, baseline, attributed):
    selected = set(baseline)
    events = []
    parent = {}
    seen = set()

    def offer(phase, trigger, members):
        new = set(members) - selected
        for mid in tuple(new):
            if mid not in parent:
                parent[mid] = unit_parents(mid, wire.pool)
            if parent[mid] is None:
                events.append(
                    {
                        "phase": phase,
                        "trigger": trigger,
                        "members": members,
                        "result": "missing_parent",
                        "added": [],
                        "after": wire.measure(selected, attributed),
                    }
                )
                return
            new.update(parent[mid] - selected)
        before = wire.measure(selected, attributed)
        proposed = wire.measure(selected | new, attributed)
        accepted = bool(new) and wire.fits(selected | new, attributed)
        added = sorted(new, key=wire.aliases.__getitem__)
        if accepted:
            selected.update(new)
        events.append(
            {
                "phase": phase,
                "trigger": trigger,
                "members": members,
                "before": before,
                "proposed": proposed,
                "after": proposed if accepted else before,
                "result": "accepted" if accepted else "space" if new else "already_present",
                "proposed_originals": added,
                "added": added if accepted else [],
            }
        )

    for bundle in bundles:
        key = bundle.seed.message.id
        offer("whole_bundle", key, [key, *(e.source.message.id for e in bundle.expansions)])
    phases = [("seed", [b.seed.message.id for b in bundles])]
    phases.extend(
        (
            phase,
            [
                e.source.message.id
                for b in bundles
                for e in b.expansions
                if bool(e.evidence) == graph
            ],
        )
        for phase, graph in (("structural", False), ("graph", True))
    )
    for phase, ids in phases:
        for mid in ids:
            if mid not in seen and mid not in selected:
                offer(phase, mid, [mid])
                seen.add(mid)
    require(
        selected == extension(wire, bundles, baseline, attributed),
        "Instrumented order differs from the frozen extension",
    )
    return selected, events


def participation(bundles):
    seeds = {b.seed.message.id: idx for idx, b in enumerate(bundles, 1)}
    links = defaultdict(list)
    for idx, bundle in enumerate(bundles, 1):
        for edge in bundle.expansions:
            links[edge.source.message.id].append(
                {
                    "seed": bundle.seed.message.id,
                    "seed_position": idx,
                    "reason": edge.reason,
                }
            )
    return seeds, links


def scores_for(pool, channels, fused):
    raw = {**channels, "fused": fused}
    ranks = {}
    for name, values in raw.items():
        unique = sorted(
            set(values.get(s.sequence) for s in pool.values() if s.sequence in values), reverse=True
        )
        ranks[name] = {score: rank for rank, score in enumerate(unique, 1)}
    return {
        mid: {
            name: {
                "score": values[source.sequence],
                "dense_rank": ranks[name][values[source.sequence]],
            }
            if source.sequence in values
            else None
            for name, values in raw.items()
        }
        for mid, source in pool.items()
    }


def categorize(mid, review, native, contextual):
    found = [
        name
        for name in ("direct", "support", "background", "irrelevant", "separate")
        if mid in review[name]
    ]
    if native and contextual and mid in contextual:
        found.append("in_registered_session_turn_necessity_unknown")
    return found or ["unreviewed"]


def missing_with_support(mid, review, wire):
    edges = defaultdict(set)
    for child, parent in review["dependencies"]:
        edges[child].add(parent)
    required, todo = {mid}, [mid]
    while todo:
        child = todo.pop()
        parents = edges[child] - required
        if parents:
            required.update(parents)
            todo.extend(parents)
    for child in tuple(required):
        if (parents := unit_parents(child, wire.pool)) is None:
            return required, None
        required.update(parents)
    return required, required <= wire.pool.keys()


def classify_failures(
    row,
    targets,
    wire,
    baseline,
    attributed,
    events,
    cards,
    seeds,
    links,
    review,
    messages,
    historical,
    notes,
):
    progress = set(baseline)
    initial = wire.measure(baseline, attributed)
    units = {}
    for mid in targets:
        parents = unit_parents(mid, wire.pool)
        require(parents is not None, "Residual original itself lacks a usable native parent")
        units[mid] = parents | {mid}
    output = []
    for mid, group in units.items():
        crossing = None
        progress = set(baseline)
        for idx, event in enumerate(events, 1):
            if not event["added"]:
                continue
            before_group = wire.measure(progress | group, attributed)
            progress.update(event["added"])
            after_group = wire.measure(progress | group, attributed)
            if after_group[0] > CAP or after_group[1] > BYTE_CAP:
                crossing = {
                    "event": idx,
                    "unit_size_before": before_group,
                    "unit_size_after": after_group,
                    "free_before": [
                        CAP - event["before"][0],
                        BYTE_CAP - event["before"][1],
                    ],
                }
                break
        require(crossing is not None and mid not in progress, "Missing crowding crossover")
        support, available = missing_with_support(mid, review, wire)
        offers = [i for i, e in enumerate(events, 1) if mid in e["members"]]
        relevant = [i for i in offers if events[i - 1]["result"] != "already_present"]
        msg = wire.pool[mid].message
        exact = sorted(
            k
            for k in progress
            if wire.pool[k].message.text == msg.text
            and wire.pool[k].message.role == msg.role
            and wire.pool[k].message.conversation_id == msg.conversation_id
        )
        state = review["state"]
        earlier = {k for e in events[: crossing["event"]] for k in e["added"]}
        exact_repeat_groups = Counter(
            (
                wire.pool[k].message.conversation_id,
                wire.pool[k].message.role,
                wire.pool[k].message.timestamp,
                wire.pool[k].message.text,
            )
            for k in earlier
        )
        before_first = [e for e in events[: crossing["event"]] if e["added"]]
        same_score = [
            e["trigger"]
            for e in before_first
            if cards[e["trigger"]]["fused"]
            and cards[mid]["fused"]
            and cards[e["trigger"]]["fused"]["score"] == cards[mid]["fused"]["score"]
        ]
        output.append(
            {
                "id": mid,
                "original": vars(msg),
                "review_annotation": notes.get(mid),
                "seed_position": seeds.get(mid),
                "expansion_positions": links.get(mid, []),
                "scores": cards[mid],
                "initial_payload": initial,
                "isolated_native_unit_size": wire.measure(set(baseline) | group, attributed),
                "crossover": crossing,
                "offer_indices": offers,
                "all_actionable_offer_indices": relevant,
                "accepted_event_indices_through_crossover": [
                    i for i, e in enumerate(events[: crossing["event"]], 1) if e["added"]
                ],
                "missing_with_reviewed_support": sorted(support - set(baseline)),
                "reviewed_support_known": len(support) > len(group),
                "reviewed_support_union_size": (
                    wire.measure(set(baseline) | support, attributed) if available else None
                ),
                "reviewed_support_union_fits": (
                    wire.fits(set(baseline) | support, attributed) if available else None
                ),
                "target_wording_repeat": exact,
                "exact_duplicate_added_occurrences": sum(
                    v - 1 for v in exact_repeat_groups.values()
                ),
                "same_fused_score_earlier_triggers": sorted(set(same_score)),
                "reviewed_current": len(state) > 1 and state[-1] == mid,
                "reviewed_old_already_selected": len(state) > 1
                and state[-1] == mid
                and state[0] in progress,
                "archived_base_role": row["corpus"],
                "earlier_selected_original_count": len(earlier),
            }
        )
    return output
