"""Aggregate Set A receipts and paired grouped diagnostics without reading Set B."""

import gzip
import json
from collections import Counter, defaultdict
from random import Random
from statistics import median

from .external import write_json
from .external_data import opaque
from .iteration8 import digest, read
from .iteration8_continue import PREVIOUS, arithmetic_representatives
from .iteration8_continue import ROOT as BASELINES
from .iteration8_population import families
from .iteration8_threshold_eval import distribution
from .iteration8_thresholds import GRID, PATHS, POLICIES, VERSION
from .memory import search_terms


class Aggregate:
    def __init__(self):
        self.totals = Counter()
        self.values = defaultdict(list)

    def add(self, metrics):
        for key, value in metrics.items():
            if isinstance(value, (int, float)):
                self.totals[key] += value
                self.values[key].append(value)

    def describe(self):
        return {
            "totals": dict(self.totals),
            "distributions": {key: distribution(values) for key, values in self.values.items()},
        }


def interval(clusters):
    """Bootstrap paired differences while keeping each source cluster intact."""
    observations = list(clusters.values())
    if not observations:
        return {"clusters": 0}
    total_n = sum(n for _, n in observations)
    mean = sum(delta for delta, _ in observations) / total_n
    result = {"clusters": len(observations), "n": total_n, "mean": mean}
    if len(observations) >= 2:
        rng = Random(VERSION)
        samples = []
        for _ in range(499):
            chosen = rng.choices(observations, k=len(observations))
            samples.append(sum(x for x, _ in chosen) / sum(n for _, n in chosen))
        samples.sort()
        result["ci95"] = [samples[12], samples[-13]]
    return result


def baseline_hits(metrics, groups):
    if "hit_count" in metrics:
        count = metrics["hit_count"]
        return count, (set(range(groups)) if count == groups else set() if count == 0 else None)
    ids = set(range(groups)) - set(metrics["missing"])
    return len(ids), ids


def paired_fields(outcome, baseline, groups):
    compact = {}
    final = set(outcome["packed"]["hits"])
    for name, modes in baseline.items():
        observed = modes["provenance-v1"]
        count, identities = baseline_hits(observed, groups)
        compact[name] = {
            "delta_hits": len(final) - count,
            "delta_chars": outcome["packed"]["chars"] - observed["chars"],
            "baseline_chars": observed["chars"],
            "baseline_hits": count,
            "baseline_active": int(bool(observed["sources"])),
        }
        if identities is not None:
            compact[name]["newly_lost"] = {
                g: outcome["losses"][str(g)] for g in sorted(identities - final)
            }
            compact[name]["newly_recovered"] = sorted(final - identities)
    return compact


def diag(outcome, strict, groups, baseline, criterion):
    packed = outcome["packed"]
    unbounded = outcome["unrestricted"]
    return {
        "cases": 1,
        "groups": groups,
        "hits": len(packed["hits"]),
        "unrestricted_hits": len(unbounded["hits"]),
        "all_groups": int(groups > 0 and len(packed["hits"]) == groups),
        "packed_sources": packed["sources"],
        "packed_chars": packed["chars"],
        "packed_bytes": packed["bytes"],
        "unrestricted_sources": unbounded["sources"],
        "unrestricted_chars": unbounded["chars"],
        "unrestricted_bytes": unbounded["bytes"],
        "strict": int(strict),
        "strict_activated": int(strict and bool(packed["sources"])),
        "strict_unrestricted_activated": int(strict and bool(unbounded["sources"])),
        "packed_irrelevant": packed["irrelevant"],
        "prepack_irrelevant": unbounded["irrelevant"],
        "packed_irrelevant_chars": packed["irrelevant_chars"],
        "prepack_irrelevant_chars": unbounded["irrelevant_chars"],
        "seeds": outcome["seeds"],
        "candidate_groups": len(outcome["candidate_hits"]),
        "seed_groups": len(outcome["seed_hits"]),
        "new_groups_from_expansion": len(set(unbounded["hits"]) - set(outcome["seed_hits"])),
        "admitted_links": sum(outcome["admitted_by_path"].values()),
        "expansion_links": outcome["expansion_links"],
        "limited_bundles": outcome["limited_bundles"],
        "graph_saturation": int(outcome["graph_allowance_exhausted"]),
        "unique_nonseed_expansion": unbounded["sources"] - outcome["seeds"],
        "expansion_irrelevant": outcome["expanded_irrelevant"],
        "association_growth": int(
            unbounded["sources"] - outcome["seeds"] > outcome["seeds"]
            and outcome["expanded_irrelevant"] > 0
        ),
        "budget_saturation": int(bool(packed["omitted"])),
        "packing_group_loss": len(unbounded["hits"]) - len(packed["hits"]),
        "unrestricted_over_budget": int(unbounded["chars"] > 6000),
        "retrieval_phases_ms": sum(outcome["phase_ms"].values()) + criterion,
        **{f"admitted/{p}": n for p, n in outcome["admitted_by_path"].items()},
        **{f"unique_groups/{p}": len(g) for p, g in outcome["unique_seed_groups_by_path"].items()},
        **{f"loss/{reason}": n for reason, n in Counter(outcome["losses"].values()).items()},
        **{f"baseline_hits/{p}": info["baseline_hits"] for p, info in baseline.items()},
        **{f"baseline_chars/{p}": info["baseline_chars"] for p, info in baseline.items()},
        **{
            f"strict_baseline_activated/{p}": int(strict) * info["baseline_active"]
            for p, info in baseline.items()
        },
    }


def feature_probe(root, protocol):
    """Analyze observable candidate features on the preregistered synthetic sweep."""
    from .iteration8_checkpoint2 import adapt_synthetic, synthetic_rows

    raw = defaultdict(Aggregate)
    count = 0
    for row, _, build, _ in synthetic_rows():
        key = row["id"]
        for case in protocol["calibration"].get(key, ()):
            path = root / "principal/synthetic" / f"{opaque(key, case)}.json.gz"
            if not path.with_suffix("").exists():
                continue
            messages, question, labels = adapt_synthetic(row, case, build)
            gold = set().union(*labels.groups)
            query_terms = set(search_terms(question.text))
            token_cache = {}
            frequency = Counter()
            for message in messages:
                if message.text not in token_cache:
                    token_cache[message.text] = query_terms.intersection(search_terms(message.text))
                frequency.update(token_cache[message.text])
            distinctive = set(sorted(frequency, key=lambda term: (frequency[term], term))[:3])

            def category(seq):
                identity = messages[seq - 1].id
                if identity in gold:
                    return "necessary"
                if identity in labels.irrelevant:
                    return "irrelevant"
                return "optional" if identity in labels.optional else "unlabelled"

            with gzip.open(path, "rt", encoding="utf-8") as file:
                trace = json.load(file)
            best = trace["bm25"][0][1] if trace["bm25"] else 0
            for seq, score in trace["bm25"]:
                words = token_cache[messages[seq - 1].text]
                raw["bm25", category(seq)].add(
                    {
                        "raw": score,
                        "gap_from_best": score - best,
                        "relative_strength": score / best if best else 1.0,
                        "distinctive_coverage": len(distinctive & words) / len(distinctive)
                        if distinctive
                        else 0.0,
                    }
                )
            for _, matches in trace["anchors"]:
                episodes = len({thread for _, thread, _ in matches})
                for rank, (seq, _, _) in enumerate(matches, 1):
                    raw["anchors", category(seq)].add(
                        {
                            "chronological_rank": rank,
                            "episode_matches": episodes,
                            "phrase_matches": len(matches),
                            "history_position": seq / len(messages),
                        }
                    )
            for score, seq, start, end in trace["semantic"]:
                raw["semantic", category(-seq)].add(
                    {
                        "cosine": score,
                        "winning_span_characters": end + start,
                    }
                )
            count += 1
    return {
        "cases": count,
        "by_path_and_label": {" / ".join(key): total.describe() for key, total in raw.items()},
    }


def label_positions():
    from .iteration8_checkpoint2 import adapt_synthetic, synthetic_rows

    positions = {}
    for row, _, build, _ in synthetic_rows():
        messages, _, labels = adapt_synthetic(row, "base", build)
        sequences = {message.id: seq for seq, message in enumerate(messages, 1)}
        positions[row["id"]] = (
            {sequences[key] for group in labels.groups for key in group},
            {sequences[key] for key in labels.optional - set().union(*labels.groups)},
            [(sequences[child], sequences[parent]) for child, parent in labels.dependencies],
            any(len(group) > 1 for group in labels.groups),
        )
    return positions


def context_classes(outcome, positions, trace):
    necessary, optional, dependencies, _ = positions
    sets = {}
    if trace is not None:
        sets = {
            "packed": set(trace["packed"]),
            "unrestricted": {int(seq) for seq in trace["admission"]}
            | {edge[1] for edge in trace["links"]},
        }
    metrics = {}
    for condition in ("packed", "unrestricted"):
        result = outcome[condition]
        selected = sets.get(condition, set())
        gold = len(selected & necessary) if trace is not None else len(result["hits"])
        helpful = len(selected & optional)
        metrics[f"{condition}_optional"] = helpful
        metrics[f"{condition}_unlabelled"] = (
            result["sources"] - result["irrelevant"] - gold - helpful
        )
        metrics[f"{condition}_broken_dependencies"] = sum(
            child in selected and parent not in selected for child, parent in dependencies
        )
    return metrics


def report(root, protocol):
    signature = digest(root / "criteria.json")
    representatives = arithmetic_representatives(families("A"))
    aggregates = defaultdict(Aggregate)
    calibration = defaultdict(Aggregate)
    cohort_clusters = defaultdict(Counter)
    conversation_totals = defaultdict(Counter)
    participant_totals = defaultdict(Counter)
    paired = defaultdict(lambda: defaultdict(lambda: [0, 0]))
    matched = defaultdict(Aggregate)
    matched_intervals = defaultdict(lambda: defaultdict(lambda: [0, 0]))
    path_scores = defaultdict(Counter)
    path_overlap = Counter()
    raw_scores = defaultdict(Aggregate)
    overlap_denominators = Counter()
    curves = defaultdict(Counter)
    heldout_sensitivity = defaultdict(Counter)
    coverage = defaultdict(Counter)
    trace_bytes = 0
    cutoff = read(root / "criteria.json")["criteria"]
    recon = root / "lexical-group-reconciliation.json"
    lexical_identities = read(recon) if recon.exists() else {}
    synthetic_positions = label_positions()
    original = read(PREVIOUS / "conversational/external-plan.json")["assignments"]
    convo = {
        row["key"]: row for row in read(BASELINES / "convomem-amendment.json")["assignments"]["A"]
    }
    detail_file = root / "case-diagnostics.jsonl"
    with detail_file.open("w", encoding="utf-8") as details:
        for key, unit in protocol["units"].items():
            track = unit["track"]
            corpus = unit["stratum"] if track == "conversational" else track
            fold = unit["fold"]
            cluster = (
                unit["stratum"]
                if unit["stratum"].startswith(
                    (
                        "fixed-node-weighted-route",
                        "logical-packing-rules",
                    )
                )
                else unit["cluster"]
            )
            variants = {}
            coverage[corpus]["planned_cases"] += len(unit["cases"])
            coverage[corpus]["planned_units"] += 1
            for case in unit["cases"]:
                source = root / "principal" / track / f"{opaque(key, case)}.json"
                if not source.exists():
                    continue
                row = read(source)
                if (row["signature"], row["family"], row["variant"]) != (
                    signature,
                    key,
                    case,
                ) or row["censored"]:
                    raise ValueError(f"Invalid or censored principal receipt: {source}.")
                if row["policies"].keys() != POLICIES.keys():
                    raise ValueError(f"Principal policies missing: {source}.")
                coverage[corpus]["cases"] += 1
                coverage[corpus][f"completed_{fold}"] += 1
                trace_bytes += row["trace_bytes"]
                groups = row["groups"]
                if track == "conversational":
                    for name, hits in lexical_identities.get(case, {}).items():
                        reference = row["baseline"][name]["provenance-v1"]
                        if reference["hit_count"] != len(hits):
                            raise ValueError("Reconciled lexical evidence differs from receipt.")
                        reference["missing"] = sorted(set(range(groups)) - set(hits))
                        del reference["hit_count"]
                strict = (
                    track == "synthetic"
                    and groups == 0
                    and (key in representatives or not unit["stratum"].startswith("A:standalone-"))
                )
                if case == "base":
                    coverage[corpus]["eligible_base_units"] += int(groups > 0 or strict)
                    coverage[corpus]["strict_base_units"] += int(strict)
                if case == "growth-25000":
                    coverage[corpus]["completed_25000_families"] += 1

                def category_name(label):
                    if label != "necessary" or track == "synthetic":
                        return label
                    return "supporting-session-member" if corpus == "rumba" else "annotated"

                for path in PATHS:
                    evidence = row["distributions"][path]
                    for bin_name, frequency in evidence["hist"].items():
                        label, score = bin_name.split("/")
                        path_scores[corpus, fold, path][f"{category_name(label)}/{score}"] += (
                            frequency
                        )
                    path_overlap[corpus, fold, path] += evidence["irrelevant_outranks_necessary"]
                    classes = evidence["stats"]
                    overlap_denominators[corpus, fold, path] += int(
                        bool(classes.get("necessary", {}).get("n"))
                        and bool(classes.get("irrelevant", {}).get("n"))
                    )
                    for category, statistics in classes.items():
                        raw_scores[corpus, fold, path, category_name(category)].add(
                            {k: v for k, v in statistics.items() if k != "n"}
                        )
                    for index, criterion in enumerate(GRID[path]):
                        entry = row["grid"][path][index]
                        calibration[corpus, fold, path, str(criterion)].add(
                            {
                                "cases": 1,
                                "groups": groups,
                                "hits": len(entry["hits"]),
                                "seeds": entry["seeds"],
                                "irrelevant": entry["irrelevant"],
                                "lost_vs_grid_origin": len(
                                    set(row["grid"][path][0]["hits"]) - set(entry["hits"])
                                ),
                            }
                        )
                        if fold == "validation":
                            heldout_sensitivity[corpus, cluster, path, str(criterion)].update(
                                cases=1,
                                groups=groups,
                                hits=len(entry["hits"]),
                                seeds=entry["seeds"],
                            )
                details_by_policy = {}
                exact_context = None
                positions = synthetic_positions.get(key)
                if positions is not None and any(positions[1:]):
                    with gzip.open(source.with_suffix(".json.gz"), "rt", encoding="utf-8") as file:
                        exact_context = json.load(file)["policies"]
                for name, outcome in row["policies"].items():
                    policy = name.removeprefix(VERSION + "-")
                    base = paired_fields(outcome, row["baseline"], groups)
                    operational = row["admission_ms"] + sum(
                        row["candidate_ms"][path] for path in POLICIES[name][0]
                    )
                    values = diag(outcome, strict, groups, base, operational)
                    if positions is not None:
                        trace = exact_context[name] if exact_context is not None else None
                        values.update(context_classes(outcome, positions, trace))
                    values.update(
                        prepare_ms=row["preparation"]["wall_ms"],
                        prepare_cpu_ms=row["preparation"]["cpu_ms"],
                        evaluator_wall_ms=row["wall_ms"],
                        evaluator_cpu_ms=row["cpu_ms"],
                        admission_ms=row["admission_ms"],
                        enumeration_cpu_ms=row["candidate_cost"]["cpu_ms"],
                        **{
                            f"enumerate_{path}_ms": row["candidate_ms"][path]
                            for path in POLICIES[name][0]
                        },
                        **outcome["phase_ms"],
                    )
                    seed_bin = 1 << (values["seeds"].bit_length() - 1) if values["seeds"] else 0
                    for axis, bucket in (
                        ("seeds_lower_bound", seed_bin),
                        ("packed_characters_lower_bound", values["packed_chars"] // 500 * 500),
                    ):
                        curves[corpus, policy, axis, str(bucket)].update(
                            cases=1,
                            groups=groups,
                            packed_hits=values["hits"],
                            unrestricted_hits=values["unrestricted_hits"],
                            context_chars=values["packed_chars"],
                        )
                    production = row["baseline"]["bm25-2"]["whole-bundle"]
                    values.update(
                        production_hits=baseline_hits(production, groups)[0],
                        production_chars=production["chars"],
                        production_strict_activated=int(strict and bool(production["sources"])),
                    )
                    for group in (
                        (corpus, "all", policy),
                        (corpus, fold, policy),
                        (corpus, f"archetype={unit['stratum']}", policy),
                        (corpus, f"required={groups}", policy),
                        (corpus, outcome.get("packing_sizing", "reference-serialization"), policy),
                    ):
                        aggregates[group].add(values)
                    cohort_clusters[corpus, cluster, policy].update(values)
                    if track == "conversational":
                        conversation_totals[corpus, key, policy].update(values)
                        participant_totals[corpus, original[key]["participant"], policy].update(
                            values
                        )
                    elif track == "convomem":
                        participant_totals[corpus, convo[key]["persona"], policy].update(values)
                        for fingerprint in convo[key]["conversations"]:
                            conversation_totals[corpus, fingerprint, policy].update(values)
                    for fixed, info in base.items():
                        for metric in ("delta_hits", "delta_chars"):
                            pair = paired[corpus, fold, policy, fixed, metric][cluster]
                            pair[0] += info[metric]
                            pair[1] += 1
                        if strict:
                            pair = paired[corpus, fold, policy, fixed, "delta_activation"][cluster]
                            pair[0] += values["strict_activated"] - info["baseline_active"]
                            pair[1] += 1
                    details_by_policy[policy] = {
                        "comparison": base,
                        "losses": outcome["losses"],
                        "unrestricted_hits": outcome["unrestricted"]["hits"],
                        "packed_hits": outcome["packed"]["hits"],
                    }
                    variants.setdefault(case, {})[policy] = values
                details.write(
                    json.dumps(
                        {
                            "track": track,
                            "corpus": corpus,
                            "family_or_conversation": key,
                            "variant": case,
                            "cluster": cluster,
                            "fold": fold,
                            "policies": details_by_policy,
                        }
                    )
                    + "\n"
                )
            if len(variants) == len(unit["cases"]):
                coverage[corpus]["complete_units"] += 1
            if track != "synthetic":
                continue
            for prefix, sizes in (
                ("similar", (10, 50, 100, 500)),
                ("unrelated", (10, 50, 100, 500)),
                ("growth", (250, 2500, 25000)),
                ("paraphrase", (0,)),
            ):
                names = [f"{prefix}-{size}" for size in sizes]
                expected = set(names) & set(unit["cases"])
                if expected and expected <= variants.keys() and "base" in variants:
                    coverage[corpus][f"complete_{prefix}_families"] += 1
                for index, name in enumerate(names):
                    control = "growth-250" if prefix == "growth" and index else "base"
                    if name not in variants or control not in variants:
                        continue
                    for policy, values in variants[name].items():
                        reference = variants[control][policy]
                        changes = {
                            f"delta_{metric}": values[metric] - reference[metric]
                            for metric in (
                                "packed_chars",
                                "unrestricted_chars",
                                "packed_irrelevant_chars",
                                "prepack_irrelevant_chars",
                                "seeds",
                                "hits",
                                "unrestricted_hits",
                                "packing_group_loss",
                                "retrieval_phases_ms",
                            )
                        }
                        comparison = control, name, policy
                        matched[comparison].add(
                            changes
                            | {
                                "base_packed_chars": reference["packed_chars"],
                                "base_irrelevant_chars": reference["packed_irrelevant_chars"],
                            }
                        )
                        for metric, change in changes.items():
                            pair = matched_intervals[*comparison, metric][cluster]
                            pair[0] += change
                            pair[1] += 1
    paired_results = {" / ".join(key): interval(values) for key, values in paired.items()}
    matched_results = {}
    for comparison, total in matched.items():
        entry = total.describe()
        entry["paired_intervals"] = {
            key: interval(matched_intervals[*comparison, key])
            for key in total.values
            if key.startswith("delta_")
        }
        for metric in ("packed_chars", "packed_irrelevant_chars"):
            key = f"delta_{metric}"
            paired_ci = entry["paired_intervals"][key].copy()
            base_key = "base_packed_chars" if metric == "packed_chars" else "base_irrelevant_chars"
            base = median(total.values[base_key])
            relative = median(total.values[key]) / base if base else None
            paired_ci["relative_median"] = relative
            paired_ci["material_growth"] = bool(
                relative is not None and relative >= 0.1 and paired_ci.get("ci95", [-1])[0] > 0
            )
            entry[key] = paired_ci
        matched_results[" / ".join(comparison)] = entry
    value = {
        "criteria": cutoff,
        "complete": all(item["cases"] == item["planned_cases"] for item in coverage.values()),
        "coverage": coverage,
        "trace_bytes": trace_bytes,
        "labelled_feature_probe": feature_probe(root, protocol),
        "annotation_units": {
            "synthetic": "required group",
            "rumba": "annotated session",
            "lufy": "annotated original turn",
            "convomem": "annotated original turn",
        },
        "exact_gemma_token_count": None,
        "metrics": {" / ".join(key): total.describe() for key, total in aggregates.items()},
        "by_source_component": {" / ".join(key): v for key, v in cohort_clusters.items()},
        "by_conversation": {" / ".join(key): v for key, v in conversation_totals.items()},
        "by_participant": {" / ".join(key): v for key, v in participant_totals.items()},
        "paired_internal_intervals": paired_results,
        "matched": matched_results,
        "direct_admission_sensitivity": {
            " / ".join(key): total.describe() for key, total in calibration.items()
        },
        "heldout_cluster_sensitivity": {
            " / ".join(key): v for key, v in heldout_sensitivity.items()
        },
        "recall_and_context_curves": {" / ".join(key): v for key, v in curves.items()},
        "path_score_histograms": {" / ".join(key): v for key, v in path_scores.items()},
        "path_overlap_cases": {" / ".join(key): v for key, v in path_overlap.items()},
        "path_overlap_denominators": {
            " / ".join(key): v for key, v in overlap_denominators.items()
        },
        "per_case_score_statistics": {
            " / ".join(key): v.describe() for key, v in raw_scores.items()
        },
    }
    write_json(root / "report.json", value)
    print(
        json.dumps(
            {
                "complete": value["complete"],
                "coverage": coverage,
                "criteria": cutoff,
                "path_overlap_cases": value["path_overlap_cases"],
                "trace_bytes": trace_bytes,
            },
            indent=2,
        )
    )
