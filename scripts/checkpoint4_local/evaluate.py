"""Run the paired benchmark, checkpoint progress, and publish aggregate results."""

from collections import Counter
from dataclasses import asdict
from pathlib import Path

import psutil
from checkpoint4_run import (
    APPROVAL,
    FREEZE,
    PROFILE,
    adapter_pins,
    check,
    cold_process,
    panel,
    preflight,
)

from llm_memory_lab.checkpoint4_eval import POLICIES, aggregate_panel, judge_delivery

from .engine import ResourceLimit, guard_peak, positive, verified_evidence, wire
from .localio import Checkpoints, encode, hash_value, loads, locked, write_once
from .population import Population

ORIGINAL_RUN = "5ae8414446b59dd52cbce225dbe676dbee012af9ad08bc5bc7e3562b3fa27e31"
CORRECTION = Path("docs/checkpoint4.profile-correction.json")
PROFILE_FILES = {
    "checkpoint4_run.py",
    "checkpoint4_local/engine.py",
    "checkpoint4_local/evaluate.py",
    "checkpoint4_local/population.py",
}


def resume_provenance(raw, current):
    if raw == encode(current):
        return current
    saved = loads(raw)
    record = loads(CORRECTION.read_bytes())
    old = saved["adapter"]
    new = current["adapter"]
    if (
        raw != encode(saved)
        or hash_value(saved) != ORIGINAL_RUN
        or saved != current | {"adapter": old}
        or old.keys() != new.keys()
        or {name for name in old if old[name] != new[name]} != PROFILE_FILES
        or record
        != {
            "original_run_sha256": ORIGINAL_RUN,
            "original_adapter": old,
            "corrected_adapter": new,
        }
    ):
        raise ValueError("Checkpoint 4 resume provenance or approved profiling hashes differ")
    # The original digest remains the identity of every committed checkpoint.
    return saved


def get(channel):
    row = channel.receive()
    if row == {"error": "resource-ceiling"}:
        raise ResourceLimit
    check(isinstance(row, dict) and "error" not in row)
    return row


def profile_order(ordinal):
    start = ordinal % len(POLICIES)
    return POLICIES[start:] + POLICIES[:start]


def processed_batches(checkpoints, population):
    remaining = set(population.expected)
    for scope, (plan, keys) in population.expected.items():
        record = checkpoints.load("batch", scope)
        if record is None:
            continue
        check(record.keys() == {"scope", "plan", "cases", "order", "peak_bytes"})
        peak_value(record["peak_bytes"])
        check(record["scope"] == list(scope) and record["plan"] == plan and record["order"] == keys)
        check(record["cases"].keys() == set(keys))
        for key, case in record["cases"].items():
            check(
                case.keys() == {"meta", "history", "judged", "evidence"}
                and case["judged"].keys() == case["evidence"].keys() == set(POLICIES)
            )
            source, _, variant, strict = population.meta[key]
            check(
                case["meta"]["source"] == source
                and case["meta"]["strict"] is strict
                and case["meta"]["growth25000"] == (variant == "growth-25000")
            )
        remaining.remove(scope)
    return remaining


def peak_value(value):
    check(type(value) is int and value > 0)
    return guard_peak(value)


def panels(channel, checkpoints, population, pending):
    for scope, batch in population.batches(set(pending)):
        cases = list(batch)
        plan, ordered = population.expected[scope]
        check({case.key for case in cases} == set(ordered) and len(cases) == len(ordered))
        check(scope in pending and len({case.source for case in cases}) == 1)
        document = cases[0].source == "nolima"
        channel.send({"op": "batch", "document": document, "size": len(cases[-1].messages)})
        history = []
        result = {}
        batch_peak = 0
        for case in cases:
            check(len(case.messages) >= len(history) and case.messages[: len(history)] == history)
            projection = wire(case.messages, case.question)
            metadata = case.metadata()
            channel.send(
                {
                    "messages": projection["messages"][len(history) :],
                    "question": projection["question"],
                }
            )
            received = get(channel)
            check(received.keys() == {"outcomes", "peak_bytes"})
            batch_peak = max(batch_peak, peak_value(received["peak_bytes"]))
            check(received["outcomes"].keys() == set(POLICIES))
            estimates = {
                name: verified_evidence(row, case) for name, row in received["outcomes"].items()
            }
            # Fix all four deliveries before joining annotations.
            result[case.key] = {
                "meta": metadata,
                "history": hash_value(projection),
                "evidence": {n: delivery_hash(v) for n, v in estimates.items()},
                "judged": {
                    n: judge_delivery(v, case.messages, case.labels) for n, v in estimates.items()
                },
            }
            history = case.messages
        channel.send({"op": "close"})
        closed = get(channel)
        check(closed.keys() == {"state", "peak_bytes"} and closed["state"] == "closed")
        batch_peak = max(batch_peak, peak_value(closed["peak_bytes"]))
        checkpoints.save(
            "batch",
            scope,
            dict(scope=scope, plan=plan, order=ordered, cases=result, peak_bytes=batch_peak),
        )
        pending.remove(scope)
        if len(pending) % 100 == 0:
            total = len(population.expected)
            print(f"Checkpoint 4 committed {total - len(pending)} of {total} batches.", flush=True)
    check(not pending)
    channel.send({"op": "finished"})
    check(get(channel) == {"state": "finished"})


def delivery_hash(outcome):
    return hash_value({k: v for k, v in asdict(outcome).items() if k != "pipeline_ms"})


def profiles(checkpoints, population, scratch, measure=cold_process):
    external = {
        case.key: (case, ends, size)
        for case, ends, size in population.profile_cases(
            {key for key in population.profile if key not in population.builds}
        )
    }
    membership = {
        key: scope
        for scope, (_, keys) in population.expected.items()
        for key in keys
        if key in population.profile
    }
    count = len(list(checkpoints.root.glob("profile-*.json")))
    total = len(population.profile) * len(POLICIES)
    for ordinal, key in enumerate(population.profile):
        prepared = external.get(key)
        batch = checkpoints.load("batch", membership[key])
        check(batch is not None)
        baseline = batch["cases"][key]
        for offset, policy in enumerate(profile_order(ordinal), 1):
            if checkpoints.load("profile", [key, policy]) is not None:
                continue
            if prepared is None:
                case = population.builds[key]()
                prepared = case, (len(case.messages),), len(case.messages)
            source, ends, size = prepared
            projection = wire(source.messages, source.question)
            index = ordinal * len(POLICIES) + offset
            context = f"profile {index} ({policy}, {key})"
            try:
                if baseline["history"] != hash_value(projection):
                    raise ValueError("history fingerprint differs from panel")
                measurement = measure(
                    {
                        "document": source.source == "nolima",
                        "request": projection,
                        "policy": policy,
                        "ingest_ends": ends,
                        "store_size": size,
                    },
                    scratch,
                )
                if measurement.keys() != {"evidence", "milliseconds", "peak_bytes"}:
                    raise ValueError("invalid measurement fields")
                peak_value(measurement["peak_bytes"])
                if not positive(measurement["milliseconds"]):
                    raise ValueError("invalid preparation latency")
                outcome = verified_evidence(measurement["evidence"], source)
                if delivery_hash(outcome) != baseline["evidence"][policy]:
                    raise ValueError("returned evidence fingerprint differs from panel")
            except ResourceLimit:
                print(f"Checkpoint 4 {context} exceeded the engine RAM ceiling.", flush=True)
                raise
            except ValueError as error:
                raise ValueError(f"{context}: {error}") from error
            checkpoints.save(
                "profile",
                [key, policy],
                {
                    "history": baseline["history"],
                    "evidence": baseline["evidence"][policy],
                    "milliseconds": measurement["milliseconds"],
                    "peak_bytes": measurement["peak_bytes"],
                },
            )
            count += 1
            print(f"Checkpoint 4 committed {count} of {total} profile measurements.", flush=True)


def reduced(checkpoints, population):
    roster, judgments, measurements = {}, {}, {}
    checkpoint_paths = set()
    memberships = {}
    panel_peak = 0
    for scope, (_, keys) in population.expected.items():
        checkpoint_paths.add(checkpoints.path("batch", scope))
        data = checkpoints.load("batch", scope)
        check(data is not None)
        panel_peak = max(panel_peak, peak_value(data["peak_bytes"]))
        for key in keys:
            row = data["cases"][key]
            roster[key], judgments[key] = row["meta"], row["judged"]
            if key in population.profile:
                memberships[key] = row
    for key in population.profile:
        times, peaks = {}, []
        for name in POLICIES:
            checkpoint_paths.add(checkpoints.path("profile", [key, name]))
            row = checkpoints.load("profile", [key, name])
            check(
                row is not None
                and row["history"] == memberships[key]["history"]
                and row["evidence"] == memberships[key]["evidence"][name]
                and positive(row["milliseconds"])
            )
            times[name] = row["milliseconds"]
            peaks.append(peak_value(row["peak_bytes"]))
        measurements[key] = dict(milliseconds=times, peak_bytes=max(peaks))
    check(
        checkpoint_paths
        == set(checkpoints.root.glob("batch-*.json")) | set(checkpoints.root.glob("profile-*.json"))
    )
    check(
        Counter(m["source"] for m in roster.values())
        == Counter(m[0] for m in population.meta.values())
    )
    cases = sum(len(members) for _, members in population.expected.values())
    check(len(roster) == cases and len(measurements) == len(population.profile))
    aggregate, _ = aggregate_panel(roster, judgments.items(), population.profile, measurements)
    aggregate["scope"] = dict(
        cases=cases,
        batches=len(population.expected),
        outcomes=cases * len(POLICIES),
        profile=len(measurements) * len(POLICIES),
    )
    aggregate["panel_peak_bytes"] = panel_peak
    aggregate["evaluator_peak_bytes"] = psutil.Process().memory_info().peak_wset
    return aggregate


def evaluate(root, mode):
    manifest = root / "run.json"
    if mode == "run" and manifest.exists():
        raise ValueError("An independent run already exists. Use resume.")
    if mode == "resume" and not manifest.is_file():
        raise ValueError("No independent run has been started.")
    freeze, rules = preflight()
    population = Population(rules, freeze)
    check(hash_value(population.profile) == PROFILE)
    provenance = {
        "schema": "checkpoint4-local-evaluation-v1",
        "freeze_sha256": FREEZE,
        "approval_contract_sha256": APPROVAL,
        "historical_seal_sha256": rules["historical_seal_sha256"],
        "reconstructed_seal_sha256": rules["reconstructed_seal_sha256"],
        "closure_sha256": rules["closure_sha256"],
        "case_roster_sha256": rules["case_roster_sha256"],
        "profile_roster_sha256": PROFILE,
        "adapter": adapter_pins(),
    }
    profiling_adapter = provenance["adapter"]
    root.mkdir(parents=True, exist_ok=True)
    with locked(root):
        if mode == "run":
            if manifest.exists():
                raise ValueError("An independent run already exists. Use resume.")
            check(
                all(
                    path.name == "run.lock" or path.name.startswith(".pending-")
                    for path in root.iterdir()
                )
            )
            write_once(manifest, encode(provenance))
        else:
            provenance = resume_provenance(manifest.read_bytes(), provenance)

        checkpoints = Checkpoints(root, hash_value(provenance))
        if checkpoints.load("state", "resource-failed") is not None:
            raise ResourceLimit
        output = root / "aggregate.json"
        finished = checkpoints.load("state", "final")
        if finished is None:
            check(not output.exists())
            scratch = root / "scratch"
            scratch.mkdir(exist_ok=True)
            try:
                pending = processed_batches(checkpoints, population)
                if pending:
                    with panel(scratch) as channel:
                        panels(channel, checkpoints, population, pending)
                check(not processed_batches(checkpoints, population))
                profiles(checkpoints, population, scratch)
                finished = provenance | {"result": reduced(checkpoints, population)}
                if profiling_adapter != provenance["adapter"]:
                    finished["profiling_adapter"] = profiling_adapter
                checkpoints.save("state", "final", finished)
            except ResourceLimit:
                checkpoints.save("state", "resource-failed", True)
                raise

        if output.exists():
            check(output.read_bytes() == encode(finished))
        else:
            write_once(output, encode(finished))
        print(f"Checkpoint 4 finalized. Aggregate report: {output}")
