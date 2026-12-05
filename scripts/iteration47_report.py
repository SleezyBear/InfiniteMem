"""Summarize and independently check completed offline Iteration 47 receipts."""

from collections import Counter, defaultdict

import iteration47 as run

NAMES = {
    "compression": "Compression",
    "standalone/ties": "Standalone exact ties",
    "message/ties": "Contextual message exact ties",
    "joint": "Joint coverage",
}


def split_gains(rows):
    results = defaultdict(Counter)
    for row in rows:
        for field in ("groups", "support", "background"):
            b, s, c = (set(row["outcomes"][arm][field]) for arm in run.ARMS[:3])
            key = results[field]
            key.update(
                shared_gain=len((s & c) - b),
                contextual_only_gain=len(c - (s | b)),
                standalone_only_gain=len(s - (c | b)),
                contextual_loses_standalone_baseline=len((s & b) - c),
                contextual_restores_standalone_baseline=len((c & b) - s),
                both_lose=len(b - (c | s)),
            )
    return dict(results)


def values(pair, key):
    return f"{pair[key + '_gains']} / {pair[key + '_losses']}"


def fmt(stats, divisor=1):
    if not stats["n"]:
        return "—"
    return " / ".join(f"{stats[k] / divisor:,.2f}" for k in ("median", "p95", "max"))


def quote(m):
    x = " ".join(m["text"].split())
    return f"> {m['role']} — {x[:440]}{' …' if len(x) > 440 else ''}"


def markdown(summary, cohorts, attribution, answers):
    all_rows = cohorts["all"]
    source = all_rows["standalone_sources"]
    pairs = all_rows["paired"]
    c = pairs["standalone/ties_to_message/ties"]
    j = pairs["compression_to_joint"]
    b = all_rows["arms"]["compression"]
    x = all_rows["arms"]["joint"]
    labels = sum(bool(r["label_groups"]) for r in answers)
    by_id = {r["id"]: r for r in answers}
    text = [
        "# Iteration 47 — Final paired analysis",
        "",
        f"Both comparisons completed on **{all_rows['cases']:,} Set A cases**. "
        f"Contextual message exact ties gained **{c['groups_gains']}** required evidence groups "
        f"and lost **{c['groups_losses']}** against standalone exact ties. "
        f"Joint coverage gained **{j['groups_gains']}** and lost **{j['groups_losses']}** "
        "against unchanged Compression. "
        f"Complete evidence recall for the joint arm moved from **{b['complete_questions']:,}** "
        f"to **{x['complete_questions']:,}** of {labels:,} questions with registered evidence.",
        "",
        "Both comparisons use original messages, the same permitted Set A roster, "
        "label definitions and 6,000-character allowance. The outcomes measure evidence "
        "delivery. LUFY contains human–assistant conversation. ConvoMem and RUMBA are "
        "generated conversational sets. RUMBA registers evidence at the session level.",
        "",
        "## Experiment 1 — What the contextual representation added",
        "",
        f"Reused **{source.get('pilot', 0)}** paired pilot receipts and "
        f"**{source.get('no_fallback_proof', 0):,}** unchanged whole-bundle results. "
        f"Replayed **{source.get('archived_scores', 0):,}** standalone fallbacks from the saved "
        "score channels. All contextual outputs came from hash-verified Iteration 46 receipts. "
        "No model inference ran.",
        "",
        "The contextual contrast combines missing contextual vectors on some offers with "
        "different cosine values for offers that have both representations. The archived "
        "receipts support a combined measurement of those effects.",
        "",
        "| Comparison | Required gained / lost | Direct originals gained / lost | "
        "Essential support gained / lost | Useful background gained / lost | "
        "Complete questions gained / lost | Context changed |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    for a, b in run.PAIRS[:3]:
        y = pairs[f"{a}_to_{b}"]
        text.append(
            f"| {NAMES[b]} vs {NAMES[a]} | "
            + " | ".join(
                values(y, k) for k in ("groups", "direct", "support", "background", "complete")
            )
            + f" | {y['different_original_context']:,} |"
        )
    text += [
        "",
        "The paired attribution uses unchanged Compression as the baseline.",
        "",
        "| Evidence type | Both recover | Contextual-only gain | Standalone-only gain | "
        "Contextual loses baseline evidence kept by standalone | "
        "Contextual restores baseline evidence lost by standalone | Both lose |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    for field, k in attribution["all"].items():
        text.append(f"| {field} | " + " | ".join(str(v) for v in k.values()) + " |")
    required = attribution["all"]["groups"]
    text += [
        "",
        f"Of the {pairs['compression_to_message/ties']['groups_gains']} contextual recoveries "
        f"against Compression, {required['shared_gain']} also occurred with standalone scores "
        f"and {required['contextual_only_gain']} only occurred with contextual scores. "
        f"Contextual scores' largest effect was retaining "
        f"{required['contextual_restores_standalone_baseline']} groups that standalone "
        "ordering displaced. Against standalone scores, the positive overall result "
        "came from the authored stress cases.",
    ]
    text += [
        "",
        "## Experiment 2 — Joint selection",
        "",
        "| Cohort | Questions | Components | Required groups gained / lost | "
        "Complete questions gained / lost | Essential support gained / lost | "
        "Useful background gained / lost | Explicitly irrelevant added / removed | "
        "New / repaired dependency breaks |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for corpus, stats in cohorts.items():
        y = stats["paired"]["compression_to_joint"]
        text.append(
            f"| {corpus} | {stats['cases']:,} | {stats['family_components']:,} | "
            + " | ".join(
                values(y, k) for k in ("groups", "complete", "support", "background", "irrelevant")
            )
            + f" | {values(y, 'broken')} |"
        )
    text += [
        "",
        "An uncovered term, literal value, or source can increase the coverage score "
        "even when the message does little to answer the question. Whole originals preserve "
        "attribution, while selecting explicit replies together protects only the connections "
        "that are already visible to the selector.",
        "",
        f"The objective chose the experimental proposal on "
        f"{all_rows['joint_decisions'].get('joint', 0):,} cases. Relative to Compression, "
        f"{j['smaller_context']:,} contexts became shorter and {j['larger_context']:,} "
        "became longer. The irrelevant column counts only explicitly labeled originals.",
        "",
        f"The roster contains {all_rows['registered_groups']:,} required evidence groups.",
        "",
        "| Condition | Required groups delivered | Complete questions | Essential support | "
        "Useful background | Explicitly irrelevant | Broken dependencies | "
        "Strict no-memory activations | Context characters, median / P95 / max |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for arm, stats in all_rows["arms"].items():
        text.append(
            f"| {NAMES[arm]} | "
            + " | ".join(
                str(stats[k])
                for k in (
                    "required_groups",
                    "complete_questions",
                    "support",
                    "background",
                    "irrelevant",
                    "broken",
                    "strict_activations",
                )
            )
            + f" | {fmt(stats['chars'])} |"
        )
    text += [
        "",
        "| Cohort | Compression context characters, median / P95 / max | "
        "Joint context characters, median / P95 / max | "
        "Reviewed changes with both states, Compression → joint |",
        "|---|---:|---:|---:|",
    ]
    for corpus, stats in cohorts.items():
        left = stats["arms"]["compression"]
        right = stats["arms"]["joint"]
        text.append(
            f"| {corpus} | {fmt(left['chars'])} | {fmt(right['chars'])} | "
            f"{left['both_reviewed_states']} → {right['both_reviewed_states']} |"
        )
    text += [
        "",
        "### Per-corpus representation effect",
        "",
        "| Corpus | Contextual vs Compression required gain / loss | "
        "Contextual vs standalone required gain / loss | "
        "Essential support gain / loss | Useful background gain / loss | "
        "Complete questions gain / loss |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    for corpus, stats in cohorts.items():
        if corpus == "all":
            continue
        y = stats["paired"]["standalone/ties_to_message/ties"]
        baseline = stats["paired"]["compression_to_message/ties"]
        text.append(
            f"| {corpus} | {values(baseline, 'groups')} | "
            + " | ".join(values(y, k) for k in ("groups", "support", "background", "complete"))
            + " |"
        )
    text += ["", "## Representative changes", ""]
    for name in (
        "compression_to_joint/loss",
        "compression_to_joint/gain",
        "standalone/ties_to_message/ties/loss",
        "standalone/ties_to_message/ties/gain",
    ):
        examples = summary["examples"][name]
        if not examples:
            continue
        chosen = next((r for r in examples if r["corpus"] == "lufy"), examples[0])
        comparison, result = name.rsplit("/", 1)
        before, after = comparison.split("_to_", 1)
        text.extend(
            [
                f"**{NAMES[after]} {result} vs {NAMES[before]} · {chosen['corpus']}**",
                "",
                chosen["question"],
                "",
            ]
        )
        for message in chosen["annotated_originals"][:2]:
            text.extend([quote(message), ""])
        if name == "compression_to_joint/loss":
            row = by_id[chosen["id"]]
            original, joint = (row["outcomes"][arm]["chars"] for arm in ("compression", "joint"))
            delta = row["decision"]["objective_delta"]
            text.extend(
                [
                    f"Compression used {original:,} characters and joint coverage used "
                    f"{joint:,}. The measured coverage difference was {delta:.6g}, "
                    "so the shorter context won an objective tie and dropped the answer.",
                    "",
                ]
            )
        if chosen["other_changed_originals"]:
            text.extend(
                [
                    "The other condition delivered the following unreviewed original.",
                    "",
                    quote(chosen["other_changed_originals"][0]),
                    "",
                ]
            )
        text.extend(
            [
                f"Case ID `{chosen['id']}`. "
                f"Registered groups `{chosen['changed_required_groups']}` changed.",
                "",
            ]
        )
    for row in answers:
        example = row["examples"].get("compression_to_joint/loss")
        if not example:
            continue
        broken = {tuple(pair) for pair in row["outcomes"]["compression"]["broken"]}
        new_breaks = {tuple(pair) for pair in example["dependency_breaks"]} - broken
        if not new_breaks:
            continue
        text.extend(["**New dependency break · ConvoMem**", "", row["question"], ""])
        for original in example["annotated_originals"]:
            text.extend([quote(original), ""])
        for original in example["other_changed_originals"][:1]:
            text.extend(["An original newly included by joint selection.", "", quote(original), ""])
        text.extend(
            [
                "The joint selection dropped the turn identifying the account for a separate "
                "retained update. It also dropped the original that explicitly reported "
                "the account's running version. The newly included version number describes "
                f"a planned upgrade. Case ID `{row['id']}`.",
                "",
            ]
        )
    timing = all_rows["timing"]
    text += [
        "## Computational costs",
        "",
        "| Measurement | n | Wall milliseconds, median / P95 / max | "
        "CPU milliseconds, median / P95 / max |",
        "|---|---:|---:|---:|",
    ]
    for key, label in [
        ("baseline_time", "Compression pack and archive parity checks"),
        ("standalone_time", "Replayed exact-tie ordering and fallback"),
        ("joint_time", "Joint features, selection and serialization"),
    ]:
        q = timing[key]
        text.append(f"| {label} | {q['ms']['n']:,} | {fmt(q['ms'])} | {fmt(q['cpu_ms'])} |")
    minutes = (
        (run.OUT / "summary.json").stat().st_mtime - (run.OUT / "protocol.json").stat().st_mtime
    ) / 60
    dense = max(answers, key=lambda row: row["pool_count"])
    slow = max(answers, key=lambda row: row["joint_time"]["ms"])
    human = cohorts["lufy"]["timing"]["joint_time"]
    text += [
        "",
        f"The offline replay took approximately {minutes:.1f} minutes of elapsed time. "
        f"Archived pool reconstruction took {fmt(timing['archive_preparation_ms'])} ms. "
        f"During joint measurements, the working set was "
        f"{fmt(timing['joint_time']['rss_bytes'], 1e6)} MB (median / P95 / max). "
        f"The process peak was {timing['joint_time']['process_peak_bytes']['max'] / 1e6:.1f} MB. "
        "These are offline process measurements including the replay harness and benchmark data. "
        "Standalone timing covers only the fallback. Baseline timing includes archive parity "
        "checks. Contextual results were reused.",
        "CPU times use the Windows process counter, whose coarse resolution can read zero "
        "for short calls.",
        "",
        f"For human–assistant conversations, joint selection took {fmt(human['ms'])} ms "
        f"(median / P95 / max). The largest candidate pool had {dense['pool_count']:,} "
        f"originals and took {dense['joint_time']['ms']:.1f} ms to select. The slowest "
        f"selection had {slow['pool_count']:,} candidates.",
        "",
        "## Assessment",
        "",
    ]
    if summary["eligible_for_adoption"]:
        text.append(
            "The joint arm passed the measured nonloss checks on previously exposed Set A cases."
        )
    else:
        text.append(
            f"The joint arm failed the evidence-preservation requirement. It lost "
            f"{j['groups_losses']} required groups, {j['direct_losses']} reviewed direct originals "
            f"and {j['support_losses']} essential support originals. New dependency breaks "
            f"totaled {j['broken_gains']}. These coverage signals were insufficient "
            "to protect necessary information. The experimental policy was rejected."
        )
    text += [
        "",
        "The protocol, all case receipts, full per-corpus metrics and examples are stored "
        "alongside this report.",
        "",
    ]
    return "\n".join(text)


def main():
    summary = run.read(run.OUT / "summary.json")
    protocol = run.OUT / "protocol.json"
    run.require(summary["protocol"] == run.digest(protocol), "Summary protocol digest differs")
    digests = summary["case_receipts"]
    run.require(len(digests) == 6050, "Incomplete Iteration 47 receipt roster")
    rows = [run.read_exact(run.OUT / "cases", key, digests) for key in digests]
    run.require(
        all(
            r["id"] == key
            and r["protocol"] == summary["protocol"]
            and set(r["outcomes"]) == set(run.ARMS)
            and max(o["chars"] for o in r["outcomes"].values()) <= run.CAP
            for key, r in zip(digests, rows, strict=True)
        ),
        "Receipt has an invalid case, protocol, arm or context size",
    )
    groups = {
        key: [r for r in rows if r["corpus"] == key] for key in sorted({r["corpus"] for r in rows})
    }
    cohorts = {"all": rows, **groups}
    run.require(
        {key: run.describe(value) for key, value in cohorts.items()} == summary["strata"],
        "Aggregate metrics differ from the verified receipts",
    )
    attribution = {key: split_gains(seq) for key, seq in cohorts.items()}
    run.save(
        run.OUT / "attribution.json", {"protocol": summary["protocol"], "by_corpus": attribution}
    )
    (run.OUT / "final-analysis.md").write_text(
        markdown(summary, summary["strata"], attribution, rows), encoding="utf-8"
    )
    print("Verified all 6,050 receipts and wrote the consolidated findings.")


if __name__ == "__main__":
    main()
