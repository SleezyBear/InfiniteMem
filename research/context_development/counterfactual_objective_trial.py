"""Compare one matched continuation pass with more weight on set-level errors."""

import argparse
from pathlib import Path
from time import perf_counter, process_time

import psutil

from research.context_selection.data import digest, read

from .counterfactual_data import DESTINATION, write_new
from .counterfactual_live import replay_saved_route
from .counterfactual_student import DirectNecessity, LinguisticBackbone
from .counterfactual_training import (
    Adam,
    FeatureCache,
    distinct_schedule,
    load_training_weights,
    planned_cases,
    save_weights,
    train_epoch,
)

TRIAL_ARMS = ("paired_control", "paired_worst_error")


def run(output, checkpoint, comparison, threads, *, factorial_against=None):
    previous_stage = checkpoint.parent
    if not (previous_stage.parent / "live-input-diagnostic.json").is_file():
        raise ValueError("Finish the matched training comparison before starting the trial")
    recorded = read(checkpoint)
    frozen = previous_stage / "frozen-fit-roster.json"
    run_plan = read(previous_stage.parent / "run-plan.json")
    comparison_data = read(comparison)
    if (
        comparison_data["direct_checkpoint_sha256"] != recorded["weights_sha256"]
        or comparison_data["roster_sha256"] != run_plan["development_sha256"]
    ):
        raise ValueError("The starting weights must match the recorded development comparison")

    prefix = DESTINATION / "curve-material-2000/requests-2000/frozen-fit-roster.json"
    core_path = DESTINATION / "fit.json"
    supplement_path = DESTINATION / "support-counterfactual-supplement.json"
    for path, key in (
        (core_path, "fit_sha256"), (supplement_path, "support_supplement_sha256"),
        (prefix, "prefix_roster_sha256"),
    ):
        if digest(path) != run_plan[key]:
            raise ValueError(f"Continuation input differs from the completed plan: {path}")
    core, supplement = read(core_path), read(supplement_path)
    ids = read(frozen)["ids"]
    rows, edges = distinct_schedule(
        planned_cases(core["cases"], core["pairs"]), core["pairs"], read(prefix)["ids"], supplement,
    )
    rows = rows[:len(ids)]
    if [row["case_id"] for row in rows] != ids:
        raise ValueError("The reconstructed fitting roster differs from the frozen roster")

    quarantine = previous_stage.parent / "fitting-label-quarantine-for-continuation.json"
    reviewed = read(quarantine)
    if reviewed["frozen_fit_roster_sha256"] != digest(frozen):
        raise ValueError("The quarantine belongs to a different fitting roster")
    excluded = {item["case_id"] for item in reviewed["excluded"]}
    if not excluded or excluded - set(ids):
        raise ValueError("The fitting exclusions do not match the frozen roster")
    rows = [row for row in rows if row["case_id"] not in excluded]
    fitting_ids = [row["case_id"] for row in rows]
    selected = {row["case_id"] for row in rows}
    edges = [edge for edge in edges if {edge["left"], edge["right"]} <= selected]

    if factorial_against:
        prior = read(factorial_against / "trial-plan.json")
        if (
            prior["checkpoint_sha256"] != digest(checkpoint) or prior["fitting_ids"] != fitting_ids
            or read(factorial_against / "live-input-diagnostic.json")["answering_calls"] != 0
        ):
            raise ValueError("The earlier control must use the same weights and fitting roster")
        focus = {"paired_required_only": ("required",), "paired_optional_only": ("optional",)}
    else:
        focus = {"paired_control": (), "paired_worst_error": ("required", "optional")}
    arms = tuple(focus)
    output.mkdir()
    backbone = LinguisticBackbone(threads=threads)
    cache = FeatureCache(
        backbone, output, min(512 * 2**20, psutil.virtual_memory().available // 2), use_disk=False,
    )
    models = {arm: DirectNecessity(backbone.gain) for arm in arms}
    for model in models.values():
        load_training_weights(checkpoint, "counterfactual", model)
    optimizers = {arm: Adam(model.weights) for arm, model in models.items()}
    here = Path(__file__).parent
    write_new(output / "trial-plan.json", {
        "scope": "One fitting pass from the same weights. No live policy changes.",
        "checkpoint_sha256": digest(checkpoint),
        "starting_student_sha256": recorded["weights_sha256"]["counterfactual"],
        "completed_comparison_sha256": digest(comparison),
        "parent_roster_sha256": digest(frozen),
        "excluded_supervision_sha256": digest(quarantine),
        "fitting_ids": fitting_ids,
        "previous_control_sha256": (
            digest(factorial_against / "live-input-diagnostic.json") if factorial_against else None
        ),
        "both_arms_use_paired_supervision": True,
        "both_optimizer_states_reset_after_roster_change": True,
        "worst_error_fraction": 0.5,
        "focused_groups": focus,
        "threads": threads,
        "code_sha256": {p: digest(here / p) for p in (
            Path(__file__).name, "counterfactual_training.py", "counterfactual_student.py",
        )},
        "answering_calls": 0,
    })
    started, cpu = perf_counter(), process_time()
    loss = train_epoch(
        cache, models, optimizers, rows, edges, recorded["epoch"] + 1,
        paired_arms=arms, focus_by_arm=focus,
    )
    seconds, cpu_seconds = perf_counter() - started, process_time() - cpu
    new_updates = {arm: opt.steps for arm, opt in optimizers.items()}
    prior_updates = recorded["cumulative_updates"]["counterfactual"]
    write_new(output / "epoch-01.json", {
        "epoch": 1,
        "distinct_trained_requests": len(rows),
        "optimization_updates": new_updates,
        "cumulative_updates": {arm: prior_updates + steps for arm, steps in new_updates.items()},
        "training_losses": loss,
        "wall_seconds": seconds,
        "cpu_seconds": cpu_seconds,
        "weights_sha256": {arm: save_weights(output / f"{arm}-epoch-01.npz", model)
                           for arm, model in models.items()},
        "optimizer_sha256": {arm: opt.save(output / f"{arm}-optimizer-01.npz")
                             for arm, opt in optimizers.items()},
        "answering_calls": 0,
    })
    del optimizers, models, cache, backbone
    replay_saved_route(output / "live-input-diagnostic.json", output, 1, threads=1, arms=arms)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--checkpoint", type=Path, required=True)
    parser.add_argument("--checkpoint-comparison", type=Path, required=True)
    parser.add_argument("--factorial-against", type=Path)
    parser.add_argument("--threads", type=int, default=4)
    args = parser.parse_args()
    run(
        args.output, args.checkpoint, args.checkpoint_comparison, args.threads,
        factorial_against=args.factorial_against,
    )
