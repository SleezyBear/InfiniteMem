"""Verify completed Iteration 48 receipts and report the paired outcomes."""

from collections import Counter
from pathlib import Path

from iteration29_run import save
from iteration47 import read_exact
from iteration48 import ARMS, CAP, OUT, expansion_gate

from llm_memory_lab.iteration8 import digest, read
from llm_memory_lab.iteration8_threshold_eval import distribution
from llm_memory_lab.iteration10 import require

FIELDS = ("groups", "direct", "support", "background", "irrelevant", "broken", "separate")
TIMING = (
    "inference_ms",
    "total_indexed_ms",
    "peak_bytes",
    "working_set_bytes",
    "windows",
    "long_passages",
)


def outcomes(row, arm):
    value = row["outcomes"][arm]
    return value | {
        "complete": ["complete"]
        if row["label_groups"] and len(value["groups"]) == row["label_groups"]
        else [],
        "no_memory_activation": ["activated"] if row["strict"] and value["original_ids"] else [],
    }


def summarize(rows):
    arms = {}
    for arm in ARMS:
        available = [r for r in rows if arm in r["outcomes"]]
        if not available:
            continue
        counts, comparisons, spans, decisions = Counter(), Counter(), Counter(), Counter()
        chars = []
        for row in available:
            base, current = (outcomes(row, key) for key in ("compression", arm))
            chars.append(current["chars"])
            states = current["reviewed_state"]
            if len(states) == 2:
                counts["reviewed_update_cases"] += 1
                counts["superseded_delivered"] += states[0]
                counts["current_delivered"] += states[1]
                counts["superseded_only"] += states[0] and not states[1]
                counts["both_delivered"] += all(states)
            for field in (*FIELDS, "complete", "no_memory_activation"):
                values = {
                    k: {tuple(x) if isinstance(x, list) else x for x in v[field]}
                    for k, v in (("base", base), ("current", current))
                }
                counts[field] += len(values["current"])
                comparisons[field + "_gain"] += len(values["current"] - values["base"])
                comparisons[field + "_loss"] += len(values["base"] - values["current"])
            comparisons["altered_context"] += base["original_ids"] != current["original_ids"]
            if arm != "compression":
                audit = row["audit"][arm]
                spans.update(audit["classes"])
                spans["positive_questions"] += audit["positives"] > 0
                spans["delivered_span_questions"] += audit["top_delivered"] is not None
                spans["strict_positive_questions"] += row["strict"] and audit["positives"] > 0
                if arm.startswith("complementary-"):
                    mode = arm.split("-", 1)[1]
                    decisions[row["decisions"][mode]] += 1
                exact = audit["reviewed_answer_exact"]
                spans["reviewed_answer_checks"] += exact is not None
                spans["reviewed_answer_exact"] += exact is True
        costs = (
            {"total_indexed_ms": distribution([r["baseline_indexed_ms"] for r in available])}
            if arm == "compression"
            else {
                metric: distribution([r["timings"][arm][metric] for r in available])
                for metric in TIMING
            }
        )
        arms[arm] = {
            "cases": len(available),
            "totals": dict(counts),
            "paired": dict(comparisons),
            "chars": distribution(chars),
            "costs": costs,
            "spans": dict(spans),
            "decisions": dict(decisions),
        }
    return {
        "cases": len(rows),
        "components": len({r["cluster"] for r in rows}),
        "answerable_cases": sum(bool(r["label_groups"]) for r in rows),
        "strict_no_memory_cases": sum(r["strict"] for r in rows),
        "groups": sum(r["label_groups"] for r in rows),
        "questions_with_incomplete_pool": sum(
            r["pool_hit_groups"] < r["label_groups"] for r in rows
        ),
        "ingest_ms": distribution([r["ingest_ms"] for r in rows]),
        "arms": arms,
    }


def read_completed(phase):
    marker = read(OUT / f"{phase}-complete.json")
    directory = OUT / ("cases" if phase == "pilot" else "expanded-cases")
    pin = digest(OUT / "protocol.json")
    require(marker["protocol"] == pin, "Iteration 48 completion pin differs")
    rows = [read_exact(directory, key, marker["case_receipts"]) for key in marker["case_receipts"]]
    require(
        all(
            row["protocol"] == pin
            and row["id"] == key
            and max(value["chars"] for value in row["outcomes"].values()) <= CAP
            for key, row in zip(marker["case_receipts"], rows, strict=True)
        ),
        "Invalid receipt scope",
    )
    return marker, rows


def line(metric, scale=1):
    return " / ".join(f"{metric[name] / scale:,.2f}" for name in ("median", "p95", "max"))


def paired(arm, field):
    return f"{arm['paired'][field + '_gain']} / {arm['paired'][field + '_loss']}"


def report(summary, rows):
    source = summary["pilot"]["all"]
    gate = summary["expansion"]
    qual = summary["qualification"]
    text = [
        "# Iteration 48 — Extractive answer-support selection",
        "",
        "Independent extraction lost too much evidence to replace Compression's ordering. "
        "Complementary selection preserved more useful context and sometimes recovered "
        "evidence, especially with connected exchanges. Its gains fell short on review, "
        "while scoring added seconds to typical indexed requests.",
        "",
        f"The pilot compared unchanged Compression and four extractive configurations on "
        f"**{source['cases']} permitted Set A questions** across {source['components']} "
        f"components. It included {source['strict_no_memory_cases']} strict no-memory "
        f"questions and {source['questions_with_incomplete_pool']} questions whose candidate "
        "pools lacked at least one registered evidence group.",
        "",
        "Both extractive methods saw the unchanged Compression pool. The independent method "
        "packed positive-margin span offers. The complementary method promoted the strongest "
        "omitted span when the whole offer fit, then tried the usual fallback order. It retained "
        "Compression when the model had no suitable reason to intervene. Whole originals and "
        "existing explicit reply components were preserved.",
        "",
        "A positive margin means the best span's raw start and end logits exceeded the CLS "
        "null score. Passage-level answerability does not establish global relevance or "
        "correctness. Long passages were evaluated with overlapping windows. The output "
        "contains intact originals under the same 6,000-character allowance.",
        "",
        "## Qualification",
        "",
        f"Pinned CPU-only INT8 MobileBERT loaded in {qual['load_ms'] / 1000:.2f} seconds.",
        "",
        "| Fixture | Expected | Extracted | Margin |",
        "|---|---|---|---:|",
    ]
    for case in qual["cases"]:
        expected, actual = (case[key] or "No span" for key in ("expected", "prediction"))
        text.append(f"| {case['kind']} | {expected} | {actual} | {case['margin']:.2f} |")
    text += ["", "## Paired context delivery", ""]
    for title, panel in (
        ("All pilot cases", source),
        ("Human–assistant (LUFY)", summary["pilot"]["lufy"]),
        ("Family-separated validation", summary["pilot"]["family_separated_validation"]),
    ):
        text += [
            f"### {title}",
            "",
            f"{panel['cases']} questions, including {panel['answerable_cases']} with registered "
            f"evidence and {panel['groups']} required groups.",
            "",
            "| Method | Required gain / loss | Complete gain / loss | Essential support "
            "gain / loss | Background gain / loss | Irrelevant added / removed | "
            "Dependency breaks added / repaired | Context characters, median / P95 / max |",
            "|---|---:|---:|---:|---:|---:|---:|---:|",
        ]
        for name, arm in panel["arms"].items():
            text.append(
                f"| {name} | "
                + " | ".join(
                    paired(arm, key)
                    for key in (
                        "groups",
                        "complete",
                        "support",
                        "background",
                        "irrelevant",
                        "broken",
                    )
                )
                + f" | {line(arm['chars'])} |"
            )
        text.append("")
    text += [
        "The structured summary also separates ConvoMem, RUMBA, authored controls, "
        "question categories, prior diagnostics, family-separated development, and validation.",
        "",
        "### When the complementary policy intervened",
        "",
        "| Input | Contexts changed | Kept Compression because no span qualified | "
        "Kept Compression because the strongest span was already present |",
        "|---|---:|---:|---:|",
    ]
    for mode in ("message", "exchange"):
        arm = source["arms"][f"complementary-{mode}"]
        decisions = arm["decisions"]
        text.append(
            f"| {mode} | {arm['paired']['altered_context']} | "
            f"{decisions.get('no_span', 0)} | {decisions.get('best_span_already_present', 0)} |"
        )
    text += [
        "",
        "The policy screened whether a span justified changing the pack after scoring the "
        "candidate pool. Retaining Compression did not save the inference cost.",
        "The insufficiency check used a controlled passage with missing evidence. The natural "
        "pilot offers no estimate of accuracy on questions with genuinely insufficient history.",
        "",
        "## Updates and false spans",
        "",
        "| Method | Required groups / complete questions | "
        "Current / superseded / both delivered | Superseded only | "
        "Strict activations | Strict cases with a positive span | Spans on explicitly "
        "irrelevant originals | Reviewed exact-match spans / delivered reviewed checks |",
        "|---|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for name, arm in source["arms"].items():
        totals = arm["totals"]
        spans = arm["spans"]
        text.append(
            f"| {name} | {totals['groups']} / {totals['complete']} | "
            f"{totals.get('current_delivered', 0)} / "
            f"{totals.get('superseded_delivered', 0)} / {totals.get('both_delivered', 0)} | "
            f"{totals.get('superseded_only', 0)} | {totals['no_memory_activation']} | "
            f"{spans.get('strict_positive_questions', '—')} | "
            f"{spans.get('explicitly_irrelevant', '—')} | "
            f"{spans.get('reviewed_answer_exact', '—')} / "
            f"{spans.get('reviewed_answer_checks', '—')} |"
        )
    text += [
        "",
        f"Current-state delivery is evaluated on "
        f"{source['arms']['compression']['totals'].get('reviewed_update_cases', 0)} "
        "questions with both states reviewed.",
        f"The pilot includes {sum(bool(row['expected']) for row in rows)} questions with a "
        "previously reviewed answer string.",
        "",
        "State counts track the reviewed originals that actually reached context. They cannot "
        "show whether an answering system would distinguish current from superseded facts. "
        "Exact span matching uses the small previously reviewed answer subset and can miss "
        "valid paraphrases or answers distributed across messages. Unjudged spans remain unknown.",
        "",
        "## Measured costs",
        "",
        "| Method | ONNX milliseconds, median / P95 / max | Indexed replay milliseconds, "
        "median / P95 / max | Peak process RAM, MB |",
        "|---|---:|---:|---:|",
    ]
    for name, arm in source["arms"].items():
        cost = arm["costs"]
        inference = line(cost["inference_ms"]) if "inference_ms" in cost else "—"
        memory = f"{cost['peak_bytes']['max'] / 1e6:.1f}" if "peak_bytes" in cost else "—"
        text.append(f"| {name} | {inference} | {line(cost['total_indexed_ms'])} | {memory} |")
    dense = max(rows, key=lambda row: row["pool_count"])
    message = dense["timings"]["independent-message"]
    exchange = dense["timings"]["independent-exchange"]
    minutes = (
        (OUT / "pilot-complete.json").stat().st_mtime - (OUT / "protocol.json").stat().st_mtime
    ) / 60
    text += [
        "",
        f"The pilot replay took {minutes:.1f} minutes from protocol freeze to completion. ",
        f"Replay index construction took {line(source['ingest_ms'])} ms "
        "(median / P95 / max) separately. Indexed timings use archived retrieval scores and "
        "include selection and offline Compression parity where applicable. RAM is the full "
        "replay process high-water mark. It includes benchmark data and the extractive model, "
        "without a live embedding model resident.",
        f"The largest candidate pool had {dense['pool_count']:,} originals. Message scoring "
        f"used {message['windows']:,} windows and took "
        f"{message['inference_ms'] / 1000:.2f} seconds in ONNX. "
        f"Exchange scoring used {exchange['windows']:,} windows and took "
        f"{exchange['inference_ms'] / 1000:.2f} seconds in ONNX on the same question.",
        "",
        "## Representative outcomes",
        "",
    ]
    probe = summary["model_residency"]
    if probe:
        idle = probe["both_models_loaded"]["rss_bytes"] / 1e6
        base = probe["existing_model_loaded"]["rss_bytes"] / 1e6
        end = probe["peak_bytes"] / 1e6
        boundary = text.index("## Representative outcomes")
        text[boundary:boundary] = [
            f"In a separate model-only process, the existing MiniLM loaded at {base:.1f} MB "
            f"working set. Loading MobileBERT raised it to {idle:.1f} MB. Peak RAM reached "
            f"{end:.1f} MB while MobileBERT scored overlapping long passages with MiniLM idle. "
            "This probe did not include the live history index or generate embeddings.",
            "",
        ]
    for arm in ARMS[1:]:
        for direction in ("gain", "loss"):
            key = f"{arm}/{direction}"
            matches = [r for r in rows if key in r["examples"]]
            if not matches:
                continue
            row = min(matches, key=lambda r: (r["corpus"] != "lufy", r["id"]))
            example = row["examples"][key]
            top = row["audit"][arm]["top_delivered"]
            text.extend([f"**{arm} {direction} ({row['corpus']})**", "", row["question"], ""])
            for original in example["originals"]:
                quote = " ".join(original["text"].split())
                text.extend([f"> {quote[:400]}{' …' if len(quote) > 400 else ''}", ""])
            if top:
                span = " ".join(top["text"].split())
                text.extend([f"Highest accepted span: “{span[:240]}”.", ""])
            text.extend([f"Case `{row['id']}`.", ""])
    text += [
        "### What the recovered and rejected text shows",
        "",
        "- **Supporting information without a direct answer.** On a lasagna recommendation, "
        "the exchange method picked the word “pasta” but recovered the user's intact message "
        "about a severe gluten intolerance. The gain came from connected context. The span "
        "itself missed the fact that mattered. Case `b77a823724fb526361ce7f1a`.",
        "- **Specific answers can benefit from an exchange.** In the Finnegan question, the "
        "individual-message span was “dog” and the exchange span was “Royal Canin joint health "
        "formula”. Compression had already delivered the relevant originals in this case, "
        "so the better span did not improve context delivery. Case `31e5ebc3f3946d0fe125ae28`.",
        "- **A plausible span can be obsolete.** The Element Financial question asked for its "
        "running version. The archived review identifies version 9.0. Message scoring "
        "picked 8.0, while exchange scoring picked “CRM”. Independent exchange selection "
        "still included the current-state original, despite extracting the wrong text. "
        "Case `c1cc02b7e32d0cd9c406bd32`.",
        "- **An apparent answer can displace the real one.** For Watanabe's top three hobbies, "
        "complementary exchange scoring accepted “insects” and displaced the original "
        "“I love ramen, manga, and Gundam”. Case `e4a0651e1a2ddf735c840204`.",
        "",
    ]
    text += [
        "## Expansion decision",
        "",
        f"The gate used {gate['validation_cases']} family-separated validation questions.",
    ]
    for arm, metrics in gate["arms"].items():
        text.append(
            f"- **{arm}** {'passed' if metrics['passed'] else 'did not pass'}. "
            f"Required gains {metrics['required_gains']} across {metrics['gain_components']} "
            f"components, required losses {metrics['groups_losses']}, support losses "
            f"{metrics['support_losses']}, background losses {metrics['background_losses']}."
        )
    audit = summary["turn_audit"]
    if audit:
        text.extend(
            [
                "",
                "RUMBA's labels credit any delivered turn from a registered session. The "
                "original-message audit checked each credited validation gain from complementary "
                "exchange selection against the question and original turns.",
                "",
            ]
        )
        for result in audit["gains"]:
            text.append(f"- **{result['case']}** {result['finding']}")
        text.append("")
        text.append(audit["decision"])
    elif summary["remaining_cases"] is None:
        text.extend(
            [
                "",
                "The pilot completed both methodologies. The comparison ended at the frozen "
                "expansion gate because none of the four variants qualified.",
            ]
        )
    else:
        remaining = summary["remaining_cases"]
        text.extend(
            [
                "",
                f"The qualifying variants were tested on the remaining "
                f"{remaining['cases']:,} cases.",
                "",
                "| Method | Required gain / loss | Complete gain / loss | Essential support "
                "gain / loss | Useful background gain / loss | "
                "Dependency breaks added / repaired |",
                "|---|---:|---:|---:|---:|---:|",
            ]
        )
        for name, arm in remaining["arms"].items():
            text.append(
                f"| {name} | "
                + " | ".join(
                    paired(arm, k)
                    for k in ("groups", "complete", "support", "background", "broken")
                )
                + " |"
            )
    return "\n".join(text) + "\n"


def main():
    marker, rows = read_completed("pilot")
    plan = read(OUT / "protocol.json")
    require(set(marker["case_receipts"]) == set(plan["pilot"]), "Incorrect pilot roster")
    gate = expansion_gate(marker)
    require(gate == read(OUT / "expansion-decision.json"), "Expansion gate changed")
    summaries = {"all": summarize(rows)}
    for key in ("corpus", "category", "stratum", "fold"):
        for field in sorted({r[key] for r in rows if r[key]}):
            summaries[field] = summarize([r for r in rows if r[key] == field])
    more = None
    audit_path = OUT / "validation-turn-audit.json"
    audit = read(audit_path) if audit_path.exists() else None
    if audit:
        require(audit["protocol"] == marker["protocol"], "Validation audit protocol differs")
        for item in audit["gains"]:
            require(
                marker["case_receipts"][item["case"]] == item["receipt_sha256"],
                "Validation audit receipt differs",
            )
        for key in audit["partial_expansion_receipts"]:
            row = read_exact(OUT / "expanded-cases", key, audit["partial_expansion_receipts"])
            require(
                row["id"] == key and row["protocol"] == marker["protocol"],
                "Partial expansion receipt scope differs",
            )
    if any(result["passed"] for result in gate["arms"].values()) and not audit:
        _, expanded = read_completed("expanded")
        require(len(rows) + len(expanded) == plan["allowed"], "Expanded scope differs")
        more = summarize(expanded)
    summary = {
        "protocol": marker["protocol"],
        "qualification": read(OUT / "qualification.json"),
        "pilot": summaries,
        "expansion": gate,
        "remaining_cases": more,
        "turn_audit": audit,
        "model_residency": (
            read(OUT / "model-residency.json") if (OUT / "model-residency.json").exists() else None
        ),
    }
    if summary["model_residency"]:
        require(
            summary["model_residency"]["protocol"] == marker["protocol"],
            "Model co-residency protocol differs",
        )
    save(OUT / "summary.json", summary)
    Path(OUT / "final-analysis.md").write_text(report(summary, rows), encoding="utf-8")
    print(f"Verified {len(rows)} pilot receipts and wrote the Iteration 48 analysis.")


if __name__ == "__main__":
    main()
