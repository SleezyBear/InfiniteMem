"""Audit and summarize the parser graph experiment's saved receipts."""

import argparse
from collections import Counter, defaultdict
from hashlib import sha256

from iteration29_run import save
from iteration47 import read_exact
from iteration51 import ARMS, CAP, ROOT

from llm_memory_lab.iteration8 import digest, read
from llm_memory_lab.iteration8_threshold_eval import distribution
from llm_memory_lab.iteration10 import require

FIELDS = ("groups", "direct", "support", "background", "broken", "irrelevant")
ABLATIONS = ("C-node", "C-path", "D-node", "D-path")


def stage(name, pin):
    marker = read(ROOT / f"{name}-complete.json")
    require(marker["protocol"] == pin, "Completed-stage pin differs")
    rows = [read_exact(ROOT / name, k, marker["receipts"]) for k in marker["receipts"]]
    require(
        len(rows) == marker["cases"]
        and all(
            r["protocol"] == pin and r["id"] == k
            for k, r in zip(marker["receipts"], rows, strict=True)
        ),
        "Completed-stage scope differs",
    )
    return rows


def pair(before, after):
    def sets(r):
        return {tuple(x) if isinstance(x, list) else x for x in r}

    a, b = sets(before), sets(after)
    return len(b - a), len(a - b)


def contrast(rows, setting, before, after):
    count, work = Counter(), Counter()
    gains_families = set()
    timings, chars = [], []
    for case in rows:
        runs = case["runs"][setting]
        a = case["baseline"] if before == "compression" else runs[before]["outcome"]
        b = case["baseline"] if after == "compression" else runs[after]["outcome"]
        for field in FIELDS:
            gained, lost = pair(a[field], b[field])
            count[f"{field}_gain"] += gained
            count[f"{field}_loss"] += lost
            count[field] += len(b[field])
        if case["annotation"] == "message":
            gained, lost = pair(a["groups"], b["groups"])
            count["message_gain"] += gained
            count["message_loss"] += lost
            if gained:
                gains_families.add(case["cluster"])
        else:
            gained, lost = pair(a["groups"], b["groups"])
            count["session_gain"] += gained
            count["session_loss"] += lost
        complete_a, complete_b = (
            bool(case["total_groups"]) and len(item["groups"]) == case["total_groups"]
            for item in (a, b)
        )
        count["complete_gain"] += complete_b and not complete_a
        count["complete_loss"] += complete_a and not complete_b
        count["complete"] += complete_b
        count["strict_activations"] += case["strict"] and bool(b["original_ids"])
        count["both_states"] += b["both_states"]
        count["changed_context"] += a["original_ids"] != b["original_ids"]
        added, removed = pair(a["original_ids"], b["original_ids"])
        count["added_originals"] += added
        count["removed_originals"] += removed
        baseline_missing = set(case["pool_groups"]) - set(case["baseline"]["groups"])
        count["found_but_omitted_recovered"] += len(baseline_missing & set(b["groups"]))
        chars.append(b["chars"])
        if after != "compression":
            result = runs[after]
            work.update(
                {k: result[k] for k in ("visited", "skipped", "selected", "partners_offered")}
            )
            work["early_stop_misses"] += len(result["early_stop_misses"])
            work["reached_groups"] += len(result["reachable"])
            work["reached_outside_unchanged_pool"] += len(
                set(result["reachable"]) - set(case["pool_groups"])
            )
            timings.append(result["indexed_ms"])
        else:
            timings.append(case["base_ms"])
    return dict(count) | {
        "families_with_message_gain": len(gains_families),
        "cases": len(rows),
        "chars": distribution(chars),
        "work": dict(work),
        "indexed_ms": distribution(timings),
    }


def accuracy(rows):
    result = {}
    for arm in ("existing", "parsed"):
        stats, types = Counter(), Counter()
        for row in rows:
            item = row["accuracy"][arm]
            stats.update({k: v for k, v in item.items() if isinstance(v, int)})
            types.update(item["types"])
        result[arm] = dict(stats) | {"types": dict(types)}
    return result


def audit_sample(rows):
    groups = defaultdict(dict)
    for r in rows:
        for item in r["cross_examples"]:
            if item["reviewed"] or item["negative"]:
                continue
            pair_key = item["older_text"], item["newer_text"]
            groups[r["fold"], item["kind"]].setdefault(
                pair_key, item | {"case": r["id"], "corpus": r["corpus"]}
            )
    selected = []
    for (fold, kind), options in sorted(groups.items()):
        ordered = sorted(options, key=lambda pair: sha256(repr(pair).encode()).hexdigest())
        for pair in ordered[:2]:
            selected.append(options[pair] | {"fold": fold, "stratum_size": len(options)})
    return selected


def fmt(arm, field):
    return f"{arm.get(field + '_gain', 0)} / {arm.get(field + '_loss', 0)}"


def triple(stats):
    return " / ".join(f"{stats[name]:,.2f}" for name in ("median", "p95", "max"))


def report(stats, rows, setting, reviews):
    broad = stats["all"]
    valid = stats["validation"]
    types = stats["relationship_accuracy"]
    control, parser = types["existing"], types["parsed"]
    resource = stats["resources"]
    parts = [
        "# Iteration 51 — Parser-assisted graph and recursive selection",
        "",
        f"All four configurations completed on **{broad['compression']['cases']} permitted "
        "Set A questions**. The unchanged Compression pool and the 6,000-character limit "
        "were held fixed. The audit evaluated original, intact messages.",
        "",
        "A and B used archived retrieval signals with zero parser calls during retrieval. "
        "The parser indexed original turns before retrieval and stored grammatical metadata "
        "and directed links in SQLite. C and D used the same one-time question parse per case. "
        "Experimental graph traversal follows both incidences of an edge while retaining its "
        "original type and direction in storage. It keeps weak intermediate turns out unless "
        "they separately qualify for delivery.",
        "",
        "All arms use identical early partner packing for graph-selected original candidates. "
        "A fitting original first pass is preserved. During fallback, each eligible omitted "
        "partner gets an offer immediately after its originating seed. The remaining options "
        "follow the existing seed, structural, and graph order. Explicit reply components "
        "retain their original packaging. A versus unchanged Compression includes the graph "
        "traversal and partner-packing intervention.",
        "",
        f"The development-only common choice was **{setting}**. The choice compared 2, 3 and 4 "
        "consecutive lows and leading-tie versus all admitted seeds. Missing scores did not "
        "count as low votes. Separate validation families used this one common setting.",
        "",
        "## Relationship accuracy",
        "",
        "| Graph | Edge types and counts | Cross-conversation edges | Reviewed exact hits | "
        "Reviewed pairs missed | Known wrong / uncertain | Unreviewed cross edges |",
        "|---|---|---:|---:|---:|---:|---:|",
    ]
    for name, s in (("Existing", control), ("Parser-assisted", parser)):
        kinds = ", ".join(f"{k} {v:,}" for k, v in sorted(s["types"].items()))
        parts.append(
            f"| {name} | {kinds} | {s['cross']} | {s['reviewed_exact']} | "
            f"{s['reviewed_missed']} | {s['known_wrong']} / {s['known_uncertain']} | "
            f"{s['unreviewed_cross']} |"
        )
    parts += [
        "",
        f"Among the exact matches with a reviewed change label, "
        f"{parser['correct_change_type']} of {parser['reviewed_change_type']} were typed "
        "as a correction or supersession. Counts are pair occurrences on the frozen roster. "
        "An unmatched link can be valid and remains unjudged without a source review.",
        f"The parser recovered "
        f"{stats['validation_relationship_accuracy']['parsed']['reviewed_exact']} of the "
        "reviewed pairs on family-separated validation. The development hits include the "
        "Pizzeria Bianco reservation, where the later original explicitly says it "
        "“cancelled that 7 PM dinner reservation for Saturday.” The parser linked it "
        "to the original 7 PM booking as a supersession.",
        "",
        f"The builder withheld cross- or local proposals from "
        f"{resource['ambiguous']:,} occurrences with more than one plausible prior episode "
        f"in the same search scope. Archived MiniLM vectors were available for "
        f"{resource['cached_semantic_turns']:,} message occurrences and resolved "
        f"{resource['semantic_ties']:,} structurally tied within-episode choices. "
        "A cosine score alone cannot establish relation identity.",
        "",
    ]
    if reviews:
        counts = Counter(r["decision"] for r in reviews)
        typed = [r["type_correct"] for r in reviews if isinstance(r.get("type_correct"), bool)]
        parts += [
            f"An additional source-text review covered {len(reviews)} distinct predicted "
            f"cross-conversation pairs. {counts['correct']} were correct, "
            f"{counts['incorrect']} were incorrect, and {counts['uncertain']} were uncertain. "
            "This stratified inspection illustrates which types fail. It does not estimate "
            "corpus-wide precision.",
            f"Among the {len(typed)} manually type-judged pairs, "
            f"{sum(typed)} had the correct directed relation type.",
            "",
        ]
        for outcome in ("correct", "incorrect", "uncertain"):
            ex = next((r for r in reviews if r["decision"] == outcome), None)
            if ex:
                parts.extend(
                    [
                        f"**{outcome.capitalize()} event match, predicted {ex['kind']}.** "
                        f"{ex['reason']}",
                        "",
                        f"> Earlier original — {' '.join(ex['older_text'].split())[:260]}",
                        "",
                        f"> Later original — {' '.join(ex['newer_text'].split())[:260]}",
                        "",
                    ]
                )
    if stats["local_cue_overlap"]:
        local = stats["local_cue_overlap"]
        parts += [
            f"The parser graph retained {sum(bool(r['parser_link']) for r in local)} of "
            f"{len(local)} exact endpoints in the prior local cue sample. It dropped the "
            "false Dr. Evans meeting-to-car antecedent and the sea-fishing elaboration. "
            "Those omissions illustrate both effects of replacing the local graph.",
            "",
        ]
    parts += [
        "## Required evidence and final context",
        "",
        "| Cohort | Arm | Required gain / loss | Complete question gain / loss | "
        "Essential support gain / loss | Background gain / loss | New / repaired breaks | "
        "Explicitly irrelevant added / removed |",
        "|---|---|---:|---:|---:|---:|---:|---:|",
    ]
    for label, cohort in (
        ("All", broad),
        ("Family-separated validation", valid),
        ("Human–assistant (LUFY)", stats["lufy"]),
    ):
        for arm in ARMS:
            measured = cohort[arm]
            parts.append(
                f"| {label} | {arm} | "
                + " | ".join(
                    fmt(measured, name)
                    for name in (
                        "groups",
                        "complete",
                        "support",
                        "background",
                        "broken",
                        "irrelevant",
                    )
                )
                + " |"
            )
    parts += [
        "",
        "All paired results in this table compare against unchanged Compression. "
        "The structured results additionally separate ConvoMem, RUMBA and authored histories. "
        "RUMBA's session gains do not establish that the exact answer-bearing turn survived.",
        "",
        "| Matched factor comparison | Required gain / loss | Complete question gain / loss |",
        "|---|---:|---:|",
    ]
    for name, item in stats["contrasts"].items():
        parts.append(f"| {name} | {fmt(item, 'groups')} | {fmt(item, 'complete')} |")
    parts += [
        "",
        "Node-only and path-only rows use the same selected setting and budget. They "
        "separate grammatical node promotion from allowing the branch to continue.",
        "",
        "### Selective starts on development cases",
        "",
        "| Traversal setting | A required gain / loss | B required gain / loss | "
        "C required gain / loss | D required gain / loss |",
        "|---|---:|---:|---:|---:|",
    ]
    for name, table in stats["development_grid"].items():
        parts.append(f"| {name} | " + " | ".join(fmt(table[arm], "groups") for arm in ARMS) + " |")
    parts += [
        "",
        "These comparisons used development cases only. The common setting used for "
        "validation was frozen before validation outcomes were available.",
        f"At leading/2, replacing the graph (B versus A) gained and lost "
        f"{fmt(stats['leading_contrasts']['B vs A'], 'groups')} required groups, "
        f"and adding grammar to parser-graph selection (D versus B) gained and lost "
        f"{fmt(stats['leading_contrasts']['D vs B'], 'groups')}. The graph replacement "
        "changes which provisional edges survive as well as which new edges are added.",
        "",
        "| Arm | Visited / skipped / selected | Early-stop evidence misses | Previously found "
        "evidence recovered | Strict activations | Context characters median / P95 / max |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    for arm in ARMS:
        s = broad[arm]
        w = s["work"]
        parts.append(
            f"| {arm} | {w['visited']:,} / {w['skipped']:,} / {w['selected']:,} | "
            f"{w['early_stop_misses']} | {s['found_but_omitted_recovered']} | "
            f"{s['strict_activations']} | {triple(s['chars'])} |"
        )
    parts += [
        "",
        "## Cost and scale",
        "",
        "| Measurement | Milliseconds median / P95 / maximum |",
        "|---|---:|",
    ]
    for name, values in resource["timings"].items():
        parts.append(f"| {name} | {triple(values)} |")
    parts += [
        "",
        f"SQLite experiment storage reached {resource['sqlite_bytes'] / 1e6:.2f} MB. "
        f"Parser loading took {resource['load_ms']:.1f} ms. "
        f"Peak replay process RAM was {resource['peak_bytes'] / 1e6:.1f} MB, including "
        "the parser and audit harness. Update times measure whole replay-history batches "
        "and include exact-text cache reuse. Indexed timings exclude creating the history "
        "and reuse archived Compression discovery scores.",
        "",
        f"The largest history contained {resource['max_history']:,} turns. The densest "
        f"conversational history generated {resource['max_natural_links']:,} parser edges "
        f"across {resource['max_natural_links_turns']:,} turns. Its link-construction "
        f"time was {resource['max_natural_links_ms']:.2f} ms.",
        f"The 25,000-turn authored history used only {resource['largest_distinct_texts']} "
        "distinct texts. Repeated anchors nevertheless triggered "
        f"{resource['largest_link_comparisons']:,} candidate comparisons in "
        f"{resource['largest_link_ms'] / 1000:.1f} seconds of link construction.",
        "",
        "## Concrete delivery outcomes",
        "",
    ]
    for arm in ARMS:
        candidates = [
            row
            for row in rows
            if row["runs"][setting][arm]["gains"] and row["annotation"] == "message"
        ]
        if candidates:
            case = min(candidates, key=lambda row: (row["fold"] != "validation", row["id"]))
            first = case["runs"][setting][arm]["gains"][0]
            parts += [
                f"**Arm {arm}.** {case['question']}",
                "",
                f"> {' '.join(first['text'].split())[:370]}",
                "",
                f"Case `{case['id']}`, original turn {first['seq']}.",
                "",
            ]
    if setting.startswith("all"):
        probe = "leading/2"
        alternatives = [
            (r, arm)
            for r in rows
            if r["fold"] == "dev"
            for arm in ("B", "D")
            if r["runs"][probe][arm]["gains"] and r["annotation"] == "message"
        ]
        if alternatives:
            case, arm = alternatives[0]
            first = case["runs"][probe][arm]["gains"][0]
            parts += [
                f"**Selective development example, arm {arm}.** {case['question']}",
                "",
                f"> {' '.join(first['text'].split())[:370]}",
                "",
                f"Case `{case['id']}`, {probe}, original turn {first['seq']}. "
                "The table above records the corresponding losses across development cases.",
                "",
            ]
        parts += [
            "Selective arm B still dropped the new food in “What brand of food does "
            "Finnegan eat?” The original says “I'm switching him to the Royal Canin "
            "joint health formula instead.” Case `31e5ebc3f3946d0fe125ae28`.",
            "",
        ]
    parts += ["## Expansion decision", ""]
    for arm, result in stats["expansion_gate"].items():
        parts.append(
            f"- **{arm}** {'qualified' if result['qualified'] else 'did not qualify'}. "
            f"Validation message gains from {result['components']} components. "
            f"Pilot required losses {result['losses']}, support losses "
            f"{result['support_losses']}, and new dependency breaks {result['new_breaks']}."
        )
    if not any(a["qualified"] for a in stats["expansion_gate"].values()):
        parts += ["", "The remaining permitted Set A cases were left outside the experiment."]
    return "\n".join(parts) + "\n"


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--sample-only", action="store_true")
    args = cli.parse_args()
    protocol = ROOT / "protocol.json"
    pin = digest(protocol)
    dev = stage("development", pin)
    val = stage("validation", pin)
    rows = dev + val
    require({r["id"] for r in rows} == set(read(protocol)["roster"]), "Combined scope differs")
    require(
        all(
            o["outcome"]["chars"] <= CAP
            for r in rows
            for v in r["runs"].values()
            for o in v.values()
        ),
        "Context allowance differs",
    )
    sample = audit_sample(rows)
    save(ROOT / "relationship-review-sample.json", {"protocol": pin, "rows": sample})
    if args.sample_only:
        print(f"Prepared {len(sample)} unreviewed pairs for source checks.")
        return
    reviews = []
    review_path = ROOT / "relationship-review.json"
    if review_path.exists():
        reviewed = read(review_path)
        require(
            reviewed["protocol"] == pin and len(reviewed["rows"]) == len(sample),
            "Source review does not match the frozen sample",
        )
        for item, annotation in zip(sample, reviewed["rows"], strict=True):
            require(
                (item["case"], item["older"], item["newer"])
                == (annotation["case"], annotation["older"], annotation["newer"]),
                "Source review endpoint mismatch",
            )
            reviews.append(item | annotation)
    setting = read(ROOT / "development-choice.json")["choice"]
    strata = {"all": rows, "development": dev, "validation": val}
    strata.update(
        {
            k: [r for r in rows if r["corpus"] == k]
            for k in ("lufy", "convomem", "rumba", "synthetic")
        }
    )
    stats = {
        name: {arm: contrast(rr, setting, "compression", arm) for arm in ("compression", *ARMS)}
        for name, rr in strata.items()
    }
    contrasts = {
        f"{b} vs {a}": contrast(rows, setting, a, b)
        for a, b in (
            ("A", "B"),
            ("A", "C"),
            ("B", "D"),
            ("C", "D"),
            ("A", "C-node"),
            ("A", "C-path"),
            ("B", "D-node"),
            ("B", "D-path"),
        )
    }
    gate = {}
    for arm in ARMS:
        a, v = stats["all"][arm], stats["validation"][arm]
        losses, support, breaks = a["groups_loss"], a["support_loss"], a["broken_gain"]
        components = v["families_with_message_gain"]
        gate[arm] = {
            "losses": losses,
            "support_losses": support,
            "new_breaks": breaks,
            "components": components,
            "qualified": not (losses or support or breaks)
            and v.get("message_gain", 0) >= 2
            and components >= 2,
        }
    qualification = read(ROOT / "qualification.json")
    dense = max((r for r in rows if r["corpus"] != "synthetic"), key=lambda r: r["update"]["links"])
    largest = max(rows, key=lambda r: r["update"]["turns"])["update"]
    local = ROOT / "local-cue-overlap.json"
    stats.update(
        {
            "protocol": pin,
            "setting": setting,
            "contrasts": contrasts,
            "leading_contrasts": {
                f"{b} vs {a}": contrast(dev, "leading/2", a, b) for a, b in (("A", "B"), ("B", "D"))
            },
            "local_cue_overlap": read(local)["rows"] if local.exists() else [],
            "development_grid": {
                key: {arm: contrast(dev, key, "compression", arm) for arm in ARMS}
                for key in dev[0]["runs"]
            },
            "relationship_accuracy": accuracy(rows),
            "validation_relationship_accuracy": accuracy(val),
            "expansion_gate": gate,
            "resources": {
                "sqlite_bytes": (ROOT / "index.sqlite3").stat().st_size,
                "peak_bytes": max(r["peak_bytes"] for r in rows),
                "load_ms": qualification["load_ms"],
                "ambiguous": sum(r["update"]["ambiguous"] for r in rows),
                "cached_semantic_turns": sum(r["update"]["cached_semantic_turns"] for r in rows),
                "semantic_ties": sum(r["update"]["semantic_ties"] for r in rows),
                "max_history": max(r["update"]["turns"] for r in rows),
                "largest_distinct_texts": largest["distinct_texts"],
                "largest_link_comparisons": largest["comparisons"],
                "largest_link_ms": largest["link_ms"],
                "max_natural_links": dense["update"]["links"],
                "max_natural_links_turns": dense["update"]["turns"],
                "max_natural_links_ms": dense["update"]["link_ms"],
                "timings": {
                    "Historical parsing and storage per history": distribution(
                        [r["update"]["parse_and_store_ms"] for r in rows]
                    ),
                    "Link construction per history": distribution(
                        [r["update"]["link_ms"] for r in rows]
                    ),
                    "Question parsing once": distribution([r["question_parse_ms"] for r in rows]),
                }
                | {
                    f"{name} indexed retrieval": item["indexed_ms"]
                    for name, item in stats["all"].items()
                },
            },
        }
    )
    save(ROOT / "summary.json", stats)
    (ROOT / "final-analysis.md").write_text(report(stats, rows, setting, reviews), encoding="utf-8")
    print(f"Verified {len(rows)} cases. Wrote the consolidated parser report.")


if __name__ == "__main__":
    main()
