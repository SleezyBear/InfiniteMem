"""Validate Iteration 55 receipts and aggregate paired outcomes."""

from collections import Counter, defaultdict
from pathlib import Path

from iteration29_run import save
from iteration53_report import dist, set_for

from llm_memory_lab.iteration8 import digest, read
from llm_memory_lab.iteration10 import require

OUT = Path("outputs/iteration55")
ARMS = "ABCD"
MEASURES = ("groups", "direct", "support", "background", "irrelevant", "broken", "reply_breaks")


class Summary:
    def __init__(self):
        self.totals = Counter()
        self.counts = defaultdict(Counter)
        self.timings = defaultdict(list)
        self.routes = defaultdict(Counter)

    def add(self, case):
        self.totals["cases"] += 1
        self.totals[case["origins"]] += 1
        self.totals["with_official_evidence"] += bool(case["groups"])
        self.totals["strict_no_memory"] += case["strict"]
        for field in ("retrieval_ms", "wire_ms", "peak_working_set_bytes"):
            if field in case:
                self.timings[field].append(case[field])
        for name, arm in case["arms"].items():
            count = self.counts[name]
            count["baseline_originals_lost"] += len(
                set(case["arms"]["A"]["original_ids"]) - set(arm["original_ids"])
            )
            count["originals"] += len(arm["original_ids"])
            count["complete"] += case["groups"] > 0 and len(arm["groups"]) == case["groups"]
            count["attributed_cases"] += bool(arm["attributed_turns"])
            count["attributed_turns"] += arm["attributed_turns"]
            count["strict_context"] += case["strict"] and bool(arm["original_ids"])
            count["strict_extra_originals_vs_A"] += (
                (len(arm["original_ids"]) - len(case["arms"]["A"]["original_ids"]))
                if case["strict"]
                else 0
            )
            if case["strict"]:
                self.timings[f"{name}/strict_chars"].append(arm["chars"])
            for field in MEASURES:
                current = set_for(arm, field)
                count[field] += len(current)
                for compare in ("A", "B", "C"):
                    old = set_for(case["arms"][compare], field)
                    count[f"{field}_gain_vs_{compare}"] += len(current - old)
                    count[f"{field}_loss_vs_{compare}"] += len(old - current)
            for compare in ("A", "B", "C"):
                old = case["arms"][compare]
                was_complete = case["groups"] > 0 and len(old["groups"]) == case["groups"]
                complete = case["groups"] > 0 and len(arm["groups"]) == case["groups"]
                count[f"complete_gain_vs_{compare}"] += complete and not was_complete
                count[f"complete_loss_vs_{compare}"] += was_complete and not complete
                count[f"added_vs_{compare}"] += len(
                    set(arm["original_ids"]) - set(old["original_ids"])
                )
                count[f"removed_vs_{compare}"] += len(
                    set(old["original_ids"]) - set(arm["original_ids"])
                )
            for field in (
                "chars",
                "original_text_chars",
                "serialization_chars",
                "utf8_bytes",
                "minilm_wire_tokens",
                "selection_ms",
                "serialize_verify_ms",
            ):
                if field in arm:
                    self.timings[f"{name}/{field}"].append(arm[field])
            self.routes[name].update(case["irrelevant_by_route"].get(name, {}))

    def finish(self):
        return {
            "population": dict(self.totals),
            "arms": {k: dict(v) for k, v in self.counts.items()},
            "measurements": {k: dist(v) for k, v in self.timings.items()},
            "sample_counts": {k: len(v) for k, v in self.timings.items()},
            "irrelevant_addition_routes": {k: dict(v) for k, v in self.routes.items()},
        }


def run():
    manifest = read(OUT / "full-complete.json")
    require(manifest["protocol"] == digest(OUT / "protocol.json"), "Protocol differs")
    phases = defaultdict(Summary)
    groups = defaultdict(Counter)
    coverage = {}
    examples = []
    failures = []
    for location in (OUT / "cases").glob("*.json"):
        r = read(location)
        require(
            r["protocol"] == manifest["protocol"] and r["id"] == location.stem, "Unexpected receipt"
        )
        coverage[r["id"]] = digest(location)
        strata = {"all", r["corpus"], "authored" if r["track"] == "synthetic" else "natural"}
        if r["history"] >= 25000:
            strata.add("25k")
        elif r["history"] >= 2500:
            strata.add("2.5k")
        if r["fold"] == "validation" and r["track"] != "synthetic":
            strata.add("natural_validation")
        if r["crowding"]:
            strata.add("diagnosed_questions")
        for tag in strata:
            phases[tag].add(r)
        for mid, original in r["crowding"].items():
            for arm in ("C", "D"):
                details = original["arms"][arm]
                if details["delivered"]:
                    groups[arm]["recovered"] += 1
                    groups[arm]["recovered_with_verified_support"] += (
                        bool(original["known_support"]) and not details["support_missing"]
                    )
                    groups[arm]["recovered_missing_verified_support"] += bool(
                        details["support_missing"]
                    )
                    groups[arm][
                        "recovered_without_additional_verified_support_requirement"
                    ] += not original["known_support"]
                else:
                    groups[arm][details["remaining_failure"]["classification"]] += 1
            failures.append({"case": r["id"], "id": mid, **original})
        if r["origins"] == "replayed":
            b, c = [r["arms"][k] for k in "BC"]
            if (
                set(b["groups"]) != set(c["groups"])
                or set(b["support"]) != set(c["support"])
                or set(b["background"]) != set(c["background"])
            ):
                examples.append(
                    {
                        "id": r["id"],
                        "corpus": r["corpus"],
                        "B_groups": b["groups"],
                        "C_groups": c["groups"],
                        "B_support": b["support"],
                        "C_support": c["support"],
                        "B_background": b["background"],
                        "C_background": c["background"],
                        "B_originals_only": sorted(set(b["original_ids"]) - set(c["original_ids"])),
                        "C_originals_only": sorted(set(c["original_ids"]) - set(b["original_ids"])),
                    }
                )
    require(len(coverage) == manifest["cases"] == 4916 and len(failures) == 46, "Coverage differs")
    require(
        not any(phases["all"].counts[k]["baseline_originals_lost"] for k in ARMS),
        "Baseline ownership differs",
    )
    save(
        OUT / "summary.json",
        {
            "protocol": manifest["protocol"],
            "receipts": coverage,
            "strata": {k: v.finish() for k, v in phases.items()},
            "crowding_counts": {k: dict(v) for k, v in groups.items()},
            "changed_evidence": examples,
        },
    )
    save(
        OUT / "crowding-ledger.json",
        {"originals": sorted(failures, key=lambda v: (v["case"], v["id"]))},
    )


if __name__ == "__main__":
    run()
