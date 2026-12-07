"""Summarize exact pair mechanisms and frozen-score diagnostic comparisons."""

from collections import Counter, defaultdict
from pathlib import Path
from statistics import median

from iteration29_run import save
from iteration56_scores import average

from llm_memory_lab.iteration8 import digest, read
from llm_memory_lab.iteration9_scoring import bucket
from llm_memory_lab.iteration10 import require

OUT = Path("outputs/iteration56")


def term_projection(case, removed, calibration):
    """A one-term arithmetic ablation. Seed membership and packing are untouched."""
    source = {}
    for r in case["candidates"]:
        raw = sum(v for k, v in r["raw_bm25_term_contributions"].items() if k != removed)
        if raw < 0:
            source[r["sequence"]] = -raw
    largest = max(source.values(), default=1)
    scores = {}
    for r in case["candidates"]:
        if r["direct_seed_rank"] is None:
            continue
        i = r["sequence"]
        votes = {p: v["calibrated"] for p, v in r["channels"].items() if p != "bm25" and v}
        if i in source:
            votes["bm25"] = calibration["bm25"][bucket("bm25", source[i] / largest)]
        scores[i] = average(votes, calibration["weights"]) if votes else -1
    return {i: j for j, i in enumerate(sorted(scores, key=lambda i: (-scores[i], i)), 1)}


def identifier(q, c):
    return f"{q['case'][:8]}/{c['sequence']}"


def textcell(text, limit=110):
    text = " ".join(text.split()).replace("|", "\\|")
    return text if len(text) <= limit else text[:limit].rstrip() + "…"


def main():
    ledger = read(OUT / "scoring-ledger.json")
    counts = Counter()
    mechanisms = defaultdict(Counter)
    mechanism_targets = defaultdict(lambda: defaultdict(set))
    projects = defaultdict(Counter)
    rank_moves = defaultdict(list)
    protected = defaultdict(Counter)
    other_required = defaultdict(Counter)
    evidence_labels = Counter()
    lexical_leaders = Counter()
    weak_vote_sensitivity = Counter()
    cases = []
    markdown = [
        "# Iteration 56 case-by-case scoring diagnosis",
        "",
        "Case suffix after the slash is the original turn sequence. The competing source shown "
        "is the offer that first made the required original exceed capacity. The "
        "[complete scoring ledger](scoring-ledger.json) includes every ranked candidate, raw "
        "score, calibrated vote, all prior consumers and exact packing offers.",
        "",
        "| Case / seq | Question | Required original | Seed rank / full rank | Target score | "
        "Decisive source (seed rank, score) | First fit loss, chars | Exact numerical mechanism "
        "at the decisive offer or admission |",
        "| --- | --- | --- | ---: | ---: | --- | ---: | --- |",
    ]
    for q in ledger["cases"]:
        by_id = {c["id"]: c for c in q["candidates"]}
        counts["complete_scoring_rows"] += len(q["candidates"])
        counts["channel_scored_rows"] += sum(c["full_rank"] is not None for c in q["candidates"])
        counts["compression_pool_rows"] += sum(c["pool"] for c in q["candidates"])
        counts["direct_seed_rows"] += q["seed_count"]
        for name, data in q["protected_rank_diagnostics"].items():
            protected[name].update(data)
        focal = {row["original"] for row in q["targets"]}
        distractions = [
            c
            for c in q["candidates"]
            if c["direct_seed_rank"]
            and (
                ("irrelevant" in c["reviewed_roles"] or "separate" in c["reviewed_roles"])
                and not {"direct", "support"}.intersection(c["reviewed_roles"])
            )
        ]
        for c in q["candidates"]:
            if not c["direct_seed_rank"] or c["id"] in focal or "direct" not in c["reviewed_roles"]:
                continue
            for name, new in c["diagnostic_ranks"].items():
                values = other_required[name]
                values["eligible"] += 1
                values["rank_earlier"] += new < c["direct_seed_rank"]
                values["rank_later"] += new > c["direct_seed_rank"]
                if c["delivered"]["A"]:
                    values["was_delivered_in_A_rank_later"] += new > c["direct_seed_rank"]
                for r in distractions:
                    old_win = c["direct_seed_rank"] < r["direct_seed_rank"]
                    new_win = new < r["diagnostic_ranks"][name]
                    values["reviewed_distractor_pairs"] += 1
                    values["wins_gained"] += new_win and not old_win
                    values["wins_lost"] += old_win and not new_win
        terms = {k: term_projection(q, k, ledger["calibration"]) for k in q["search_terms"]}
        for original in q["candidates"]:
            lexical = original["channels"]["bm25"]
            semantic = original["channels"]["semantic"]
            if not (
                original["cutoff"] == "below_cutoff"
                and lexical
                and semantic
                and lexical["calibrated"] == ledger["calibration"]["bm25"][0]
                and original["channels"]["anchors"] is None
                and semantic["calibrated"] >= ledger["cutoff"]
            ):
                continue
            weak_vote_sensitivity["crossings_before_compression_tail"] += 1
            roles = original["reviewed_roles"]
            weak_vote_sensitivity[
                "reviewed_direct"
                if "direct" in roles
                else "reviewed_support"
                if "support" in roles
                else "explicit_irrelevant"
                if "irrelevant" in roles
                else "other_reviewed"
                if roles
                else "unreviewed"
            ] += 1
        for t in q["targets"]:
            c = by_id[t["original"]]
            ident = identifier(q, c)
            decisive_id = t["first_loss_of_fit"]["trigger"]
            rival = by_id[decisive_id]
            first = t["first_loss_of_fit"]
            case = {
                "case": q["case"],
                "question": q["question"],
                "target": c["id"],
                "sequence": c["sequence"],
                "seed_rank": c["direct_seed_rank"],
                "full_rank": c["full_rank"],
                "fused_score": c["fused_score"],
                "crossing_trigger": decisive_id,
                "crossing_trigger_seed_rank": rival["direct_seed_rank"],
                "crossing_context_chars": first["need_after"][0],
            }
            if c["direct_seed_rank"] is None:
                counts["optional_targets"] += 1
                weak = (
                    c["channels"]["bm25"] is not None
                    and c["channels"]["semantic"]["calibrated"] >= ledger["cutoff"]
                    and c["fused_score"] < ledger["cutoff"]
                )
                reason = (
                    "Lowest lexical vote diluted a qualifying semantic vote."
                    if weak
                    else "Semantic-only calibrated vote below cutoff."
                )
                case["why_optional"] = reason
                case["rank_without_weak_vote"] = None
                if weak:
                    promoted_score = c["channels"]["semantic"]["calibrated"]
                    case["rank_without_weak_vote"] = 1 + sum(
                        other["fused_score"] is not None
                        and (
                            other["fused_score"] > promoted_score
                            or (
                                other["fused_score"] == promoted_score
                                and other["sequence"] < c["sequence"]
                            )
                        )
                        for other in q["candidates"]
                        if other["id"] != c["id"]
                    )
                else:
                    case["candidate_growth_covering_target_at_cutoff"] = sum(
                        other["fused_score"] is not None
                        and c["fused_score"] <= other["fused_score"] < ledger["cutoff"]
                        for other in q["candidates"]
                    )
                counts["optional_weak_vote"] += weak
                counts["optional_semantic_floor"] += not weak
            else:
                counts["direct_targets"] += 1
                higher = [p for p in t["pair_comparisons"] if p["is_higher_direct"]]
                consumers = [
                    p
                    for p in t["pair_comparisons"]
                    if p["consumed_before_target_offer"] and p["is_higher_direct"]
                ]
                decisive = next(p for p in t["pair_comparisons"] if p["decisive_offer_trigger"])
                labels = Counter()
                for level, pairs in (
                    ("higher_ranked", higher),
                    ("earlier_actual_consumers", consumers),
                    ("decisive", [decisive]),
                ):
                    for p in pairs:
                        counts[f"{level}_pairs"] += 1
                        for mechanism in p["mechanisms"]:
                            mechanisms[level][mechanism] += 1
                            mechanism_targets[level][mechanism].add(ident)
                        if level == "earlier_actual_consumers":
                            label = "+".join(p["reviewed_roles"]) or "unreviewed"
                            labels[label] += 1
                            evidence_labels[label] += 1
                same = [p for p in higher if p["fusion_sign"] == 0]
                clustered = Counter()
                for p in consumers:
                    member = by_id[p["rival"]]
                    if member["conversation_id"] == c["conversation_id"]:
                        continue
                    vector = tuple(
                        (k, v["calibrated"] if v else None) for k, v in member["channels"].items()
                    )
                    clustered[member["conversation_id"], vector] += 1
                repeats = [count for count in clustered.values() if count >= 2]
                counts["targets_with_repeated_cross_conversation_vote_vector"] += bool(repeats)
                counts["cross_conversation_repeated_vote_groups"] += len(repeats)
                counts["cross_conversation_repeated_vote_occurrences"] += sum(repeats)
                no_support = sum(
                    1 not in p["raw_target_minus_rival_sign"].values() for p in consumers
                )
                no_score = not any(
                    1 in p["raw_target_minus_rival_sign"].values() for p in consumers
                )
                counts["direct_no_raw_favor_in_any_actual_rival"] += no_score
                counts["direct_all_actual_rivals_have_at_least_one_raw_favor"] += no_support == 0
                counts["direct_equal_score_precedents"] += bool(same)
                counts["direct_total_equal_score_precedents"] += len(same)
                if rival["raw_bm25_term_contributions"]:
                    strongest = min(
                        rival["raw_bm25_term_contributions"],
                        key=rival["raw_bm25_term_contributions"].get,
                    )
                    lexical_leaders[strongest] += 1
                for name, new_rank in c["diagnostic_ranks"].items():
                    up = sum(
                        p["diagnostic_order_prefers_target"].get(name, False) for p in consumers
                    )
                    cut = decisive["diagnostic_order_prefers_target"].get(name, False)
                    change = c["direct_seed_rank"] - new_rank
                    projects[name]["targets_rank_earlier"] += change > 0
                    projects[name]["targets_rank_later"] += change < 0
                    projects[name]["targets_overtake_decisive_rival"] += cut
                    projects[name]["earlier_actual_rivals_overtaken"] += up
                    projects[name]["targets_any_earlier_actual_rival_overtaken"] += up > 0
                    rank_moves[name].append(change)
                case["pair_counts"] = {
                    "higher_ranked": len(higher),
                    "actual_direct_consumers": len(consumers),
                    "earlier_exact_fused_ties": len(same),
                    "earlier_actual_consumer_labels": dict(labels),
                }
                case["decisive_pair"] = decisive
                case["diagnostic_ranks"] = c["diagnostic_ranks"]
                case["leave_one_term_out_ranks"] = {k: v[c["sequence"]] for k, v in terms.items()}
                case["decisive_rival_rank_without_each_term"] = {
                    k: v[rival["sequence"]] for k, v in terms.items()
                }
                if q["question"] == "What drinks do I like?":
                    case["earlier_actual_seeds_in_decisive_conversation"] = sum(
                        by_id[m]["conversation_id"] == rival["conversation_id"]
                        for m in t["prior_consumer_ids"]
                    )
                flags = decisive["mechanisms"]
                reason = " ? ".join(flags).replace("_", " ") or "Higher fused score."
                target_cos = c["channels"]["semantic"]
                rival_cos = rival["channels"]["semantic"]
                if target_cos and rival_cos:
                    reason = (
                        f"Cosine {target_cos['raw']:.3f} vs {rival_cos['raw']:.3f}, "
                        f"calibrated {target_cos['calibrated']:.3f} vs "
                        f"{rival_cos['calibrated']:.3f}. {reason}"
                    )
            cases.append(case)
            rival_text = textcell(rival["text"], 70)
            markdown.append(
                f"| {ident} | {textcell(q['question'])} | {textcell(c['text'])} | "
                f"{c['direct_seed_rank'] or '—'} / {c['full_rank']} | {c['fused_score']:.6f} | "
                f"{rival_text} ({rival['direct_seed_rank'] or '—'}, {rival['fused_score']:.6f}) | "
                f"{first['need_before'][0]} → {first['need_after'][0]} | {reason} |"
            )
    require(len(cases) == 33 and counts["direct_targets"] == 28, "Wrong diagnostic scope")
    (OUT / "case-diagnoses.md").write_text("\n".join(markdown) + "\n", encoding="utf-8")
    save(
        OUT / "summary.json",
        {
            "ledger_sha256": digest(OUT / "scoring-ledger.json"),
            "counts": counts,
            "mechanisms": {k: dict(v) for k, v in mechanisms.items()},
            "mechanism_target_counts": {
                k: {m: len(v) for m, v in s.items()} for k, s in mechanism_targets.items()
            },
            "mechanism_target_ids": {
                k: {m: sorted(v) for m, v in s.items()} for k, s in mechanism_targets.items()
            },
            "weak_vote_cutoff_sensitivity": weak_vote_sensitivity,
            "actual_competitor_labels": evidence_labels,
            "decisive_bm25_leading_terms": lexical_leaders,
            "diagnostic_order_impacts": {
                k: dict(v) | {"median_seed_positions_gained": median(rank_moves[k])}
                for k, v in projects.items()
            },
            "protected_order_impacts": protected,
            "non_target_required_order_impacts": other_required,
            "targets": cases,
        },
    )
    print("Summarized 33 target originals and all observed ranking comparisons.")


if __name__ == "__main__":
    main()
