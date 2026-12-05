"""Verify Iteration 49 receipts and compare recorded context outcomes."""

from collections import Counter

from iteration29_run import save
from iteration47 import read_exact
from iteration49 import CAP, OUT, P47

from llm_memory_lab.iteration8 import digest, read
from llm_memory_lab.iteration8_threshold_eval import distribution
from llm_memory_lab.iteration10 import require

FIELDS = ("groups", "direct", "support", "background", "broken", "irrelevant")


def paired(rows, outcome):
    counts, components = Counter(), set()
    sizes = []
    for row in rows:
        a, b = row["compression"], outcome(row)
        for field in FIELDS:
            old, new = [
                {tuple(v) if isinstance(v, list) else v for v in value[field]} for value in (a, b)
            ]
            counts[f"{field}_gain"] += len(new - old)
            counts[f"{field}_loss"] += len(old - new)
            if field == "groups" and new - old and row["potential"]["annotation_unit"] == "message":
                components.add(row["cluster"])
                counts["message_group_gain"] += len(new - old)
            if field == "groups" and row["potential"]["annotation_unit"] == "session":
                counts["session_group_gain"] += len(new - old)
                counts["session_group_loss"] += len(old - new)
        complete_a, complete_b = [
            row["groups"] > 0 and len(x["groups"]) == row["groups"] for x in (a, b)
        ]
        counts["complete_gain"] += complete_b and not complete_a
        counts["complete_loss"] += complete_a and not complete_b
        counts["complete"] += complete_b
        counts["required"] += len(b["groups"])
        counts["states_both"] += b["both_states"]
        counts["strict_activations"] += row["strict"] and bool(b["original_ids"])
        counts["changed"] += b["original_ids"] != a["original_ids"]
        sizes.append(b["chars"])
    return dict(counts) | {
        "cases": len(rows),
        "message_gain_components": len(components),
        "characters": distribution(sizes),
    }


def topology(rows):
    total = Counter()
    hops, low_runs, missing_runs = Counter(), Counter(), Counter()
    for row in rows:
        p = row["potential"]
        total.update(
            {
                field: p[field]
                for field in (
                    "edges",
                    "explicit_edges",
                    "roots",
                    "leading_roots",
                    "full_nodes",
                    "leading_nodes",
                    "adjacency_nodes",
                )
            }
        )
        for key in ("full_hits", "full_omitted", "newly_reachable", "pool_hits"):
            total[key] += len(p[key])
        target = "message" if p["annotation_unit"] == "message" else "session"
        total[f"reachable_but_omitted_{target}"] += len(p["full_omitted"])
        total["leading_loses_reach"] += len(set(p["full_hits"]) - set(p["leading_hits"]))
        total["adjacency_adds_reach"] += len(set(p["adjacency_hits"]) - set(p["full_hits"]))
        total["full_reconstructs_question"] += (
            row["groups"] > 0 and len(p["full_hits"]) == row["groups"]
        )
        for hop, lows, missing, _ in p["shortest_witness"].values():
            hops[hop] += 1
            low_runs[lows] += 1
            missing_runs[missing] += 1
        total.update(row["signals"])
    return dict(total) | {
        "cases": len(rows),
        "witness_hops": dict(hops),
        "witness_low_runs": dict(low_runs),
        "witness_missing": dict(missing_runs),
    }


def graph_metrics(rows):
    if not rows:
        return {}
    result = {}
    for name in rows[0]["variants"]:
        work = Counter()
        elapsed, pack_time = [], []
        for row in rows:
            candidate = row["variants"][name]
            stats = candidate["work"]
            work.update({k: v for k, v in stats.items() if isinstance(v, int)})
            uncovered = set(row["potential"]["full_hits"]) - set(stats["reachable_hits"])
            work["missing_relative_to_full_roots"] += len(uncovered)
            start = "leading-unlimited" if name.startswith("leading-") else "all-unlimited"
            unlimited = row["variants"][start]["work"]["reachable_hits"]
            stopped = set(unlimited) - set(stats["reachable_hits"])
            work["missed_specifically_from_termination"] += len(stopped)
            work["termination_misses_message"] += (
                len(stopped) if row["potential"]["annotation_unit"] == "message" else 0
            )
            elapsed.append(row["graph_ms"] + candidate["traversal"]["ms"])
            pack_time.append(candidate["packing"]["ms"])
        result[name] = {
            "work": dict(work),
            "graph_and_traversal_ms": distribution(elapsed),
            "two_pack_measurement_ms": distribution(pack_time),
            "graph_only": paired(rows, lambda r: r["variants"][name]["graph_only"]),
            "alongside": paired(rows, lambda r: r["variants"][name]["alongside"]),
        }
    return result


def colbert_metrics(rows):
    if not rows:
        return {}
    result = {}
    for name in rows[0]["results"]:
        policy = name.removeprefix("colbert-")
        time_key = policy if policy in ("independent", "complementary") else name
        work = Counter()
        for row in rows:
            work.update(
                {
                    k: v
                    for k, v in row["timings"][time_key].get("work", {}).items()
                    if isinstance(v, int)
                }
            )
        result[name] = paired(rows, lambda r: r["results"][name]) | {
            "work": dict(work),
            "upper_bound_indexed_ms": distribution(
                [
                    row["base_ms"]
                    + row["score_ms"]
                    + row["timings"][time_key]["ms"]
                    + (row["graph_ms"] if time_key.startswith("colbert-graph") else 0)
                    for row in rows
                ]
            ),
            "packing_ms": distribution([r["timings"][time_key]["ms"] for r in rows]),
        }
    return result


def read_stage(stage, plan, pin):
    marker = read(OUT / f"{stage}-complete.json")
    require(
        marker["protocol"] == pin
        and marker["counts"] == len(plan["panel"])
        and set(marker["receipts"]) == set(plan["panel"]),
        f"Incorrect {stage} completed roster",
    )
    return [read_exact(OUT / stage, key, marker["receipts"]) for key in plan["panel"]]


def pair(cell, field="groups"):
    return f"{cell.get(field + '_gain', 0)} / {cell.get(field + '_loss', 0)}"


def triple(values, scale=1):
    return " / ".join(f"{values[k] / scale:,.2f}" for k in ("median", "p95", "max"))


def subset(rows):
    return {
        "all": rows,
        "development": [r for r in rows if r["stratum"] == "family_separated_dev"],
        "validation": [r for r in rows if r["stratum"] == "family_separated_validation"],
        "reviewed": [r for r in rows if r["stratum"] == "previously_reviewed"],
        **{
            name: [r for r in rows if r["corpus"] == name]
            for name in (
                "lufy",
                "convomem",
                "rumba",
                "synthetic",
            )
        },
    }


def gate(all_results, validation):
    return {
        key: {
            "pilot_group_losses": metrics.get("groups_loss", 0),
            "pilot_direct_losses": metrics.get("direct_loss", 0),
            "pilot_support_losses": metrics.get("support_loss", 0),
            "pilot_dependency_breaks": metrics.get("broken_gain", 0),
            "validation_message_gains": validation[key].get("message_group_gain", 0),
            "validation_message_gain_components": validation[key]["message_gain_components"],
            "qualified": (
                not any(
                    metrics.get(k, 0)
                    for k in (
                        "groups_loss",
                        "direct_loss",
                        "support_loss",
                        "broken_gain",
                    )
                )
                and validation[key].get("message_group_gain", 0) >= 2
                and validation[key]["message_gain_components"] >= 2
            ),
        }
        for key, metrics in all_results.items()
    }


def render(summary, graphs, tokens):
    choice = summary["development"]["development_winner"]
    finite = summary["development"]["colbert_comparison"]
    topo = summary["graph"]["all"]["topology"]
    primary = summary["graph"]["all"]["variants"]
    compact = summary["colbert"]["all"]
    test = summary["qualification"]
    resources = summary["resources"]
    text = [
        "# Iteration 49 — Recursive graph traversal and late interaction",
        "",
        f"Both experiments completed on {topo['cases']} previously registered, permitted "
        f"Set A cases. The graph-only comparison used "
        f"{summary['development']['development_cases']} "
        f"family-separated development questions to choose a rule and "
        f"{summary['graph']['validation']['topology']['cases']} family-separated validation "
        "questions to check it. Reviewed diagnostics and authored controls remain separate "
        "in the structured results.",
        "",
        "The graph uses existing explicit replies and the provisional within-conversation "
        "edges rebuilt with the frozen derivation. Ordinary same-conversation adjacency is "
        "included only in a connectivity sensitivity test. No experimental links from "
        "Iterations 31–35 or evaluator-provided relationships were installed.",
        "",
        "## What the graph can reach",
        "",
        "| Cohort | Cases | Edge instances | Seed instances | Visited, unlimited | "
        "Visited, leading ties only | Required groups reachable but unpacked | "
        "Required groups outside Compression pool |",
        "|---|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for name in ("all", "lufy", "convomem", "rumba", "synthetic"):
        p = summary["graph"][name]["topology"]
        text.append(
            f"| {name} | "
            + " | ".join(
                str(p[k])
                for k in (
                    "cases",
                    "edges",
                    "roots",
                    "full_nodes",
                    "leading_nodes",
                    "full_omitted",
                    "newly_reachable",
                )
            )
            + " |"
        )
    text += [
        "",
        f"Of the already unpacked reachable groups, "
        f"{topo['reachable_but_omitted_message']} use message labels and "
        f"{topo['reachable_but_omitted_session']} use session labels. "
        f"Starting only from the top fused-score tie missed {topo['leading_loses_reach']} "
        f"of the groups reachable from every seed. Adding ordinary adjacency as a "
        f"diagnostic exposed {topo['adjacency_adds_reach']} further groups. ",
        "",
        f"Nearest graph witness distances for omitted evidence were "
        f"{dict(sorted(topo['witness_hops'].items(), key=lambda item: int(item[0])))}. "
        f"The longest measured low-score stretch along those witnesses had distribution "
        f"{topo['witness_low_runs']}. Missing scores carry no low-score vote.",
        "",
        f"Continuity was measurable on {topo['measured_edges']} reachable edge instances. "
        f"In {topo['low_fused_source_high_continuity']} edge instances, a measured "
        "below-cutoff endpoint still had at least median MiniLM continuity. This measures "
        "co-occurrence. Relative cutoffs below test whether following such edges helps.",
        "",
        f"Of the {topo['full_omitted']} reachable but unpacked groups, "
        f"{topo['witness_hops'].get(0, topo['witness_hops'].get('0', 0))} were reachable "
        "at depth zero. The starting memories already included most of what traversal "
        "could recover. Only "
        f"{topo['explicit_edges']} explicit reply edge instance entered the pilot. The "
        "imported conversations primarily expose provisional local links.",
        "",
        "## Graph traversal and delivery",
        "",
        "| Rule | Visited | Skipped | Selected | Evidence missed by stopping | "
        "Reviewed wrong nodes visited | Graph-only required gain / loss | "
        "Alongside Compression required gain / loss | Complete questions gain / loss |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    listed = set(
        (
            "all-unlimited",
            "leading-unlimited",
            choice,
            finite,
            "fused/1",
            "fused/2",
            "fused/3",
            "fused/4",
        )
    )
    listed.update(name for name in primary if name.endswith("/2"))
    reach_only = min(
        (
            name
            for name, row in primary.items()
            if "/" in name
            and not name.startswith("leading")
            and row["work"]["missed_specifically_from_termination"] == 0
        ),
        key=lambda name: primary[name]["work"]["visited"],
        default="all-unlimited",
    )
    listed.add(reach_only)
    for name, row in primary.items():
        if name not in listed:
            continue
        work = row["work"]
        text.append(
            f"| {name} | {work['visited']} | {work['skipped']} | {work['selected']} | "
            f"{work['missed_specifically_from_termination']} | {work['reviewed_wrong_nodes']} | "
            f"{pair(row['graph_only'])} | {pair(row['alongside'])} | "
            f"{pair(row['alongside'], 'complete')} |"
        )
    text += [
        "",
        f"The development choice was **{choice}**. The best development rule with a finite "
        f"limit was **{finite}**. The separate ColBERT comparison uses its "
        f"{summary['development']['streak']}-node streak with the fixed fused node-selection "
        "reference. The full JSON retains all tested limits and both assembly variants.",
        "",
        f"Among all-seed rules that retained measured reach on this panel, "
        f"**{reach_only}** visited the fewest nodes "
        f"({primary[reach_only]['work']['visited']:,}). Its delivery still gained and lost "
        f"{pair(primary[reach_only]['alongside'])} required groups.",
        "",
        "In the all-seed comparison, immediate fused-score stopping missed a required "
        "weeknight-hobby memory two links away. That shortest path contained two measured "
        "low nodes including the target. Allowing two low observations recovered reach. "
        "The target still failed the independent fused delivery cutoff. "
        "Case `d2e3122eca7e893a59a1ee60`.",
        "",
        "## ColBERT and matched delivery comparisons",
        "",
        f"The pinned 48-dimensional CPU model loaded in {test['load_ms'] / 1000:.2f} seconds. "
        f"The controlled query scored the relevant and unrelated passages at "
        f"{test['scores'][0]:.2f} and {test['scores'][1]:.2f} MaxSim respectively.",
        "",
        "The original publisher INT8 artifact produced almost constant scores with the "
        "default x64 CPU session. Two other INT8 exports of the same checkpoint failed "
        "qualification on that path. The publisher file passed all three checks after "
        "setting ONNX Runtime's precision option for this evaluation session.",
        "",
        "| Method | Required gain / loss | Complete gain / loss | Essential support gain / loss | "
        "Useful background gain / loss | Irrelevant added / removed | "
        "Dependencies added / repaired | Median characters |",
        "|---|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for name, row in {
        "Compression": summary["compression"],
        f"graph alongside ({choice})": primary[choice]["alongside"],
        **compact,
    }.items():
        metrics = ("groups", "complete", "support", "background", "irrelevant", "broken")
        text.append(
            f"| {name} | "
            + " | ".join(pair(row, metric) for metric in metrics)
            + f" | {row['characters']['median']:,} |"
        )
    text.extend(
        [
            "",
            "| Method | Message-level gains | Session-level gains | Strict no-memory activations |",
            "|---|---:|---:|---:|",
        ]
    )
    for name, row in compact.items():
        text.append(
            f"| {name} | {row.get('message_group_gain', 0)} | "
            f"{row.get('session_group_gain', 0)} | {row['strict_activations']} |"
        )
    tie_control = summary["colbert_vs_archived_standalone_exact_ties"]
    text += [
        "",
        f"Compared directly with the archived standalone cosine exact-tie condition, "
        f"ColBERT exact ties gained and lost {pair(tie_control)} required groups "
        f"and {pair(tie_control, 'complete')} complete questions. Both used the same "
        "fallback phases and exact fused-score tie rule.",
    ]
    text.extend(
        [
            "",
            "### Human–assistant conversation",
            "",
            "| Method | Required gain / loss | Complete gain / loss | Support gain / loss |",
            "|---|---:|---:|---:|",
        ]
    )
    for key, arm in {
        f"graph alongside ({choice})": summary["graph"]["lufy"]["variants"][choice]["alongside"],
        **summary["colbert"]["lufy"],
    }.items():
        text.append(f"| {key} | {pair(arm)} | {pair(arm, 'complete')} | {pair(arm, 'support')} |")
    text += [
        "",
        "## Computational costs",
        "",
        "| Measurement | Median / P95 / max milliseconds |",
        "|---|---:|",
        f"| Compression indexed replay | {triple(resources['baseline_ms'])} |",
        f"| Graph load and traversal ({choice}) | "
        f"{triple(primary[choice]['graph_and_traversal_ms'])} |",
        f"| Graph independent and complementary packing ({choice}) | "
        f"{triple(primary[choice]['two_pack_measurement_ms'])} |",
        f"| Continuity-vector preparation, batched with cache | "
        f"{triple(resources['continuity_update_ms'])} |",
        f"| ColBERT history update, cache-aware | {triple(resources['colbert_update_ms'])} |",
        f"| ColBERT original-question encoding | {triple(resources['colbert_query_ms'])} |",
        f"| ColBERT query and shared MaxSim scoring | {triple(resources['colbert_score_ms'])} |",
    ]
    for name, arm in compact.items():
        text.append(f"| {name} indexed replay | {triple(arm['upper_bound_indexed_ms'])} |")
    text += [
        "",
        f"The peak replay working sets were {resources['graph_peak_bytes'] / 1e6:.1f} MB "
        f"for the graph phase and {resources['colbert_peak_bytes'] / 1e6:.1f} MB for ColBERT. "
        "They include the offline harness. The phases ran separately. The indexed replay "
        "uses archived discovery scores and the shared ColBERT pass measures the union "
        "of graph and ordinary candidates, so the in-pool timing is an upper bound.",
        f"The graph and qualified ColBERT phases took {resources['graph_elapsed_minutes']:.1f} "
        f"and {resources['colbert_elapsed_minutes']:.1f} minutes of elapsed replay time.",
        "",
        f"The deduplicated ColBERT store occupied {resources['index_file_bytes'] / 1e6:.1f} MB "
        f"on disk across the panel and supplied {resources['unique_texts']:,} new and "
        f"{resources['cached_texts']:,} reused document encodings. The "
        f"{resources['max_history']:,}-message authored history contained "
        f"{resources['largest_history_unique_texts']} distinct texts and used "
        f"{resources['largest_history_payload'] / 1e6:.2f} MB of deduplicated vectors. "
        f"The largest observed unique token payload was "
        f"{resources['max_observed_history_payload'] / 1e6:.2f} MB for "
        f"{resources['max_payload_history_sources']} original messages. The authored "
        "fixture does not estimate storage for a diverse history of the same length.",
        "",
        "## Representative evidence",
        "",
    ]
    for name in (choice, "all-unlimited"):
        examples = [r for r in graphs if r["examples"].get(name)]
        if examples:
            chosen = min(examples, key=lambda r: r["potential"]["annotation_unit"] != "message")
            text.extend(example_text(chosen, name))
    for name in ("colbert-independent", "colbert-complementary", "colbert-graph-both"):
        examples = [r for r in tokens if r["examples"].get(name)]
        if examples:
            chosen = min(examples, key=lambda r: r["potential"]["annotation_unit"] != "message")
            text.extend(example_text(chosen, name))
    for name in ("colbert-independent", "colbert-graph-both"):
        example = next(
            (
                r
                for r in tokens
                if r["corpus"] == "lufy"
                and set(r["compression"]["groups"]) - set(r["results"][name]["groups"])
            ),
            None,
        )
        if example:
            text += [
                f"**Loss, {name}.** {example['question']} Compression delivered "
                f"{len(example['compression']['groups'])} required groups and this condition "
                f"delivered {len(example['results'][name]['groups'])}. "
                f"Case `{example['id']}`.",
                "",
            ]
    for entry in summary["audited_losses"]:
        text.extend([f"**Verified loss, {entry['arm']}.** {entry['question']}", ""])
        for original in entry["originals_lost"][:1]:
            body = " ".join(original.split())
            text.extend([f"> {body[:410]}{' …' if len(body) > 410 else ''}", ""])
    text += ["## Expansion decision", ""]
    for name, values in summary["expansion"].items():
        text.append(
            f"- **{name}** had {values['pilot_group_losses']} pilot group losses and "
            f"{values['validation_message_gains']} validation message-level gains across "
            f"{values['validation_message_gain_components']} components."
        )
    if not any(value["qualified"] for value in summary["expansion"].values()):
        text.extend(
            [
                "",
                "No frozen candidate passed the expansion gate. The remaining permitted cases "
                "were left unevaluated by these configurations.",
            ]
        )
    text += [
        "",
        "Complete-context preservation was the decision gate. Higher reach and session-level "
        "matches alone were insufficient. The report measures offline evidence delivery. "
        "No answering-model requests were made.",
        "",
    ]
    return "\n".join(text)


def example_text(row, name):
    sample = [f"**{name} · {row['corpus']}** {row['question']}", ""]
    for entry in row["examples"][name][:1]:
        body = " ".join(entry["original"]["text"].split())
        sample.extend([f"> {body[:410]}{' …' if len(body) > 410 else ''}", ""])
    sample.extend(
        [
            f"Case `{row['id']}`. Annotation unit is {row['potential']['annotation_unit']}.",
            "",
        ]
    )
    return sample


def main():
    plan = read(OUT / "protocol.json")
    pin = digest(OUT / "protocol.json")
    graphs = read_stage("graph", plan, pin)
    tokens = read_stage("colbert", plan, pin)
    amendment = read(OUT / "colbert-amendment.json")
    qualification = read(OUT / "colbert-qualification.json")
    require(
        all(a["compression"] == b["compression"] for a, b in zip(graphs, tokens, strict=True)),
        "Compression baseline differs between phases",
    )
    require(
        all(
            variant[arm]["chars"] <= CAP
            for row in graphs
            for variant in row["variants"].values()
            for arm in ("graph_only", "alongside")
        )
        and all(value["chars"] <= CAP for row in tokens for value in row["results"].values()),
        "A completed result exceeds the frozen context allowance",
    )
    require(
        amendment["protocol"] == pin
        and amendment["graph"] == digest(OUT / "graph-complete.json")
        and amendment["adapter"]
        == digest(OUT.parent.parent / "scripts/iteration49_colbert_recovery.py")
        and amendment["model"] == qualification["manifest"]
        and qualification["qualified"],
        "ColBERT qualification does not match the measured run",
    )
    development = read(OUT / "graph-development-choice.json")
    winner = development["development_winner"]
    graph = {
        key: {"topology": topology(value), "variants": graph_metrics(value)}
        for key, value in subset(graphs).items()
    }
    colbert = {key: colbert_metrics(value) for key, value in subset(tokens).items()}
    inherited = read(P47 / "summary.json")
    require(inherited["protocol"] == digest(P47 / "protocol.json"), "Exact-tie archive pin differs")
    matched_ties = []
    for row in tokens:
        previous = read_exact(P47 / "cases", row["id"], inherited["case_receipts"])
        matched_ties.append(row | {"compression": previous["outcomes"]["standalone/ties"]})
    largest = max(tokens, key=lambda r: r["update"]["history_sources"])
    heaviest = max(tokens, key=lambda r: r["update"]["unique_bytes"])
    resources = {
        "graph_peak_bytes": max(r["peak_bytes"] for r in graphs),
        "colbert_peak_bytes": max(r["peak_bytes"] for r in tokens),
        "baseline_ms": distribution([r["base_ms"] for r in graphs]),
        "continuity_update_ms": distribution([r["continuity_update"]["ms"] for r in graphs]),
        "colbert_update_ms": distribution([r["update"]["ms"] for r in tokens]),
        "colbert_query_ms": distribution([r["query_ms"] for r in tokens]),
        "colbert_score_ms": distribution([r["score_ms"] for r in tokens]),
        "index_file_bytes": (OUT / "colbert.sqlite3").stat().st_size,
        "unique_texts": sum(r["update"]["new_texts"] for r in tokens),
        "cached_texts": sum(r["update"]["reused_texts"] for r in tokens),
        "max_history": largest["update"]["history_sources"],
        "largest_history_payload": largest["update"]["unique_bytes"],
        "largest_history_unique_texts": largest["update"]["new_texts"]
        + largest["update"]["reused_texts"],
        "max_observed_history_payload": heaviest["update"]["unique_bytes"],
        "max_payload_history_sources": heaviest["update"]["history_sources"],
        "positive_session_gains_provisional": True,
        "graph_elapsed_minutes": (
            (OUT / "graph-complete.json").stat().st_mtime - (OUT / "protocol.json").stat().st_mtime
        )
        / 60,
        "colbert_elapsed_minutes": (
            (OUT / "colbert-complete.json").stat().st_mtime
            - (OUT / "colbert-amendment.json").stat().st_mtime
        )
        / 60,
    }
    expansion = gate(
        {"graph-winner": graph["all"]["variants"][winner]["alongside"], **colbert["all"]},
        {
            "graph-winner": graph["validation"]["variants"][winner]["alongside"],
            **colbert["validation"],
        },
    )
    examples = OUT / "loss-examples.json"
    audited = read(examples) if examples.exists() else []
    receipts = read(OUT / "colbert-complete.json")["receipts"]
    require(
        all(item["receipt"] == receipts[item["case"]] for item in audited),
        "Audited example receipt differs",
    )
    summary = {
        "protocol": pin,
        "development": development,
        "compression": paired(tokens, lambda row: row["compression"]),
        "graph": graph,
        "colbert": colbert,
        "colbert_vs_archived_standalone_exact_ties": paired(
            matched_ties, lambda r: r["results"]["colbert-complementary"]
        ),
        "resources": resources,
        "expansion": expansion,
        "qualification": qualification,
        "colbert_runtime_amendment": amendment,
        "audited_losses": audited,
    }
    save(OUT / "summary.json", summary)
    (OUT / "final-analysis.md").write_text(render(summary, graphs, tokens), encoding="utf-8")
    print(f"Verified {len(graphs)} graph and {len(tokens)} ColBERT receipts.", flush=True)


if __name__ == "__main__":
    main()
