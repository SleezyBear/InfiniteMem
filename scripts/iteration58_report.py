"""Summarize paired delivery outcomes and the frozen expansion gate."""

from collections import Counter, defaultdict

from iteration29_run import save
from iteration53_report import dist, set_for
from iteration58 import OUT

from llm_memory_lab.iteration8 import digest, read
from llm_memory_lab.iteration10 import require

FIELDS = ("groups", "direct", "support", "background", "irrelevant", "broken", "reply_breaks")
PAIRS = ("AB", "AC", "AD", "CD", "BD")


class Panel:
    def __init__(self):
        self.metrics = defaultdict(Counter)
        self.times = defaultdict(list)
        self.pairs = defaultdict(Counter)
        self.opportunities = defaultdict(Counter)
        self.targets = defaultdict(Counter)
        self.count = 0
        self.families = set()

    def add(self, row):
        self.count += 1
        self.families.add(row["cluster"])
        arms = row["arms"]
        for arm, result in arms.items():
            self.metrics[arm].update({k: len(result[k]) for k in FIELDS})
            self.metrics[arm]["complete"] += bool(
                row["labels"] and row["labels"] == len(result["groups"])
            )
            self.metrics[arm]["no_group_nonempty"] += (
                not row["labels"] and bool(result["original_ids"])
            )
            for key in ("chars", "utf8_bytes", "minilm_wire_tokens", "selection_ms"):
                if key in result:
                    self.times[f"{arm}/{key}"].append(result[key])
            self.metrics[arm]["compression_originals_lost"] += len(
                set(row["baseline"]["original_ids"]) - set(result["original_ids"])
            )
        for pair in PAIRS:
            left, right = (arms[k] for k in pair)
            for field in (*FIELDS, "original_ids"):
                old, new = set_for(left, field), set_for(right, field)
                self.pairs[pair][field + "_gain"] += len(new - old)
                self.pairs[pair][field + "_loss"] += len(old - new)
            count = row["labels"]
            past = bool(count and count == len(left["groups"]))
            now = bool(count and count == len(right["groups"]))
            self.pairs[pair]["complete_gain"] += now and not past
            self.pairs[pair]["complete_loss"] += past and not now
            if "selection_ms" in right:
                self.times[f"{pair}/paired_ms"].append(right["selection_ms"] - left["selection_ms"])
        if "peak_bytes" in row:
            self.times["peak_bytes"].append(row["peak_bytes"])
        for name, audit in row.get("audits", {}).items():
            counters = self.opportunities[name]
            for field in ("opportunities", "wasted"):
                counters[field] += audit[field]
                counters[field + "_cases"] += bool(audit[field])
            counters["wasted_recovered"] += len(audit["wasted_recovered"])
            for t in row["targets"]:
                subject = t["original"]
                kind = "direct" if t["classification"] == "earlier_direct_crowding" else "optional"
                counters[kind + "_wasted"] += subject in audit["wasted_ids"]
                counters[kind + "_recovered_of_wasted"] += subject in audit["wasted_recovered"]
        for t in row.get("targets", []):
            kind = "direct" if t["classification"] == "earlier_direct_crowding" else "optional"
            for name, result in arms.items():
                selected = set(result["original_ids"])
                self.targets[name][kind + "_total"] += 1
                self.targets[name][kind + "_delivered"] += t["original"] in selected
                self.targets[name][kind + "_delivered_without_support"] += (
                    t["original"] in selected and bool(set(t["known_support"]) - selected)
                )

    def report(self):
        return {
            "cases": self.count, "families": len(self.families),
            "arms": self.metrics, "pairs": self.pairs, "targets": self.targets,
            "opportunities": self.opportunities,
            "distributions": {k: dist(v) for k, v in self.times.items()},
        }


def main():
    pin = digest(OUT / "protocol.json")
    completed = read(OUT / "panel-complete.json")
    require(pin == completed["protocol"], "Panel protocol differs")
    full = OUT / "full-complete.json"
    files = read(full)["receipts"] if full.exists() else completed["receipts"]
    panels = defaultdict(Panel)
    cases = {}
    for case, checksum in files.items():
        path = OUT / "cases" / f"{case}.json"
        require(digest(path) == checksum, "Receipt differs")
        row = read(path)
        require(row["id"] == case and row["protocol"] == pin, "Invalid case receipt")
        cases[case] = row
        if case in completed["receipts"]:
            panels[row["phase"]].add(row)
            panels[f"{row['phase']}/{row['corpus']}"].add(row)
        if full.exists():
            panels["full"].add(row)
            panels[f"full/{row['corpus']}"].add(row)
    gate = defaultdict(list)
    for arm, matched in (("B", "AB"), ("D", "CD")):
        for phase in ("diagnostic", "development", "validation"):
            panel = panels[phase]
            for compare in sorted({"A" + arm, matched}):
                paired = panel.pairs[compare]
                if compare[0] == "A" and phase != "diagnostic" and not paired["groups_gain"]:
                    gate[arm].append(f"{phase}/{compare}: no registered gain")
                for key in ("groups", "direct", "support", "background"):
                    if paired[key + "_loss"]:
                        gate[arm].append(f"{phase}/{compare}: {key} loss")
                for key in ("broken", "reply_breaks"):
                    if paired[key + "_gain"]:
                        gate[arm].append(f"{phase}/{compare}: new {key}")
            if panel.metrics[arm]["compression_originals_lost"]:
                gate[arm].append(f"{phase}: lost Compression original")
    qualified = [a for a in "BD" if not gate[a]]
    save(OUT / "summary.json", {
        "protocol": pin,
        "panels": {k: p.report() for k, p in panels.items()},
        "gate": gate, "qualifying": qualified,
    })
    losses = [
        r for r in cases.values() if r["phase"] == "validation" and r["lost_groups_vs_A"]["C"]
    ]
    require(len(losses) == 2, "Expected exactly two prior validation loss cases")
    save(OUT / "registered-loss-audit.json", losses)
    print(f"Verified {len(cases)} cases. Qualified: {qualified}", flush=True)


if __name__ == "__main__":
    main()
