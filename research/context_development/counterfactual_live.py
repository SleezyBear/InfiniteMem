"""Paired, research-only live comparison against the preserved selectors."""

import argparse
import sys
from collections import Counter, defaultdict
from importlib import import_module
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter, process_time

import numpy as np
import psutil

from llm_memory_lab.store import Message
from research.context_selection.data import digest, read

from .counterfactual_data import DESTINATION, EXPOSED, OUT, write_new
from .counterfactual_student import DirectNecessity, LinguisticBackbone
from .counterfactual_training import ARMS
from .necessity_dependencies import DependencyNecessityStudent
from .necessity_student import membership

CAPACITIES = ("characters", "matched-tokens")
SPAN_DIR = OUT / "necessity-witness-study"


def direct_context(logits, visible, frame, count, limit):
    if logits[0] >= 0:
        return frozenset()
    scored = [
        (index, score) for index, score in zip(visible, logits[1:], strict=True) if score >= 0
    ]
    chosen = frame.closure(index for index, _ in scored)
    if count(chosen) <= limit:
        return chosen
    # Use exact assembly costs and native reply closure only when the joint
    # admission output exceeds the allowance. No fillers or recall rescue.
    chosen = frozenset()
    for index, _ in sorted(scored, key=lambda row: (-row[1], row[0])):
        trial = chosen | frame.closure([index])
        if count(trial) <= limit:
            chosen = trial
    return chosen


def saved_stack():
    # The preserved evaluation script already defines the genuine shared
    # route, witness options, and frozen Compression settings.
    sys.path.insert(0, str(OUT.resolve()))
    sys.path.insert(0, str(Path("scripts").resolve()))
    witness = import_module("run-necessity-witness-study")
    live = witness.study.live
    ledger = read(SPAN_DIR / "fit.json")
    calibration = witness.attention.RETAINED / "calibration.npz"
    span = SPAN_DIR / "witnesses.npz"
    for path, expected in (
        (span, ledger["results"]["witnesses"]["checkpoint_sha256"]),
        (witness.ENCODER, ledger["original_encoder_sha256"]),
        (calibration, ledger["calibration_sha256"]),
    ):
        if digest(path) != expected:
            raise ValueError(f"Preserved span dependency differs: {path}")
    encoder = witness.attention.verify.CalibratedTokenEncoder(
        witness.study.read_calibration(calibration.parent), witness.ENCODER,
    )
    settings = live.load_settings(read(live.FREEZE))
    return live, encoder, DependencyNecessityStudent.load(span), settings


def ticket(case, allowance, capacity, baseline, encoder, models, *, deliver_arm=None):
    from .bounded_runtime import FastStockRuntime
    from .live_continuation import request_with_continuation
    from .semantic_features import LiveSemanticFeatures

    if deliver_arm is not None and deliver_arm not in models:
        raise ValueError("The live delivery arm has no loaded checkpoint")
    live, witness_encoder, witness, settings = baseline
    constructor, calibration, heads, weights = settings
    question = Message(**case["question"])
    originals = [Message(**m) for m in case["history"]]
    saved = {}
    with TemporaryDirectory(dir=DESTINATION) as directory:
        root = Path(directory)
        with FastStockRuntime(root / "history.sqlite3", token_capacity=capacity) as runtime:
            runtime.extend(originals)
            semantic = LiveSemanticFeatures(
                root / "semantic.npz", runtime.encoder.encoder, canonical_spans=True,
            )
            semantic.configure_live(semantic.dynamic_limit)

            def select(view, before, current, stock, routed, count, limit, prepared, removal):
                del removal
                frame = view.frame
                # Packet offers are needed to reproduce the historical
                # baseline only. The direct decisions receive the raw originals.
                proposals, positions, visible_originals = live.matrices(
                    view, before, current, stock, routed, count, limit, prepared,
                )
                visible = [frame.ids[m.id] for m in visible_originals]
                ids = [m.id for m in visible_originals]
                membership_options = membership(
                    [frozenset(positions[i] for i in packet) for packet in proposals], len(visible)
                )
                start = perf_counter()
                past_scores = witness.scores(
                    witness_encoder.encode(question, visible_originals), membership_options,
                )
                span = proposals[int(np.argmax(past_scores))]
                saved["source_span"] = [frame.history[i].id for i in sorted(span)]
                saved["span_wall_ms"] = (perf_counter() - start) * 1000
                saved["routed"] = ids
                saved["direct"] = {}
                saved["direct_scoring_cpu_ms"] = {}
                saved["direct_selected_before_capacity"] = {}
                saved["direct_logits"] = {}
                if not models:
                    return span
                shared_wall, shared_cpu = perf_counter(), process_time()
                features = encoder.features(question, visible_originals)
                saved["shared_feature_wall_ms"] = (perf_counter() - shared_wall) * 1000
                saved["shared_feature_cpu_ms"] = (process_time() - shared_cpu) * 1000
                delivered_choice = span
                for arm, model in models.items():
                    started = process_time()
                    logits, _ = model.forward(features)
                    choice = direct_context(logits, visible, frame, count, limit)
                    saved["direct_logits"][arm] = logits.tolist()
                    saved["direct_scoring_cpu_ms"][arm] = (process_time() - started) * 1000
                    saved["direct_selected_before_capacity"][arm] = (
                        [] if logits[0] >= 0 else [
                            mid for mid, value in zip(ids, logits[1:], strict=True) if value >= 0
                        ]
                    )
                    if count(choice) > limit or frame.closure(choice) != choice:
                        raise ValueError("Direct context violated native final assembly")
                    saved["direct"][arm] = [frame.history[i].id for i in sorted(choice)]
                    if arm == deliver_arm:
                        delivered_choice = choice
                return delivered_choice

            start = perf_counter()
            result, _ = request_with_continuation(
                runtime, question, constructor, calibration, capacity, semantic,
                heads, *weights, matched_tokens=allowance == "matched-tokens",
                complete_routed_semantic=True, routed_semantic_mode="fitted-reconciliation",
                packet_selector=select,
            )
            elapsed = perf_counter() - start
    if "direct" not in saved:
        saved.update(routed=[], direct=dict.fromkeys(models, []))
    span_selection = saved.pop("source_span", result["selected"])
    if deliver_arm is not None:
        if result["selected"] != saved["direct"][deliver_arm]:
            raise ValueError("The live runtime delivered a different set or order of originals")
        saved["delivered_arm"] = deliver_arm
        saved["delivered_originals"] = result["selected"]
    return {
        "case_id": case["case_id"],
        "arm": allowance,
        "joint_diagnostic_wall_ms": elapsed * 1000,
        "selections": saved.pop("direct") | {
            "source_span": span_selection,
            "compression": result["stock"],
        },
        **saved,
    }


def measure(result, refs, support, misleading, totals):
    selection = {name: set(ids) for name, ids in result["selections"].items()}
    complete = {name: any(ref <= selected for ref in refs) for name, selected in selection.items()}
    for name, chosen in selection.items():
        counts = totals[name]
        counts["cases"] += 1
        counts["exact"] += chosen in refs
        counts["complete"] += complete[name]
        counts["correct_empty"] += not chosen and set() in refs
        counts["false_empty"] += not chosen and set() not in refs
        counts["missing"] += min(len(ref - chosen) for ref in refs)
        counts["surplus"] += min(len(chosen - ref) for ref in refs)
        counts["missing_verified_support"] += len(support - chosen)
        counts["known_misleading_delivered"] += len(misleading & chosen)
        for rival in ("compression", "source_span"):
            counts[f"gains_against_{rival}"] += complete[name] and not complete[rival]
            counts[f"losses_against_{rival}"] += not complete[name] and complete[rival]
        logits = result.get("direct_logits", {}).get(name)
        if logits is not None and any(ref for ref in refs):
            ranking = [
                mid for mid, _ in sorted(
                    zip(result["routed"], logits[1:], strict=True), key=lambda item: -item[1]
                )
            ]
            # After delivery, verify whether the model separated the messages
            # even when its admission calibration returned the wrong set.
            counts["evaluator_only_exact_at_reference_count"] += any(
                set(ranking[:len(ref)]) == ref for ref in refs if ref
            )


def load_direct_models(stage, epoch, threads, quantized, *, arms=ARMS):
    receipt = read(stage / f"epoch-{epoch:02}.json")
    encoder = LinguisticBackbone(
        threads=threads, quantized=quantized,
        request_metadata=receipt.get("request_metadata", False),
    )
    models = {}
    for name in arms:
        weights = stage / f"{name}-epoch-{epoch:02}.npz"
        if digest(weights) != receipt["weights_sha256"][name]:
            raise ValueError("The direct-selector checkpoint differs")
        learner = DirectNecessity(encoder.gain)
        if receipt.get("terminal_finetuning"):
            learner.enable_terminal_finetuning()
        with np.load(weights, allow_pickle=False) as saved:
            if set(saved.files) != learner.weights.keys():
                raise ValueError("Unexpected direct-selector parameters")
            for key, value in learner.weights.items():
                if saved[key].shape != value.shape:
                    raise ValueError(f"Unexpected checkpoint shape for {key}")
                learner.weights[key] = saved[key]
        models[name] = learner
    return encoder, models, {name: receipt["weights_sha256"][name] for name in arms}


def evaluate(
    path, stage, epoch, population, count=None, threads=1, quantized=False, *, deliver_arm=None,
    arms=ARMS,
):
    if path.exists():
        raise FileExistsError(path)
    if population == "exposed":
        roster = EXPOSED
        expected = read(SPAN_DIR / "development-witnesses.json")["roster_sha256"]
    elif population == "additional-confirmation":
        roster = DESTINATION / "additional-natural-history-confirmation.json"
        expected = read(DESTINATION / "additional-confirmation-receipt.json")["roster_sha256"]
    else:
        roster = DESTINATION / f"sgd-natural-history-{population}.json"
        expected = read(DESTINATION / "sgd-receipt.json")[population + "_sha256"]
    if digest(roster) != expected:
        raise ValueError("The evaluation roster changed")
    cases = read(roster)["cases"]
    if count is not None:
        cases = cases[:count]
    encoder, models, weights = (None, {}, {})
    if stage:
        encoder, models, weights = load_direct_models(stage, epoch, threads, quantized, arms=arms)
    baseline = saved_stack()
    from research.context_repair.tools.count_only_qwen import DEFAULT, CountOnlyCapacity

    capacity = CountOnlyCapacity(DEFAULT.with_name("qwen-count-only-mapped"))
    totals = {arm: defaultdict(Counter) for arm in CAPACITIES}
    history = {arm: defaultdict(Counter) for arm in CAPACITIES}
    saved = []
    audit = Counter()
    begun = perf_counter()
    for i, case in enumerate(cases, 1):
        for arm in CAPACITIES:
            outcome = ticket(
                case, arm, capacity, baseline, encoder, models, deliver_arm=deliver_arm,
            )
            refs = [set(item) for item in case["accepted_selections"]]
            support = set(case.get("supporting_originals", []))
            misleading = set(case["verified_distractors"])
            routed = set(outcome["routed"])
            covered = any(ref <= routed for ref in refs)
            outcome["routed_reference_complete"] = covered
            audit[arm + ":routed_reference_complete"] += covered
            measure(outcome, refs, support, misleading, totals[arm])
            if case["status"] != "no_history_needed":
                measure(outcome, refs, support, misleading, history[arm])
            saved.append(outcome)
        if i == 1 or i % 10 == 0:
            print(f"Live comparison {i}/{len(cases)}", flush=True)
    process = psutil.Process()
    memory = process.memory_info()
    write_new(path, {
        "population": population,
        "backbone_sha256": encoder.source_sha256 if encoder else None,
        "direct_checkpoint_sha256": weights,
        "preserved_span_sha256": digest(SPAN_DIR / "witnesses.npz"),
        "roster_sha256": expected,
        "results": totals,
        "history_results": history,
        "route_coverage": audit,
        "records": saved,
        "elapsed_seconds": perf_counter() - begun,
        "joint_comparison_peak_bytes": getattr(memory, "peak_wset", memory.rss),
        "resource_scope": "All comparison models loaded; separate deployment profile pending",
        "live_delivered_selector": deliver_arm or "source_span",
        "answering_calls": 0,
    })


def replay_saved_route(path, stage, epoch, threads, population="development", *, arms=ARMS,
                       load_models=None):
    """Score the identical recorded live inputs without rerunning reference models."""
    sys.path.insert(0, str(Path("scripts").resolve()))
    from research.context_repair.runtime import source_map
    from research.context_repair.tools.count_only_qwen import DEFAULT, CountOnlyCapacity
    from research.context_selection_phase2.model import CAP, DIM, Frame

    if path.exists():
        raise FileExistsError(path)
    exposed = population == "exposed"
    if exposed:
        baseline, source = SPAN_DIR / "development-witnesses.json", EXPOSED
    elif population == "topical-development":
        directory = DESTINATION / "diverse-scale-v3"
        baseline = directory / "topical-live-development.json"
        source = directory / "topical-development.json"
    elif population == "authored-development":
        directory = DESTINATION / "diverse-scale-v3" / "source-verified-v4"
        baseline = directory / "authored-live-development.json"
        source = directory / "authored-development.json"
    elif population == "published-request-development":
        directory = DESTINATION / "diverse-scale-v3" / "source-verified-v4" / "request-first"
        baseline = directory / "published-request-live-development.json"
        source = directory / "published-request-development.json"
    elif population == "fresh-open-development":
        directory = DESTINATION / "diverse-scale-v3" / "source-verified-v4" / "request-first"
        baseline = directory / "fresh-open-live-development.json"
        source = directory / "fresh-open-development.json"
    elif population == "independent-natural-development":
        root = DESTINATION / "diverse-scale-v3" / "source-verified-v4"
        directory = root / "request-first" / "request-scope"
        baseline = directory / "independent-natural-live-development.json"
        source = directory / "independent-natural-development.json"
    else:
        baseline = DESTINATION / "live-development-baselines.json"
        source = DESTINATION / "sgd-natural-history-development.json"
    reference = read(baseline)
    if reference["roster_sha256"] != digest(source) or (
        not exposed and reference["population"] != population
    ):
        raise ValueError("The saved live inputs belong to a different cohort")
    pinned_span = (
        read(SPAN_DIR / "fit.json")["results"]["witnesses"]["checkpoint_sha256"]
        if exposed else reference["preserved_span_sha256"]
    )
    if pinned_span != digest(SPAN_DIR / "witnesses.npz"):
        raise ValueError("The preserved source-span weights differ")
    roster = read(source)["cases"]
    required_keys = {(case["case_id"], arm) for case in roster for arm in CAPACITIES}
    recorded = {
        (row["case_id"], row["arm"]): (
            row | {"selections": {
                "source_span": row["selected"], "compression": row["compression"],
            }}
            if exposed else row
        )
        for row in reference["records"]
    }
    if recorded.keys() != required_keys or len(recorded) != len(reference["records"]):
        raise ValueError("The captured runtime did not cover the full cohort")
    loader = load_models or load_direct_models
    encoder, models, weights = loader(stage, epoch, threads, quantized=False, arms=arms)
    capacity = CountOnlyCapacity(DEFAULT.with_name("qwen-count-only-mapped"))
    totals = {arm: defaultdict(Counter) for arm in CAPACITIES}
    history_totals = {arm: defaultdict(Counter) for arm in CAPACITIES}
    outputs = []
    start = perf_counter()
    for case in roster:
        message_by_id = {m["id"]: Message(**m) for m in case["history"]}
        if any(m.reply_to is not None for m in message_by_id.values()):
            raise ValueError("The older receipt omits full reply-closure frames")
        question = Message(**case["question"])
        by_view = {}
        for arm in CAPACITIES:
            prior = recorded[case["case_id"], arm]
            routed = tuple(prior["routed"])
            history = [message_by_id[mid] for mid in routed]
            # Frame only supplies the original price and closure. The model
            # reads the identical original text and metadata from the live input.
            frame = Frame(question, history, np.zeros((len(routed), DIM)), np.zeros((1, DIM)), [])
            count, limit = frame.price, CAP
            if arm == "matched-tokens":
                token_meter = capacity.meter(question, source_map(frame))

                def count(indices):
                    return token_meter.count(frame.history[i].id for i in indices)

                limit = capacity.limit
            if routed not in by_view:
                features = encoder.features(question, history)
                by_view[routed] = {
                    name: model.forward(features)[0] for name, model in models.items()
                }
            logits = by_view[routed]
            positions = list(range(len(routed)))
            selections = {
                name: [routed[i] for i in sorted(
                    direct_context(scores, positions, frame, count, limit)
                )]
                for name, scores in logits.items()
            }
            result = {
                "case_id": case["case_id"],
                "arm": arm,
                "routed": list(routed),
                "selections": prior["selections"] | selections,
                "direct_logits": {name: scores.tolist() for name, scores in logits.items()},
            }
            refs = [set(ref) for ref in case["accepted_selections"]]
            measure(
                result, refs, set(case.get("supporting_originals", [])),
                set(case["verified_distractors"]), totals[arm],
            )
            if case["status"] != "no_history_needed":
                measure(
                    result, refs, set(case.get("supporting_originals", [])),
                    set(case["verified_distractors"]), history_totals[arm],
                )
            outputs.append(result)
    # Verify that every archived comparator result remains exact on the same
    # roster, using the same scoring code as the direct outputs.
    for arm in CAPACITIES:
        if exposed:
            original = reference["results"][arm]
            current = totals[arm]["source_span"]
            if (current["exact"], history_totals[arm]["source_span"]["complete"]) != (
                original["exact"], original["complete"],
            ):
                raise ValueError("The exposed replay changed a preserved span score")
            continue
        for name in ("compression", "source_span"):
            if totals[arm][name] != reference["results"][arm][name]:
                raise ValueError("The paired replay changed a measured baseline")
    write_new(path, {
        "scope": "identical saved live inputs with native capacity checks, no latency comparison",
        "population": population,
        "baseline_sha256": digest(baseline),
        "direct_checkpoint_sha256": weights,
        "roster_sha256": digest(source),
        "backbone_sha256": encoder.source_sha256,
        "results": totals,
        "history_results": history_totals,
        "records": outputs,
        "elapsed_seconds": perf_counter() - start,
        "answering_calls": 0,
    })
    print({arm: {name: dict(row) for name, row in vals.items()} for arm, vals in totals.items()},
          flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--stage", type=Path)
    parser.add_argument("--epoch", type=int)
    parser.add_argument("--baseline-only", action="store_true")
    parser.add_argument("--saved-route", action="store_true")
    parser.add_argument("--arm", action="append", help="Load a named scorer from the checkpoint")
    parser.add_argument(
        "--deliver-arm", help="Deliver this loaded student through live final assembly",
    )
    parser.add_argument(
        "--population",
        choices=("development", "confirmation", "additional-confirmation", "exposed",
                 "topical-development", "authored-development", "published-request-development",
                 "fresh-open-development", "independent-natural-development"),
        default="development",
    )
    parser.add_argument("--count", type=int)
    parser.add_argument("--threads", type=int, default=1)
    parser.add_argument("--quantized", action="store_true")
    args = parser.parse_args()
    replayable = {"development", "exposed", "topical-development", "authored-development",
                  "published-request-development", "fresh-open-development",
                  "independent-natural-development"}
    if args.saved_route and (
        args.baseline_only or args.population not in replayable
        or args.count or args.quantized or args.deliver_arm
    ):
        parser.error("Saved-route replay requires a whole archived cohort and the float model")
    if args.baseline_only and (args.stage is not None or args.epoch is not None):
        parser.error("A baseline-only run cannot load direct checkpoints")
    if args.baseline_only and args.deliver_arm:
        parser.error("A baseline-only run cannot deliver a student checkpoint")
    if args.population in replayable - {"development", "exposed"} and not args.saved_route:
        parser.error("Use saved-route mode for this registered live-input cohort")
    if not args.baseline_only and (args.stage is None or args.epoch is None):
        parser.error("Provide the direct checkpoint stage and epoch")
    arms = tuple(args.arm) if args.arm else ARMS
    if args.deliver_arm and args.deliver_arm not in arms:
        parser.error("The delivered arm must be among the requested checkpoint scorers")
    if args.saved_route:
        replay_saved_route(args.output, args.stage, args.epoch, args.threads, args.population,
                           arms=arms)
    else:
        evaluate(args.output, args.stage, args.epoch, args.population,
                 args.count, args.threads, args.quantized, deliver_arm=args.deliver_arm, arms=arms)
