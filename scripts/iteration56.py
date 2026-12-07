"""Audit Iteration 55 residual scores using scoped originals and frozen channels."""

from collections import Counter, defaultdict
from math import isclose
from pathlib import Path

from iteration29_run import save, sha
from iteration46_run import Review
from iteration53 import O45, O52, archived_speakers, historical_cases, key, labels_from
from iteration53_wire import Wire, compact
from iteration54_diagnose import materialize
from iteration54_trace import packing_trace, participation
from iteration55 import reviewed_labels
from iteration55_packing import direct_first
from iteration56_scores import calibrated, diagnostic_orders, pair

from llm_memory_lab.iteration8 import digest, read
from llm_memory_lab.iteration8_runner import open_store
from llm_memory_lab.iteration8_thresholds import fts_rows
from llm_memory_lab.iteration9 import read_control
from llm_memory_lab.iteration9_scoring import PATHS, bucket, original_channels
from llm_memory_lab.iteration10 import load_inputs, require
from llm_memory_lab.iteration10_admission import CUTOFF, ranked
from llm_memory_lab.iteration11_rules import compression_boundaries, original_admission
from llm_memory_lab.memory import broad_expression, literal_fts, search_terms

OUT = Path("outputs/iteration56")
P55 = OUT.parent / "iteration55"


def lexical_replay(messages, question, trace):
    terms = search_terms(question.text)
    doc_counts = {}
    contributions = defaultdict(dict)
    with open_store(OUT, None, len(messages)) as store:
        store.ingest(messages)
        with store.snapshot() as db:
            replay = list(fts_rows(db, broad_expression(terms), ranked=True))
            require(
                len(replay) == len(trace["bm25"])
                and all(
                    seq == src and isclose(score, original, rel_tol=1e-12, abs_tol=1e-15)
                    for (seq, _, score), (src, original) in zip(replay, trace["bm25"], strict=True)
                ),
                "Scoped BM25 replay differs from archive",
            )
            for token in terms:
                matches = list(fts_rows(db, literal_fts(token), ranked=True))
                doc_counts[token] = len(matches)
                for seq, _, contribution in matches:
                    contributions[seq][token] = contribution
    require(
        all(
            isclose(sum(contributions[seq].values()), raw, rel_tol=1e-12, abs_tol=1e-15)
            for seq, raw in trace["bm25"]
        ),
        "Single-term contributions do not add to stock BM25",
    )
    return terms, doc_counts, contributions


def verify_packing(case, question, pool, bundles, receipt, proof):
    speakers, _ = archived_speakers(case, None, proof, pool)
    wire = Wire(question, pool, speakers)
    base = receipt["arms"]["A"]["original_ids"]
    b, b_events = packing_trace(wire, bundles, base, False)
    c, c_events = direct_first(wire, bundles, base, audit=True)
    d_mode = bool(receipt["arms"]["D"]["attribution"])
    d, d_events = direct_first(wire, bundles, base, attributed=d_mode, audit=True)
    orders = {}
    for arm, selected, events in (("B", b, b_events), ("C", c, c_events), ("D", d, d_events)):
        doc, _ = wire.render(selected, attributed=arm == "D" and d_mode)
        expected = receipt["arms"][arm]
        require(
            sorted(selected, key=wire.aliases.__getitem__) == expected["original_ids"]
            and sha(compact(doc).encode()) == expected["payload_sha256"],
            f"Packing replay differs for {arm}",
        )
        orders[arm] = events
    return orders


def impacts(orders, pool, reviewed):
    out = {}
    positives = {pool[k].sequence for k in reviewed["direct"] if k in pool}
    supports = {pool[k].sequence for k in reviewed["support"] if k in pool}
    negatives = {
        pool[k].sequence for k in reviewed["irrelevant"] | reviewed["separate"] if k in pool
    }
    negatives -= positives | supports
    frozen = orders["frozen"]
    for name, ranking in orders.items():
        values = Counter()
        for membership, focus in (("direct", positives), ("essential_support", supports)):
            eligible = focus & frozen.keys()
            for i in eligible:
                values[f"{membership}_rank_increased"] += ranking[i] < frozen[i]
                values[f"{membership}_rank_decreased"] += ranking[i] > frozen[i]
                for j in negatives & frozen.keys():
                    was = frozen[i] < frozen[j]
                    now = ranking[i] < ranking[j]
                    values[f"{membership}_vs_reviewed_distractor_pairs"] += 1
                    values[f"{membership}_vs_distractor_wins_gained"] += now and not was
                    values[f"{membership}_vs_distractor_wins_lost"] += was and not now
            values[f"{membership}_eligible"] = len(eligible)
        out[name] = dict(values)
    return out


def score_case(case, card, receipt, misses, previous, calibration, proof, refs, annotations):
    messages, question, bundles, pool = materialize(card)
    _, trace = read_control(
        case["track"], case["family"], case["variant"], previous["prior_criteria"]
    )
    channels = original_channels(trace)
    fused, admitted = original_admission(channels, calibration)
    boundary = compression_boundaries(channels, fused, admitted)["compression"]
    seeds, links = participation(bundles)
    seed_order = admitted[:boundary]
    require(seed_order == [pool[k].sequence for k in seeds], "Frozen seed ordering differs")
    votes = {i: calibrated(channels, calibration, i) for i in fused}
    orders = diagnostic_orders(seed_order, channels, votes, fused, calibration)
    terms, df, contribution = lexical_replay(messages, question, trace)
    raw_lexical = dict(trace["bm25"])
    anchors = defaultdict(list)
    for phrase, matches in trace["anchors"]:
        for seq, _, _ in matches:
            anchors[seq].append(
                {"phrase": phrase, "matches": len(matches), "qualifies": len(matches) == 1}
            )
    events = verify_packing(case, question, pool, bundles, receipt, proof)
    delivery = {arm: set(values["original_ids"]) for arm, values in receipt["arms"].items()}
    native = card["evaluation_only"]
    if any(isinstance(x, int) for g in native["groups"] for x in g):
        native = native | {
            "groups": [x["registered_units"] for x in refs[case["iteration45_id"]]["groups"]]
        }
    labels = labels_from(native)
    reviewed = reviewed_labels(case, messages, labels, Review(), annotations)
    histories = {m.id: m for m in messages}
    rank = {i: j for j, i in enumerate(ranked(fused), 1)}
    nominations = defaultdict(dict)
    for arm, steps in events.items():
        for order, event in enumerate(steps, 1):
            entry = nominations[event["trigger"]].setdefault(arm, {})
            entry.setdefault("own_offers", []).append(order)
            for mid in event["added"]:
                nominations[mid].setdefault(arm, {})["delivered_at"] = order
    candidates = []
    by_seq = {}
    for i, m in enumerate(messages, 1):
        if i not in fused and m.id not in pool:
            continue
        vote = votes.get(i, {})
        denom = sum(calibration["weights"][k] for k in vote)
        values = {
            k: {
                "raw": raw_lexical[i] if k == "bm25" else channels[k][i],
                "normalized": channels[k][i],
                "bin": bucket(k, channels[k][i]),
                "calibrated": vote[k],
                "weight": calibration["weights"][k],
                "effective_weight": calibration["weights"][k] / denom,
            }
            if k in vote
            else None
            for k in PATHS
        }
        record = {
            "id": m.id,
            "sequence": i,
            "text": m.text,
            "role": m.role,
            "timestamp": m.timestamp,
            "conversation_id": m.conversation_id,
            "reply_to": m.reply_to,
            "raw_bm25_term_contributions": contribution.get(i, {}),
            "anchor_matches": anchors[i],
            "channels": values,
            "missing_channels": [k for k in PATHS if k not in vote],
            "fusion_weight_denominator": denom,
            "fused_score": fused.get(i),
            "full_rank": rank.get(i),
            "direct_seed_rank": seeds.get(m.id),
            "fused_tie_size": 0,
            "pool": m.id in pool,
            "cutoff": (
                "not_scored"
                if i not in fused
                else "below_cutoff"
                if fused[i] < CUTOFF
                else "direct_seed"
                if m.id in seeds
                else "compressed_tail"
            ),
            "diagnostic_ranks": {k: v.get(i) for k, v in orders.items()},
            "link_offers": links.get(m.id, []),
            "packing": nominations[m.id],
            "delivered": {arm: m.id in selected for arm, selected in delivery.items()},
            "reviewed_roles": [
                k
                for k in ("direct", "support", "background", "irrelevant", "separate")
                if m.id in reviewed[k]
            ],
        }
        candidates.append(record)
        by_seq[i] = record
    indexed = {c["id"]: c for c in candidates}
    counts = Counter(fused.values())
    for c in candidates:
        c["fused_tie_size"] = counts[c["fused_score"]]
    targets = []
    for miss in misses:
        target = indexed[miss["id"]]
        idx = target["sequence"]
        failure = miss["arms"]["C"]["remaining_failure"]
        initial = failure["classification"]
        competitors = set(failure["competitors"])
        crossing_id = failure["crossing"]["trigger"] if failure["crossing"] else None
        higher = [
            i
            for i in seed_order
            if (
                target["direct_seed_rank"] is None
                or orders["frozen"][i] < target["direct_seed_rank"]
            )
        ]
        rivals = list(
            dict.fromkeys([*higher, *(indexed[k]["sequence"] for k in sorted(competitors))])
        )
        comparisons = []
        for other in rivals:
            cand = by_seq[other]
            if other == idx or other not in votes or idx not in votes:
                continue
            details = pair(idx, other, channels, votes, fused, calibration["weights"], orders)
            details.update(
                rival=cand["id"],
                is_higher_direct=other in higher,
                consumed_before_target_offer=cand["id"] in competitors,
                decisive_offer_trigger=cand["id"] == crossing_id,
                same_conversation=cand["conversation_id"] == target["conversation_id"],
                reviewed_roles=cand["reviewed_roles"],
            )
            comparisons.append(details)
        targets.append(
            {
                "original": target["id"],
                "sequence": idx,
                "classification": initial,
                "seed_rank": target["direct_seed_rank"],
                "failed_offer": failure["offer"],
                "first_loss_of_fit": failure["crossing"],
                "known_support": miss["known_support"],
                "prior_consumer_ids": sorted(competitors),
                "pair_comparisons": comparisons,
                "no_comparable_score_competitor_ids": [
                    k for k in sorted(competitors) if indexed[k]["sequence"] not in votes
                ],
            }
        )
    candidates.sort(key=lambda c: (c["full_rank"] is None, c["full_rank"] or c["sequence"]))
    return {
        "case": case["id"],
        "family": case["family"],
        "fold": case["fold"],
        "corpus": case["corpus"],
        "question": question.text,
        "history_messages": len(histories),
        "search_terms": terms,
        "lexical_document_frequencies": df,
        "raw_bm25_best": trace["bm25"][0][1] if trace["bm25"] else None,
        "seed_count": len(seed_order),
        "before_compression_count": len(admitted),
        "compression_boundary": boundary,
        "candidates": candidates,
        "packing_events": events,
        "protected_rank_diagnostics": impacts(orders, pool, reviewed),
        "targets": targets,
    }


def run():
    OUT.mkdir(exist_ok=True)
    ledger = read(P55 / "crowding-ledger.json")["originals"]
    misses = defaultdict(list)
    for row in ledger:
        if not row["arms"]["C"]["delivered"]:
            misses[row["case"]].append(row)
    require(sum(map(len, misses.values())) == 33 and len(misses) == 30, "Unexpected target roster")
    authorized = read(O52 / "protocol.json")["case_roster"]
    natural, targets = historical_cases(authorized)
    ann = {key(x): x for x in targets.values()}
    refs = read(O45 / "analysis-source-evidence.json")
    proof = read(O52 / "summary.json")["receipt_sha256"]
    prior = read(P55 / "summary.json")
    _, _, _, protocol, selection = load_inputs()
    calibration = selection["calibration"]["individual"]
    results = []
    for case in authorized:
        i = case["id"]
        if i not in misses:
            continue
        path = P55 / "cases" / f"{i}.json"
        require(digest(path) == prior["receipts"][i], "Prior trial receipt changed")
        results.append(
            score_case(
                case,
                natural[key(case)],
                read(path),
                misses[i],
                protocol,
                calibration,
                proof,
                refs,
                ann,
            )
        )
    require(len(results) == 30, "Some questions could not be replayed")
    save(
        OUT / "scoring-ledger.json",
        {
            "cases": results,
            "calibration": calibration,
            "cutoff": CUTOFF,
            "prior_crowding_digest": digest(P55 / "crowding-ledger.json"),
            "scorer": "frozen calibrated weighted mean over available votes, then source sequence",
        },
    )
    print("Verified 30 questions, 28 direct misses, five optional misses, and exact B/C/D packing.")


if __name__ == "__main__":
    run()
