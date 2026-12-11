"""Isolate verified question wording while holding the supervision and routes fixed."""

import argparse
from collections import defaultdict
from pathlib import Path
from time import perf_counter, process_time, time_ns

import psutil

from research.context_selection.data import digest, read

from .counterfactual_data import key, write_new
from .counterfactual_live import replay_saved_route
from .counterfactual_recency_training import fitting_source
from .counterfactual_request_scope_data import OUT
from .counterfactual_request_scope_training import ARM, epoch_progress, schedule, scope_results
from .counterfactual_student import DirectNecessity, LinguisticBackbone
from .counterfactual_training import (
    Adam,
    FeatureCache,
    load_training_weights,
    material_signature,
    save_weights,
    train_epoch,
)
from .counterfactual_verified_scale import audited_pairs


def wording_roster(split):
    path = OUT / f"natural-wording-controlled-{split}.json"
    return fitting_source(path, path.with_name(path.stem + "-receipt.json"))


def cohort(saved_sources=None):
    rehearsal, links, _, sources = schedule(8200, saved_sources)
    paired, held = wording_roster("fit"), wording_roster("development")
    by_id = {row["case_id"]: row for row in rehearsal}
    reserved = {material_signature(row) for row in paired["cases"]}
    held_sessions = {sid for row in held["cases"] for sid in row["source_dialogues"]}
    if any(held_sessions.intersection(row["source_dialogues"]) for row in paired["cases"]):
        raise ValueError("A held conversation appeared in the fitting language pairs")
    eligible = {cid for cid, row in by_id.items()
                if material_signature(row) not in reserved
                and held_sessions.isdisjoint(row["source_dialogues"])}
    linked = defaultdict(list)
    for edge in links:
        if {edge["left"], edge["right"]} <= eligible:
            left = by_id[edge["left"]]
            if left.get("distinction") in {"request_conversation", "request_reply",
                                           "local_chat_fact", "explicit_cross_conversation_recall"}:
                group = "scope"
            elif left["source_service"] == "Topical-Chat human dialogue":
                group = "human_dialogue"
            else:
                group = "remaining_rehearsal"
            linked[group].append(edge)
    common = {}
    limits = {"scope": 100, "human_dialogue": 260, "remaining_rehearsal": 190}
    for group, maximum in limits.items():
        taken = 0
        for edge in sorted(linked[group], key=lambda row: key("wording-rehearsal", row["left"],
                                                             row["right"])):
            ends = edge["left"], edge["right"]
            if all(mid not in common for mid in ends):
                common.update((mid, by_id[mid]) for mid in ends)
                taken += 1
                if taken == maximum:
                    break
        if taken != maximum:
            raise ValueError(f"Insufficient verified rehearsal for {group}: {taken}")
    for filename in ("verbatim-followup-fit.json", "conversation-meaning-fit.json",
                     "meeting-scope-named-roles-fit.json", "meeting-scope-supplement-fit.json",
                     "historical-reply-dependencies-fit.json",
                     "historical-reply-supplement-fit.json"):
        part = OUT / filename
        if filename not in sources["additional_sources"]:
            continue
        verified = fitting_source(part, part.with_name(part.stem + "-receipt.json"))
        for row in verified["cases"]:
            if row["case_id"] in eligible:
                common[row["case_id"]] = row
    shared, _ = audited_pairs(list(common.values()), links)
    questions = {row["case_id"]: row["question"] for row in paired["cases"]}
    formal_questions = {edge["right"]: questions[edge["left"]] for edge in paired["pairs"]}
    control = [row | {"question": formal_questions[row["case_id"]]}
               if row["case_id"] in formal_questions else row for row in paired["cases"]]
    return list(common.values()), shared, paired, control, held, sources


def run(status, output, threads, *, compare_complete_context=False, compare_explicit_scope=False):
    plan = output / "run-plan.json"
    saved = read(plan) if plan.exists() else None
    rehearsal, links, paired, control, held, sources = cohort(
        saved["sources"]["additional_sources"] if saved else None,
    )
    materials = len(rehearsal) + len(paired["pairs"])
    scope_fit, scope_dev = None, None
    if compare_explicit_scope:
        for split in ("fit", "development"):
            path = OUT / f"explicit-entity-scope-{split}.json"
            cohort_data = fitting_source(path, path.with_name(path.stem + "-receipt.json"))
            if split == "fit":
                scope_fit = cohort_data
            else:
                scope_dev = cohort_data
        rehearsal.extend(scope_fit["cases"])
        links.extend(scope_fit["pairs"])
        held_sessions = {sid for row in scope_dev["cases"] for sid in row["source_dialogues"]}
        if any(held_sessions.intersection(row["source_dialogues"])
               for row in [*rehearsal, *paired["cases"]]):
            raise ValueError("A held explicit-scope conversation appeared in fitting")
    parent = read(status)
    spec = {"parent_sha256": digest(status), "request_metadata": parent["request_metadata"],
            "fit_sha256": digest(OUT / "natural-wording-controlled-fit.json"),
            "development_sha256": digest(OUT / "natural-wording-controlled-development.json"),
            "rehearsal_ids": [row["case_id"] for row in rehearsal], "sources": sources,
            "separate_verified_materials": materials,
            "paired_wording_repetitions": len(paired["pairs"]), "threads": threads,
            "answering_calls": 0}
    if compare_complete_context:
        spec["complete_context_comparison"] = True
    if compare_explicit_scope:
        spec["explicit_scope_fit_sha256"] = digest(OUT / "explicit-entity-scope-fit.json")
        spec["explicit_scope_dev_sha256"] = digest(OUT / "explicit-entity-scope-development.json")
        spec["explicit_scope_interventions"] = len(scope_fit["cases"])
    output.mkdir(exist_ok=True)
    if saved:
        if saved != spec:
            raise ValueError("The paired wording trial plan changed")
    else:
        write_new(plan, spec)
    encoder = LinguisticBackbone(threads=threads, request_metadata=spec["request_metadata"])
    cache = FeatureCache(encoder, output / "activations",
                         min(512 * 2**20, psutil.virtual_memory().available // 4), use_disk=False)
    edges = [*links, *paired["pairs"]]
    conditions = (("original-phrasing", control, ()), ("natural-phrasing", paired["cases"], ()))
    omitted_pairs = {}
    if compare_complete_context:
        conditions = (("existing-loss", paired["cases"], ()),
                      ("full-set", paired["cases"], (ARM,)))
    if compare_explicit_scope:
        conditions = (("unpaired", paired["cases"], ()), ("paired", paired["cases"], ()))
        omitted_pairs["unpaired"] = {ARM: {edge["type"] for edge in scope_fit["pairs"]}}
    for label, variants, complete_arms in conditions:
        directory = output / label
        directory.mkdir(exist_ok=True)
        receipt = directory / "epoch-01.json"
        model = DirectNecessity(encoder.gain)
        if not receipt.exists():
            load_training_weights(status, ARM, model)
            opt = Adam(model.weights)
            started, cpu = perf_counter(), process_time()
            seen, prior, checkpoint = epoch_progress(directory, 1, model, opt,
                                                     spec["request_metadata"])
            losses = train_epoch(
                cache, {ARM: model}, {ARM: opt}, rehearsal + variants, edges, 83,
                paired_arms=(ARM,), focus_by_arm={ARM: ("required", "optional")},
                complete_context_arms=complete_arms,
                excluded_pair_types=omitted_pairs.get(label),
                start_examples=seen, earlier_losses=prior, on_checkpoint=checkpoint,
            )
            weights = directory / f"{ARM}-epoch-01.npz"
            optimizer = directory / f"{ARM}-optimizer-01.npz"
            for path in (weights, optimizer):
                if path.exists():
                    path.rename(path.with_name(f"{path.name}.interrupted-{time_ns()}"))
            write_new(receipt, {
                "epoch": 1, "request_metadata": spec["request_metadata"],
                "weights_sha256": {ARM: save_weights(weights, model)},
                "optimizer_sha256": opt.save(optimizer),
                "optimization_updates": opt.steps,
                "cumulative_updates": {ARM: parent["cumulative_updates"][ARM] + opt.steps},
                "processed_inputs": len(rehearsal) + len(variants), "training_loss": losses,
                "wall_seconds": perf_counter() - started, "cpu_seconds": process_time() - cpu,
                "answering_calls": 0,
            })
        else:
            load_training_weights(receipt, ARM, model)
        test = directory / "wording-scope.json"
        if not test.exists():
            sample = [row | {"distinction": "held_wording_variation"} for row in held["cases"]]
            write_new(test, scope_results(encoder, model, sample, held["pairs"]))
        if scope_dev and not (directory / "explicit-scope.json").exists():
            write_new(directory / "explicit-scope.json",
                      scope_results(encoder, model, scope_dev["cases"], scope_dev["pairs"]))
        for board in ("independent-natural-development", "authored-development", "development",
                      "exposed", "published-request-development", "fresh-open-development"):
            target = directory / f"{board}.json"
            if not target.exists():
                replay_saved_route(target, directory, 1, 1, population=board, arms=(ARM,))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--parent", type=Path, default=OUT / "expanded/epoch-01.json")
    parser.add_argument("--output", type=Path, default=OUT / "wording-trial")
    parser.add_argument("--threads", type=int, default=4)
    choice = parser.add_mutually_exclusive_group()
    choice.add_argument("--compare-complete-context", action="store_true")
    choice.add_argument("--compare-explicit-scope", action="store_true")
    args = parser.parse_args()
    run(args.parent, args.output, args.threads,
        compare_complete_context=args.compare_complete_context,
        compare_explicit_scope=args.compare_explicit_scope)
