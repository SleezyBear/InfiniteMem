"""Audit the frozen Iteration 8 Set A traces without executing retrieval or inference."""

import argparse
import gzip
import json
from bisect import bisect_left, bisect_right
from collections import Counter, defaultdict
from pathlib import Path
from statistics import mean
from time import perf_counter

import psutil

from llm_memory_lab.external import write_json
from llm_memory_lab.iteration8 import digest, read
from llm_memory_lab.iteration8_checkpoint2 import ROOT as CP2
from llm_memory_lab.iteration8_checkpoint2 import plans
from llm_memory_lab.iteration8_checkpoint3 import (
    COMBINED,
    case_path,
    histories,
    metrics,
    trace_pipeline,
)
from llm_memory_lab.iteration8_checkpoint3 import ROOT as CP3
from llm_memory_lab.iteration8_continue import ROOT as FROZEN
from llm_memory_lab.iteration8_continue import serial_hash
from llm_memory_lab.iteration8_evidence_filter import Rule, observe, retain
from llm_memory_lab.iteration8_evidence_report import changes, receipts
from llm_memory_lab.iteration8_threshold_eval import distribution, source_cost
from llm_memory_lab.iteration8_threshold_report import Aggregate
from llm_memory_lab.iteration8_thresholds import PATHS, VERSION

OUTPUT = Path("outputs/iteration8/failure-analysis")
TRACKS = ("synthetic", "conversational", "convomem")
FEATURES = ("bm25", "cosine", "agreement", "coverage", "incoming", "near_best_cosine")
SEALED = "3a14f665bafe6af36636f2ea87ed871d8812a3e0d6da10a6fc074e1e884ccaad"


def verify_seal():
    root = FROZEN / "sealed"
    inventory = []
    by_track = Counter()
    receipts = set(root.glob("*/*.json"))
    if {path.with_suffix(".dpapi") for path in receipts} != set(root.glob("*/*.dpapi")):
        raise ValueError("Set B receipt and ciphertext inventories differ.")
    for path in sorted(receipts):
        receipt = read(path)
        if set(receipt) != {"cases", "plan", "sha256"}:
            raise ValueError("Unexpected Set B receipt fields.")
        if not receipt["cases"] or digest(path.with_suffix(".dpapi")) != receipt["sha256"]:
            raise ValueError("Sealed receipt incomplete or hash mismatch.")
        inventory.append((path.parent.name, path.stem, receipt["sha256"]))
        by_track[path.parent.name] += 1
    closure = read(FROZEN / "final-receipt-audit.json")["sealing"]
    if serial_hash(sorted(inventory)) != SEALED or len(inventory) != 5406:
        raise ValueError("Set B inventory changed.")
    if by_track != closure["receipts_by_track"]:
        raise ValueError("Set B track coverage changed.")
    return dict(by_track)


def case_cohorts(corpus, key, variant, unit, principal):
    yield corpus
    yield f"{corpus}/{unit['fold']}"
    if corpus == "synthetic":
        if principal["strict"]:
            yield "strict"
        if principal["groups"] and variant == "base":
            yield "memory-base"
        if "crowding" in unit["tags"]:
            yield "crowding-families"
        if variant == "similar-500":
            yield "similar-500"
        if "growth" in unit["tags"]:
            yield "growth-families"
        if variant.startswith("growth-"):
            yield variant
        if key == "pump-calibration":
            yield "pump-control"


def trace_sets(policy):
    seeds = {int(seq) for seq in policy["admission"]}
    return seeds, seeds | {link[1] for link in policy["links"]}


def hits(groups, seqs):
    return {i for i, alternatives in enumerate(groups) if not alternatives.isdisjoint(seqs)}


def group_positions(messages, labels):
    positions = defaultdict(set)
    for seq, message in enumerate(messages, 1):
        identity = labels.sessions[message.id] if labels.sessions is not None else message.id
        positions[identity].add(seq)
    return [set().union(*(positions[key] for key in group)) for group in labels.groups]


def costs_by_source(messages, metadata):
    costs = {seq: chars for seq, *_, chars in metadata}
    costs.update(
        (seq, source_cost(msg)[0]) for seq, msg in enumerate(messages, 1) if seq not in costs
    )
    return costs


def admission_stats(trace, old, messages, groups, irrelevant):
    sizes = costs_by_source(messages, trace["metadata"])
    history_chars = sum(sizes.values())
    outputs = {}
    combined = trace["policies"][COMBINED]
    all_seed, all_expanded = trace_sets(combined)
    supports = {}
    discovered = {
        "bm25": {seq for seq, _ in trace["bm25"]},
        "anchors": {seq for _, matches in trace["anchors"] for seq, *_ in matches},
        "semantic": {-seq for _, seq, *_ in trace["semantic"]},
    }
    for name in (*PATHS, "combined", "combined-graph"):
        policy_id = f"{VERSION}-{name}"
        policy = trace["policies"][policy_id]
        paths = (name,) if name in PATHS else PATHS
        seen = set().union(*(discovered[p] for p in paths))
        seeds, expanded = trace_sets(policy)
        saved = old["policies"][policy_id]
        if (len(seeds), len(expanded)) != (saved["seeds"], saved["unrestricted"]["sources"]):
            raise ValueError("Source inventory differs from pinned receipt.")
        seed_chars = sum(sizes[seq] for seq in seeds)
        expanded_chars = sum(sizes[seq] for seq in expanded)
        outputs[name] = {
            "cases": 1,
            "history": len(messages),
            "history_chars": history_chars,
            "examined": len(seen),
            "admitted": len(seeds),
            "expansion_links": len(policy["links"]),
            "additional": len(expanded - seeds),
            "unique_expanded": len(expanded),
            "admitted_history": len(seeds) / len(messages),
            "expanded_history": len(expanded) / len(messages),
            "admitted_chars": seed_chars,
            "expanded_chars": expanded_chars,
            "admitted_character_share": seed_chars / history_chars,
            "expanded_character_share": expanded_chars / history_chars,
            "required": len(groups),
            "seed_groups": len(hits(groups, seeds)),
            "expanded_groups": len(hits(groups, expanded)),
            "irrelevant_seeds": len(irrelevant & seeds),
            "irrelevant_expanded": len(irrelevant & expanded),
        }
        if name in PATHS:
            supports[name] = hits(groups, expanded)
            reduced = {
                int(seq) for seq, paths in combined["admission"].items() if paths.keys() - {name}
            }
            kept = reduced | {target for seed, target, *_ in combined["links"] if seed in reduced}
            exclusive_seeds = all_seed - reduced
            outputs[name].update(
                exclusive_direct_sources=len(exclusive_seeds),
                exclusive_direct_groups=len(hits(groups, all_seed) - hits(groups, reduced)),
                lost_frozen_link_groups=len(hits(groups, all_expanded) - hits(groups, kept)),
                lost_frozen_link_sources=len(all_expanded - kept),
                lost_frozen_link_cases=int(hits(groups, all_expanded) != hits(groups, kept)),
            )
            if name == "anchors":
                outputs[name]["phrase_matches"] = sum(
                    len(matches) for _, matches in trace["anchors"]
                )
    for name, support in supports.items():
        outputs[name]["exclusive_standalone_expanded_groups"] = len(
            support - set().union(*(v for key, v in supports.items() if key != name))
        )
    return outputs


def feature_diagnostics(features, groups, irrelevant):
    rows = features.rows
    gold = set().union(*groups) & rows.keys()
    noise = irrelevant & rows.keys()
    if not gold or not noise:
        return {}
    out = {}
    for feature in FEATURES:
        highest = [max(rows[seq][feature] for seq in group if seq in rows) for group in groups]
        negatives = sorted(rows[seq][feature] for seq in noise)
        positives = [rows[seq][feature] for seq in gold]
        # Inclusive recall-preserving ceilings give each required group its best alternative.
        cutoff = min(highest)
        inversions = sum(len(negatives) - bisect_right(negatives, value) for value in positives)
        ties = sum(bisect_right(negatives, v) - bisect_left(negatives, v) for v in positives)
        out[feature] = dict(
            cases=1,
            group_floor=cutoff,
            pairs=len(negatives) * len(positives),
            inversions=inversions,
            tied_pairs=ties,
            inversion_case=int(inversions > 0),
            outranks_best_for_a_group=int(negatives[-1] > cutoff),
            irrelevant=len(negatives),
            ceiling_removable=bisect_left(negatives, cutoff),
            ceiling_fraction=bisect_left(negatives, cutoff) / len(negatives),
        )
    for decimals in (None, 2):

        def signature(seq):
            row = rows[seq]
            return (
                tuple(row.values())
                if decimals is None
                else tuple(round(v, decimals) for v in row.values())
            )

        signatures = {signature(seq) for seq in noise}
        count = sum(signature(seq) in signatures for seq in gold)
        out["exact_collision" if decimals is None else "rounded_collision"] = {
            "cases": 1,
            "positive_sources": len(gold),
            "colliding_sources": count,
            "collision_cases": int(bool(count)),
        }
    if features.replies:
        visited = set()
        components = []
        for seq in rows:
            if seq in visited:
                continue
            component = {seq}
            pending = [seq]
            while pending:
                for peer in features.replies.get(pending.pop(), ()):
                    if peer not in component:
                        component.add(peer)
                        pending.append(peer)
            visited.update(component)
            components.append(component)
        for feature in ("cosine", "bm25", "agreement"):
            maximum = {}
            for component in components:
                maximum.update(
                    dict.fromkeys(component, max(rows[seq][feature] for seq in component))
                )
            floor = min(max(maximum[seq] for seq in group if seq in rows) for group in groups)
            removed = sum(maximum[seq] < floor for seq in noise)
            out[f"exchange_{feature}"] = {
                "cases": 1,
                "irrelevant": len(noise),
                "ceiling_removable": removed,
                "ceiling_fraction": removed / len(noise),
            }
    return out


def forensic_case(key, variant, unit, messages, question, labels, old, trace, current, rule):
    before = old["policies"][COMBINED]
    after = current["filtered"]
    rejected = set(before["unrestricted"]["hits"]) - set(after["unrestricted"]["hits"])
    if not rejected and variant != "similar-500":
        return [], None
    bundles, sources, admission, incoming = trace_pipeline(messages, trace)
    features = observe(question, sources, admission, trace["bm25"], trace["semantic"], incoming)
    retained = retain(features, rule)
    groups = group_positions(messages, labels)
    if hits(groups, set(sources)) - hits(groups, retained) != rejected:
        raise ValueError("Forensic replay differs from saved filter loss identities.")
    noise = {seq for seq in retained if sources[seq].message.id in labels.irrelevant}
    ranked_noise = sorted(
        noise, key=lambda seq: max(features.rows[seq][p] for p in ("bm25", "cosine")), reverse=True
    )

    def item(seq):
        source = sources[seq].message
        return {
            "seq": seq,
            "id": source.id,
            "text": source.text,
            "episode": source.conversation_id,
            "speaker": source.role,
            "reply_to": source.reply_to,
            "peers": features.replies.get(seq, []),
            "features": features.rows[seq],
            "paths": admission.get(seq, {}),
            "retained": seq in retained,
        }

    misses = [
        {
            "family": key,
            "variant": variant,
            "stratum": unit["stratum"],
            "fold": unit["fold"],
            "group": group,
            "question": question.text,
            "rejected": [item(seq) for seq in sorted(groups[group] & sources.keys())],
            "surviving_irrelevant_examples": [item(seq) for seq in ranked_noise[:3]],
            "previously_packed": group in before["packed"]["hits"],
        }
        for group in sorted(rejected)
    ]
    if variant != "similar-500":
        return misses, None
    decisions = []
    measure, _ = metrics(question, bundles, sources, labels)
    replay, packed_ids = measure(retained, decisions=decisions, witnesses=True)
    if replay != after:
        raise ValueError("Bounded packing audit differs from stored Checkpoint 3 result.")
    packed = {seq for seq in retained if sources[seq].message.id in packed_ids}
    witness = {
        int(i) for i, why in before["losses"].items() if why == "packing_with_irrelevance_witness"
    }
    crowd = {
        "family": key,
        "fold": unit["fold"],
        "stratum": unit["stratum"],
        "question": question.text,
        "witness": sorted(witness),
        "witness_rejected": sorted(witness & rejected),
        "witness_recovered": sorted(witness & set(replay["packed"]["hits"])),
        "witness_remaining": sorted(witness & set(replay["witness"])),
        "groups": [[item(seq) for seq in sorted(group & sources.keys())] for group in groups],
        "retained_irrelevant": [item(seq) for seq in sorted(noise)],
        "initial_packed": trace["policies"][COMBINED]["packed"],
        "packed": sorted(packed),
        "retained_but_excluded": sorted(retained - packed),
        "decisions": decisions,
    }
    return misses, crowd


def report_metrics(metrics):
    return {
        "totals": dict(metrics.totals),
        "distributions": {
            key: distribution(values) | {"mean": mean(values)}
            for key, values in metrics.values.items()
        },
    }


def external_omissions(prior, selected):
    indexed = defaultdict(set)
    for row in read(CP3 / "losses-and-recoveries.json"):
        if row["corpus"] != "synthetic" and row["prepack_lost"]:
            unit = prior["units"][row["family"]]
            indexed[unit["track"]].add((row["family"], row["variant"]))
    _, data, catalogue, _ = plans(CP2)
    counts = Counter()
    rule = Rule(*selected["parameters"])
    with (OUTPUT / "external-omissions.jsonl").open("w", encoding="utf-8") as out:
        for track, pending in indexed.items():
            for key, variant, messages, question, labels in histories(
                track, pending, data, catalogue
            ):
                old_path = case_path(CP2 / "principal", track, key, variant)
                with gzip.open(old_path.with_suffix(".json.gz"), "rt", encoding="utf-8") as file:
                    trace = json.load(file)
                unit = prior["units"][key]
                rows, _ = forensic_case(
                    key,
                    variant,
                    unit,
                    messages,
                    question,
                    labels,
                    read(old_path),
                    trace,
                    read(case_path(CP3 / "principal", track, key, variant)),
                    rule,
                )
                name = unit["stratum"] if track == "conversational" else track
                counts[name] += len(rows)
                for row in rows:
                    out.write(json.dumps(row | {"corpus": name}, ensure_ascii=False) + "\n")
    if counts != {"rumba": 1, "lufy": 8, "convomem": 7}:
        raise ValueError("External annotation omissions differ from archived totals.")
    return dict(counts)


def summarize():
    audit = read(OUTPUT / "audit.json")
    expected = {
        "synthetic": (4699, 20599, 20269, 20400, 20136, 20597),
        "rumba": (547, 803, 716, 802, 716, 716),
        "lufy": (344, 360, 306, 352, 307, 306),
        "convomem": (500, 685, 583, 678, 583, 583),
        "lufy/validation": (145, 147, 132, 145, 132, 132),
    }
    for cohort, values in expected.items():
        outcome = audit["paths"][f"{cohort} / outcomes"]["totals"]
        keys = ("cases", "groups", "initial_packed", "filtered", "filtered_packed", "oracle_packed")
        if tuple(outcome[key] for key in keys) != values:
            raise ValueError(f"Published checkpoint results differ for {cohort}.")
    strict = audit["paths"]["strict / outcomes"]["totals"]
    if tuple(
        strict[key] for key in ("cases", "before_active", "filtered_active", "oracle_active")
    ) != (333, 333, 333, 0):
        raise ValueError("Strict no-memory baseline differs.")
    parity = next(x for x in read(CP3 / "live-parity.json") if x["variant"] == "growth-25000")
    if parity["phase"]["assembly_and_evaluation"]["process_peak"] != 195321856:
        raise ValueError("Prior live parity peak differs from the published measurement.")

    prior = read(CP2 / "protocol.json")
    protocol = read(CP3 / "protocol.json")
    pilot = defaultdict(Aggregate)
    for row, _, corpus in receipts(CP3, "probe", protocol, digest(CP3 / "protocol.json"), prior):
        for rule_name, candidate in row["rules"].items():
            stats, _ = changes(row, candidate)
            for item in (corpus, "all"):
                pilot[rule_name, item].add(stats)
    omitted = defaultdict(Aggregate)
    families = defaultdict(set)
    with (OUTPUT / "omissions.jsonl").open(encoding="utf-8") as file:
        for row in map(json.loads, file):
            if len(row["rejected"]) != 1:
                raise ValueError("Published one-source omission analysis differs.")
            source = row["rejected"][0]
            scores = source["features"]
            if source["retained"] or max(scores["bm25"], scores["cosine"]) >= 0.10:
                raise ValueError("A source above the frozen cutoff was omitted.")
            causes = ["negative cosine" if scores["cosine"] < 0 else "nonnegative cosine below .10"]
            causes.append("no BM25 match" if "bm25" not in source["paths"] else "BM25 below .10")
            for label in ("all", row["stratum"], row["variant"], row["fold"], *causes):
                families[label].add(row["family"])
                omitted[label].add(
                    {
                        "groups": 1,
                        "previously_packed": int(row["previously_packed"]),
                        "missing_lexical_match": int("bm25" not in source["paths"]),
                        "negative_cosine": int(scores["cosine"] < 0),
                        "expanded_only": int(not source["paths"]),
                        "with_reply_partner": int(bool(source["peers"])),
                        "cosine": scores["cosine"],
                        "bm25_relative": scores["bm25"],
                        "coverage": scores["coverage"],
                        "incoming_links": scores["incoming"],
                    }
                )

    crowded = defaultdict(Aggregate)
    with (OUTPUT / "crowding.jsonl").open(encoding="utf-8") as file:
        for row in map(json.loads, file):
            occupied = {record["seq"] for record in row["retained_irrelevant"]}
            packed_noise = occupied.intersection(row["packed"])
            old_noise = occupied.intersection(row["initial_packed"])
            negative_scores = [
                item["features"]
                for item in row["retained_irrelevant"]
                if item["seq"] in packed_noise
            ]
            dominated = 0
            for i in row["witness"]:
                if all(
                    any(
                        neg["bm25"] >= item["features"]["bm25"]
                        and neg["cosine"] >= item["features"]["cosine"]
                        and (
                            neg["bm25"] > item["features"]["bm25"]
                            or neg["cosine"] > item["features"]["cosine"]
                        )
                        for neg in negative_scores
                    )
                    for item in row["groups"][i]
                ):
                    dominated += 1
            label = "lost" if row["witness"] else "control"
            crowded[label].add(
                {
                    "cases": 1,
                    "witness_groups": len(row["witness"]),
                    "rejected_witnesses": len(row["witness_rejected"]),
                    "remaining_witnesses": len(row["witness_remaining"]),
                    "recovered_witnesses": len(row["witness_recovered"]),
                    "packed_noise_dominates": dominated,
                    "retained_irrelevant": len(occupied),
                    "packed_irrelevant": len(packed_noise),
                    "preserved_packed_irrelevant": len(old_noise),
                    "same_packed_sources": int(set(row["initial_packed"]) == set(row["packed"])),
                    "dual_path_packed_irrelevant": sum(
                        {"bm25", "semantic"} <= item["paths"].keys()
                        for item in row["retained_irrelevant"]
                        if item["seq"] in packed_noise
                    ),
                    "unpacked_retained": len(row["retained_but_excluded"]),
                }
            )
    litmus = crowded["lost"].totals
    if (
        litmus["cases"],
        litmus["witness_groups"],
        litmus["recovered_witnesses"],
        omitted["all"].totals["groups"],
    ) != (56, 69, 0, 199):
        raise ValueError("Forensic replay differs from the published loss counts.")
    out = {
        "pilot_inventory": {" / ".join(key): report_metrics(value) for key, value in pilot.items()},
        "omissions": {
            key: report_metrics(value) | {"families": len(families[key])}
            for key, value in omitted.items()
        },
        "crowding": {key: report_metrics(value) for key, value in crowded.items()},
        "live_25000_working_set": parity["phase"]["assembly_and_evaluation"]["process_peak"],
        "external_omissions": external_omissions(prior, read(CP3 / "selection.json")),
    }
    write_json(OUTPUT / "findings.json", out)
    print({"synthetic_omissions": dict(omitted["all"].totals), "crowding": dict(litmus)})


def main():
    start = perf_counter()
    OUTPUT.mkdir(parents=True, exist_ok=True)
    seal = verify_seal()
    prior, data, catalogue, signature = plans(CP2)
    criteria, selection = read(CP2 / "criteria.json"), read(CP3 / "selection.json")
    protocol = read(CP3 / "protocol.json")
    if protocol["checkpoint2_protocol"] != signature or criteria["protocol"] != signature:
        raise ValueError("Checkpoint protocol ancestry changed.")
    if protocol["checkpoint2_report"] != digest(CP2 / "report.json"):
        raise ValueError("Checkpoint 2 report changed.")
    if protocol["checkpoint2_criteria"] != digest(CP2 / "criteria.json") or selection[
        "plan"
    ] != digest(CP3 / "protocol.json"):
        raise ValueError("Criteria or selection ancestry changed.")
    rule = Rule(*selection["parameters"])
    selected = digest(CP3 / "selection.json")
    totals, scores = defaultdict(Aggregate), defaultdict(Aggregate)
    count = Counter()
    misses = Counter()
    with (
        (OUTPUT / "crowding.jsonl").open("w", encoding="utf-8") as crowd_file,
        (OUTPUT / "omissions.jsonl").open("w", encoding="utf-8") as loss_file,
    ):
        for track in TRACKS:
            pending = {
                (key, v)
                for key, unit in prior["units"].items()
                if unit["track"] == track
                for v in unit["cases"]
            }
            audited = set()
            for key, variant, messages, question, labels in histories(
                track, pending, data, catalogue
            ):
                unit = prior["units"][key]
                corpus = unit["stratum"] if track == "conversational" else track
                path = case_path(CP2 / "principal", track, key, variant)
                old = read(path)
                result = read(case_path(CP3 / "principal", track, key, variant))
                oracle = read(case_path(CP3 / "opportunity", track, key, variant))
                archive = path.with_suffix(".json.gz")
                if digest(archive) != old["trace_sha256"] or old["censored"]:
                    raise ValueError("Invalid frozen A trace.")
                if (old["signature"], result["plan"], oracle["plan"]) != (
                    protocol["checkpoint2_criteria"],
                    selected,
                    selection["plan"],
                ):
                    raise ValueError("Frozen receipt ancestry changed.")
                for receipt in (old, result, oracle):
                    if (receipt["family"], receipt["variant"], receipt["history"]) != (
                        key,
                        variant,
                        len(messages),
                    ):
                        raise ValueError("Frozen historical scope changed.")
                with gzip.open(archive, "rt", encoding="utf-8") as file:
                    trace = json.load(file)
                groups = group_positions(messages, labels)
                irrelevant = {
                    seq for seq, msg in enumerate(messages, 1) if msg.id in labels.irrelevant
                }
                paths = admission_stats(trace, old, messages, groups, irrelevant)
                cohorts = tuple(case_cohorts(corpus, key, variant, unit, result))
                for cohort in cohorts:
                    for name, stats in paths.items():
                        totals[cohort, name].add(stats)
                before = old["policies"][COMBINED]
                after = result["filtered"]
                expected_unrestricted = list(range(len(groups)))
                if before["unrestricted"]["hits"] != expected_unrestricted:
                    raise ValueError("Initial unrestricted coverage differs from the checkpoint.")
                if (
                    any(
                        result["unfiltered"][mode][name] != before[mode][name]
                        for mode in ("unrestricted", "packed")
                        for name in ("hits", "chars", "sources", "bytes")
                    )
                    or oracle["unfiltered"] != result["unfiltered"]
                ):
                    raise ValueError("Principal and oracle controls differ.")
                for cohort in cohorts:
                    totals[cohort, "outcomes"].add(
                        {
                            "cases": 1,
                            "groups": len(groups),
                            "initial_packed": len(before["packed"]["hits"]),
                            "filtered": len(after["unrestricted"]["hits"]),
                            "filtered_packed": len(after["packed"]["hits"]),
                            "oracle_packed": len(oracle["oracle"]["packed"]["hits"]),
                            "before_active": int(bool(before["packed"]["sources"])),
                            "filtered_active": int(bool(after["packed"]["sources"])),
                            "oracle_active": int(bool(oracle["oracle"]["packed"]["sources"])),
                        }
                    )
                if track == "synthetic" and groups and irrelevant:
                    _, sources, admission, incoming = trace_pipeline(messages, trace)
                    features = observe(
                        question, sources, admission, trace["bm25"], trace["semantic"], incoming
                    )
                    for name, stats in feature_diagnostics(features, groups, irrelevant).items():
                        for cohort in ("synthetic", unit["stratum"], unit["fold"], variant):
                            scores[cohort, name].add(stats)
                if track == "synthetic":
                    losses, crowd = forensic_case(
                        key, variant, unit, messages, question, labels, old, trace, result, rule
                    )
                    for lost in losses:
                        misses[key] += 1
                        loss_file.write(json.dumps(lost, ensure_ascii=False) + "\n")
                    if crowd is not None:
                        crowd_file.write(json.dumps(crowd, ensure_ascii=False) + "\n")
                count[corpus] += 1
                audited.add((key, variant))
                if sum(count.values()) % 500 == 0:
                    print(f"Audited {sum(count.values()):,} frozen traces", flush=True)
            if audited != pending:
                raise ValueError(f"Incomplete {track} case coverage.")
    resource = psutil.Process().memory_info()
    output = {
        "cases": count,
        "sealed": seal,
        "criteria": criteria["criteria"],
        "rule": selection["rule"],
        "omission_families": len(misses),
        "omissions": sum(misses.values()),
        "paths": {" / ".join(key): report_metrics(value) for key, value in totals.items()},
        "discrimination": {" / ".join(key): report_metrics(value) for key, value in scores.items()},
        "analysis_peak_working_set": getattr(resource, "peak_wset", resource.rss),
        "wall_seconds": perf_counter() - start,
    }
    write_json(OUTPUT / "audit.json", output)
    print(
        {
            k: output[k]
            for k in (
                "cases",
                "sealed",
                "omission_families",
                "omissions",
                "analysis_peak_working_set",
                "wall_seconds",
            )
        }
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--summarize", action="store_true", help="Summarize completed trace diagnostics"
    )
    if parser.parse_args().summarize:
        summarize()
    else:
        main()
        summarize()
