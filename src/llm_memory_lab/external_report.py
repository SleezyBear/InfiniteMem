"""Aggregate frozen-policy measurements and pair LongMemEval histories."""

import json
from collections import Counter, defaultdict


def divide(numerator, denominator):
    return numerator / denominator if denominator else None


def accumulate(total, row):
    score, screen, limits = row["score"], row["eligibility"], row["limits"]
    total.update(
        evaluated=1,
        context_characters=row["size"]["characters"],
        context_utf8_bytes=row["size"]["utf8_bytes"],
        sources=row["source_count"],
        source_fraction=score["source_fraction"],
        history_character_fraction=score["history_character_fraction"],
        budget_omitted_sources=len(limits["budget_omitted_ids"]),
        budget_affected=int(bool(limits["budget_omitted_ids"])),
        overflow=int(limits["budget_overflow"]),
        final_over_budget=int(
            row["size"]["characters"] > row["configuration"]["max_context_chars"]
        ),
        unannotated_sources=score["unannotated_sources"],
        evaluations_with_sources=int(bool(row["source_count"])),
        evaluations_with_annotations=int(bool(score["turns"] or score["sessions"])),
        evaluation_ms=score["evaluation_ms"],
    )
    for phase, duration in row["timings_ms"].items():
        if duration is not None:
            total.update({f"timing:{phase}": duration, f"timed:{phase}": 1})
    total.update(
        {
            "timing:retrieval_and_assembly": row["timings_ms"]["retrieval"]
            + row["timings_ms"]["assembly"],
            "timed:retrieval_and_assembly": 1,
        }
    )
    if screen["turn"]:
        hits, turns = score["hits"], score["turns"]
        total.update(
            turn_eligible_evaluated=1,
            turns=turns,
            hits=hits,
            recall_sum=hits / turns,
            any=int(hits > 0),
            all=int(hits == turns),
            none=int(hits == 0),
            partial=int(0 < hits < turns),
            gold_over_budget=int(score["gold_exceeds_budget"]),
        )
        if score["gold_exceeds_budget"]:
            total.update(
                over_budget_hits=hits, over_budget_turns=turns, over_budget_all=int(hits == turns)
            )
        total.update({f"stage:{stage}": count for stage, count in score["by_stage"].items()})
        total.update({f"miss:{stage}": count for stage, count in score["missed_by_stage"].items()})
    if screen["session"]:
        hits, sessions = score["session_hits"], score["sessions"]
        total.update(
            session_eligible_evaluated=1,
            sessions=sessions,
            session_hits=hits,
            session_recall_sum=hits / sessions,
            all_sessions=int(hits == sessions),
        )


def results(total, population):
    n, turn, session = (
        total[k] for k in ("evaluated", "turn_eligible_evaluated", "session_eligible_evaluated")
    )
    return {
        "population": dict(population),
        "primary_excluded": population["released"] - population["primary_eligible"],
        "strict_turn_excluded": population["released"] - population["turn_eligible"],
        "unevaluated_planned": max(0, population["planned"] - n),
        "counts_and_sums": dict(total),
        "turn_micro_recall": divide(total["hits"], total["turns"]),
        "turn_macro_recall": divide(total["recall_sum"], turn),
        "any_turn_hit_rate": divide(total["any"], turn),
        "all_annotated_turn_rate": divide(total["all"], turn),
        "session_micro_recall": divide(total["session_hits"], total["sessions"]),
        "session_macro_recall": divide(total["session_recall_sum"], session),
        "all_supporting_sessions_rate": divide(total["all_sessions"], session),
        "means": {
            key: divide(total[key], n)
            for key in (
                "context_characters",
                "context_utf8_bytes",
                "sources",
                "source_fraction",
                "history_character_fraction",
                "unannotated_sources",
                "evaluation_ms",
            )
        },
        "mean_phase_ms": {
            key[7:]: divide(value, total[f"timed:{key[7:]}"])
            for key, value in total.items()
            if key.startswith("timing:")
        },
    }


def summarize(paths, populations, audit, descriptor):
    totals = defaultdict(Counter)
    build = defaultdict(Counter)
    for path in paths:
        history = json.loads(path.read_text(encoding="utf-8"))
        split = history["partition"]
        build[split].update(
            histories=1, parsing_ms=history["parsing_ms"], adaptation_ms=history["adaptation_ms"]
        )
        if "history_evaluation_wall_ms" in history:
            build[split].update(
                history_evaluation_wall_ms=history["history_evaluation_wall_ms"],
                histories_with_wall_time=1,
            )
        build[split].update(history["preparation"])
        for row in history["rows"]:
            policy = row["policy"]
            labels = row["labels"]
            tags = [
                ("overall", "all"),
                ("category", labels["category"]),
                ("cohort", labels["cohort"]),
            ]
            if row["eligibility"]["primary"]:
                tags.extend((("primary", "all"), ("primary_category", labels["category"])))
            else:
                # Preserve the evaluated question count for the primary view without scoring it.
                totals[split, policy, "primary", "all"].update(evaluated_nonprimary=1)
            if "conversation_number" in history["audit"]:
                conversation = str(history["audit"]["conversation_number"])
                tags.append(("conversation", conversation))
                if row["eligibility"]["primary"]:
                    tags.append(("primary_conversation", conversation))
            tags.extend(("eligibility_reason", reason) for reason in row["eligibility"]["reasons"])
            for group, label in tags:
                accumulate(totals[split, policy, group, label], row)
    output = {
        "run": descriptor,
        "completed_histories": len(paths),
        "population_audit": audit,
        "shared_preparation_sums": build,
        "results": {},
    }
    filters = set(totals)
    for split, group, label in populations:
        for policy in descriptor["policies"]:
            filters.add((split, policy, group, label))
            if group in ("overall", "category", "conversation"):
                filters.add(
                    (split, policy, f"primary_{group}" if group != "overall" else "primary", label)
                )
    for split, policy, group, label in sorted(filters):
        primary = group == "primary" or group.startswith("primary_")
        base = "overall" if group == "primary" else group.removeprefix("primary_")
        population = populations[split, base, label].copy()
        if primary:
            population["planned"] = population["planned_primary"]
        value = results(totals[split, policy, group, label], population)
        output["results"].setdefault(split, {}).setdefault(policy, {}).setdefault(group, {})[
            label
        ] = value
    return output


def paired_oracle_small(oracle, small):
    return paired_longmemeval(oracle, small, "oracle", "small")


def paired_longmemeval(first_dir, second_dir, first_variant, second_variant):
    def results_by_question(directory, variant):
        run = json.loads((directory / "run.json").read_text(encoding="utf-8"))
        if (run["dataset"], run["variant"]) != ("longmemeval", variant):
            raise ValueError(f"Expected a LongMemEval {variant} run at {directory}.")
        rows = {}
        for path in sorted(directory.glob("*/histories/*.json")):
            history = json.loads(path.read_text(encoding="utf-8"))
            for row in history["rows"]:
                labels = row["labels"]
                rows[labels["original_question"], row["policy"]] = (
                    history["partition"],
                    labels["category"],
                    row["eligibility"],
                    row["score"],
                )
        plan = json.loads((directory / "partitions.json").read_text(encoding="utf-8"))
        return run, plan, rows

    left, left_plan, baseline = results_by_question(first_dir, first_variant)
    right, right_plan, comparison = results_by_question(second_dir, second_variant)
    if (
        left_plan != right_plan
        or left["oracle_pairing_source"] != right["oracle_pairing_source"]
        or (first_variant == "oracle" and left["source"] != right["oracle_pairing_source"])
        or left["policies"] != right["policies"]
        or left["semantic_signature"] != right["semantic_signature"]
    ):
        raise ValueError("Pair runs with identical partitions, Oracle pin and frozen policies.")
    totals = defaultdict(Counter)
    for key in sorted(baseline.keys() & comparison.keys()):
        split, category, eligible, first = baseline[key]
        other_split, other_category, other_eligible, second = comparison[key]
        if (split, category) != (other_split, other_category):
            raise ValueError("Paired question metadata differs.")
        for group in ("all", category):
            total = totals[split, key[1], group]
            total.update(matched=1)
            for flag, hit, available in (
                ("primary", "hits", "turns"),
                ("session", "session_hits", "sessions"),
            ):
                if eligible[flag] and other_eligible[flag]:
                    a, b = first[hit] / first[available], second[hit] / second[available]
                    total.update(
                        {
                            f"{flag}_eligible": 1,
                            f"{flag}_{first_variant}_sum": a,
                            f"{flag}_{second_variant}_sum": b,
                            f"{flag}_{second_variant}_lower": int(b < a),
                            f"{flag}_{second_variant}_higher": int(b > a),
                            f"{flag}_{second_variant}_equal": int(b == a),
                        }
                    )
    paired = {}
    for (split, policy, group), total in sorted(totals.items()):
        for flag in ("primary", "session"):
            for variant in (first_variant, second_variant):
                total[f"{flag}_{variant}_macro_recall"] = divide(
                    total[f"{flag}_{variant}_sum"], total[f"{flag}_eligible"]
                )
            total[f"{flag}_{second_variant}_minus_{first_variant}"] = divide(
                total[f"{flag}_{second_variant}_sum"] - total[f"{flag}_{first_variant}_sum"],
                total[f"{flag}_eligible"],
            )
        paired.setdefault(split, {}).setdefault(policy, {})[group] = dict(total)
    return {
        f"{first_variant}_source": left["source"],
        f"{second_variant}_source": right["source"],
        "split_version": left["split_version"],
        "results": paired,
    }


def render_summary(report):
    run = report["run"]
    title = f"{run['dataset']} {run['variant']}"
    planned = report["planned_questions_per_policy"]
    evaluated = min(report["evaluated_questions_by_policy"].values())
    lines = [
        f"# {title} retrieval evaluation",
        "",
        f"{report['status'].capitalize()} {run['mode']} evaluation. "
        f"{evaluated} of {planned} planned questions per policy across "
        f"{report['completed_histories']} histories.",
        "",
        "Turn recall uses resolved text-supported annotations. All counts refer to the "
        "selected partition and policy. Session metrics use their own eligibility rules.",
        "",
    ]
    if not report["full_population_scan"]:
        lines.extend(
            ["Population scan interrupted. Released and eligibility counts may be incomplete.", ""]
        )

    def pct(value):
        return "—" if value is None else f"{value:.1%}"

    for partition, policies in report["results"].items():
        lines.extend([f"## {partition.title()}", ""])
        for group, heading in (
            ("overall", "All questions"),
            ("category", "By category"),
            ("conversation", "By conversation"),
            ("cohort", "By cohort"),
            ("eligibility_reason", "By exclusion reason"),
        ):
            if not any(group in sections for sections in policies.values()):
                continue
            if group == "cohort":
                lines.extend(
                    ["Cohort recall uses all resolvable annotated turns in that cohort.", ""]
                )
            lines.extend(
                [
                    f"### {heading}",
                    "",
                    "| Policy | Group | Released | Evaluated | Text eligible | Turn n | Micro "
                    "| Macro | Any | All | Session n | Session micro | Mean chars | Mean sources |",
                    "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
                ]
            )
            for policy, sections in policies.items():
                for label, value in sections.get(group, {}).items():
                    primary = "primary" if group == "overall" else f"primary_{group}"
                    turn = sections.get(primary, {}).get(label, value)
                    count = value["counts_and_sums"]
                    population = value["population"]
                    chars, sources = (
                        value["means"][key] for key in ("context_characters", "sources")
                    )
                    line = [
                        f"`{policy}`",
                        label,
                        population.get("released", 0),
                        count.get("evaluated", 0),
                        population.get("primary_eligible", 0),
                        turn["counts_and_sums"].get("turn_eligible_evaluated", 0),
                        pct(turn["turn_micro_recall"]),
                        pct(turn["turn_macro_recall"]),
                        pct(turn["any_turn_hit_rate"]),
                        pct(turn["all_annotated_turn_rate"]),
                        count.get("session_eligible_evaluated", 0),
                        pct(value["session_micro_recall"]),
                        f"{chars:.0f}" if chars is not None else "—",
                        f"{sources:.2f}" if sources is not None else "—",
                    ]
                    lines.append("| " + " | ".join(map(str, line)) + " |")
            lines.append("")
    return "\n".join(lines)
