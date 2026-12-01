"""Aggregate-only custodian orchestration. No legacy ciphertext is ever opened."""

import os
from collections import Counter
from dataclasses import asdict
from pathlib import Path

import psutil
from checkpoint4_run import check, connect, plain_path

from llm_memory_lab.checkpoint4_eval import POLICIES, aggregate_panel, judge_delivery

from .engine import ResourceLimit, guard_peak, positive, verified_evidence, wire
from .localio import Channel, Vault, digest, encode, hash_value, locked, offline, write_once
from .population import Population


def get(channel):
    row = channel.receive()
    if row == {"error": "resource-ceiling"}:
        raise ResourceLimit
    check(isinstance(row, dict) and "error" not in row)
    return row


def profile_order(ordinal):
    start = ordinal % len(POLICIES)
    return POLICIES[start:] + POLICIES[:start]


def processed_batches(vault, population):
    remaining = set(population.expected)
    for scope, (plan, keys) in population.expected.items():
        record = vault.load("batch", scope)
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


def panels(channel, vault, population, pending):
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
            # Authenticate and fix all four deliveries before joining private annotations.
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
        vault.save(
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


def profiles(channel, vault, population):
    external = {
        case.key: case
        for case in population.profile_cases(
            {key for key in population.profile if key not in population.builds}
        )
    }
    membership = {
        key: scope
        for scope, (_, keys) in population.expected.items()
        for key in keys
        if key in population.profile
    }
    for ordinal, key in enumerate(population.profile):
        source = external.get(key)
        batch = vault.load("batch", membership[key])
        check(batch is not None)
        baseline = batch["cases"][key]
        for policy in profile_order(ordinal):
            if vault.load("profile", [key, policy]) is not None:
                continue
            if source is None:
                source = population.builds[key]()
            projection = wire(source.messages, source.question)
            check(baseline["history"] == hash_value(projection))
            channel.send(
                {"document": source.source == "nolima", "request": projection, "policy": policy}
            )
            measurement = get(channel)
            check(measurement.keys() == {"evidence", "milliseconds", "peak_bytes"})
            peak_value(measurement["peak_bytes"])
            check(positive(measurement["milliseconds"]))
            outcome = verified_evidence(measurement["evidence"], source)
            check(delivery_hash(outcome) == baseline["evidence"][policy])
            vault.save(
                "profile",
                [key, policy],
                {
                    "history": baseline["history"],
                    "evidence": baseline["evidence"][policy],
                    "milliseconds": measurement["milliseconds"],
                    "peak_bytes": measurement["peak_bytes"],
                },
            )
    channel.send({"op": "finished"})
    check(get(channel) == {"state": "finished"})


def reduced(vault, population):
    roster, judgments, measurements = {}, {}, {}
    checkpoint_paths = set()
    memberships = {}
    panel_peak = 0
    for scope, (_, keys) in population.expected.items():
        checkpoint_paths.add(vault.path("batch", scope))
        data = vault.load("batch", scope)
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
            checkpoint_paths.add(vault.path("profile", [key, name]))
            row = vault.load("profile", [key, name])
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
        == set(vault.root.glob("batch-*.c4")) | set(vault.root.glob("profile-*.c4"))
    )
    check(
        Counter(m["source"] for m in roster.values())
        == Counter(m[0] for m in population.meta.values())
    )
    check(len(roster) * len(POLICIES) == 25828 and len(measurements) * len(POLICIES) == 88)
    aggregate, deltas = aggregate_panel(roster, judgments.items(), population.profile, measurements)
    previous = vault.load("private", "paired-deltas")
    if previous is None:
        vault.save("private", "paired-deltas", deltas)
    else:
        check(encode(deltas) == encode(previous))
    # Only release predeclared aggregate facets meeting the minimum cohort size.
    aggregate["totals"] = {
        name: values
        for name, values in aggregate["totals"].items()
        if min(row["cases"] for row in values.values()) >= 22
    }
    aggregate["scope"] = dict(cases=6457, batches=5406, outcomes=25828, profile=88)
    aggregate["panel_peak_bytes"] = panel_peak
    aggregate["custodian_peak_bytes"] = psutil.Process().memory_info().peak_wset
    return aggregate


def custody(args, spec, freeze, rules):
    os.chdir(plain_path(spec["source"]))
    check(spec["datasets_manifest_sha256"] == digest("docs/datasets.manifest.json"))
    if args.mode == "roster":
        check(
            input("Type PREPARE PROFILE ROSTER to inspect the opaque inventory: ")
            == "PREPARE PROFILE ROSTER"
        )
        population = Population(rules, freeze)
        print("Profile roster SHA-256", hash_value(population.profile))
        return

    check(
        input(f"Type AUTHORIZE ONCE {spec['run_id']} to start or resume: ")
        == f"AUTHORIZE ONCE {spec['run_id']}"
    )
    root = plain_path(spec["vault"])
    check(Path(root, "private.canary").is_file())
    vault = Vault(root, args.sha256)
    registry = plain_path(Path(os.environ["LOCALAPPDATA"]))
    registry = registry / "InfiniteMem-Checkpoint4"
    registry.mkdir(exist_ok=True)
    registry = plain_path(registry)
    with locked(registry), locked(root):
        receipt = registry / ("claimed-" + rules["case_roster_sha256"] + ".json")
        claim = {
            "approval": args.sha256,
            "run_id": spec["run_id"],
            "roster": rules["case_roster_sha256"],
        }
        if receipt.exists():
            check(receipt.read_bytes() == encode(claim))
        else:
            write_once(receipt, encode(claim))
        if vault.load("state", "resource-failed") is not None:
            raise ResourceLimit
        check(vault.load("state", "integrity-failed") is None)
        finished = vault.load("state", "final")
        if finished is not None:
            publish(root, finished)
            return
        population = Population(rules, freeze)
        check(spec["profile_sha256"] == hash_value(population.profile))
        offline()
        pending = processed_batches(vault, population)
        try:
            if pending:
                print("Waiting for the retrieval account's panel process.", flush=True)
                with connect(spec, "panel", server=True) as conn:
                    panels(Channel(conn), vault, population, pending)
            check(not processed_batches(vault, population))
            if any(
                vault.load("profile", [key, name]) is None
                for key in population.profile
                for name in POLICIES
            ):
                print("Waiting for the retrieval account's resource-profile process.", flush=True)
                with connect(spec, "profile", server=True) as conn:
                    profiles(Channel(conn), vault, population)
            aggregate = reduced(vault, population)
        except ResourceLimit:
            vault.save("state", "resource-failed", True)
            raise
        except ValueError:
            vault.save("state", "integrity-failed", True)
            raise
        final = {
            "run_manifest_sha256": args.sha256,
            "freeze_sha256": rules["freeze_sha256"],
            "historical_seal_sha256": rules["historical_seal_sha256"],
            "reconstructed_seal_sha256": rules["reconstructed_seal_sha256"],
            "closure_sha256": rules["closure_sha256"],
            "case_roster_sha256": rules["case_roster_sha256"],
            "profile_roster_sha256": spec["profile_sha256"],
            "result": aggregate,
        }
        vault.save("state", "final", final)
        publish(root, final)


def publish(path, value):
    output = path / "aggregate.json"
    if output.exists():
        check(output.read_bytes() == encode(value))
    else:
        write_once(output, encode(value))
    print("Checkpoint 4 finalized. Custodian may release aggregate.json.", flush=True)
