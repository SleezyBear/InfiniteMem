"""Freeze the expanded synthetic plans and resume isolated offline baseline batches."""

import argparse
import json
from collections import Counter
from fractions import Fraction
from hashlib import sha256
from itertools import combinations
from pathlib import Path
from time import perf_counter

import psutil

from .external import safe_output, write_json
from .external_data import opaque
from .iteration8 import (
    digest,
    gold_args,
    gold_cost,
    instances,
    load_scenarios,
    materialize,
    read,
    verify_result,
)
from .iteration8_population import SEED, coverage_matrix, families, generated_history, variants
from .iteration8_runner import BatchEncoder, Checkpoints, benchmark_history, config_manifest
from .semantic import MiniLM

ROOT = Path("outputs/iteration8/continuation")
PREVIOUS = Path("outputs/iteration8/checkpoint1")


def serial_hash(value):
    return sha256(json.dumps(value, ensure_ascii=False, sort_keys=True).encode()).hexdigest()


def check_history(source, target):
    turns, question, groups, irrelevant, optional, dependencies = source
    checked, candidate, labels, ignored, useful, links = target
    if (
        checked[: len(turns)] != turns
        or candidate != question
        or labels != groups
        or useful != optional
        or links != dependencies
        or set(ignored) != set(irrelevant) | {turn.id for turn in checked[len(turns) :]}
    ):
        raise ValueError("Matched variant changed the question, support, or original dialogue.")


def inspect(generated):
    old = load_scenarios()
    histories = {"A": set(), "B": set()}
    sample = {}
    all_text = {"A": set(), "B": set()}
    for pop, catalogue in generated.items():
        for row in [*(row for row in old if row["p"] == pop), *catalogue]:
            base = materialize(row, "base")
            turns, question, groups, ignored, optional, dependencies = base
            by_id = {turn.id: turn for turn in turns}
            supports = [key for group in groups for key in group["any_of"]]
            if (
                len(by_id) != len(turns)
                or len(set(supports)) != len(supports)
                or not set(supports) | optional | set(ignored) <= by_id.keys()
                or (set(supports) & set(ignored))
                or any(turn.timestamp >= question.timestamp for turn in turns)
                or any(by_id[k].timestamp <= by_id[v].timestamp for k, v in dependencies.items())
                or any(not turn.text.strip() for turn in turns)
            ):
                raise ValueError(f"Invalid annotation or dialogue chronology for {row['id']}.")
            texts = [" ".join(turn.text.casefold().split()) for turn in turns]
            histories[pop].add(serial_hash(texts))
            all_text[pop].update(texts)
            if "archetype" in row:
                sample.setdefault((pop, row["archetype"], tuple(row["tags"])), row)
    if histories["A"] & histories["B"]:
        raise ValueError("An exact source history is shared across populations.")
    if all_text["A"] & all_text["B"]:
        raise ValueError("An exact original message is shared across populations.")
    inspection = []
    for (pop, archetype, _), row in sorted(sample.items()):
        base = materialize(row, "base")
        for variant in variants(row):
            if variant not in {"base", "paraphrase-0"} and variant.endswith(("-10", "-250")):
                check_history(base, generated_history(row, variant))
        tokens = set(row["question"].casefold().split())
        inspection.append((pop, archetype, row["id"], tokens))
    near = Counter()
    for (a, _, _, first), (b, _, _, second) in combinations(inspection, 2):
        if len(first & second) >= 0.8 * len(first | second):
            near["same_population" if a == b else "across_populations"] += 1
    return {
        "inspected": [[pop, archetype, identity] for pop, archetype, identity, _ in inspection],
        "unique_normalized_histories": {pop: len(digests) for pop, digests in histories.items()},
        "jaccard_ge_0_8_on_sample_questions": dict(near),
    }


def register(output):
    generated = {pop: families(pop) for pop in ("A", "B")}
    previous_path = PREVIOUS / "synthetic-plan.json"
    previous = read(previous_path)
    plan = {
        "seed": SEED,
        "previous": digest(previous_path),
        "generator_sha256": digest(Path(__file__).with_name("iteration8_population.py")),
        "policies": config_manifest(),
        "audit": inspect(generated),
        "matrix": {pop: coverage_matrix(rows) for pop, rows in generated.items()},
        "append": {
            r["id"]: {
                "set": pop,
                "archetype": r["archetype"],
                "domain": r["domain"],
                "groups": len(r["groups"]),
                "instances": list(variants(r)),
                "tags": r["tags"],
                "spec_sha256": serial_hash(r),
                "necessary_chars": gold_cost(*gold_args(materialize(r, "base"))),
            }
            for pop, rows in generated.items()
            for r in rows
        },
    }
    if set(plan["append"]) & previous["families"].keys():
        raise ValueError("A generated assignment tries to replace an existing family.")
    path = output / "synthetic-amendment.json"
    if path.exists():
        if read(path) != plan:
            raise ValueError("Synthetic amendment differs from the frozen plan.")
    else:
        write_json(path, plan, pretty=True)
    return generated, previous, plan, digest(path)


def workload(pop, generated, previous):
    if pop == "B":
        for row in load_scenarios():
            if previous["families"][row["id"]]["set"] == pop:
                yield row, list(instances(row)), False
    for row in generated[pop]:
        yield row, list(variants(row)), True


def arithmetic_representatives(rows):
    """Credit only one representative per equivalent ordered arithmetic task."""
    representatives = {}
    for row in rows:
        if row["groups"]:
            continue
        form, *ops = row["structure"]
        scale, offset = Fraction(1), Fraction(0)
        for op in ops:
            if op == "+":
                offset += 16
            elif op == "-":
                offset -= 8
            else:
                factor = Fraction(2) if op == "*" else Fraction(1, 2)
                scale *= factor
                offset *= factor
        signature = form == "reverse", scale, offset
        owner = "AB"[int(opaque(SEED, "arithmetic-topology", *(str(x) for x in signature)), 16) % 2]
        if row["p"] == owner:
            representatives.setdefault(signature, row["id"])
    return set(representatives.values())


def run(output, pop, generated, previous, plan_hash, cohort, limit):
    done = Checkpoints(output, pop, "synthetic", plan_hash)
    encoder = BatchEncoder(MiniLM())
    count = 0
    start = perf_counter()
    peak = psutil.Process()
    for row, cases, composed in workload(pop, generated, previous):
        select = {
            "core": lambda key: key.startswith(("base", "paraphrase")),
            "crowding": lambda key: key.startswith(("similar-", "unrelated-")),
            "growth": lambda key: key.startswith("growth-"),
            "all": lambda key: True,
        }[cohort]
        pending = [
            (variant, opaque(SEED, row["id"], variant)) for variant in cases if select(variant)
        ]
        pending = [(case, key) for case, key in pending if not done.completed(key, [key])]
        if not pending:
            continue
        if limit and count >= limit:
            break
        build = generated_history if composed else materialize
        base = build(row, "base")
        for variant, key in pending:
            candidate = base if variant == "base" else build(row, variant)
            if not variant.startswith(("base", "paraphrase")):
                check_history(base, candidate)
            turns, question, groups, irrelevant, _, dependencies = candidate
            score = benchmark_history(
                output,
                encoder,
                turns,
                question,
                [g["any_of"] for g in groups],
                irrelevant,
                dependencies,
            )
            done.save(key, [key], {key: score})
        count += 1
        if count in (1, 10) or count % 100 == 0:
            print(f"Set {pop} {cohort}: {count} new family batches", flush=True)
    info = peak.memory_info()
    print(
        json.dumps(
            {
                "population": pop,
                "cohort": cohort,
                "new_family_batches": count,
                "batch_limit": limit,
                "wall_seconds": round(perf_counter() - start, 2),
                "process_peak_working_set_bytes": getattr(info, "peak_wset", None),
            }
        )
    )


def coverage(output, generated, previous, plan_hash):
    data = {}
    for pop in ("A", "B"):
        done = Checkpoints(output, pop, "synthetic", plan_hash)
        planned = Counter()
        completed = Counter()
        representatives = arithmetic_representatives(generated[pop])
        for row, cases, _ in workload(pop, generated, previous):
            eligible = bool(row["groups"] or "structure" not in row or row["id"] in representatives)
            planned.update(families=1, eligible_families=int(eligible), instances=len(cases))
            available = set()
            for case in cases:
                identity = opaque(SEED, row["id"], case)
                if done.completed(identity, [identity]):
                    available.add(case)
            completed["instances"] += len(available)
            if "base" not in available:
                continue
            completed.update(families=1, strict=int(not row["groups"]))
            if eligible:
                completed.update(eligible_families=1, eligible_strict=int(not row["groups"]))
            for tag in row["tags"]:
                completed[f"stress/{tag}"] += 1
            required = {key for key in cases if key.startswith(("similar-", "unrelated-"))}
            completed["crowding"] += bool(required and required <= available)
            completed["nested_growth"] += {"growth-250", "growth-2500"} <= available
            completed["at_25000"] += "growth-25000" in available
        data[pop] = {"continuation_registered": planned, "continuation_completed": completed}
    carried = Counter()
    for row in load_scenarios():
        if previous["families"][row["id"]]["set"] != "A":
            continue
        cases = set(instances(row))
        for variant in cases:
            verify_result(PREVIOUS / "synthetic" / row["id"] / f"{variant}.json", previous)
        carried.update(
            families=1,
            instances=len(cases),
            strict=int(not row["groups"]),
            crowding=int(any(case.startswith("similar-") for case in cases)),
            nested_growth=int({"growth-250", "growth-2500"} <= cases),
            at_25000=int("growth-25000" in cases),
        )
    data["carried_from_previous_A"] = carried
    write_json(output / "synthetic-coverage.json", data, pretty=True)
    print(json.dumps(data, indent=2))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("plan", "run", "coverage"))
    parser.add_argument("--output", type=Path, default=ROOT)
    parser.add_argument("--set", choices=("A", "B"), default="A")
    parser.add_argument("--cohort", choices=("core", "crowding", "growth", "all"), default="core")
    parser.add_argument("--limit-families", type=int, default=100, help="0 runs all remaining")
    args = parser.parse_args()
    if args.limit_families < 0:
        parser.error("The family batch limit must be nonnegative.")
    output = safe_output(args.output)
    generated, previous, _, plan_hash = register(output)
    if args.mode == "run":
        run(output, args.set, generated, previous, plan_hash, args.cohort, args.limit_families)
    else:
        coverage(output, generated, previous, plan_hash)


if __name__ == "__main__":
    main()
