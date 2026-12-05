"""Replay the frozen Iteration 42 trees with every representable reviewer option."""

from collections import Counter, defaultdict
from itertools import product
from pathlib import Path

from iteration41_choices import SelectionContext, feature_row
from iteration42 import case_panel, input_pins, load_data, summarize
from iteration42_tree import HARM_COST, choose, predict, vector

from llm_memory_lab.iteration8 import digest, read
from llm_memory_lab.iteration9 import fixed
from llm_memory_lab.iteration10 import require

ROOT = Path("outputs")
OLD = ROOT / "iteration42"
OUT = ROOT / "iteration43"
ARMS = ("compression", "operational", "expanded")


def feature_contexts(wanted, cases):
    """Read the label-free fields used to generate the original feature rows."""
    fields = ("case_id", "question", "turns", "pool", "baseline", "bundles")
    result = {}
    expanded = ROOT / "iteration41/expanded"
    sources = [expanded / f"{track}.json" for track in ("convomem", "conversational", "synthetic")]
    for path in sources:
        for case in read(path):
            key = case["case_id"]
            if key in wanted:
                result[key] = SelectionContext({name: case[name] for name in fields})
    pilot = ROOT / "iteration41"
    stored = read(pilot / "retrieval-features.json")["cases"]
    for case in read(pilot / "review-cards.json")["cases"]:
        key = case["id"]
        if key not in wanted or key in result or key not in stored:
            continue
        raw = stored[key]
        require(cases[key]["partition"] == "calibration", "Pilot question outside calibration")
        result[key] = SelectionContext(
            {
                "case_id": key,
                "question": case["question"],
                "turns": [case["turns"][str(i)] for i in range(1, len(case["turns"]) + 1)],
                "pool": raw["pool"],
                "baseline": raw["baseline_ids"],
                "bundles": [[bundle["seed"], bundle["expansions"]] for bundle in raw["bundles"]],
            }
        )
    return result


def is_reviewed(row):
    return any(origin.startswith("reviewer") for origin in row["origins"])


def reviewer_options(cases, contexts, features, decisions):
    rows = [
        row for row in decisions.values() if row["partition"] == "calibration" and is_reviewed(row)
    ]
    raw = feature_contexts({row["case_id"] for row in rows}, cases)
    prepared, unavailable = {}, {}
    for row in rows:
        key, pair = row["case_id"], row["pair_id"]
        context = raw.get(key)
        proposal = contexts[pair]
        after = frozenset(proposal["after_ids"])
        if context is None:
            unavailable[pair] = "archived runtime inputs are unavailable"
            continue
        if not after <= context.pool.keys():
            unavailable[pair] = "an original message is outside the frozen pool"
            continue
        if context.size(after) > 6000:
            unavailable[pair] = "replacement exceeds the frozen allowance"
            continue
        require(
            context.baseline == set(proposal["before_ids"]), "Reviewer context baseline differs"
        )
        require(context.ordered(after) == proposal["after_ids"], "Reviewer chronology differs")
        current = feature_row(context, after)
        # The pilot's published comparison uses its original stable ID convention.
        current["pair_id"] = pair
        require(current == features[pair], "Recomputed reviewer runtime features differ")
        prepared[pair] = current
    return rows, prepared, unavailable


def leaf(model, values):
    path = ""
    while "feature" in model:
        direction = "L" if values[model["feature"]] <= model["threshold"] else "R"
        path += direction
        model = model["left" if direction == "L" else "right"]
    return path


def score_options(tree, options):
    scores = {}
    for option in options:
        values = vector(option)
        good, bad, neutral = predict(tree, values)
        scores[option["pair_id"]] = {
            "leaf": leaf(tree, values),
            "class_scores": [good, bad, neutral],
            "utility": good - HARM_COST * bad,
        }
    return scores


def frozen_verdict(pair, decisions):
    row = decisions.get(pair)
    if row is None:
        return "keep"
    return row["verdict"] if row["definitive"] else "unreviewed"


def reasons(beneficial, selected, scored, decisions):
    disposition = {}
    for pair in beneficial:
        score = scored[pair]["utility"]
        if pair == selected:
            reason = "selected"
        elif selected is None:
            reason = "kept_baseline"
        else:
            selected_verdict = frozen_verdict(selected, decisions)
            if scored[selected]["utility"] == score:
                reason = f"tied_with_{selected_verdict}_earlier_option"
            else:
                reason = f"ranked_below_{selected_verdict}"
        disposition[pair] = reason
    return disposition


def conflicts(case_id, scores, good, adverse, features):
    rows = []
    for pos, neg in product(good, adverse):
        left, right = vector(features[pos]), vector(features[neg])
        a, b = scores[pos], scores[neg]
        if left == right or a["utility"] == b["utility"]:
            rows.append(
                {
                    "case_id": case_id,
                    "beneficial_pair": pos,
                    "harmful_pair": neg,
                    "exact_features": left == right,
                    "same_leaf": a["leaf"] == b["leaf"],
                    "same_utility": a["utility"] == b["utility"],
                    "differing_runtime_dimensions": sum(
                        x != y for x, y in zip(left, right, strict=True)
                    ),
                }
            )
    return rows


def replay(tree, panel, contexts, decisions, reviewer_rows, recomputed, unavailable, expected):
    by_case = defaultdict(list)
    for row in reviewer_rows:
        by_case[row["case_id"]].append(row["pair_id"])
    previous = {r["case_id"]: r for r in expected["rows"]}
    outcomes, comparisons, all_rows = [], [], {}
    for case_id, case, evidence, operational, _, _ in panel:
        options = {item["pair_id"]: item for item in operational}
        added = [
            p
            for p in by_case[case_id]
            if p in recomputed
            and p not in options
            and contexts[p]["after_ids"] != contexts[p]["before_ids"]
        ]
        expanded = operational + [recomputed[p] for p in added]
        options.update({p: recomputed[p] for p in added})
        old_pick, old_score = choose(tree, operational)
        new_pick, new_score = choose(tree, expanded)
        old_result = previous[case_id]
        require(
            old_result["arms"]["ranker"]["pair_id"] == old_pick
            and old_result["ranker_score"] == old_score,
            "Iteration 42 choice differs",
        )
        scored = score_options(tree, expanded)
        require(
            all(
                x is None or scored[x]["utility"] == utility
                for x, utility in ((old_pick, old_score), (new_pick, new_score))
            ),
            "Ranking score differs",
        )
        arms = {}
        for arm, pair in zip(ARMS, (None, old_pick, new_pick), strict=True):
            keys = contexts[pair]["after_ids"] if pair else evidence.base
            delta = evidence.compare(keys)
            if arm != "expanded":
                legacy = old_result["arms"]["compression" if arm == "compression" else "ranker"]
                require(
                    all(legacy[k] == value for k, value in delta.items()),
                    "Iteration 42 context or paired metrics differ",
                )
            if pair:
                require(
                    delta["chars"] == options[pair]["after_chars"], "Context cap receipt differs"
                )
            arms[arm] = delta | {
                "pair_id": pair,
                "verdict": frozen_verdict(pair, decisions),
                "source_ids": list(keys),
            }
        good = [p for p in options if frozen_verdict(p, decisions) == "beneficial"]
        adverse = [p for p in options if frozen_verdict(p, decisions) == "harmful"]
        old_good = [p for p in good if p not in added]
        reasons_old = reasons(old_good, old_pick, scored, decisions)
        reasons_new = reasons(good, new_pick, scored, decisions)
        comparisons.extend(conflicts(case_id, scored, good, adverse, options))
        all_rows.update({p: options[p] for p in options})
        outcomes.append(
            {
                "case_id": case_id,
                "corpus": case["corpus"],
                "capacity": case["capacity"]["status"],
                "operational_options": len(operational),
                "expanded_options": len(expanded),
                "reviewer_options_added": added,
                "arms": arms,
                "scores": scored,
                "operational_beneficial_dispositions": reasons_old,
                "expanded_beneficial_dispositions": reasons_new,
                "unrepresentable_reviewers": {
                    p: unavailable[p] for p in by_case[case_id] if p in unavailable
                },
            }
        )
    return outcomes, comparisons, all_rows


def summaries(rows):
    out = {}
    for name, subset in (
        ("all", rows),
        ("synthetic", [row for row in rows if row["corpus"] == "synthetic"]),
        ("conversational", [row for row in rows if row["corpus"] != "synthetic"]),
    ):
        report = {}
        for arm in ARMS:
            item = summarize(subset, arm)
            if arm != "compression":
                dispositions = [row[f"{arm}_beneficial_dispositions"] for row in subset]
                status = Counter(reason for d in dispositions for reason in d.values())
                item.update(
                    available_beneficial_options=sum(len(d) for d in dispositions),
                    beneficial_option_questions=sum(bool(d) for d in dispositions),
                    no_known_beneficial_option_questions=sum(not d for d in dispositions),
                    missed_beneficial_dispositions=dict(status),
                    incorrect_keep_known_opportunity=sum(
                        row["arms"][arm]["verdict"] == "keep" and bool(d)
                        for row, d in zip(subset, dispositions, strict=True)
                    ),
                    changed_from_compression=sum(
                        row["arms"][arm]["pair_id"] is not None for row in subset
                    ),
                    option_count=sum(row[f"{arm}_options"] for row in subset),
                )
            report[arm] = item
        out[name] = report
    return out


def cross_question_conflicts(rows, decisions):
    by_vector = defaultdict(list)
    for pair, row in rows.items():
        verdict = frozen_verdict(pair, decisions)
        if verdict in {"beneficial", "harmful"}:
            by_vector[vector(row)].append((pair, verdict))
    return [
        sorted(entries)
        for entries in by_vector.values()
        if {verdict for _, verdict in entries} == {"beneficial", "harmful"}
    ]


def run():
    OUT.mkdir(exist_ok=True)
    complete = read(OLD / "complete.json")
    require(digest(OLD / "protocol.json") == complete["protocol"], "Iteration 42 freeze changed")
    known = read(OLD / "audit.json")
    stale = known["diagnostic"]["stale_kpi_case"]
    pins = input_pins()
    require(pins == read(OLD / "protocol.json")["inputs"], "Iteration 42 inputs changed")
    data = load_data()
    cases, originals, contexts, features, decisions, _, _ = data
    panel = case_panel(*data[:5])
    reviewer, computed, unavailable = reviewer_options(cases, contexts, features, decisions)
    disputed_cases = {
        row["case_id"]
        for row in decisions.values()
        if row["partition"] == "calibration" and row["status"] in {"disputed", "unresolved"}
    } | {stale}
    implementations = (
        Path(__file__),
        Path(__file__).with_name("iteration42.py"),
        Path(__file__).with_name("iteration42_tree.py"),
        Path(__file__).with_name("iteration41_choices.py"),
    )
    old_protocol = read(OLD / "protocol.json")
    require(
        digest(implementations[1]) == old_protocol["runner"]
        and digest(implementations[2]) == old_protocol["ranker"],
        "Saved ranking code changed",
    )
    preparation = {
        "iteration42": complete["protocol"],
        "implementations": {p.name: digest(p) for p in implementations},
        "inputs": pins,
        "feature_replay": (
            "Recompute reviewer features with the existing Iteration 41 feature row builder."
        ),
        "option_order": (
            "Archived operational options first, then remaining reviewer options in archive order."
        ),
        "decision_threshold": "Unchanged saved tree utility and tie rules.",
        "sensitivity_excluded_cases": sorted(disputed_cases),
        "sensitivity_policy": (
            "Remove affected cases from evaluation after selection; keep rankings and labels fixed."
        ),
        "stale_kpi_case": stale,
    }
    protocol_path = OUT / "protocol.json"
    if protocol_path.exists():
        preparation["implementations"][Path(__file__).name] = read(protocol_path)[
            "implementations"
        ][Path(__file__).name]
    freeze = fixed(protocol_path, preparation)
    final = {}
    for fraction, files in complete["curve"].items():
        model = OLD / f"model-{fraction}.json"
        reference = OLD / f"evaluation-{fraction}.json"
        require(
            digest(model) == files["model"] and digest(reference) == files["evaluation"],
            "Saved model or evaluation hash changed",
        )
        tree = read(model)["tree"]
        rows, ties, option_rows = replay(
            tree, panel, contexts, decisions, reviewer, computed, unavailable, read(reference)
        )
        questionable = [
            {
                "case_id": row["case_id"],
                "arm": arm,
                "pair_id": delta["pair_id"],
                "reason": "An archived beneficial choice adds labelled misleading information.",
            }
            for row in rows
            for arm, delta in row["arms"].items()
            if delta["verdict"] == "beneficial" and delta["misleading_gained"]
        ]
        record = {
            "protocol": freeze,
            "model_sha256": files["model"],
            "iteration42_evaluation_sha256": files["evaluation"],
            "reproduced_cases": len(rows),
            "reviewer_tagged_options": len(reviewer),
            "reviewer_options_recomputed": len(computed),
            "unrepresentable_reviewers": unavailable,
            "results": summaries(rows),
            "restricted_evaluation": summaries(
                [r for r in rows if r["case_id"] not in disputed_cases]
            ),
            "within_question_ties": ties,
            "cross_question_exact_feature_conflicts": cross_question_conflicts(
                option_rows, decisions
            ),
            "questionable_selected_labels": questionable,
            "rows": rows,
        }
        receipt = fixed(OUT / f"evaluation-{fraction}.json", record)
        final[fraction] = {
            "receipt": receipt,
            "results": record["results"],
            "restricted_evaluation": record["restricted_evaluation"],
        }
        print(f"Verified {len(rows)} cases for the saved {fraction}% tree.", flush=True)
    fixed(OUT / "summary.json", {"protocol": freeze, "models": final})
    fixed(
        OUT / "replay-verification.json",
        {
            "protocol": freeze,
            "replay_source_sha256": digest(Path(__file__)),
            "receipts_reproduced": {
                fraction: value["receipt"] for fraction, value in final.items()
            },
        },
    )


if __name__ == "__main__":
    run()
