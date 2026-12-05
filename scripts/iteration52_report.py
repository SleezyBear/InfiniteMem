"""Summarize frozen case receipts and the archived identity-support cost audit."""

import statistics
from collections import Counter
from math import ceil

from iteration29_run import save
from iteration52 import ARMS, O45, OUT, PRIOR, read_exact
from iteration52_selection import render

from llm_memory_lab.iteration8 import digest, read
from llm_memory_lab.iteration10 import require
from llm_memory_lab.memory import Source
from llm_memory_lab.store import Message

ITEMS = ("groups", "direct", "support", "background", "irrelevant", "broken", "broken_replies")


def distribution(values):
    values = sorted(values)
    if not values:
        return None
    return {
        "median": statistics.median(values),
        "p95": values[ceil(0.95 * len(values)) - 1],
        "max": values[-1],
    }


def summary(rows):
    results = {}
    for arm in ARMS:
        changes = {k: [0, 0] for k in (*ITEMS, "complete")}
        total = Counter()
        baseline_sizes, sizes, overhead, timings, peaks = [], [], [], [], []
        for row in rows:
            a = row["arms"]["A"]
            v = row["arms"][arm]
            for metric in ITEMS:
                old, new = (
                    {tuple(i) if isinstance(i, list) else i for i in source[metric]}
                    for source in (a, v)
                )
                changes[metric][0] += len(new - old)
                changes[metric][1] += len(old - new)
                total[metric] += len(new)
            if row["label_groups"]:
                ca = len(a["groups"]) == row["label_groups"]
                cv = len(v["groups"]) == row["label_groups"]
                changes["complete"][0] += cv and not ca
                changes["complete"][1] += ca and not cv
                total["complete"] += cv
                total["required_cases"] += 1
            else:
                total["no_registered_group_cases"] += 1
                total["no_registered_group_with_context"] += bool(v["original_ids"])
            total["receipt_reuses"] += v["answer"] is not None
            total["originals"] += len(v["original_ids"])
            total["metadata_cases"] += bool(v["named_originals"])
            total["metadata_originals"] += v["named_originals"]
            total["attributed_required_users"] += len(v["attributed_required_users"])
            total["required_user_attribution_cases"] += bool(v["attributed_required_users"])
            total["changed_original_sets"] += a["original_ids"] != v["original_ids"]
            total["metadata_overflow"] += row["metadata_overflow"]
            total["cases_with_added_identity_original"] += any(
                kind == "identity" and state == "placed"
                for _, kind, state, _ in row["details"][arm]["decisions"]
            )
            for _, kind, state, _ in row["details"][arm]["decisions"]:
                total[f"{kind}_{state}"] += 1
            baseline_sizes.append(a["chars"])
            sizes.append(v["chars"])
            overhead.append(v["chars"] - a["chars"])
            timing = row["details"][arm]["time"]
            prep_ms = timing["ms"]
            if arm == "D":
                prep_ms += row["details"]["B"]["time"]["ms"]
            timings.append(prep_ms)
            peaks.append(timing["process_peak_bytes"])
        results[arm] = {
            "totals": dict(total),
            "gains_then_losses": changes,
            "chars": distribution(sizes),
            "extra_chars_vs_A": distribution(overhead),
            "extra_chars_on_changed_cases": distribution(x for x in overhead if x),
            "assembly_A_or_additional_arm_ms": distribution(timings),
            "evaluator_peak_bytes": max(peaks),
        }
    return {
        "cases": len(rows),
        "families": len({r["cluster"] for r in rows}),
        "archive_discovery_and_scratch_index_ms": distribution(row["discovery_ms"] for row in rows),
        "arms": results,
    }


def identity_cost(rows, originals):
    cases = []
    for receipt in rows:
        audit = receipt["forensic"]
        if not audit:
            continue
        source = originals[receipt["iteration45_id"]]
        messages = {k: Message(**v) for k, v in source["messages"].items()}
        q = Message(**source["question"])
        # All compared originals are intact and rendered in source chronology.
        chronology = list(messages)
        needed = set(source["arms"]["necessary"])
        base = {k: Source(i, messages[k]) for i, k in enumerate(chronology) if k in needed}
        bare_chars = render(q, base, {})[1]
        witnesses = []
        for k in audit["compression_identity_witnesses"]:
            witness = base | {k: Source(chronology.index(k), messages[k])}
            witnesses.append((render(q, witness, {})[1], k))
        witness_chars, identity = min(witnesses)
        metadata_chars = audit["necessary_with_metadata"]["chars"]
        cases.append(
            {
                "id": receipt["iteration45_id"],
                "question": receipt["question"],
                "bare_chars": bare_chars,
                "bare_plus_verified_metadata_chars": metadata_chars,
                "bare_plus_shortest_verified_original_witness_chars": witness_chars,
                "compression_chars": receipt["arms"]["A"]["chars"],
                "witness_original": messages[identity].text,
                "witness_role": messages[identity].role,
            }
        )
    require(len(cases) == 15, "Missing forensic cases")
    return {
        "cases": cases,
        "bare": distribution(c["bare_chars"] for c in cases),
        "bare_plus_metadata": distribution(c["bare_plus_verified_metadata_chars"] for c in cases),
        "bare_plus_original_identity_witness": distribution(
            c["bare_plus_shortest_verified_original_witness_chars"] for c in cases
        ),
        "chars_saved_metadata_vs_witness": distribution(
            c["bare_plus_shortest_verified_original_witness_chars"]
            - c["bare_plus_verified_metadata_chars"]
            for c in cases
        ),
        "compression_context": distribution(c["compression_chars"] for c in cases),
    }


def main():
    protocol = OUT / "protocol.json"
    pin = digest(protocol)
    roster = read(protocol)["case_roster"]
    strata = read(OUT / "attribution-strata.json")["strata"]
    original = {r["id"]: r for r in read(O45 / "inputs.json")}
    new = {p.stem: p for p in (OUT / "cases").glob("*.json")}
    files = read(OUT / "applicable-run.json")["receipts"]
    prior = read(PRIOR / "summary.json")["case_receipts"]
    metrics, equivalence = {}, Counter()
    rows = []
    for case in roster:
        k = case["id"]
        if k not in new:
            require(case["corpus"] != "lufy", "Missing applicable replay")
            old = read_exact(PRIOR / "cases", k, prior)["outcomes"]["compression"]
            require(old["chars"] <= 6000, "Archived Compression context exceeded allowance")
            equivalence[case["corpus"]] += 1
            continue
        row = read_exact(OUT / "cases", k, files) if k in files else read(new[k])
        require(row["protocol"] == pin and row["id"] == k, "Mismatched experiment receipt")
        rows.append(row)
    categories = {
        "all_measured": rows,
        "iteration45_actual": [r for r in rows if r["iteration45_id"] is not None],
        "lufy": [r for r in rows if r["corpus"] == "lufy"],
        "rumba": [r for r in rows if r["corpus"] == "rumba"],
        "convomem": [r for r in rows if r["corpus"] == "convomem"],
        "forensic": [r for r in rows if r["forensic"] is not None],
    }
    for name in set(strata.values()):
        categories[name] = [r for r in rows if strata.get(r["id"]) == name]
    for name, population in categories.items():
        metrics[name] = summary(population)
    save(
        OUT / "summary.json",
        {
            "protocol": pin,
            "receipt_sha256": {k: digest(p) for k, p in new.items()},
            "strata": metrics,
            "forensic_cost": identity_cost(rows, original),
            "B_archive_equivalence_without_names": dict(equivalence),
            "C_and_D_equivalence_outside_measured_cases": "not assessed",
            "inference_requests": 0,
            "new_answer_quality_results": 0,
        },
    )


if __name__ == "__main__":
    main()
