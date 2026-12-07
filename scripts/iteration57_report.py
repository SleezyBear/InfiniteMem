"""Verify scoped Iteration 57 receipts and produce paired score and delivery metrics."""

from collections import Counter, defaultdict

from iteration29_run import save
from iteration53_report import dist, set_for
from iteration57 import OUT, P56, PRIMARY

from llm_memory_lab.iteration8 import digest, read
from llm_memory_lab.iteration10 import require

TRACKED = ("groups", "direct", "support", "background", "irrelevant", "broken", "reply_breaks")


class Aggregate:
    def __init__(self):
        self.cases = set()
        self.families = set()
        self.totals = defaultdict(Counter)
        self.times = defaultdict(list)
        self.target_counts = defaultdict(Counter)
        self.examples = []

    def count(self, r):
        self.cases.add(r["id"])
        self.families.add(r["cluster"])
        arms = r["arms"]
        baseline = arms["compression"]
        compact = arms["compact"]
        for key in (
            "retrieval_preparation_ms",
            "score_and_lexical_preparation_ms",
            "combined_priority_ms",
            "reference_packing_ms",
            "peak_bytes",
        ):
            if key in r:
                self.times[key].append(r[key])
        for name, outcome in arms.items():
            totals = self.totals[name]
            groups = set(outcome["groups"])
            complete = r["label_groups"] > 0 and len(groups) == r["label_groups"]
            totals["labeled_questions"] += r["label_groups"] > 0
            totals["complete"] += complete
            totals["chars"] += outcome["chars"]
            totals["original_text_chars"] += outcome["original_text_chars"]
            totals["originals"] += len(outcome["original_ids"])
            totals["protected_baseline_originals_lost"] += len(
                set(baseline["original_ids"]) - set(outcome["original_ids"])
            )
            for field in (
                "chars",
                "minilm_wire_tokens",
                "selection_ms",
                "serialize_verify_ms",
                "original_text_chars",
            ):
                if field in outcome:
                    self.times[f"{name}/{field}"].append(outcome[field])
            for field in TRACKED:
                ids = set_for(outcome, field)
                totals[field] += len(ids)
                for label, ref in (("compact", compact), ("compression", baseline)):
                    previous = set_for(ref, field)
                    totals[f"{field}_gain_vs_{label}"] += len(ids - previous)
                    totals[f"{field}_loss_vs_{label}"] += len(previous - ids)
            for label, ref in (("compact", compact), ("compression", baseline)):
                prior = r["label_groups"] > 0 and len(ref["groups"]) == r["label_groups"]
                totals[f"complete_gain_vs_{label}"] += complete and not prior
                totals[f"complete_loss_vs_{label}"] += prior and not complete
            totals.update(r["reviewed_pairwise"].get(name, {}))
        catalog = {t["original"]: t for t in r.get("target_definitions", [])}
        for name, details in r["targets"].items():
            for item in details:
                source = catalog[item["original"]]
                cohort = (
                    "direct"
                    if source["classification"] == "earlier_direct_crowding"
                    else "optional"
                )
                current = self.target_counts[name]
                current[f"{cohort}_total"] += 1
                current[f"{cohort}_delivered"] += item["delivered"]
                current[f"{cohort}_delivered_missing_verified_support"] += item[
                    "delivered"
                ] and bool(item["missing_verified_support"])
                current[f"{cohort}_ahead_of_prior_decisive_rival"] += (
                    item["ahead_of_decisive_rival"] is True
                )
                if source["no_shared_raw_signal_favored_target"] and cohort == "direct":
                    current["no_shared_signal_total"] += 1
                    current["no_shared_signal_delivered"] += item["delivered"]
        notable = {}
        for name in PRIMARY:
            if name not in arms:
                continue
            outcome = arms[name]
            values = {}
            for field in ("groups", "support", "background", "broken"):
                new, old = set_for(outcome, field), set_for(compact, field)
                if old != new:
                    values[field] = {"gains": sorted(new - old), "losses": sorted(old - new)}
            if values:
                notable[name] = values
        if notable:
            self.examples.append(
                {"id": r["id"], "changes": notable, "originals": r["changed_reviewed_originals"]}
            )

    def report(self):
        return {
            "cases": len(self.cases),
            "families": len(self.families),
            "arms": {
                k: dict(v) | {"groups_per_1000_characters": 1000 * v["groups"] / v["chars"]}
                for k, v in self.totals.items()
            },
            "resources": {k: dist(v) for k, v in self.times.items()},
            "sample_counts": {k: len(v) for k, v in self.times.items()},
            "target_results": {k: dict(v) for k, v in self.target_counts.items()},
            "changed_cases": self.examples,
        }


def gate(reports):
    decisions = {}
    for name in PRIMARY:
        stages = {}
        for part in ("development", "validation"):
            current = reports[part]["arms"][name]
            failures = []
            if not current["groups_gain_vs_compact"]:
                failures.append("no registered evidence gain")
            for key in ("groups", "direct", "support", "background"):
                if current[f"{key}_loss_vs_compact"]:
                    failures.append(f"{key} loss vs compact")
            for key in ("broken", "reply_breaks"):
                if current[f"{key}_gain_vs_compact"]:
                    failures.append(f"new {key} vs compact")
            if current["protected_baseline_originals_lost"]:
                failures.append("Compression original omitted")
            stages[part] = failures
        decisions[name] = stages
    return {
        "qualifying": [name for name, v in decisions.items() if not any(v.values())],
        "failure_criteria": decisions,
    }


def excerpt(value, limit=110):
    text = " ".join(value.split()).replace("|", "\\|")
    return text if len(text) <= limit else text[:limit].rstrip() + "…"


def target_ledger(locked, prior):
    table = [
        "# Iteration 57 — All 33 diagnosed originals",
        "",
        "Cells give delivery and original seed rank. A dash indicates an optional-only "
        "source. The exact prior decisive-rival rank and known support are in the JSON receipts.",
        "",
        "| Case | Question | Required original | Compression / compact | B plateau | "
        "C lexical | D combined | Raw cosine | Exact fused ties |",
        "| --- | --- | --- | --- | --- | --- | --- | --- | --- |",
    ]
    count = 0
    details = []
    for case in prior["cases"]:
        r = locked[case["case"]]
        by_id = {m["id"]: m for m in case["candidates"]}
        for target in r["target_definitions"]:
            key = target["original"]
            original = by_id[key]
            results = {
                name: next(x for x in vals if x["original"] == key)
                for name, vals in r["targets"].items()
            }
            cells = []
            for arm in ("compression", "compact", *PRIMARY, "E_raw_cosine", "E_exact_fused_ties"):
                outcome = results[arm]
                delivered = "Yes" if outcome["delivered"] else "No"
                suffix = "*" if outcome["delivered"] and outcome["missing_verified_support"] else ""
                cells.append(f"{delivered}{suffix} ({outcome['seed_rank'] or '—'})")
            table.append(
                f"| {r['id'][:8]}/{original['sequence']} | {excerpt(case['question'])} | "
                f"{excerpt(original['text'])} | {cells[0]} / {cells[1]} | "
                + " | ".join(cells[2:])
                + " |"
            )
            count += 1
            details.append(
                {
                    "case": r["id"],
                    "question": case["question"],
                    "original": original["text"],
                    "target": target,
                    "outcomes": results,
                }
            )
    require(count == 33, "Target output incomplete")
    table += ["", "An asterisk marks a delivered target that still lacks known support."]
    (OUT / "target-results.md").write_text("\n".join(table) + "\n", encoding="utf-8")
    save(OUT / "target-results.json", {"originals": details})


def main():
    plan = read(OUT / "protocol.json")
    pin = digest(OUT / "protocol.json")
    reports = {}
    phases = ("diagnostic", "development", "validation")
    certified = {k: read(OUT / f"{k}-complete.json") for k in phases}
    require(all(v["protocol"] == pin for v in certified.values()), "Replay markers differ")
    reports, locked, receipts = defaultdict(Aggregate), {}, {}
    for file in (OUT / "cases").glob("*.json"):
        r = read(file)
        require(
            r["protocol"] == pin
            and r["id"] == file.stem
            and plan["partitions"][r["id"]] == r["phase"],
            "Receipt does not match frozen evaluation",
        )
        locked[r["id"]] = r
        receipts[r["id"]] = digest(file)
        reports[r["phase"]].count(r)
        reports[f"{r['phase']}/{r['corpus']}"].count(r)
    for name, prior in certified.items():
        require(len(reports[name].cases) == prior["cases"], "Missing question receipt")
    result = {k: v.report() for k, v in reports.items()}
    qualified = gate(result)
    save(OUT / "qualification.json", {"protocol": pin, **qualified})
    if (OUT / "full-complete.json").exists():
        finish = read(OUT / "full-complete.json")
        require(
            finish["protocol"] == pin and finish["arms"] == qualified["qualifying"],
            "Full-run gate differs",
        )
        expanded = defaultdict(Aggregate)
        for path in (OUT / "expansion-cases").glob("*.json"):
            r = read(path)
            require(r["protocol"] == pin, "Expanded receipt differs")
            expanded["all"].count(r)
            expanded[r["corpus"]].count(r)
        require(len(expanded["all"].cases) == finish["cases"], "Expansion coverage differs")
        result.update({f"full/{k}": v.report() for k, v in expanded.items()})
    save(
        OUT / "summary.json",
        {"protocol": pin, "receipts": receipts, "results": result, "qualification": qualified},
    )
    target_ledger(locked, read(P56 / "scoring-ledger.json"))
    print("Verified all measured arms and the expansion gate.", flush=True)


if __name__ == "__main__":
    main()
