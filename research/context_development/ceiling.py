"""Measure the evidence that the authorized archive can deliver at equal capacity."""

from collections import Counter

from research.context_repair.runtime import source_map
from research.context_repair.tools.compact_tokenizer import CompactCapacity
from research.context_selection.data import read, write
from research.context_selection.engine import CAP
from research.context_selector.data import witnesses

from .archive import replay
from .data import OUT


def scenarios(case, frame, stock, count, limit):
    available = set(frame.ids)
    registered = witnesses(case)
    review = set().union(*registered)
    support = set(case.get("known_support", ()))
    for dependencies in case.get("dependencies", {}).values():
        support.update(dependencies)
    stock_reviewed = set(stock) & (review | support)
    stock_background = set(stock) & set(case.get("background", ()))
    complete = [r for r in registered if r <= available]
    groups = [(r, frame.closure(frame.ids[i] for i in r | stock_reviewed)) for r in complete]
    used = frozenset(frame.ids[i] for i in stock)
    confirmed_background = frozenset(frame.ids[i] for i in stock_background)
    options = []
    for reference, group in groups:
        options.append(
            {
                "required": sorted(reference),
                "identities_after_native_dependencies": [
                    frame.history[i].id for i in sorted(group)
                ],
                "essential_cost": count(group),
                "essential_and_reviewed_background_cost": count(group | confirmed_background),
                "stock_plus_repair_cost": count(used | group),
            }
        )
    fitting = [r for r in options if r["essential_cost"] <= limit]
    return {
        "limit": limit,
        "stock_cost": count(used),
        "stock_complete": any(r <= set(stock) for r in registered),
        "source_inventory_covers_registered_alternative": bool(complete),
        "reviewed_stock_support": sorted(stock_reviewed),
        "reviewed_stock_background": sorted(stock_background),
        "unavailable_witness_originals": sorted(review - available),
        "feasible_if_replacing_unjudged_stock": bool(fitting),
        "feasible_preserving_reviewed_background": any(
            r["essential_and_reviewed_background_cost"] <= limit for r in fitting
        ),
        "feasible_with_every_stock_original": any(
            r["stock_plus_repair_cost"] <= limit for r in fitting
        ),
        "alternatives": options,
    }


def main():
    capacity = CompactCapacity()
    dest = OUT / "same-capacity-recovery-ceiling.json"
    data = read(dest)["cases"] if dest.exists() else []
    for case, frame, _, baseline, token_stock in replay(
        {r["id"] for r in data}, include_tokens=False
    ):
        material = source_map(frame)
        meter = capacity.meter(frame.question, material)

        def token_cost(indices):
            return meter.count(frame.history[i].id for i in indices)

        data.append(
            {
                "id": case["case_id"],
                "ordinal": case["review"],
                "confirmed_regression": "confirmed" in case["tags"],
                "characters": scenarios(case, frame, baseline, frame.price, CAP),
                "matched-tokens": scenarios(case, frame, token_stock, token_cost, capacity.limit),
            }
        )
    stats = {}
    for arm in ("characters", "matched-tokens"):
        counted = Counter()
        for case in data:
            row = case[arm]
            if not row["stock_complete"]:
                counted.update(k for k, v in row.items() if isinstance(v, bool) and v)
                counted["incomplete_stock"] += 1
        stats[arm] = dict(counted)
    write(
        dest,
        {
            "totals": stats,
            "cases": data,
            "answering_calls": 0,
            "evaluator_only": True,
            "unjudged_stock_is_not_classified": True,
        },
    )
    print(stats, flush=True)


if __name__ == "__main__":
    main()
