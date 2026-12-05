"""Consolidate verified Iteration 53 receipt and message-capacity measurements."""

from collections import Counter, defaultdict
from math import ceil
from statistics import correlation, median

from iteration29_run import save
from iteration53 import O52, OUT
from iteration53_evidence import read_corrected

from llm_memory_lab.iteration8 import digest, read
from llm_memory_lab.iteration10 import require

ARMS = "ABCDE"
FIELDS = ("groups", "direct", "support", "background", "irrelevant", "broken", "reply_breaks")


def dist(values):
    sorted_values = sorted(values)
    if not sorted_values:
        return None
    return {
        "median": median(sorted_values),
        "p95": sorted_values[ceil(0.95 * len(sorted_values)) - 1],
        "max": sorted_values[-1],
    }


def set_for(v, metric):
    return {tuple(x) if isinstance(x, list) else x for x in v[metric]}


def difference(a, b):
    return len(b - a), len(a - b)


class Summary:
    def __init__(self):
        self.population = Counter()
        self.arm = defaultdict(Counter)
        self.samples = defaultdict(list)
        self.partition = defaultdict(list)

    def add(self, row):
        self.population["cases"] += 1
        self.population["questions_with_groups"] += bool(row["labels"])
        self.population["maximum_history"] = max(
            row["history_messages"], self.population["maximum_history"]
        )
        self.population["maximum_pool"] = max(
            row["candidate_count"], self.population["maximum_pool"]
        )
        self.samples["replay_ms"].append(row["retrieval_replay_ms"])
        self.samples["wire_init_ms"].append(row["wire_init_ms"])
        self.samples["peak_working_set"].append(row["process_peak_bytes"])
        for field, size in row["partition"].items():
            self.partition[field].append(size)
        a = row["arms"]["A"]
        for name in ARMS:
            b = row["arms"][name]
            count = self.arm[name]
            for field in FIELDS:
                old, new = set_for(a, field), set_for(b, field)
                up, down = difference(old, new)
                count[field] += len(new)
                count[field + "_gained"] += up
                count[field + "_lost"] += down
            complete = bool(row["labels"]) and len(b["groups"]) == row["labels"]
            was_complete = bool(row["labels"]) and len(a["groups"]) == row["labels"]
            count["complete"] += complete
            count["complete_up"] += complete and not was_complete
            count["complete_down"] += was_complete and not complete
            count["no_group_with_context"] += not row["labels"] and bool(b["original_ids"])
            count["selected_messages"] += len(b["original_ids"])
            additions = set(b["original_ids"]) - set(a["original_ids"])
            count["added_messages"] += len(additions)
            labelled = set().union(
                *(set(b[x]) for x in ("direct", "support", "background", "irrelevant", "separate"))
            )
            count["added_outside_message_level_labels"] += len(additions - labelled)
            count["required_groups_gained_cases"] += bool(set(b["groups"]) - set(a["groups"]))
            count["metadata_turns"] += b["attributed_turns"]
            count["metadata_cases"] += bool(b["attributed_turns"])
            count["unit_offers"] += len(b.get("unit_additions", []))
            count["proof_same_as_d"] += b["original_ids"] == row["arms"]["D"]["original_ids"]
            count["compact_over_limit"] += bool(b.get("compact_exceeds_allowance"))
            count["both_states"] += b["both_states"]
            count["both_states_gained"] += b["both_states"] and not a["both_states"]
            count["both_states_lost"] += a["both_states"] and not b["both_states"]
            missing = [k for k, fits in row["missing_original_fit"].items() if fits]
            count["a_plus_single_fitting_but_omitted"] += len(set(missing) - set(b["original_ids"]))
            for field in (
                "chars",
                "original_text_chars",
                "serialization_chars",
                "minilm_wire_tokens",
                "selection_ms",
                "serialize_verify_ms",
                "utf8_bytes",
                "trace_map_bytes",
            ):
                if field in b:
                    self.samples[f"{name}/{field}"].append(b[field])
        old, new = row["arms"]["A"], row["arms"]["B"]
        self.samples["A_to_B_saved_chars"].append(old["chars"] - new["chars"])
        self.samples["A_to_B_saved_proxy_tokens"].append(
            old["minilm_wire_tokens"] - new["minilm_wire_tokens"]
        )

    def serialize(self):
        return {
            "population": dict(self.population),
            "partition": {k: dist(v) for k, v in self.partition.items()},
            "arms": {k: dict(v) for k, v in self.arm.items()},
            "measurements": {k: dist(v) for k, v in self.samples.items()},
        }


def audit_aggregate(audit):
    groups = defaultdict(list)
    for row in audit:
        groups["all"].append(row)
        groups[row["dataset"]].append(row)
        if row["history"] is not None:
            groups["1_to_250" if row["history"] <= 250 else "over_250"].append(row)
        else:
            groups["unrecorded_history"].append(row)
        if row.get("selection_audit"):
            groups["verified_selection"].append(row)
        if row.get("attribution_audit"):
            groups["attribution_failure"].append(row)
    output = {}
    for name, group in groups.items():
        output[name] = {
            "cases": len(group),
            "timings_and_sizes": {
                k: dist(row[k] for row in group)
                for k in (
                    "a_chars",
                    "b_chars",
                    "a_bytes",
                    "b_bytes",
                    "a_reference_prompt_chars",
                    "proxy_a_tokens",
                    "proxy_b_tokens",
                    "qwen_a_tokens",
                    "a_serialize_ms",
                    "b_serialize_ms",
                    "trace_map_bytes",
                )
            },
            "saved_chars": dist(row["a_chars"] - row["b_chars"] for row in group),
            "overhead_percent_A": dist(
                100 * (row["a_chars"] - row["partition"]["original_text"]) / row["a_chars"]
                for row in group
            ),
            "partition": {
                k: dist(x["partition"].get(k, 0) for x in group) for k in audit[0]["partition"]
            },
            "qwen_A_character_correlation": (
                correlation([r["a_chars"] for r in group], [r["qwen_a_tokens"] for r in group])
                if len({r["a_chars"] for r in group}) > 1
                and len({r["qwen_a_tokens"] for r in group}) > 1
                else None
            ),
        }
    return output


def main():
    paths = {name: OUT / f"{name}-complete.json" for name in ("natural", "synthetic")}
    complete = {name: read(p) for name, p in paths.items()}
    approved = {value["protocol"] for value in complete.values()}
    roster = read(O52 / "protocol.json")["case_roster"]
    expected = {r["id"]: r for r in roster}
    cases, cohorts, receipt_pins = Counter(), defaultdict(Summary), {}
    examples = {}
    attributed = defaultdict(Counter)
    corrections = read(OUT / "evidence-correction.json")["receipts"]
    scope = read(OUT / "attribution-scope-correction.json")
    for path in (OUT / "cases").glob("*.json"):
        row = read_corrected(path, corrections, scope)
        require(
            row["protocol"] in approved and path.stem == row["id"] and path.stem in expected,
            "Unexpected receipt provenance",
        )
        receipt_pins[path.stem] = digest(path)
        label = "synthetic" if row["track"] == "synthetic" else "natural"
        cases[label] += 1
        for name in {
            "all",
            label,
            row["corpus"],
            "25k"
            if row["history_messages"] >= 25000
            else "2.5k"
            if row["history_messages"] >= 2500
            else "over250"
            if row["history_messages"] > 250
            else "up_to250",
        }:
            cohorts[name].add(row)
        if label == "natural" and row["fold"] == "validation":
            cohorts["natural_frozen_validation"].add(row)
        for name in "CDE":
            a, b = (row["arms"][k] for k in ("A", name))
            gain = len(set(b["groups"]) - set(a["groups"]))
            if gain or b["both_states"] and not a["both_states"]:
                key = f"{row['corpus']}/{name}"
                item = {
                    "id": row["id"],
                    "question": row["question"],
                    "groups_gained": gain,
                    "before": a["groups"],
                    "after": b["groups"],
                    "history_messages": row["history_messages"],
                    "pool": row["candidate_count"],
                    "complete_before": len(a["groups"]) == row["labels"],
                    "complete_after": len(b["groups"]) == row["labels"],
                    "both_states_before": a["both_states"],
                    "both_states_after": b["both_states"],
                    "new_direct": {
                        mid: row["examples"][mid]
                        for mid in sorted(set(b["direct"]) - set(a["direct"]))
                        if mid in row["examples"]
                    },
                }
                old = examples.setdefault(key, [])
                old.append(item)
                old.sort(
                    key=lambda i: (i["both_states_after"], i["groups_gained"], i["pool"]),
                    reverse=True,
                )
                del old[3:]
        if row["corpus"] == "lufy":
            p52 = O52 / "cases" / path.name
            if p52.is_file():
                old = read(p52)
                for name in "CD":
                    missing = {
                        mid
                        for _, kind, state, mids in old["details"][name]["decisions"]
                        if kind == "identity" and state == "space"
                        for mid in mids
                    }
                    for arm in "CDE":
                        hit = missing & set(row["arms"][arm]["original_ids"])
                        attributed[name, arm]["old_witnesses"] += len(missing)
                        attributed[name, arm]["old_witnesses_delivered"] += len(hit)
                        attributed[name, arm]["cases_with_old_witnesses_delivered"] += bool(hit)
    require(
        cases == Counter({k: v["cases"] for k, v in complete.items()}),
        "One or more expected replay receipts are missing",
    )
    audit = read(OUT / "iteration45-audit.json")
    save(
        OUT / "summary.json",
        {
            "receipts": receipt_pins,
            "phases": complete,
            "permitted_registered": len(expected),
            "unreplayed_by_corpus": dict(
                Counter(x["corpus"] for k, x in expected.items() if k not in receipt_pins)
            ),
            "measurements": {k: v.serialize() for k, v in cohorts.items()},
            "iteration45": audit_aggregate(audit["cases"]),
            "recovery_examples": examples,
            "older_identity_witness_recovery": {
                "/".join(k): dict(v) for k, v in attributed.items()
            },
            "evidence_correction": digest(OUT / "evidence-correction.json"),
            "attribution_scope_correction": digest(OUT / "attribution-scope-correction.json"),
            "inference_calls": 0,
            "answer_verification_panel": digest(OUT / "answer-verification-panel.json"),
        },
    )


if __name__ == "__main__":
    main()
