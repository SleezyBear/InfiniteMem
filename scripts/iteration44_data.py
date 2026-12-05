"""Build bounded offline inventories from already archived original turns."""

import json
import re
from collections import Counter, defaultdict
from itertools import chain, combinations
from pathlib import Path

from iteration41_choices import SelectionContext, feature_row
from iteration42 import Evidence, load_data, reference_annotations
from iteration42_tree import vector

from llm_memory_lab.iteration8 import digest, read
from llm_memory_lab.iteration9 import fixed
from llm_memory_lab.iteration10 import require

OUT = Path("outputs/iteration44")
ROOT = Path("outputs")
CAP = 6000
INVENTORIES = ("existing", "reviewer", "supported", "combined")
ADDED_FEATURES = (
    "add_user_fraction",
    "drop_user_fraction",
    "add_update_cue",
    "drop_update_cue",
    "add_retained_episode_overlap",
    "drop_retained_episode_overlap",
    "added_mass_new_words",
    "removed_mass_unique_words",
    "add_after_baseline_tail",
    "unmatched_query_words_after",
    "seeds_added",
    "seeds_removed",
    "original_reply_components_added",
)
_UPDATE = re.compile(
    r"\b(?:instead|actually|correct(?:ion|ed)|now|changed|rescheduled|cancelled|"
    r"canceled|replaced|switched|no longer|from now on|new date)\b",
    re.I,
)


def raw_contexts(keys):
    base = ROOT / "iteration41"
    sources = [
        base / "expanded" / f"{track}.json" for track in ("convomem", "conversational", "synthetic")
    ]
    for path in sources:
        for r in read(path):
            if r["case_id"] in keys:
                yield (
                    r["case_id"],
                    {
                        k: r[k]
                        for k in ("case_id", "question", "turns", "pool", "baseline", "bundles")
                    },
                )
    features = read(base / "retrieval-features.json")["cases"]
    for row in read(base / "review-cards.json")["cases"]:
        cid = row["id"]
        if cid not in keys or cid not in features:
            continue
        feature = features[cid]
        yield (
            cid,
            {
                "case_id": cid,
                "question": row["question"],
                "turns": [row["turns"][str(k)] for k in range(1, len(row["turns"]) + 1)],
                "pool": feature["pool"],
                "baseline": feature["baseline_ids"],
                "bundles": [[b["seed"], b["expansions"]] for b in feature["bundles"]],
            },
        )


def structural_ok(ctx, after):
    return all(
        ctx.messages[k].reply_to in after
        or ctx.messages[k].reply_to is None
        or (k in ctx.baseline and ctx.messages[k].reply_to not in ctx.baseline)
        for k in after
    )


def best_victims(ctx, offer, groups, max_groups):
    base = ctx.baseline | offer
    deficit = ctx.size(base) - CAP
    if deficit <= 0:
        return [base] if structural_ok(ctx, base) else []
    elig = [
        (g, sum(ctx.cost[k] + 1 for k in g), sum(ctx.pool[k].get("fused") or 0 for k in g))
        for g in groups
        if not offer & g
    ]
    best = [None, None, None]
    for size in range(1, max_groups + 1):
        for items in combinations(elig, size):
            freed = sum(row[1] for row in items)
            if freed < deficit:
                continue
            removed = frozenset(chain.from_iterable(row[0] for row in items))
            retained = base - removed
            weight = sum(row[2] for row in items)
            order = tuple(sorted(ctx.sequence[k] for k in removed))
            ranks = (
                (len(removed), weight, freed, order),
                (weight, len(removed), freed, order),
                (freed, weight, len(removed), order),
            )
            if not any(
                item is None or rank < item[0] for item, rank in zip(best, ranks, strict=True)
            ):
                continue
            if not structural_ok(ctx, retained):
                continue
            for i, rank in enumerate(ranks):
                if best[i] is None or rank < best[i][0]:
                    best[i] = (rank, retained)
    return list(dict.fromkeys(row[1] for row in best if row is not None))


def new_choices(ctx):
    missing = ctx.pool.keys() - ctx.baseline
    groups = list(
        dict.fromkeys(
            ctx.reply_components[k] & ctx.baseline for k in ctx.useful_order(ctx.baseline)
        )
    )
    order = ctx.useful_order(missing)
    seeds = list(
        dict.fromkeys(
            order[:8]
            + [
                k
                for channel in ("bm25", "semantic")
                for k in sorted(
                    order,
                    key=lambda k: (
                        -(ctx.pool[k].get(channel) if ctx.pool[k].get(channel) is not None else -2)
                    ),
                )[:8]
            ]
        )
    )
    bundle_map = {}
    for head, edges in ctx.case["bundles"]:
        bundle_map[head] = ctx.closured(
            [head, *(k for k, why in edges if why.startswith("adjacency"))]
        )
    offers = dict.fromkeys(
        chain((ctx.closured([k]) for k in seeds), (bundle_map[k] for k in seeds if k in bundle_map))
    )
    for offer in offers:
        if not offer - ctx.baseline or ctx.size(offer) > CAP:
            continue
        for result in best_victims(ctx, offer, groups, 1):
            yield "supported", result
        for result in best_victims(ctx, offer, groups, 3):
            yield "combined", result


def rich_vector(ctx, before, after, seeds, base_vector):
    added, removed = after - before, before - after
    retained = before & after
    episodes = {ctx.messages[k].conversation_id for k in retained}
    retained_tokens = set().union(*(ctx.tokens[k] for k in retained))
    unique_a = set().union(*(ctx.tokens[k] for k in added)) - retained_tokens
    unique_b = set().union(*(ctx.tokens[k] for k in removed)) - retained_tokens
    last = max((ctx.sequence[k] for k in before), default=0)
    present_query = set().union(*(ctx.tokens[k] for k in after)) & ctx.question_tokens
    return list(base_vector) + [
        sum(ctx.messages[k].role == "user" for k in added) / max(1, len(added)),
        sum(ctx.messages[k].role == "user" for k in removed) / max(1, len(removed)),
        sum(bool(_UPDATE.search(ctx.messages[k].text)) for k in added),
        sum(bool(_UPDATE.search(ctx.messages[k].text)) for k in removed),
        sum(ctx.messages[k].conversation_id in episodes for k in added),
        sum(ctx.messages[k].conversation_id in episodes for k in removed),
        len(unique_a),
        len(unique_b),
        sum(ctx.sequence[k] > last for k in added),
        len(ctx.question_tokens - present_query),
        len(added & seeds),
        len(removed & seeds),
        sum(len(ctx.reply_components[k]) > 1 for k in added),
    ]


def measure(evidence, ctx, after):
    before = evidence.before
    ids = after
    represented = {evidence.sessions[k] for k in ids} if evidence.sessions is not None else ids
    hits = {i for i, group in enumerate(evidence.groups) if represented & group}
    broken = {(c, p) for c, p in evidence.edges if c in ids and p not in ids}
    delta = {
        "gain": len(hits - before["hits"]),
        "loss": len(before["hits"] - hits),
        "complete": int(len(hits) == len(evidence.groups)) if evidence.groups else None,
        "broken": len(broken - before["broken"]),
        "latest": int(evidence.latest in ids) if evidence.latest is not None else None,
        "both_states": int(set(evidence.old_new) <= ids) if evidence.old_new else None,
        "chars": ctx.size(ids),
        "irrelevant": len(ids & evidence.roles["irrelevant"]),
    }
    for k in ("essential_support", "useful_background", "misleading"):
        seen = ids & evidence.roles[k]
        delta[k + "_gain"] = len(seen - before[k])
        delta[k + "_loss"] = len(before[k] - seen)
    return delta


def target(delta, old, unknown, keep, latest_is_missing):
    if keep:
        return "neutral", "retain", False
    if any(
        delta[k] for k in ("loss", "broken", "essential_support_loss", "useful_background_loss")
    ):
        return "harmful", "preservation_failure", True
    if latest_is_missing and delta["misleading_gain"]:
        return "harmful", "adds_outdated_state_without_current", True
    if old and old["definitive"]:
        return {"no_change": "neutral"}.get(old["verdict"], old["verdict"]), "inherited", False
    if old and old["status"] in {"disputed", "unresolved"}:
        return "uncertain", "previous_review_disagreement", False
    if unknown:
        return "uncertain", "unreviewed_changed_original", False
    if delta["gain"] or delta["essential_support_gain"] or delta["useful_background_gain"]:
        return "beneficial", "reviewed_originals_and_preservation", False
    return "neutral", "reviewed_changes_without_gain", False


def write_jsonl(path, rows):
    with path.open("x", encoding="utf-8", newline="\n") as out:
        for row in rows:
            out.write(json.dumps(row, ensure_ascii=False, separators=(",", ":")) + "\n")


def prepare():
    OUT.mkdir(exist_ok=True)
    cases, originals, contexts, features, decisions, _, _ = load_data()
    by_case = defaultdict(list)
    for row in decisions.values():
        by_case[row["case_id"]].append(row)
    refs = reference_annotations()
    feature_records, targets, bundle_rows, frozen_contexts = [], [], [], []
    keys = {cid for cid, meta in cases.items() if meta["archived_compression"]}
    for index, (cid, raw) in enumerate(raw_contexts(keys), start=1):
        ctx = SelectionContext(raw)
        meta = cases[cid]
        known = {k: v["label"] for k, v in meta["source_labels"].items()}
        ev = Evidence(meta, originals[cid], ctx.ordered(ctx.baseline), refs)
        seeds = {key for key, _ in raw["bundles"]}
        choices = {ctx.baseline: [set(INVENTORIES), None]}
        for row in by_case[cid]:
            pair = row["pair_id"]
            after = frozenset(contexts[pair]["after_ids"])
            if not structural_ok(ctx, after):
                continue
            if after == ctx.baseline:
                continue
            inv = set(INVENTORIES) if row["operational_candidate"] else {"reviewer"}
            if not row["operational_candidate"] and not any(
                o.startswith("reviewer") for o in row["origins"]
            ):
                continue
            choices[after] = [inv, row]
        for inv, after in new_choices(ctx):
            labels = choices.setdefault(after, [set(), None])[0]
            labels.add(inv)
            if inv == "supported":
                labels.add("combined")
        for after, (inventories, inherited) in choices.items():
            require(after <= ctx.pool.keys() and ctx.size(after) <= CAP, "Bad experiment context")
            keep = after == ctx.baseline
            saved = features[inherited["pair_id"]] if inherited else feature_row(ctx, after)
            f = rich_vector(ctx, ctx.baseline, after, seeds, vector(saved))
            pid = saved["pair_id"]
            delta = measure(ev, ctx, after)
            unknown = (ctx.baseline ^ after) - {k for k, val in known.items() if val != "uncertain"}
            label, origin, corrected = target(delta, inherited, unknown, keep, delta["latest"] == 0)
            feature_records.append(
                {"pair": pid, "case": cid, "x": f, "keep": keep, "inventories": sorted(inventories)}
            )
            targets.append(
                {
                    "pair": pid,
                    "case": cid,
                    "label": label,
                    "reason": origin,
                    "corrected": corrected,
                    "prior": inherited["verdict"] if inherited else None,
                    "metrics": delta,
                    "unknown_changed": len(unknown),
                }
            )
            frozen_contexts.append({"pair": pid, "case": cid, "after": ctx.ordered(after)})

        for head, edges in raw["bundles"]:
            group = ctx.closured([head, *(k for k, _ in edges)])
            if ctx.size(group) > CAP or not structural_ok(ctx, group):
                continue
            # The bundle arm estimates useful source priority before assembly.
            bare = feature_row(ctx, ctx.baseline | group)
            usable = [known.get(k) for k in group]
            label = (
                "beneficial"
                if any(k in {"essential", "essential_support", "useful_background"} for k in usable)
                else "harmful"
                if usable and all(k in {"irrelevant", "misleading"} for k in usable)
                else "uncertain"
            )
            bundle_rows.append(
                {
                    "case": cid,
                    "seed": head,
                    "group": ctx.ordered(group),
                    "x": rich_vector(ctx, ctx.baseline, ctx.baseline | group, seeds, vector(bare)),
                    "label": label,
                    "stock": ctx.rank[head],
                }
            )
        if index % 100 == 0:
            print(f"Prepared {index}/{len(keys)} original histories", flush=True)
    require({r["case"] for r in targets} == keys, "Archived roster replay differs")
    for name, rows in (
        ("features", feature_records),
        ("targets", targets),
        ("contexts", frozen_contexts),
        ("bundle-pairs", bundle_rows),
    ):
        write_jsonl(OUT / f"{name}.jsonl", rows)
    metadata = {
        cid: {k: cases[cid][k] for k in ("family", "component", "partition", "corpus")}
        for cid in sorted(keys)
    }
    fixed(OUT / "cases.json", metadata)
    fixed(OUT / "data-pins.json", {p.name: digest(p) for p in OUT.glob("*.jsonl")})
    print(dict(Counter(r["label"] for r in targets)))


if __name__ == "__main__":
    prepare()
