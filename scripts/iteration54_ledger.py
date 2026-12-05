"""Render the case-by-case crowding ledger from the exact ordered trace."""

from collections import Counter
from pathlib import Path
from statistics import median

from iteration29_run import read, save

OUT = Path("outputs/iteration54")


def snippet(value, width=115):
    text = " ".join(value.split()).replace("|", "\\|")
    if len(text) > width:
        return text[:width].rstrip() + "…"
    return text


def compact_scores(target):
    return " / ".join(
        f"{target['scores'][name]['score']:.3f}" if target["scores"][name] else "—"
        for name in ("bm25", "semantic", "anchors", "fused")
    )


def run():
    cases = read(OUT / "crowding-cases.json")["cases"]
    text = [
        "# Iteration 54 crowding ledger",
        "",
        "One row per required original. Event numbers index the 1-based ordered event list "
        "in the JSON trace. Full originals and every earlier accepted addition are in that trace.",
        "",
        "Scores are normalized BM25, raw semantic cosine, unique anchor and calibrated fusion. "
        "A dash means the source had no score or no direct-seed position. The context ceiling "
        "is 6,000 characters. The diagnostic also verified the UTF-8 byte guard.",
        "",
        "| Case / original | Question | Required original, excerpt | Seed / first offer / "
        "loss of fit | BM25 / cosine / anchor / fusion | Spare chars starting / before "
        "loss of fit | Context + required unit before → after | Decisive original, excerpt | "
        "A + required and known support |",
        "| --- | --- | --- | --- | --- | ---: | ---: | --- | ---: |",
    ]
    counts = Counter()
    values = {
        "starting_spare_chars": [],
        "before_crossing_spare_chars": [],
        "above_cap_at_crossing": [],
        "seed_rank": [],
    }
    for case in sorted(cases, key=lambda x: x["id"]):
        for row in sorted(case["misses"], key=lambda x: x["id"]):
            crossing = row["crossover"]
            event = case["events"][crossing["event"] - 1]
            trigger = case["originals"][event["trigger"]]
            lower = row["scores"]["semantic"]["score"] > trigger["scores"]["semantic"]["score"]
            tied = row["scores"]["fused"]["score"] == trigger["scores"]["fused"]["score"]
            counts["raw_semantic_prefers_required"] += lower
            counts["fused_score_tied"] += tied
            counts["fused_tied_but_semantic_prefers_required"] += lower and tied
            counts["bm25_present_only_for_trigger"] += (
                bool(trigger["scores"]["bm25"]) and not (row["scores"]["bm25"])
            )
            counts["whole_bundle_crossing"] += event["phase"] == "whole_bundle"
            counts["crossed_before_first_offer"] += crossing["event"] < row["offer_indices"][0]
            diff = [
                i["original"]["conversation_id"] != row["original"]["conversation_id"]
                for i in row["crossing_originals"]
            ]
            counts["all_decisive_originals_from_other_conversation"] += all(diff)
            counts["only_neighbours_decisive"] += all(
                i["seed_position"] is None for i in row["crossing_originals"]
            )
            counts["only_assistant_decisive"] += all(
                i["original"]["role"] == "assistant" for i in row["crossing_originals"]
            )
            counts["already_selected_reviewed_old_state"] += row["reviewed_old_already_selected"]
            counts["reviewed_current_state_missing"] += row["reviewed_current"]
            counts["reviewed_support_available"] += row["reviewed_support_known"]
            counts["fits_after_discounting_earlier_non_seed_additions"] += row[
                "fitting_without_preceding_optional_neighbours"
            ]
            counts["exact_repeat_in_earlier_additions"] += bool(
                row["exact_duplicate_added_occurrences"]
            )
            counts["expansion_only_target"] += row["seed_position"] is None
            counts["earlier_explicit_irrelevance"] += bool(
                row["competitor_status_counts"].get("irrelevant")
            )
            counts["units_initially_fit"] += row["reviewed_support_union_fits"]
            values["starting_spare_chars"].append(6000 - row["initial_payload"][0])
            values["before_crossing_spare_chars"].append(crossing["free_before"][0])
            values["above_cap_at_crossing"].append(crossing["unit_size_after"][0] - 6000)
            if row["seed_position"] is not None:
                values["seed_rank"].append(row["seed_position"])
            first = row["offer_indices"][0]
            hit = row["crossing_originals"][0]
            label = ", ".join(hit["status"])
            support = row["reviewed_support_union_size"][0]
            text.append(
                f"| `{case['id'][:8]}` / `{row['id'][:8]}` | {snippet(case['question'])} | "
                f"{snippet(row['original']['text'])} | "
                f"{row['seed_position'] or '—'} / {first} / {crossing['event']} | "
                f"{compact_scores(row)} | {6000 - row['initial_payload'][0]} / "
                f"{crossing['free_before'][0]} | {crossing['unit_size_before'][0]} → "
                f"{crossing['unit_size_after'][0]} | "
                f"{snippet(hit['original']['text'], 95)} ({label}) | {support}"
                f"{' (reviewed support)' if row['reviewed_support_known'] else ''} |"
            )
    text += [
        "",
        "The last column includes verified supporting originals wherever available. "
        "A fit calculation alone cannot establish that the available record exhausts "
        "all necessary support.",
        "",
        "[Full ordered event traces and original records](crowding-cases.json)",
    ]
    (OUT / "crowding-ledger.md").write_text("\n".join(text) + "\n", encoding="utf-8")
    save(
        OUT / "crowding-totals.json",
        {
            "questions": len(cases),
            "required_originals": sum(len(c["misses"]) for c in cases),
            "counts": counts,
            "ranges": {
                k: {"min": min(v), "median": median(v), "max": max(v)} for k, v in values.items()
            },
        },
    )


if __name__ == "__main__":
    run()
