"""Set A diagnosis of the archived Iteration 9 individual unified policy."""

import argparse
import hashlib
from bisect import bisect_left, bisect_right
from collections import Counter, defaultdict
from dataclasses import replace
from pathlib import Path
from time import perf_counter
from uuid import UUID

import psutil

from .assembly import available_sources
from .experimental import _graph_choices
from .external import write_json
from .iteration8 import digest, read
from .iteration8_checkpoint3 import case_path, histories, metrics
from .iteration8_continue import serial_hash
from .iteration8_runner import open_store
from .iteration8_thresholds import expand
from .iteration9 import read_control
from .iteration9_eval import context_receipt, positions
from .iteration9_scoring import PATHS, bucket, fusion_scores, original_channels, unified
from .iteration10_prefix import prefixes

OUT = Path("outputs/iteration10")
CP2 = Path("outputs/iteration8/checkpoint2")
CP3 = Path("outputs/iteration8/checkpoint3")
I9 = Path("outputs/iteration9")
FROZEN = Path("outputs/iteration8/continuation")
HISTORICAL_SEAL = "3a14f665bafe6af36636f2ea87ed871d8812a3e0d6da10a6fc074e1e884ccaad"
NEW_SEAL = "c2994f81446d93da2c8ec93f6ab861f2599f5cdcc23f9d4cecbfc7d846f271d3"
PINS = {
    "checkpoint1/synthetic-plan.json": (
        "289023e36445dadb750465a896c7d1790cdc1d4fca89bb4fa1e5b7e742f578c4"
    ),
    "continuation/synthetic-amendment.json": (
        "bde6c2b94337b6192398a6d7d87306cdbf353fda2e30085abd787768b811bfad"
    ),
    "continuation/standalone-amendment.json": (
        "4df9a915d40568ee8e2c5a1d731a1030142f8f1920bde3f15165ee44b4c01970"
    ),
    "checkpoint1/conversational/external-plan.json": (
        "24d8d997e4c41f1fc75b91d5a8fe99867a34fa25237850c70ec3d95849204f78"
    ),
    "continuation/convomem-amendment.json": (
        "ce391b870ea5df8ff22464757aad20967ba11a523055375726ce91e1eef338d1"
    ),
}
TRACKS = ("synthetic", "conversational", "convomem")
POLICY = "individual-unified"
BOUNDARIES = (0.01, 0.05, 0.10, 0.25, 0.50, 0.75, 1.0)
# This revision differs only in metadata handling for external plan entries.
SYNTHETIC_PREDECESSOR = "9ef150013e6cdda32cc2b176579132803eb929f37b95698d9938bfa9f7081613"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def verify_seals():
    """Authenticate the regenerated inventory using its independent receipt."""
    closure = read(FROZEN / "final-receipt-audit.json")
    require(
        closure["historical_ciphertext_inventory_sha256"] == HISTORICAL_SEAL,
        "Historical digest changed",
    )
    summary = read(Path("outputs/setup/regenerated-seal.json"))
    paths = list((FROZEN / "sealed").glob("*/*.json"))
    require(
        {p.with_suffix(".dpapi") for p in paths} == set((FROZEN / "sealed").glob("*/*.dpapi")),
        "Sealed inventory differs",
    )
    header = b"\x01\0\0\0" + UUID("df9d8cd0-1501-11d1-8c7a-00c04fc297eb").bytes_le
    inventory = []
    for path in paths:
        receipt = read(path)
        require(
            set(receipt) == {"cases", "plan", "sha256"} and receipt["cases"],
            "Invalid opaque metadata",
        )
        with path.with_suffix(".dpapi").open("rb") as file:
            require(file.read(len(header)) == header, "Invalid DPAPI envelope")
            file.seek(0)
            sha = hashlib.file_digest(file, "sha256").hexdigest()
        require(sha == receipt["sha256"], "Ciphertext hash differs")
        inventory.append((path.parent.name, path.stem, sha))
    require(
        len(inventory) == 5406 and serial_hash(sorted(inventory)) == NEW_SEAL,
        "Regenerated digest differs",
    )
    require(
        summary == {"verified_ciphertexts": 5406, "regenerated_inventory_sha256": NEW_SEAL}
        and all(closure["sealing"][k] == v for k, v in summary.items())
        and not closure["missing"],
        "Closure seal verification differs",
    )
    print("Verified all 5,406 reconstructed ciphertexts without decryption.", flush=True)


def load_inputs():
    from . import iteration8
    from .iteration8_checkpoint2 import plans

    # The canonical fixture is a Git-blob copy authenticated by the starter plan.
    canonical = Path("outputs/setup/source-e53d398/tests/fixtures/iteration8/scenarios.jsonl")
    starter = read(Path("outputs/iteration8") / next(iter(PINS)))
    if digest(iteration8.SCENARIOS) != starter["scenario_sha256"]:
        require(digest(canonical) == starter["scenario_sha256"], "Starter fixture pin changed")
        iteration8.SCENARIOS = canonical
    for path, expected in PINS.items():
        require(digest(Path("outputs/iteration8") / path) == expected, "Population pin differs")
    previous, data, catalogue, cp2_pin = plans(CP2)
    protocol, selection = read(I9 / "protocol.json"), read(I9 / "selection.json")
    require(
        protocol["population"] == previous["population"] == "A"
        and protocol["prior_protocol"] == cp2_pin
        and protocol["prior_criteria"] == digest(CP2 / "criteria.json")
        and protocol["prior_report"] == digest(CP2 / "report.json")
        and selection["plan"] == digest(I9 / "protocol.json")
        and selection["amendment"] == digest(I9 / "fusion-amendment.json"),
        "Inconsistent receipt ancestry",
    )
    require(selection["choices"][POLICY] == "calibrated-weighted/0.2", "Frozen rule changed")
    require(
        sum(len(u["cases"]) for u in previous["units"].values()) == 6090, "Set A coverage differs"
    )
    require(
        read(I9 / "report.json")["complete"] and read(CP3 / "report.json")["case_complete"],
        "Historical principal coverage incomplete",
    )
    return previous, data, catalogue, protocol, selection


def score_summary(values, scores, membership, irrelevant, chosen):
    needed = set(membership)
    histograms = {}
    for name, population in (
        ("required", needed),
        ("irrelevant", irrelevant),
        ("all", scores.keys()),
    ):
        counts = Counter(scores[seq] for seq in population if seq in scores)
        bins = Counter()
        for score, count in counts.items():
            bins[min(19, int(score * 20))] += count
        histograms[name] = dict(bins)
    negatives = sorted(scores[seq] for seq in irrelevant if seq in scores)
    positives = [scores[seq] for seq in needed if seq in scores]
    wins = sum(
        (bisect_left(negatives, score) + bisect_right(negatives, score)) / 2 for score in positives
    )
    return {
        "signal_counts": {path: len(values[path]) for path in PATHS},
        "masks_admitted": Counter(
            "+".join(path for path in PATHS if seq in values[path]) for seq in chosen
        ),
        "admitted_without_path": {
            path: sum(seq not in values[path] for seq in chosen) for path in PATHS
        },
        "admitted_only_path": {
            path: sum(set(votes) == {path} for votes in chosen.values()) for path in PATHS
        },
        "hist": histograms,
        "auc": wins / (len(positives) * len(negatives)) if positives and negatives else None,
        "required_range": [min(positives), max(positives)] if positives else None,
        "irrelevant_range": [min(negatives), max(negatives)] if negatives else None,
        "required_unscored": len(needed - scores.keys()),
        "irrelevant_unscored": len(irrelevant - scores.keys()),
        "unique_scores": len(set(scores.values())),
        "largest_tie": max(Counter(scores.values()).values(), default=0),
        "largest_irrelevant_tie": max(Counter(negatives).values(), default=0),
        "component_hist": {
            name: {
                path: dict(
                    Counter(
                        bucket(path, values[path][seq]) for seq in population if seq in values[path]
                    )
                )
                for path in PATHS
            }
            for name, population in (("required", needed), ("irrelevant", irrelevant))
        },
        "required_scores": {
            seq: [scores.get(seq), *[values[path].get(seq) for path in PATHS]] for seq in needed
        },
        "component_absent_required": {path: len(needed - values[path].keys()) for path in PATHS},
    }


def check_parity(actual, frozen, chosen, direct_hits):
    require(
        len(chosen) == frozen["seeds"] and sorted(direct_hits) == frozen["seed_hits"],
        "Admission parity failed",
    )
    for mode in ("unrestricted", "packed"):
        require(actual[mode] == frozen[mode], f"Historical {mode} outcome differs")


def prefix_bundles(ordered, state, cache, graph_choices):
    bundles = [cache[seq] for seq in ordered[: state.size]]
    if state.graph:
        seed, target = state.graph
        offset = ordered.index(seed, 0, state.size)
        bundle = bundles[offset]
        edge = next(edge for edge in graph_choices(seed) if edge.source.sequence == target)
        bundles[offset] = replace(bundle, expansions=(*bundle.expansions, edge))
    return bundles


def diagnosed_case(
    track,
    key,
    variant,
    messages,
    question,
    labels,
    protocol,
    selection,
    unit,
    i9_pin,
    selection_pin,
):
    started = perf_counter()
    old, trace = read_control(track, key, variant, protocol["prior_criteria"])
    require(
        (old["family"], old["variant"], old["history"], old["groups"])
        == (key, variant, len(messages), len(labels.groups)),
        "Old trace identity differs",
    )
    for seq, mid, conversation, reply, length, _ in trace["metadata"]:
        msg = messages[seq - 1]
        require(
            (msg.id, msg.conversation_id, msg.reply_to, len(msg.text))
            == (mid, conversation, reply, length),
            "Trace source identity differs",
        )
    context_receipt(I9, track, key, variant, i9_pin, len(messages))
    receipt = read(case_path(I9 / "principal", track, key, variant))
    require(
        (receipt["plan"], receipt["family"], receipt["variant"], receipt["history"])
        == (selection_pin, key, variant, len(messages)),
        "Principal identity differs",
    )
    frozen = receipt["results"][POLICY]
    values = original_channels(trace)
    best_bm25 = -trace["bm25"][0][1] if trace["bm25"] else None
    del trace
    method, cutoff = selection["choices"][POLICY].split("/")
    calibration = selection["calibration"]["individual"]
    scores = fusion_scores(values, calibration, method)
    ordered = sorted(scores, key=lambda seq: (-scores[seq], seq))
    chosen = unified(values, calibration, method, float(cutoff))
    require(list(chosen) == ordered[: len(chosen)], "Operational cutoff is not a score prefix")
    membership, irrelevant = positions(messages, labels)
    direct_hits = {g for seq in chosen for g in membership.get(seq, ())}
    seqs = {msg.id: seq for seq, msg in enumerate(messages, 1)} if labels.dependencies else {}
    dependencies = [(seqs[a], seqs[b]) for a, b in labels.dependencies]
    target_groups = set(range(len(labels.groups))) - set(frozen["unrestricted"]["hits"])
    recoveries = {}
    crowded = (
        set(receipt["previous_witnesses"]) - set(frozen["packed"]["hits"])
        if variant == "similar-500"
        else set()
    )
    prepare = perf_counter()
    with open_store(OUT, None, len(messages)) as store:
        store.ingest(messages)
        prepare_ms = (perf_counter() - prepare) * 1000
        with store.snapshot() as db:
            replay_start = perf_counter()
            cache = {}
            bundles, graph_capped = expand(db, chosen, True, cache)
            expansion_ms = (perf_counter() - replay_start) * 1000
            require(graph_capped == frozen["graph_capped"], "Association cap differs")
            sources = available_sources(bundles)
            index = {src.sequence: src for src in sources.values()}
            actual, _ = metrics(question, bundles, index, labels)[0]()
            check_parity(actual, frozen, chosen, direct_hits)
            relationships = Counter()
            by_reason = defaultdict(set)
            structural = set(chosen)
            edge_count = 0
            for bundle in bundles:
                for edge in cache[bundle.seed.sequence].expansions:
                    structural.add(edge.source.sequence)
                for edge in bundle.expansions:
                    relationships[edge.reason] += 1
                    by_reason[edge.reason].add(edge.source.sequence)
                    edge_count += 1
            direct = set(chosen)
            graph_only = set(index) - structural
            structural_hits = {g for seq in structural for g in membership.get(seq, ())}
            stage = {
                "history": len(messages),
                "ranked": len(scores),
                "direct": len(direct),
                "structural_only": len(structural - direct),
                "graph_only": len(graph_only),
                "expanded": len(index),
                "packed": actual["packed"]["sources"],
                "edges": edge_count,
                "duplicate_paths": edge_count - len(set(index) - direct),
                "direct_hits": len(direct_hits),
                "structural_hits": len(structural_hits),
                "expanded_hits": len(actual["unrestricted"]["hits"]),
                "packed_hits": len(actual["packed"]["hits"]),
                "expansion_only_hits": len(set(actual["unrestricted"]["hits"]) - direct_hits),
                "graph_only_hits": len(set(actual["unrestricted"]["hits"]) - structural_hits),
                "direct_irrelevant": len(direct & irrelevant),
                "structural_extra_irrelevant": len((structural - direct) & irrelevant),
                "graph_extra_irrelevant": len(graph_only & irrelevant),
                "packed_irrelevant": actual["packed"]["classes"].get("irrelevant", [0])[0],
                "direct_unlabelled": len(direct - irrelevant - membership.keys()),
            }
            del bundles, sources, index
            expand(db, ordered, False, cache)
            first_required = {}
            if target_groups:
                for rank, seq in enumerate(ordered, 1):
                    for supported in (seq, *(e.source.sequence for e in cache[seq].expansions)):
                        for group in target_groups.intersection(membership.get(supported, ())):
                            first_required.setdefault(group, rank)
            points = []
            for point in prefixes(
                ordered,
                scores,
                lambda seq: (seq, *(e.source.sequence for e in cache[seq].expansions)),
                lambda seq: (e.source.sequence for e in _graph_choices(db, cache[seq].seed)),
                membership,
                dependencies,
            ):
                points.append(point)
                for group in target_groups - recoveries.keys():
                    if point.size and (
                        first_required.get(group, float("inf")) <= point.size
                        or (point.graph and group in membership.get(point.graph[1], ()))
                    ):
                        recoveries[group] = [point.size, point.sources, point.score]
            active = next(p for p in points if p.size == len(chosen))
            require(
                (active.sources, active.hits, active.broken)
                == (
                    stage["expanded"],
                    stage["expanded_hits"],
                    len(actual["unrestricted"]["broken_dependencies"]),
                ),
                "Prefix parity failed",
            )
            complete = (
                next((p for p in points if p.hits == len(labels.groups) and not p.broken), None)
                if labels.groups
                else None
            )
            best = max((p for p in points if not p.broken), key=lambda p: p.hits)
            selected = complete or best
            inspect = {selected.size}
            if len(messages) >= 2500 or crowded:
                for fraction in BOUNDARIES:
                    bound = fraction * len(scores)
                    inspect.add(max(p.size for p in points if p.size <= bound))
            packed_curve = {
                active.size: [
                    stage["packed"],
                    stage["packed_hits"],
                    len(actual["packed"]["broken_dependencies"]),
                ]
            }
            for size in sorted(inspect - packed_curve.keys()):
                state = next(p for p in points if p.size == size)
                branch = prefix_bundles(
                    ordered, state, cache, lambda seq: _graph_choices(db, cache[seq].seed)
                )
                new_index = {src.sequence: src for src in available_sources(branch).values()}
                outcome, _ = metrics(question, branch, new_index, labels)[0]()
                require(
                    (
                        len(new_index),
                        len(outcome["unrestricted"]["hits"]),
                        len(outcome["unrestricted"]["broken_dependencies"]),
                    )
                    == (state.sources, state.hits, state.broken),
                    "Cutoff replay differs",
                )
                packed_curve[size] = [
                    outcome["packed"]["sources"],
                    len(outcome["packed"]["hits"]),
                    len(outcome["packed"]["broken_dependencies"]),
                ]
            details = {}
            rank = {seq: j for j, seq in enumerate(ordered, 1)} if target_groups or crowded else {}
            for group in sorted(target_groups | crowded):
                support = [seq for seq, groups in membership.items() if group in groups]
                details[group] = {
                    "lost_before_packing": group in target_groups,
                    "crowding_failure": group in crowded,
                    "first_recovery": recoveries.get(group),
                    "support": [
                        {
                            "seq": seq,
                            "rank": rank.get(seq),
                            "score": scores.get(seq),
                            "structural": seq in structural,
                            "operational_available": seq in structural or seq in graph_only,
                            "votes": {
                                path: [
                                    values[path][seq],
                                    calibration[path][bucket(path, values[path][seq])],
                                ]
                                for path in PATHS
                                if seq in values[path]
                            },
                        }
                        for seq in sorted(support, key=lambda seq: rank.get(seq, len(rank) + 1))
                    ],
                    "eligible_support": len(support),
                    "scored_support": sum(seq in scores for seq in support),
                }
    return {
        "family": key,
        "variant": variant,
        "corpus": unit["stratum"] if track == "conversational" else track,
        "stratum": unit["stratum"],
        "cluster": unit["cluster"],
        "tags": unit.get("tags", []),
        "strict": receipt["strict"],
        "groups": len(labels.groups),
        "stage": stage,
        "relationships": relationships,
        "unique_new_by_reason": {reason: len(ids - direct) for reason, ids in by_reason.items()},
        "irrelevant_new_by_reason": {
            reason: len((ids - direct) & irrelevant) for reason, ids in by_reason.items()
        },
        "discrimination": score_summary(values, scores, membership, irrelevant, chosen),
        "required_ids": {seq: messages[seq - 1].id for seq in membership},
        "best_bm25": best_bm25,
        "minimum_complete": None
        if complete is None
        else [complete.size, complete.sources, complete.score],
        "best_dependency_valid": [best.size, best.sources, best.hits],
        "maximum_hits": max(p.hits for p in points),
        "nonmonotonic": sum(b.hits < a.hits for a, b in zip(points, points[1:])),
        "curve": [[p.size, p.sources, p.hits, p.broken, p.score] for p in points],
        "packing": packed_curve,
        "exceptions": details,
        "preparation_ms": prepare_ms,
        "expansion_ms": expansion_ms,
        "archived_preparation": old["preparation"],
        "wall_ms": (perf_counter() - started) * 1000,
    }


def diagnosis_signatures(i9_pin, selection_pin):
    prefix_pin = digest(Path(__file__).with_name("iteration10_prefix.py"))
    return tuple(
        serial_hash([i9_pin, selection_pin, source_pin, prefix_pin])
        for source_pin in (digest(Path(__file__)), SYNTHETIC_PREDECESSOR)
    )


def run(limit):
    previous, data, catalogue, protocol, selection = load_inputs()
    i9_pin, selection_pin = digest(I9 / "protocol.json"), digest(I9 / "selection.json")
    OUT.mkdir(parents=True, exist_ok=True)
    signature, synthetic_predecessor = diagnosis_signatures(i9_pin, selection_pin)
    started = perf_counter()
    count = 0
    for track in TRACKS:
        pending = {}
        for key, unit in previous["units"].items():
            if unit["track"] != track:
                continue
            for variant in unit["cases"]:
                path = case_path(OUT / "cases", track, key, variant)
                if path.is_file():
                    saved = read(path)
                    allowed = (
                        (signature, synthetic_predecessor) if track == "synthetic" else (signature,)
                    )
                    require(
                        saved["signature"] in allowed
                        and (saved["family"], saved["variant"]) == (key, variant),
                        "Existing diagnosis has other inputs",
                    )
                    continue
                pending[key, variant] = path
        if not pending:
            continue
        for key, variant, messages, question, labels in histories(track, pending, data, catalogue):
            row = diagnosed_case(
                track,
                key,
                variant,
                messages,
                question,
                labels,
                protocol,
                selection,
                previous["units"][key],
                i9_pin,
                selection_pin,
            )
            write_json(pending.pop((key, variant)), row | {"signature": signature})
            count += 1
            if count == 1 or count % 100 == 0:
                print(f"{track}: {count} new parity-checked cases", flush=True)
            if limit and count >= limit:
                break
        if limit and count >= limit:
            break
        require(not pending, "History generator did not cover the case inventory")
    m = psutil.Process().memory_info()
    status = {
        "new": count,
        "diag_seconds": perf_counter() - started,
        "peak_working_set_bytes": getattr(m, "peak_wset", m.rss),
        "signature": signature,
    }
    write_json(OUT / "resources.json", status)
    print(status, flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("run", "verify-seal"))
    parser.add_argument("--limit", type=int, default=0)
    args = parser.parse_args()
    if args.mode == "verify-seal":
        verify_seals()
    else:
        run(args.limit)


if __name__ == "__main__":
    main()
