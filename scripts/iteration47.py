"""Replay archived Set A scoring and compare exact ties with joint selection."""

import argparse
import json
import sys
from collections import Counter
from pathlib import Path
from time import perf_counter

from iteration22_perf import compression, parity, timed
from iteration29_run import save, sha
from iteration46_run import Review, delivery, fallback_order
from iteration47_selection import coverage_selection

from llm_memory_lab.assembly import assemble_provenance
from llm_memory_lab.iteration8 import digest, read
from llm_memory_lab.iteration8_checkpoint3 import histories
from llm_memory_lab.iteration8_runner import open_store
from llm_memory_lab.iteration8_threshold_eval import distribution
from llm_memory_lab.iteration9 import read_control
from llm_memory_lab.iteration9_scoring import original_channels
from llm_memory_lab.iteration10 import load_inputs, require
from llm_memory_lab.iteration12 import char_measure
from llm_memory_lab.iteration13 import archive, pins
from llm_memory_lab.memory import assemble

OUT = Path("outputs/iteration47")
PRIOR = OUT.parent / "iteration46"
CAP = 6000
ARMS = ("compression", "standalone/ties", "message/ties", "joint")
PAIRS = [
    ("compression", "standalone/ties"),
    ("standalone/ties", "message/ties"),
    ("compression", "message/ties"),
    ("compression", "joint"),
]
MEASURED = ("groups", "direct", "support", "background", "irrelevant", "broken", "separate")


def freeze(registry):
    files = [
        PRIOR / name
        for name in ("protocol.json", "expansion.json", "expanded-summary.json", "summary.json")
    ]
    archive_files = (
        "iteration38/review.json",
        "iteration38/review-source.json",
        "iteration32/replay.json",
        "iteration41/expanded/update-semantic-review.json",
        "iteration41/completed/final-reserve.json",
        "iteration12/freeze.json",
        "iteration9/protocol.json",
        "iteration9/selection.json",
    )
    inputs = (
        files
        + [OUT.parent / name for name in archive_files]
        + [
            Path(name)
            for name in (
                "scripts/iteration47.py",
                "scripts/iteration47_selection.py",
                "scripts/iteration46_run.py",
                "scripts/iteration22_perf.py",
                "tests/fixtures/iteration21_annotations.json",
            )
        ]
    )
    source, contract, expanded, pilot = [read(p) for p in files]
    cases = contract["cases"]
    reserve = read(OUT.parent / "iteration41/completed/final-reserve.json")["components"]
    protected = set(reserve["set_a_components"])
    require(
        contract["pilot"] == pilot["protocol"] == digest(files[0]), "Iteration 46 pilot pin differs"
    )
    require(
        expanded["protocol"] == digest(files[1]) and contract["arm"] == "message/ties",
        "Iteration 46 expanded policy differs",
    )
    require(
        contract["registered"] == 6090 and len(cases) == expanded["evaluated"] == 6050,
        "Unexpected archived Set A scope",
    )
    require({c["id"] for c in cases} == expanded["case_receipts"].keys(), "Incomplete archive")
    units = registry["units"]
    for c in cases:
        unit = units[c["family"]]
        require(
            c["cluster"] == unit["cluster"]
            and c["cluster"] not in protected
            and unit["track"] == c["track"]
            and c["variant"] in unit["cases"],
            "Out-of-scope case in archived replay",
        )
    plan = {
        "cases": len(cases),
        "cap": CAP,
        "arms": list(ARMS),
        "comparisons": [list(p) for p in PAIRS],
        "inputs": {p.as_posix(): digest(p) for p in inputs},
        "selector": "Max-coverage over original text facets, provenance and local support",
        "selection_gate": "Zero required-group, reviewed-direct and essential-support loss; "
        "zero added dependency breaks. No automatic adoption.",
    }
    path = OUT / "protocol.json"
    if path.exists():
        require(read(path) == plan, "Iteration 47 inputs or protocol changed")
    else:
        save(path, plan)
    return cases, expanded, pilot, source, digest(path)


def read_exact(directory, key, digests):
    payload = (directory / f"{key}.json").read_bytes()
    require(sha(payload) == digests[key], f"Prior receipt changed: {key}")
    return json.loads(payload)


def compare(case, messages, question, labels, old, pilot, previous, calibration, ancestry, review):
    track, family, variant = (case[k] for k in ("track", "family", "variant"))
    _, trace = read_control(track, family, variant, previous["prior_criteria"])
    channels = original_channels(trace)
    reference = archive(track, family, variant, ancestry)
    start = perf_counter()
    with open_store(OUT, None, len(messages)) as store:
        store.ingest(messages)
        with store.snapshot() as db:
            bundles, pool, fused = compression(db, question, channels, calibration)
    baseline, baseline_time = timed(lambda: parity(bundles, pool, reference, question, labels))
    prepare_ms = (perf_counter() - start) * 1000 - baseline_time["ms"]
    reviewed = review.get(case, messages, labels)
    origin = delivery(baseline, labels, reviewed)
    require(
        origin == old["outcomes"]["compression"] and len(pool) == old["pool_count"],
        f"Compression archive parity differs: {case['id']}",
    )
    contextual = old["outcomes"]["message/ties"]
    require(
        contextual["chars"] <= CAP and set(contextual["original_ids"]) <= pool.keys(),
        "Archived contextual condition differs in scope",
    )
    standalone_time = None
    if pilot is not None:
        require(
            pilot["outcomes"]["compression"] == origin
            and pilot["outcomes"]["message/ties"] == contextual,
            "Pilot receipt parity differs",
        )
        standalone = pilot["outcomes"]["standalone/ties"]
        reused = "pilot"
    elif not old["fallback"]:
        # Both exact-tie arms return the same initial whole-bundle pass in this case.
        require(contextual == origin, "Contextual result changed without fallback")
        standalone = origin
        reused = "no_fallback_proof"
    else:
        measure = char_measure(question, pool)
        first = assemble(question, bundles, CAP, measure=measure)
        require(bool(first.omitted_ids), "Fallback status differs from archived receipt")
        by_seq = {k: source.sequence for k, source in pool.items()}

        def rank_ties():
            order = fallback_order(bundles, by_seq, fused, channels["semantic"], "ties")
            return assemble_provenance(
                question, bundles, CAP, baseline=first, measure=measure, fallback_priority=order
            )

        packed, standalone_time = timed(rank_ties)
        standalone = delivery(packed, labels, reviewed)
        reused = "archived_scores"
    # The experimental selector has no dependency on Labels or the reviewed annotations.
    (selected, decision), joint_time = timed(
        lambda: coverage_selection(
            question, bundles, pool, channels, fused, trace["anchors"], baseline, CAP
        )
    )
    require(
        selected.characters <= CAP
        and all(m.id in pool and m == pool[m.id].message for m in selected.evidence),
        "Selection changed source scope",
    )
    joint = delivery(selected, labels, reviewed)
    outcomes = dict(zip(ARMS, (origin, standalone, contextual, joint), strict=True))
    examples = {}
    for a, b in (PAIRS[1], PAIRS[3]):
        left, right = outcomes[a], outcomes[b]
        before, after = (set(r["original_ids"]) for r in (left, right))
        for direction, removed, new in [("loss", before, after), ("gain", after, before)]:
            first, last = (left, right) if direction == "loss" else (right, left)
            hits = set(first["groups"]) - set(last["groups"])
            dependent_it = set(first["support"]) - set(last["support"])
            changed = removed - new
            if not hits and not dependent_it and first["broken"] == last["broken"]:
                continue
            relevant = []
            for key in sorted(changed, key=lambda k: pool[k].sequence):
                message = pool[key].message
                if key in dependent_it or labels.hits(labels.support([message])) & hits:
                    relevant.append(
                        {
                            "role": message.role,
                            "text": message.text,
                            "id": key,
                            "registered_groups": sorted(
                                labels.hits(labels.support([message])) & hits
                            ),
                        }
                    )
            other = [pool[k].message for k in sorted(new - removed, key=lambda k: pool[k].sequence)]
            example = {
                "changed_required_groups": sorted(hits),
                "reviewed_support": sorted(dependent_it),
                "annotated_originals": relevant,
                "other_changed_originals": [
                    {"role": m.role, "text": m.text, "id": m.id} for m in other[:2]
                ],
                "dependency_breaks": right["broken"],
            }
            examples[f"{a}_to_{b}/{direction}"] = example
    return case | {
        "question": question.text,
        "label_groups": len(labels.groups),
        "outcomes": outcomes,
        "pool_count": len(pool),
        "standalone_source": reused,
        "decision": decision,
        "prepare_ms": prepare_ms,
        "baseline_time": baseline_time,
        "standalone_time": standalone_time,
        "joint_time": joint_time,
        "examples": examples,
    }


def replay(cases, expanded, pilot, registry, data, catalogue, previous, selection, pin):
    ancestry, _ = pins()
    calibration = selection["calibration"]["individual"]
    review = Review()
    receipts = OUT / "cases"
    receipts.mkdir(exist_ok=True)
    count = 0
    for track in ("convomem", "conversational", "synthetic"):
        pending = {}
        for case in cases:
            if case["track"] != track:
                continue
            path = receipts / f"{case['id']}.json"
            if path.exists():
                row = read(path)
                require(
                    row["protocol"] == pin and row["id"] == case["id"],
                    "Incompatible resume receipt",
                )
                count += 1
            else:
                pending[case["family"], case["variant"]] = case
        if not pending:
            continue
        for family, variant, messages, question, labels in histories(
            track, set(pending), data, catalogue
        ):
            case = pending.pop((family, variant))
            key = case["id"]
            prior = read_exact(PRIOR / "expanded-cases", key, expanded["case_receipts"])
            reused = (
                read_exact(PRIOR / "cases", key, pilot["case_receipts"])
                if key in pilot["case_receipts"]
                else None
            )
            row = compare(
                case,
                messages,
                question,
                labels,
                prior,
                reused,
                previous,
                calibration,
                ancestry,
                review,
            )
            save(receipts / f"{key}.json", row | {"protocol": pin})
            count += 1
            if count % 100 == 0 or count == len(cases):
                print(f"Iteration 47 verified {count}/{len(cases)} cases", flush=True)
        require(not pending, f"Incomplete Set A source coverage: {track}")
    require(count == len(cases), "Incomplete evaluation")


def complete(row, arm):
    return bool(row["label_groups"]) and len(row["outcomes"][arm]["groups"]) == row["label_groups"]


def describe(rows):
    arms = {}
    for arm in ARMS:
        outcomes = [r["outcomes"][arm] for r in rows]
        arms[arm] = {
            "required_groups": sum(len(o["groups"]) for o in outcomes),
            "complete_questions": sum(complete(r, arm) for r in rows),
            "support": sum(len(o["support"]) for o in outcomes),
            "background": sum(len(o["background"]) for o in outcomes),
            "irrelevant": sum(len(o["irrelevant"]) for o in outcomes),
            "broken": sum(len(o["broken"]) for o in outcomes),
            "both_reviewed_states": sum(o["both_states"] for o in outcomes),
            "strict_activations": sum(
                r["strict"] and bool(r["outcomes"][arm]["original_ids"]) for r in rows
            ),
            "chars": distribution([o["chars"] for o in outcomes]),
        }
    paired = {}
    for a, b in PAIRS:
        count = Counter()
        for row in rows:
            left, right = (row["outcomes"][key] for key in (a, b))
            for key in MEASURED:
                before, after = (
                    {tuple(i) if isinstance(i, list) else i for i in r[key]} for r in (left, right)
                )
                count[f"{key}_gains"] += len(after - before)
                count[f"{key}_losses"] += len(before - after)
            count["complete_gains"] += complete(row, b) and not complete(row, a)
            count["complete_losses"] += complete(row, a) and not complete(row, b)
            count["different_original_context"] += left["original_ids"] != right["original_ids"]
            count["larger_context"] += right["chars"] > left["chars"]
            count["smaller_context"] += right["chars"] < left["chars"]
        paired[f"{a}_to_{b}"] = dict(count)
    timing = {}
    for key in ("baseline_time", "standalone_time", "joint_time"):
        values = [r[key] for r in rows if r[key] is not None]
        timing[key] = {
            metric: distribution([v[metric] for v in values])
            for metric in ("ms", "cpu_ms", "rss_bytes", "process_peak_bytes")
        }
    timing["archive_preparation_ms"] = distribution([r["prepare_ms"] for r in rows])
    return {
        "cases": len(rows),
        "family_components": len({r["cluster"] for r in rows}),
        "registered_groups": sum(r["label_groups"] for r in rows),
        "arms": arms,
        "paired": paired,
        "timing": timing,
        "standalone_sources": dict(Counter(r["standalone_source"] for r in rows)),
        "joint_decisions": dict(Counter(r["decision"]["choice"] for r in rows)),
    }


def report(cases, pin):
    receipts = OUT / "cases"
    rows = []
    hashes = {}
    for case in cases:
        key = case["id"]
        payload = (receipts / f"{key}.json").read_bytes()
        row = json.loads(payload)
        require(
            row["protocol"] == pin and row["id"] == key and set(row["outcomes"]) == set(ARMS),
            "Receipt is incomplete or has the wrong protocol",
        )
        hashes[key] = sha(payload)
        rows.append(row)
    strata = {"all": describe(rows)}
    for corpus in sorted({r["corpus"] for r in rows}):
        strata[corpus] = describe([r for r in rows if r["corpus"] == corpus])
    key = "compression_to_joint"
    result = strata["all"]["paired"][key]
    examples = {}
    for example in (
        "standalone/ties_to_message/ties/loss",
        "standalone/ties_to_message/ties/gain",
        "compression_to_joint/loss",
        "compression_to_joint/gain",
    ):
        examples[example] = []
        for corpus in ("lufy", "convomem", "rumba", "synthetic"):
            row = next(
                (r for r in rows if r["corpus"] == corpus and example in r["examples"]), None
            )
            if row:
                examples[example].append(
                    {
                        "id": row["id"],
                        "corpus": corpus,
                        "question": row["question"],
                        **row["examples"][example],
                    }
                )
    save(
        OUT / "summary.json",
        {
            "protocol": pin,
            "case_receipts": hashes,
            "strata": strata,
            "examples": examples,
            "eligible_for_adoption": not any(
                result[k]
                for k in ("groups_losses", "direct_losses", "support_losses", "broken_gains")
            ),
        },
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--report-only", action="store_true")
    args = parser.parse_args()
    OUT.mkdir(exist_ok=True)
    registry, data, catalogue, previous, selection = load_inputs()
    cases, expanded, pilot, _, pin = freeze(registry)
    if not args.report_only:
        replay(cases, expanded, pilot, registry, data, catalogue, previous, selection, pin)
    report(cases, pin)
    print(f"Iteration 47 complete: {len(cases)} paired cases.")


if __name__ == "__main__":
    try:
        main()
    except ValueError as error:
        sys.exit(str(error))
