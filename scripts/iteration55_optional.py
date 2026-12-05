"""Measure the evidence carried by optional additions without changing packing."""

import argparse
from collections import Counter, defaultdict
from pathlib import Path

from iteration29_run import save
from iteration53 import O45, O52, historical_cases, key, labels_from

from llm_memory_lab.iteration8 import digest, read
from llm_memory_lab.iteration8_checkpoint3 import histories
from llm_memory_lab.iteration9 import read_control
from llm_memory_lab.iteration9_scoring import original_channels
from llm_memory_lab.iteration10 import load_inputs, require
from llm_memory_lab.iteration11_rules import compression_boundaries, original_admission
from llm_memory_lab.store import Message

OUT = Path("outputs/iteration55")


def protected_parents(retained, by_id, selected):
    protected = set()
    for mid in retained:
        parent = by_id[mid].reply_to
        while parent in selected and parent not in protected:
            protected.add(parent)
            parent = by_id[parent].reply_to
    return protected


def inspect(case, keywords, messages, labels, channels, calibration, totals):
    scores, order = original_admission(channels, calibration)
    k = compression_boundaries(channels, scores, order)["compression"]
    admission = {messages[i - 1].id for i in order[:k]}
    by_id = {m.id: m for m in messages}
    seq_by_id = {m.id: seq for seq, m in enumerate(messages, 1)}
    base = set(case["arms"]["A"]["original_ids"])
    for name in "BCD":
        arm = case["arms"][name]
        selected = set(arm["original_ids"])
        keep = selected & (base | admission)
        protected = protected_parents(keep, by_id, selected)
        optional = selected - keep - protected
        retained = selected - optional
        officially_covered = labels.hits(labels.support(by_id[mid] for mid in retained))
        require(officially_covered <= set(arm["groups"]), "Registered groups changed")
        current = totals[keywords][name]
        current["cases_examined"] += 1
        current["optional_originals"] += len(optional)
        current["optional_irrelevant"] += len(optional & set(arm["irrelevant"]))
        current["optional_required_originals"] += len(optional & set(arm["direct"]))
        current["optional_required_groups"] += len(set(arm["groups"]) - officially_covered)
        current["optional_essential_support"] += len(optional & set(arm["support"]))
        current["optional_useful_background"] += len(optional & set(arm["background"]))
        current["cases_losing_reviewed_support_after_optional_removal"] += bool(
            optional & set(arm["support"])
        )
        bad = (selected - base) & set(arm["irrelevant"])
        current["added_irrelevant_seeds_corroborated"] += sum(
            seq_by_id[mid] in channels["bm25"] and seq_by_id[mid] in channels["semantic"]
            for mid in (bad & admission)
        )
        current["added_irrelevant_eligible_seeds"] += len(bad & admission)
        current["added_irrelevant_native_parent_of_retained_seed_or_baseline"] += len(
            bad & protected
        )


def run():
    overall = read(OUT / "summary.json")
    rows = read(O52 / "protocol.json")["case_roster"]
    cards, _ = historical_cases(rows)
    _, data, catalogue, previous, selection = load_inputs()
    calibration = selection["calibration"]["individual"]
    totals = defaultdict(lambda: defaultdict(Counter))
    pending = {}
    refs = read(O45 / "analysis-source-evidence.json")
    for registered in rows:
        cid = registered["id"]
        if cid not in overall["receipts"]:
            continue
        path = OUT / "cases" / f"{cid}.json"
        require(digest(path) == overall["receipts"][cid], "Case hash differs")
        row = read(path)
        if row["origins"] != "replayed":
            continue
        if row["track"] == "synthetic":
            pending[key(registered)] = row
            continue
        card = cards[key(registered)]
        messages = [Message(**m) for m in card["turns"]]
        native = card["evaluation_only"]
        if any(isinstance(k, int) for group in native["groups"] for k in group):
            reference = refs[registered["iteration45_id"]]
            native = native | {"groups": [v["registered_units"] for v in reference["groups"]]}
        lab = labels_from(native)
        _, raw = read_control(
            row["track"], registered["family"], registered["variant"], previous["prior_criteria"]
        )
        inspect(row, row["corpus"], messages, lab, original_channels(raw), calibration, totals)
    for family, variant, messages, _, labels in histories(
        "synthetic", set(pending), data, catalogue
    ):
        row = pending.pop((family, variant))
        _, raw = read_control("synthetic", family, variant, previous["prior_criteria"])
        inspect(row, "synthetic", messages, labels, original_channels(raw), calibration, totals)
    require(not pending, "Diagnostic missed cases")
    save(
        OUT / "optional-removal-audit.json",
        {
            "method": "Post-hoc subtraction from completed contexts only. Protect A and every "
            "retained admitted seed plus its available exact reply parents. No repacking.",
            "corpora": {k: {arm: dict(v) for arm, v in case.items()} for k, case in totals.items()},
            "selection_policy_changed": False,
        },
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.parse_args()
    run()
