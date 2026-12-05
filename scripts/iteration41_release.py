"""Reconcile blind reviews, check cross-fold identity and write learning inputs."""

import json
from collections import Counter, defaultdict
from math import ceil

from iteration41_blind import read_lines
from iteration41_choices import SelectionContext, feature_row
from iteration41_dataset import PACK, write_rows
from iteration41_prepare import OUT, stable_id

from llm_memory_lab.iteration8 import digest, read
from llm_memory_lab.iteration9 import fixed
from llm_memory_lab.iteration10 import load_inputs, require

RELEASE = OUT / "completed"


def convert_blind(cards, key):
    votes = {}
    for card in cards:
        identity = card["card_id"]
        require(identity in key and identity not in votes, "Blind review card differs")
        choice = card["preference"]
        if choice in {"left", "right"}:
            verdict = "beneficial" if choice == key[identity]["proposed_side"] else "harmful"
        else:
            require(choice in {"neutral", "tradeoff", "uncertain"}, "Invalid blind verdict")
            verdict = choice
        votes[identity] = {"verdict": verdict, "rationale": card["rationale"]}
    require(votes.keys() == key.keys(), "Independent review coverage differs")
    return {key[k]["pair_id"]: v for k, v in votes.items()}


def pilot_data():
    original = read(OUT / "review-cards.json")["cases"]
    people = {x["case_id"]: x for x in read(OUT / "annotations.json")["cases"]}
    pools = read(OUT / "retrieval-features.json")["cases"]
    authored = read(OUT / "replacement-features.json")["pairs"]
    by_case = defaultdict(list)
    for pair in authored:
        by_case[pair["case_id"]].append(pair)
    previous = load_inputs()[0]
    originals, cases, contexts, features, targets = [], [], [], [], []
    for source in original:
        key = source["id"]
        identity = key
        person = people[key]
        case_info = previous["units"].get(source.get("family"))
        partition = "calibration" if case_info and case_info["fold"] == "validation" else "training"
        history = list(source["turns"].values())
        if key in pools:
            history = [source["turns"][str(i)] for i in range(1, len(history) + 1)]
        originals.append(
            {
                "case_id": identity,
                "question": source["question"],
                "history": history,
                "history_id": stable_id("history", history),
            }
        )
        cases.append(
            {
                "case_id": identity,
                "family": source.get("family"),
                "variant": source.get("variant"),
                "component": source["cluster"],
                "partition": partition,
                "corpus": source["corpus"],
                "provenance": ["iteration41_pilot_semantic_review"],
                "capacity": {"status": "manual_review_only"},
                "source_labels": {
                    x["original_id"]: {k: v for k, v in x.items() if k != "original_id"}
                    for x in person["memory_labels"]
                },
                "reviewed_dependencies": person["reviewed_dependencies"],
                "reviewed_sufficient_alternatives": person["reviewed_sufficient_alternatives"],
                "question_review": person["question_review"],
                "archived_compression": key in pools,
            }
        )
        if key not in pools:
            continue
        pool = pools[key]
        ctx = SelectionContext(
            {
                "case_id": key,
                "question": source["question"],
                "turns": history,
                "pool": pool["pool"],
                "baseline": pool["baseline_ids"],
                "bundles": [[item["seed"], item["expansions"]] for item in pool["bundles"]],
            }
        )
        semantic = {x["pair_id"]: x for x in person["replacement_labels"]}
        _, sha_before = ctx.context(ctx.baseline)
        for choice in by_case[key]:
            after = frozenset((ctx.baseline | set(choice["add_ids"])) - set(choice["drop_ids"]))
            _, sha_after = ctx.context(after)
            feat = feature_row(ctx, after)
            # Keep the previous published pilot pair ID, which was reviewed independently.
            pair = choice["pair_id"]
            feat["pair_id"] = pair
            require(
                feat["before_chars"] == choice["baseline_chars"]
                and feat["after_chars"] == choice["proposed_chars"] <= 6000,
                "Pilot serialized context changed",
            )
            features.append(feat)
            contexts.append(
                {
                    "pair_id": pair,
                    "case_id": key,
                    "before_ids": ctx.ordered(ctx.baseline),
                    "after_ids": ctx.ordered(after),
                    "before_sha256_prefix": sha_before,
                    "after_sha256_prefix": sha_after,
                }
            )
            label = semantic[pair]
            targets.append(
                {
                    "pair_id": pair,
                    "case_id": key,
                    "verdict": label["verdict"],
                    "rationale": label["justification"],
                    "operational_candidate": False,
                    "origins": ["reviewer_pilot"],
                    "definitive": label["verdict"] != "uncertain",
                    "useful_removed": label["lost_reviewed_useful_ids"],
                    "new_dependencies_broken": label["new_reviewed_dependency_breaks"]
                    + label["new_explicit_reply_breaks"],
                }
            )
    return originals, cases, contexts, features, targets


def resolve(target, pilot, left, right):
    pair = target["pair_id"]
    initial = target["verdict"]
    row = target.copy()
    if pair in pilot:
        review = pilot[pair]
        agrees = initial == review["verdict"]
        row.update(
            independent_reviews=[review],
            status="agreement" if agrees else "disputed",
            definitive=agrees and target["definitive"],
        )
    elif pair in left:
        reviews = [left[pair], right[pair]]
        a, b = (r["verdict"] for r in reviews)
        row["independent_reviews"] = reviews
        compatible = a == b and a in {"beneficial", "harmful", "neutral"}
        conflicts = target["definitive"] and initial != a
        audit_conflict = a == "beneficial" and any(
            target.get(k)
            for k in ("registered_losses", "useful_removed", "new_dependencies_broken")
        )
        if compatible and not conflicts and not audit_conflict:
            row.update(verdict=a, status="agreement", definitive=True)
        else:
            row.update(
                status="disputed" if a != b or conflicts or audit_conflict else "unresolved",
                definitive=False,
            )
    else:
        row["status"] = "source_audit_only"
    if row["definitive"] and row["verdict"] == "beneficial":
        require(
            not row.get("registered_losses")
            and not row.get("useful_removed")
            and not row.get("new_dependencies_broken"),
            "Verified gain would discard evidence",
        )
    return row


def overlap_audit(originals, case_by_id):
    history_parts, turn_parts, exchange_parts = (defaultdict(set) for _ in range(3))
    for row in originals:
        case = case_by_id[row["case_id"]]
        partition = case["partition"]
        history = row["history"]
        signature = stable_id([(m["role"], m["text"]) for m in history])
        history_parts[signature].add(partition)
        exchanged = defaultdict(list)
        for turn in history:
            identity = turn["id"]
            if case["archived_compression"]:
                turn_parts[identity].add(partition)
            exchanged[turn.get("conversation_id")].append((turn["role"], turn["text"]))
        if case["corpus"] != "synthetic":
            for dialogue in exchanged.values():
                if len(dialogue) >= 3 and sum(len(text) for _, text in dialogue) > 200:
                    exchange_parts[stable_id(dialogue)].add(partition)
    return {
        "exact_utterance_history_content_across_folds": sum(
            len(f) > 1 for f in history_parts.values()
        ),
        "archived_original_ids_across_folds": sum(len(f) > 1 for f in turn_parts.values()),
        "exact_nonsynthetic_exchanges_across_folds": sum(
            len(f) > 1 for f in exchange_parts.values()
        ),
        "unique_history_content": len(history_parts),
    }


def learning_curve(cases, targets):
    usable = {x["case_id"] for x in targets if x["partition"] == "training" and x["definitive"]}
    components = defaultdict(set)
    for row in cases:
        if row["case_id"] in usable:
            components[row["component"]].add(row["corpus"])
    ordered = []
    by_corpus = defaultdict(list)
    for key, corpora in components.items():
        by_corpus[sorted(corpora)[0]].append(key)
    for rows in by_corpus.values():
        rows.sort(key=lambda k: stable_id("curve-family", k), reverse=True)
    while any(by_corpus.values()):
        for corpus in sorted(by_corpus):
            if by_corpus[corpus]:
                ordered.append(by_corpus[corpus].pop())
    return {
        str(fraction): ordered[: ceil(len(ordered) * fraction / 100)]
        for fraction in (25, 50, 75, 100)
    }


def main():
    RELEASE.mkdir(exist_ok=True)
    originals, cases, contexts, features, targets = pilot_data()
    originals += read_lines("originals.jsonl")
    expanded = read_lines("case-targets.jsonl")
    for row in expanded:
        row["archived_compression"] = True
    cases += expanded
    contexts += read_lines("contexts.jsonl")
    features += read_lines("runtime-features.jsonl")
    targets += read_lines("replacement-targets.jsonl")
    require(len(cases) == len(originals) == 500, "Completed question scope differs")
    cases_by_id = {r["case_id"]: r for r in cases}
    require(len(cases_by_id) == 500, "Question IDs overlap")
    ids = {row["pair_id"] for row in targets}
    require(
        ids == {r["pair_id"] for r in contexts} == {r["pair_id"] for r in features}
        and len(targets) == len(contexts) == len(features) == len(ids),
        "Pair joins differ",
    )
    original_key = read(OUT / "blinded-review-key.json")
    new_key = read(PACK / "blinded-expanded-key.json")
    a = convert_blind(read(PACK / "review-a.json"), new_key)
    b = convert_blind(read(PACK / "review-b.json"), new_key)
    pilot = convert_blind(read(OUT / "secondary-blind-review.json"), original_key)
    scored = [
        resolve(row, pilot, a, b) | {"partition": cases_by_id[row["case_id"]]["partition"]}
        for row in targets
    ]
    components = defaultdict(set)
    for row in cases:
        components[row["partition"]].add(row["component"])
    reserve = read(PACK / "provenance.json")["final_reserved_components"]
    reserved = {item for values in reserve.values() for item in values}
    require(
        not components["training"] & components["calibration"]
        and not reserved & set.union(*components.values()),
        "Partition components overlap",
    )
    overlap = overlap_audit(originals, cases_by_id)
    # Preserve measured reuse. A shared exact template/sentence can be seen
    # below, but never certify a cross-fold duplicated complete history.
    require(
        not overlap["exact_utterance_history_content_across_folds"], "Cross-fold exact histories"
    )
    for name, values in (
        ("originals.jsonl", originals),
        ("case-targets.jsonl", cases),
        ("contexts.jsonl", contexts),
        ("runtime-features.jsonl", features),
        ("all-decisions.jsonl", scored),
    ):
        write_rows(RELEASE / name, values)
    for name in ("training", "calibration"):
        write_rows(
            RELEASE / f"{name}-targets.jsonl",
            (x for x in scored if x["partition"] == name and x["definitive"]),
        )
    fixed(RELEASE / "learning-curve-components.json", learning_curve(cases, scored))
    fixed(
        RELEASE / "final-reserve.json",
        {
            "components": reserve,
            "materialized_questions": 0,
            "status": "Untouched by this annotation expansion. No independent final results.",
        },
    )
    definitive = [r for r in scored if r["definitive"]]
    reachable = Counter(
        "operational" if r["operational_candidate"] else "reviewer_only"
        for r in definitive
        if r["verdict"] == "beneficial"
    )
    joint = sum(
        r["operational_candidate"] and any(k.startswith("reviewer_") for k in r["origins"])
        for r in definitive
        if r["verdict"] == "beneficial"
    )
    matched = sum(a[k]["verdict"] == b[k]["verdict"] for k in a)
    pilot_matches = sum(r["status"] == "agreement" for r in scored if r["pair_id"] in pilot)
    summary = {
        "questions": len(cases),
        "history_prefixes_by_identity": len({r["history_id"] for r in originals}),
        "family_components": len(set.union(*components.values())),
        "questions_by_corpus": dict(Counter(r["corpus"] for r in cases)),
        "questions_by_partition": dict(Counter(r["partition"] for r in cases)),
        "components_by_partition": {k: len(v) for k, v in components.items()},
        "questions_with_archived_context": sum(r["archived_compression"] for r in cases),
        "coverage_by_provenance": dict(Counter(p for r in cases for p in r["provenance"])),
        "memory_labels": dict(
            Counter(x["label"] for c in cases for x in c["source_labels"].values())
        ),
        "proposals": len(scored),
        "all_verdicts": dict(Counter(x["verdict"] for x in scored)),
        "definitive_verdicts": dict(Counter(x["verdict"] for x in definitive)),
        "excluded_proposals": len(scored) - len(definitive),
        "definitive_by_partition": {
            part: dict(Counter(x["verdict"] for x in definitive if x["partition"] == part))
            for part in components
        },
        "beneficial_feasibility": dict(reachable),
        "exact_overlap_between_reviewer_and_operational_gains": joint,
        "review_status": dict(Counter(x["status"] for x in scored)),
        "independent_agreement": {
            "pilot_agreements": pilot_matches,
            "pilot_reviewed": len(pilot),
            "expanded_agreements_between_blind_reviewers": matched,
            "expanded_reviewed": len(a),
        },
        "cross_fold_overlap": overlap,
        "capacity": dict(Counter(r["capacity"]["status"] for r in cases)),
        "final_evaluation_materialized": 0,
    }
    fixed(RELEASE / "summary.json", summary)
    files = sorted(p for p in RELEASE.iterdir() if p.is_file() and p.name != "hashes.json")
    fixed(RELEASE / "hashes.json", {p.name: digest(p) for p in files})
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
