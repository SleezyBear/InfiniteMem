"""Set A calibration and replay using the frozen graph and assemblers."""

from collections import Counter, defaultdict
from time import perf_counter, process_time

from .assembly import available_sources
from .external import write_json
from .iteration8 import digest, read
from .iteration8_checkpoint3 import COMBINED, case_path, histories, metrics
from .iteration8_continue import arithmetic_representatives
from .iteration8_population import families
from .iteration8_runner import open_store
from .iteration8_threshold_eval import telemetry
from .iteration8_thresholds import expand
from .iteration9 import CONFIGS, TRACKS, fixed, pending_for, read_control, resource_report
from .iteration9_scoring import (
    BINS,
    PATHS,
    add_context,
    calibration_histogram,
    fit_monotone,
    independent,
    independent_curve,
    original_channels,
    reliability,
    unified,
    unified_curve,
)


def context_receipt(root, track, key, variant, signature, history):
    path = case_path(root / "context", track, key, variant)
    row = read(path)
    if (row["plan"], row["family"], row["variant"], row["history"]) != (
        signature,
        key,
        variant,
        history,
    ):
        raise ValueError(f"Context receipt differs from the frozen scope: {path}")
    return row


def positions(messages, labels):
    alternatives = defaultdict(list)
    for group, ids in enumerate(labels.groups):
        for identity in ids:
            alternatives[identity].append(group)
    groups = {}
    irrelevant = set()
    for seq, message in enumerate(messages, 1):
        identity = labels.sessions[message.id] if labels.sessions is not None else message.id
        if identity in alternatives:
            groups[seq] = alternatives[identity]
        if message.id in labels.irrelevant:
            irrelevant.add(seq)
    return groups, irrelevant


def structural_reach(db, count, groups, membership, cache):
    reached = [set() for _ in range(groups)]
    if not reached:
        return reached
    bundles, _ = expand(db, range(1, count + 1), False, cache)
    for bundle in bundles:
        seq = bundle.seed.sequence
        touched = set(membership.get(seq, ()))
        for link in bundle.expansions:
            touched.update(membership.get(link.source.sequence, ()))
        for group in touched:
            reached[group].add(seq)
    return reached


def compute_curves(original, context, reach, calibration, grid):
    return {
        "individual-independent": dict(independent_curve(original, reach, grid)),
        "context-independent": dict(independent_curve(context, reach, grid)),
        "individual-unified": dict(unified_curve(original, reach, calibration["individual"], grid)),
        "context-unified": dict(unified_curve(context, reach, calibration["context"], grid)),
    }


def for_pilot(previous, data, catalogue, protocol):
    for track in TRACKS:
        selected = {
            (key, variant)
            for key, variants in protocol["pilot"].items()
            if previous["units"][key]["track"] == track
            for variant in variants
        }
        for case in histories(track, selected, data, catalogue):
            yield track, case


def calibrate(root, previous, data, catalogue, protocol, signature):
    start, cpu = perf_counter(), process_time()
    grid = protocol["grid"] | {
        "fusion": [*protocol["grid"]["fusion"], "calibrated-weighted", "rank-weighted"]
    }
    amendment = fixed(
        root / "fusion-amendment.json",
        {
            "plan": signature,
            "grid": grid,
            "weights": "0.05 plus the development difference of mean calibrated scores by label",
            "missing": "Average only available channel votes. Maximum is an unweighted control.",
            "partition": "Identical pinned development cohorts for reliability and "
            "cutoff selection",
        },
    )
    histograms = {
        representation: {path: [[0.0, 0.0] for _ in range(BINS)] for path in PATHS}
        for representation in ("individual", "context")
    }
    for track, (key, variant, messages, _, labels) in for_pilot(
        previous, data, catalogue, protocol
    ):
        if track != "synthetic":
            continue
        _, trace = read_control(track, key, variant, protocol["prior_criteria"])
        context = context_receipt(root, track, key, variant, signature, len(messages))
        basic = original_channels(trace)
        positives, negatives = positions(messages, labels)
        for representation, channels in (
            ("individual", basic),
            ("context", add_context(basic, context)),
        ):
            calibration_histogram(channels, set(positives), negatives, histograms[representation])
    calibration = {
        name: {path: fit_monotone(bins) for path, bins in counts.items()}
        for name, counts in histograms.items()
    }
    for representation, coefficients in calibration.items():
        coefficients["weights"] = {
            path: reliability(histograms[representation][path], coefficients[path])
            for path in PATHS
        }
    totals = defaultdict(lambda: defaultdict(Counter))
    completed = 0
    for track, (key, variant, messages, _, labels) in for_pilot(
        previous, data, catalogue, protocol
    ):
        old, trace = read_control(track, key, variant, protocol["prior_criteria"])
        context = context_receipt(root, track, key, variant, signature, len(messages))
        basic = original_channels(trace)
        both = add_context(basic, context)
        membership, _ = positions(messages, labels)
        with open_store(root, None, len(messages)) as store:
            store.ingest(messages)
            with store.snapshot() as db:
                reach = structural_reach(db, len(messages), len(labels.groups), membership, {})
        curves = compute_curves(basic, both, reach, calibration, grid)
        corpus = previous["units"][key]["stratum"] if track == "conversational" else track
        control = old["policies"][COMBINED]
        for name, points in curves.items():
            for point, (seeds, hits) in points.items():
                for cohort in ("all", corpus):
                    totals[f"{name}/{cohort}"][point].update(
                        cases=1,
                        groups=len(reach),
                        hits=hits,
                        seeds=seeds,
                        control_seeds=control["seeds"],
                        omitted_positive_cases=int(hits < len(reach)),
                    )
        completed += 1
        if completed % 50 == 0:
            print(f"Calibrated {completed} development cases", flush=True)
    if completed != sum(map(len, protocol["pilot"].values())):
        raise ValueError("Development sample coverage differs.")
    choices = {}
    for name in CONFIGS[1:]:
        points = totals[f"{name}/all"]
        choices[name] = min(
            points,
            key=lambda p: (
                points[p]["groups"] - points[p]["hits"],
                points[p]["seeds"],
                points[p]["omitted_positive_cases"],
                p,
            ),
        )
    selection = {
        "plan": signature,
        "amendment": amendment,
        "grid": grid,
        "development_cases": completed,
        "histograms": histograms,
        "calibration": calibration,
        "choices": choices,
        "sweep": {key: dict(values) for key, values in totals.items()},
    }
    pin = fixed(root / "selection.json", selection)
    print(
        {
            "pin": pin,
            "selected": {
                name: (point, totals[f"{name}/all"][point]) for name, point in choices.items()
            },
        },
        flush=True,
    )
    resource_report(root, "calibration", completed, start, cpu)


def choose(name, basic, both, selection):
    point = selection["choices"][name].split("/")
    if name == "context-independent":
        return independent(both, *map(float, point))
    method, cutoff = point
    representation = "individual" if name == "individual-unified" else "context"
    return unified(
        basic if representation == "individual" else both,
        selection["calibration"][representation],
        method,
        float(cutoff),
    )


def summarize_result(question, bundles, labels, available, expansion_ms):
    original = {source.sequence: source for source in available_sources(bundles).values()}
    start, cpu = perf_counter(), process_time()
    evaluate, _ = metrics(question, bundles, original, labels)
    packing_time = {}
    result, _ = evaluate(
        witnesses=available is None or available <= 6000, packing_time=packing_time
    )
    result["evaluation"] = telemetry(start, cpu)
    result["packing"] = packing_time
    result["expansion"] = expansion_ms
    return result


def evaluate_case(
    root, track, key, variant, messages, question, labels, protocol, signature, selection
):
    old, trace = read_control(track, key, variant, protocol["prior_criteria"])
    if old["history"] != len(messages) or old["groups"] != len(labels.groups):
        raise ValueError("Archived history or annotations differ.")
    context = context_receipt(root, track, key, variant, signature, len(messages))
    basic = original_channels(trace)
    both = add_context(basic, context)
    del trace
    membership, irrelevant = positions(messages, labels)
    control = old["policies"][COMBINED]
    cp3 = read(case_path(root.parent / "iteration8/checkpoint3/principal", track, key, variant))
    if any(
        cp3["unfiltered"][where]["hits"] != control[where]["hits"]
        for where in ("unrestricted", "packed")
    ):
        raise ValueError("Checkpoint 3 control differs from Checkpoint 2.")
    targeted = sorted(
        set(control["unrestricted"]["hits"]) - set(cp3["filtered"]["unrestricted"]["hits"])
    )
    start, cpu = perf_counter(), process_time()
    with open_store(root, None, len(messages)) as store:
        store.ingest(messages)
        partial_prepare = telemetry(start, cpu)
        with store.snapshot() as db:
            cache = {}
            reach = structural_reach(db, len(messages), len(labels.groups), membership, cache)
            curves = compute_curves(basic, both, reach, selection["calibration"], selection["grid"])
            result = {
                "individual-independent": cp3["unfiltered"]
                | {
                    "seeds": control["seeds"],
                    "seed_irrelevant": control["seed_irrelevant"],
                    "examined": len(set().union(*(values.keys() for values in basic.values()))),
                    "seed_hits": control["seed_hits"],
                    "witness": [
                        int(group)
                        for group, reason in control["losses"].items()
                        if reason == "packing_with_irrelevance_witness"
                    ],
                }
            }
            for name in CONFIGS[1:]:
                start, cpu = perf_counter(), process_time()
                chosen = choose(name, basic, both, selection)
                admission = telemetry(start, cpu)
                start, cpu = perf_counter(), process_time()
                bundles, graph_capped = expand(db, chosen, True, cache)
                expanded = telemetry(start, cpu)
                measured = summarize_result(
                    question, bundles, labels, old["gold_capacity_chars"], expanded
                )
                measured.update(
                    seeds=len(chosen),
                    seed_irrelevant=len(irrelevant & chosen.keys()),
                    examined=len(
                        set().union(
                            *(
                                a.keys()
                                for a in (
                                    basic if name.startswith("individual-") else both
                                ).values()
                            )
                        )
                    ),
                    seed_hits=sorted(
                        {group for seq in chosen for group in membership.get(seq, ())}
                    ),
                    admission=admission,
                    graph_capped=graph_capped,
                )
                result[name] = measured
    return {
        "history": len(messages),
        "groups": len(labels.groups),
        "results": result,
        "curves_structural": curves,
        "old_control_structural": len(
            old["policies"][COMBINED.removesuffix("-graph")]["unrestricted"]["hits"]
        ),
        "previous_omissions": targeted,
        "previous_witnesses": [
            int(k)
            for k, reason in control["losses"].items()
            if reason == "packing_with_irrelevance_witness"
        ],
        "context": {
            k: context[k] for k in ("index_bytes", "documents", "spans", "preparation", "retrieval")
        },
        "graph_only_preparation": partial_prepare,
    }


def principal(track, root, previous, data, catalogue, protocol, signature, limit, shard):
    selection = read(root / "selection.json")
    if selection["plan"] != signature or selection["amendment"] != digest(
        root / "fusion-amendment.json"
    ):
        raise ValueError("Configuration is not pinned to this protocol.")
    pin = digest(root / "selection.json")
    work = pending_for(root, previous, track, "principal", pin)
    suffix = ""
    if shard:
        index, total = shard
        work = {
            case: path
            for case, path in work.items()
            if int(path.stem[:16], 16) % total == index - 1
        }
        suffix = f"-{index}-of-{total}"
    if not work:
        return
    reps = arithmetic_representatives(families("A"))
    wall, process = perf_counter(), process_time()
    count = 0
    for key, variant, messages, question, labels in histories(track, work, data, catalogue):
        started, cpu = perf_counter(), process_time()
        row = evaluate_case(
            root, track, key, variant, messages, question, labels, protocol, signature, selection
        )
        unit = previous["units"][key]
        row.update(
            plan=pin,
            family=key,
            variant=variant,
            elapsed=telemetry(started, cpu),
            strict=track == "synthetic"
            and not labels.groups
            and (key in reps or not unit["stratum"].startswith("A:standalone-")),
        )
        write_json(work[key, variant], row)
        count += 1
        if count in (1, 10) or count % 100 == 0:
            print(f"Principal {track}: {count} new cases", flush=True)
        if limit and count == limit:
            break
    if count != min(limit or len(work), len(work)):
        raise ValueError("Principal work differed from the planned inventory.")
    resource_report(root, f"principal-{track}{suffix}", count, wall, process)


def dispatch(args, root, previous, data, catalogue, protocol, signature):
    if args.mode == "calibrate":
        calibrate(root, previous, data, catalogue, protocol, signature)
    elif args.mode == "principal":
        principal(
            args.track, root, previous, data, catalogue, protocol, signature, args.limit, args.shard
        )
    elif args.mode == "profile":
        from .iteration9_report import profile

        profile(root, previous, data, catalogue, protocol)
    else:
        from .iteration9_report import report

        report(root, previous, protocol, signature)
