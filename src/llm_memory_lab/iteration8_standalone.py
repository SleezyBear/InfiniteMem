"""Append strictly self-contained relational problems without counting relabelled graphs."""

import argparse
import json
from itertools import permutations, product
from random import Random
from time import perf_counter

from .external import safe_output, write_json
from .external_data import opaque
from .iteration8 import digest, materialize, read
from .iteration8_continue import ROOT, serial_hash
from .iteration8_runner import BatchEncoder, Checkpoints, benchmark_history, config_manifest
from .semantic import MiniLM

SEED = "iteration8-standalone-relations-v1"
SIZE = 300


def route_problem(rng):
    names = ("Depot", "Cove", "Harbour", "Viaduct", "Pond", "Orchard", "Jetty")
    edges = sorted(
        {(i, i + 1) for i in range(6)}
        | {(i, j) for i in range(7) for j in range(i + 2, 7) if rng.random() < 0.42}
    )
    required, blocked = rng.sample(range(1, 6), 2)
    weights = [rng.randrange(2, 13) for _ in edges]
    links = dict(zip(edges, weights, strict=True))
    ways = []
    for n in range(1, 5):
        for middle in permutations(set(range(1, 6)) - {blocked}, n):
            route = (0, *middle, 6)
            steps = tuple(zip(route, route[1:], strict=False))
            if required in middle and all(step in links for step in steps):
                ways.append((sum(links[step] for step in steps), route))
    ways.sort()
    if len(ways) < 2 or ways[0][0] == ways[1][0]:
        return None
    text = "; ".join(f"{names[i]} to {names[j]} takes {w} min" for (i, j), w in links.items())
    question = (
        f"For this new route puzzle, use only these one-way links: {text}. "
        f"Begin at Depot, visit {names[required]}, avoid {names[blocked]}, and end at Jetty. "
        "Which route minimizes travel time and what is its total?"
    )
    turns = [
        "The timing panel for the Depot to Jetty route had to be taken down.",
        f"Our photo of {names[required]} and {names[blocked]} was moved to the route notebook.",
        "Cove, Harbour, Viaduct, Pond and Orchard are shown as separate stops on the old map.",
    ]
    # Only name relabellings that preserve start, goal and the roles of both special
    # vertices are allowed in the graph's canonical identity. Weights do not count.
    ordinary = set(range(1, 6)) - {required, blocked}
    identity = min(
        tuple(sorted((mapping[i], mapping[j]) for i, j in edges))
        for rest in permutations(ordinary)
        for mapping in [{node: pos for pos, node in enumerate((0, required, blocked, *rest, 6))}]
    )
    return identity, question, turns, ways[0][0]


def allocation_problem(rng):
    names = ("linens", "soup", "lanterns", "cards", "bowls", "chalk", "blankets")
    fixed, goal = rng.sample(range(7), 2)
    chosen = rng.sample(range(7), rng.choice((3, 4)))
    if fixed not in chosen or goal not in chosen:
        return None
    clauses = set()
    for _ in range(14):
        a, b = sorted(rng.sample(range(7), 2))
        kind = rng.choice(("couple", "apart", "some"))
        found = a in chosen, b in chosen
        if (
            (kind == "couple" and found[0] == found[1])
            or (kind == "apart" and not all(found))
            or (kind == "some" and any(found))
        ):
            clauses.add((kind, a, b))
    valid = []
    for state in product((False, True), repeat=7):
        if not state[fixed] or sum(state) != len(chosen):
            continue
        if all(
            (
                state[a] == state[b]
                if kind == "couple"
                else not (state[a] and state[b])
                if kind == "apart"
                else state[a] or state[b]
            )
            for kind, a, b in clauses
        ):
            valid.append(state)
    if len(valid) not in (2, 3, 4) or not all(state[goal] for state in valid):
        return None
    formats = {
        "couple": "take both {a} and {b} or take neither",
        "apart": "do not take both {a} and {b}",
        "some": "take at least one of {a} and {b}",
    }
    rules = "; ".join(
        formats[kind].format(a=names[a], b=names[b]) for kind, a, b in sorted(clauses)
    )
    question = (
        f"In a new packing puzzle choose exactly {len(chosen)} of these supply types: "
        f"{', '.join(names)}. You must take {names[fixed]}. These are the only rules: {rules}. "
        f"Must you always take {names[goal]}? What else, if anything, must every packing contain?"
    )
    turns = [
        f"The list covering {names[fixed]} and {names[goal]} moved to the supply room.",
        "Linens, soup, lanterns, cards, bowls, chalk, and blankets all have shelf tickets.",
        "The old packing puzzle cards have been filed with no answer sheet.",
    ]
    ordinary = set(range(7)) - {fixed, goal}
    graph = min(
        tuple(sorted((kind, *sorted((mapping[a], mapping[b]))) for kind, a, b in clauses))
        for rest in permutations(ordinary)
        for mapping in [{node: pos for pos, node in enumerate((fixed, goal, *rest))}]
    )
    identity = len(chosen), graph
    return identity, question, turns, sum(all(state[i] for state in valid) for i in range(7))


def generate(pop):
    constructor = route_problem if pop == "A" else allocation_problem
    rng = Random(opaque(SEED, pop))
    seen = set()
    result = []
    for _ in range(100_000):
        rendered = constructor(rng)
        if rendered is None:
            continue
        structure, question, history, answer_check = rendered
        if structure in seen:
            continue
        seen.add(structure)
        # Use topology in the history too, but omit travel durations, supply constraints,
        # and puzzle conditions. All available historical sentences are non-evidence.
        if pop == "A":
            names = (
                "Depot",
                "Visit",
                "Closed",
                "Branch one",
                "Branch two",
                "Branch three",
                "Jetty",
            )
            history.append(
                "The case diagram for last year's event showed links "
                + ", ".join(f"{names[i]} to {names[j]}" for i, j in structure)
                + ", with the timetable detached."
            )
        else:
            degree = [sum(i in pair for _, *pair in structure[1]) for i in range(7)]
            history.append(f"The index for our packing cards has these tab sizes: {degree}.")
        result.append(
            {
                "id": opaque(SEED, pop, serial_hash(structure)),
                "p": pop,
                "question": question,
                "turns": history,
                "groups": [],
                "irrelevant": list(range(len(history))),
                "archetype": "fixed-node-weighted-route" if pop == "A" else "logical-packing-rules",
                "structural_sha256": serial_hash(structure),
                "answer_check": answer_check,
            }
        )
        if len(result) == SIZE:
            return result
    raise ValueError(f"Unable to create {SIZE} non-isomorphic Set {pop} problems.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("plan", "run", "coverage"))
    parser.add_argument("--set", choices=("A", "B"), default="A")
    args = parser.parse_args()
    started = perf_counter()
    output = safe_output(ROOT)
    earlier = digest(output / "synthetic-amendment.json")
    rows = {pop: generate(pop) for pop in "AB"}
    plan = {
        "seed": SEED,
        "previous": earlier,
        "policies": config_manifest(),
        "families": {
            pop: {row["id"]: serial_hash(row) for row in cases} for pop, cases in rows.items()
        },
    }
    path = output / "standalone-amendment.json"
    if path.exists():
        if plan != read(path):
            raise ValueError("Standalone amendment was already frozen with different content.")
    else:
        write_json(path, plan, pretty=True)
    plan_hash = digest(path)
    if args.mode == "run":
        encoder = BatchEncoder(MiniLM())
        done = Checkpoints(output, args.set, "standalone", plan_hash)
        count = 0
        for row in rows[args.set]:
            key = row["id"]
            if done.completed(key, [key]):
                continue
            messages, question, _, irrelevant, _, dependencies = materialize(row, "base")
            result = benchmark_history(
                output, encoder, messages, question, [], irrelevant, dependencies
            )
            done.save(key, [key], {key: result})
            count += 1
            if count == 1 or count % 100 == 0:
                print(f"Set {args.set}: {count} new standalone relation cases", flush=True)
    counts = {}
    for pop in "AB":
        checkpoints = Checkpoints(output, pop, "standalone", plan_hash)
        counts[pop] = {
            "registered": len(rows[pop]),
            "completed": sum(checkpoints.completed(row["id"], [row["id"]]) for row in rows[pop]),
        }
    if args.mode != "run":
        write_json(output / "standalone-coverage.json", {"plan": plan_hash, "populations": counts})
    print(json.dumps({"populations": counts, "wall_seconds": round(perf_counter() - started, 2)}))


if __name__ == "__main__":
    main()
