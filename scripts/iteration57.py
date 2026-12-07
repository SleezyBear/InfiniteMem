"""Evaluate frozen admission with experimental extension ordering on scoped Set A."""

import argparse
from collections import Counter
from pathlib import Path
from time import perf_counter

from iteration22_perf import compression
from iteration29_run import save, sha
from iteration46_run import Review
from iteration53 import O41, O45, O52, historical_cases, key, labels_from, result, tokenizer
from iteration53_evidence import read_corrected
from iteration53_wire import BYTE_CAP, CAP, Wire, compact, extension
from iteration54_diagnose import materialize
from iteration55 import reviewed_labels
from iteration56 import lexical_replay
from iteration57_priority import priorities

from llm_memory_lab.iteration8 import digest, read
from llm_memory_lab.iteration8_checkpoint3 import histories
from llm_memory_lab.iteration8_runner import open_store
from llm_memory_lab.iteration9 import read_control
from llm_memory_lab.iteration9_scoring import original_channels
from llm_memory_lab.iteration10 import load_inputs, require
from llm_memory_lab.iteration10_experiment import peak
from llm_memory_lab.iteration11_rules import compression_boundaries, original_admission

OUT = Path("outputs/iteration57")
P53 = OUT.parent / "iteration53"
P56 = OUT.parent / "iteration56"
PRIMARY = ("B_semantic_plateau", "C_weak_lexical", "D_combined")


def split(roster, diagnoses, natural):
    diagnostic_families = {r["cluster"] for r in roster if r["id"] in diagnoses}
    convomem = {
        r["cluster"]
        for r in roster
        if key(r) in natural
        and r["corpus"] == "convomem"
        and r["cluster"] not in diagnostic_families
    }
    # Keep a separate ConvoMem cohort even when historical validation families overlap the audit.
    convo_holdout = set(
        sorted(convomem, key=lambda i: sha(("iteration57-validation:" + i).encode()))[:2]
    )
    partitions = {}
    for r in roster:
        if r["id"] in diagnoses:
            phase = "diagnostic"
        elif key(r) not in natural:
            phase = "replay_expansion"
        elif r["cluster"] in diagnostic_families:
            phase = "diagnostic_family_other"
        elif (
            r["corpus"] == "convomem"
            and r["cluster"] in convo_holdout
            or r["corpus"] != "convomem"
            and r["fold"] == "validation"
        ):
            phase = "validation"
        else:
            phase = "development"
        partitions[r["id"]] = phase
    contamination = {
        name: {r["cluster"] for r in roster if partitions[r["id"]] == name}
        for name in ("diagnostic", "development", "validation")
    }
    require(
        not contamination["validation"]
        & (contamination["diagnostic"] | contamination["development"]),
        "A validation family overlaps the development or diagnostic split",
    )
    return partitions


def wins(ref, order, pool, notes):
    rank = {seq: i for i, seq in enumerate(order, 1)}
    baseline = {seq: i for i, seq in enumerate(ref, 1)}
    required = {pool[k].sequence for k in notes["direct"] | notes["support"] if k in pool}
    disliked = {pool[k].sequence for k in notes["irrelevant"] | notes["separate"] if k in pool}
    result = Counter()
    for a in required & rank.keys():
        for b in (disliked - required) & rank.keys():
            old_win = baseline[a] < baseline[b]
            new_win = rank[a] < rank[b]
            result["comparisons"] += 1
            result["corrected"] += new_win and not old_win
            result["introduced"] += old_win and not new_win
    return dict(result)


def restriction_reason(target, result_set, order, by_seq):
    row = by_seq[target["sequence"]]
    rival_seq = target.get("crossing_sequence")
    rank = {seq: i for i, seq in enumerate(order, 1)}
    return {
        "delivered": target["original"] in result_set,
        "verified_support": target["known_support"],
        "missing_verified_support": sorted(set(target["known_support"]) - result_set),
        "seed_rank": rank.get(row.sequence),
        "decisive_rival_rank": rank.get(rival_seq),
        "ahead_of_decisive_rival": (
            rank[row.sequence] < rank[rival_seq]
            if row.sequence in rank and rival_seq in rank
            else None
        ),
    }


def once(
    row,
    source,
    messages,
    question,
    bundles,
    pool,
    notes,
    labels,
    trace,
    old_scores,
    calibration,
    targets,
    active,
    prep_ms,
    proxy,
):
    prior, corpus = source, row["corpus"]
    started = perf_counter()
    channels = original_channels(trace)
    fused, admitted = original_admission(channels, calibration)
    boundary = compression_boundaries(channels, fused, admitted)["compression"]
    seed_order = [b.seed.sequence for b in bundles]
    require(seed_order == admitted[:boundary], "Admission order differs from the frozen trace")
    require(len(pool) == prior["candidate_count"], "Candidate count differs")
    if old_scores:
        df = old_scores["lexical_document_frequencies"]
        contributions = {
            r["sequence"]: r["raw_bm25_term_contributions"]
            for r in old_scores["candidates"]
            if r["raw_bm25_term_contributions"]
        }
        require(
            len(contributions) == len(trace["bm25"])
            and all(abs(sum(contributions[i].values()) - s) < 1e-10 for i, s in trace["bm25"]),
            "Iteration 56 lexical score archive differs",
        )
    else:
        _, df, contributions = lexical_replay(messages, question, trace)
    lexical_ms = (perf_counter() - started) * 1000
    started = perf_counter()
    orders, flags = priorities(seed_order, fused, channels, calibration, df, contributions)
    priority_ms = (perf_counter() - started) * 1000
    if old_scores:
        previous = [r for r in old_scores["candidates"] if r["direct_seed_rank"]]
        for now, old in (
            ("E_raw_cosine", "semantic_raw_only"),
            ("E_exact_fused_ties", "semantic_within_fused_ties"),
        ):
            expected = sorted(previous, key=lambda r: r["diagnostic_ranks"][old])
            require(orders[now] == [r["sequence"] for r in expected], "Archived control differs")
    by_seq = {s.sequence: s for s in pool.values()}
    lookup = {b.seed.sequence: b for b in bundles}
    base = set(prior["arms"]["A"]["original_ids"])
    wire = Wire(question, pool)
    data = {"compression": prior["arms"]["A"], "compact": prior["arms"]["C"]}
    # Rebuild the reference against exact original IDs, serialization, and candidate order.
    started = perf_counter()
    before = extension(wire, bundles, base)
    ref_ms = (perf_counter() - started) * 1000
    doc, _ = wire.render(before)
    require(
        sorted(before, key=wire.aliases.__getitem__) == data["compact"]["original_ids"]
        and sha(compact(doc).encode()) == data["compact"]["payload_sha256"],
        "Iteration 53 compact extension differs",
    )
    scored_pairs = {}
    exact = {}
    for name in active:
        order = orders[name]
        require(
            len(order) == len(seed_order) and set(order) == set(seed_order),
            "Seed membership differs",
        )
        started = perf_counter()
        selected = extension(wire, [lookup[i] for i in order], base)
        packing_ms = (perf_counter() - started) * 1000
        require(
            base <= selected <= pool.keys() and wire.fits(selected),
            "Baseline, scope or capacity differs",
        )
        data[name] = result(wire, selected, False, labels, notes, proxy, packing_ms)
        scored_pairs[name] = wins(seed_order, order, pool, notes)
        exact[name] = [
            restriction_reason(t, selected, order, by_seq) | {"original": t["original"]}
            for t in targets
        ]
    for name, starting in (("compact", before), ("compression", base)):
        exact[name] = [
            restriction_reason(t, starting, seed_order, by_seq) | {"original": t["original"]}
            for t in targets
        ]
    changed = {
        k
        for name, item in data.items()
        if name != "compression"
        for field in ("direct", "support", "background", "irrelevant", "separate")
        for k in set(item[field]) ^ set(data["compact"][field])
    }
    for k in tuple(changed):
        if k not in pool:
            changed.discard(k)
    ram = peak()
    require(ram <= 500_000_000, "Exceeded the fixed 500 MB ceiling")
    return {
        "id": row["id"],
        "corpus": corpus,
        "cluster": row["cluster"],
        "fold": row["fold"],
        "history": len(messages),
        "label_groups": len(labels.groups),
        "pool": len(pool),
        "retrieval_preparation_ms": prep_ms,
        "score_and_lexical_preparation_ms": lexical_ms,
        "reused_lexical_diagnostics": bool(old_scores),
        "combined_priority_ms": priority_ms,
        "reference_packing_ms": ref_ms,
        "peak_bytes": ram,
        "arms": data,
        "reviewed_pairwise": scored_pairs,
        "targets": exact,
        "seed_orders": orders,
        "weak_lexical_flags": flags,
        "changed_reviewed_originals": {k: vars(pool[k].message) for k in sorted(changed)},
    }


def write_equivalent(row, prior, active):
    a, b = (prior["arms"][k] for k in ("A", "C"))
    require(
        len(a["original_ids"]) == prior["candidate_count"]
        and a["original_ids"] == b["original_ids"],
        "Baseline does not cover the full pool",
    )
    shared = {k: v for k, v in b.items() if k not in {"selection_ms", "serialize_verify_ms"}}
    return {
        "id": row["id"],
        "corpus": row["corpus"],
        "cluster": row["cluster"],
        "fold": row["fold"],
        "history": prior["history_messages"],
        "label_groups": prior["labels"],
        "pool": prior["candidate_count"],
        "equivalence": True,
        "arms": {"compression": a, "compact": b, **dict.fromkeys(active, shared)},
        "targets": {},
        "reviewed_pairwise": {},
        "changed_reviewed_originals": {},
    }


def run(phase):
    OUT.mkdir(exist_ok=True)
    inventory = read(P53 / "summary.json")["receipts"]
    roster = [r for r in read(O52 / "protocol.json")["case_roster"] if r["id"] in inventory]
    reserve = set(read(O41 / "completed/final-reserve.json")["components"]["set_a_components"])
    require(all(r["cluster"] not in reserve for r in roster), "Reserved component in replay")
    natural, earlier_review = historical_cases(roster)
    annotations = {key(r): r for r in earlier_review.values()}
    # Keep only the score components needed from the earlier diagnostic ledger.
    diagnostic = {}
    diagnosed_targets = {}
    for old in read(P56 / "scoring-ledger.json")["cases"]:
        by_id = {c["id"]: c["sequence"] for c in old["candidates"]}
        diagnosed_targets[old["case"]] = [
            {
                "original": t["original"],
                "sequence": t["sequence"],
                "classification": t["classification"],
                "known_support": t["known_support"],
                "crossing_sequence": by_id[t["first_loss_of_fit"]["trigger"]],
                "no_shared_raw_signal_favored_target": any(
                    p["decisive_offer_trigger"]
                    and "no_shared_raw_channel_strictly_prefers_target" in p["mechanisms"]
                    for p in t["pair_comparisons"]
                ),
            }
            for t in old["targets"]
        ]
        diagnostic[old["case"]] = {
            "lexical_document_frequencies": old["lexical_document_frequencies"],
            "candidates": [
                {
                    k: r[k]
                    for k in (
                        "sequence",
                        "raw_bm25_term_contributions",
                        "direct_seed_rank",
                        "diagnostic_ranks",
                    )
                }
                for r in old["candidates"]
            ],
        }
    partitions = split(roster, diagnosed_targets, natural)
    require(
        len(diagnostic) == 30 and sum(map(len, diagnosed_targets.values())) == 33,
        "Wrong target scope",
    )
    ref = read(O45 / "analysis-source-evidence.json")
    correction = read(P53 / "evidence-correction.json")["receipts"]
    scope = read(P53 / "attribution-scope-correction.json")
    _, data, catalogue, protocol, selection = load_inputs()
    calibration = selection["calibration"]["individual"]
    files = [
        P53 / "summary.json",
        P53 / "evidence-correction.json",
        P53 / "attribution-scope-correction.json",
        P56 / "scoring-ledger.json",
        O52 / "protocol.json",
        O41 / "completed/final-reserve.json",
        Path(__file__),
        Path("scripts/iteration57_priority.py"),
        Path("scripts/iteration53_wire.py"),
    ]
    manifest = {
        "inputs": {p.as_posix(): digest(p) for p in files},
        "partitions": partitions,
        "budget": [CAP, BYTE_CAP],
        "threshold": 0.2,
        "primary": list(PRIMARY),
        "suite": "Frozen exact terms and integer document-frequency comparisons. No tuning. "
        "No speaker metadata in any compact scoring arm.",
        "qualification": "Positive required-group gains and zero group, reviewed-direct, essential "
        "support, useful-background or dependency regressions vs compact on both "
        "development and validation. Preserve all Compression originals.",
    }
    plan = OUT / "protocol.json"
    if plan.exists():
        require(read(plan) == manifest, "Frozen protocol differs")
    else:
        require(phase == "diagnostic", "Freeze the diagnostic phase first")
        save(plan, manifest)
    pin = digest(plan)
    standard = (*PRIMARY, "E_raw_cosine", "E_exact_fused_ties")
    active = standard if phase != "full" else tuple(read(OUT / "qualification.json")["qualifying"])
    if phase == "full":
        require(bool(active), "No priority candidate passed the expansion gate")
    dest = OUT / ("expansion-cases" if phase == "full" else "cases")
    dest.mkdir(exist_ok=True)
    proxy = tokenizer()
    reader = Review()
    pending = {}
    count = 0
    for row in roster:
        cid = row["id"]
        if phase != "full" and partitions[cid] != phase:
            continue
        target = dest / f"{cid}.json"
        count += 1
        if target.exists():
            require(read(target)["protocol"] == pin, "Receipt pin differs")
            continue
        path = P53 / "cases" / f"{cid}.json"
        require(digest(path) == inventory[cid], "Archived receipt hash differs")
        prior = read_corrected(path, correction, scope)
        if row["track"] == "synthetic":
            if len(prior["arms"]["A"]["original_ids"]) == prior["candidate_count"]:
                item = write_equivalent(row, prior, active)
                save(target, item | {"protocol": pin, "phase": partitions[cid]})
            else:
                pending[key(row)] = row, prior
            continue
        start = perf_counter()
        card = natural[key(row)]
        messages, question, bundles, pool = materialize(card)
        _, trace = read_control(
            row["track"], row["family"], row["variant"], protocol["prior_criteria"]
        )
        prep = (perf_counter() - start) * 1000
        native = card["evaluation_only"]
        if any(isinstance(k, int) for g in native["groups"] for k in g):
            ref_row = ref[row["iteration45_id"]]
            native = native | {"groups": [g["registered_units"] for g in ref_row["groups"]]}
        labels = labels_from(native)
        notes = reviewed_labels(row, messages, labels, reader, annotations)
        item = once(
            row,
            prior,
            messages,
            question,
            bundles,
            pool,
            notes,
            labels,
            trace,
            diagnostic.get(cid),
            calibration,
            diagnosed_targets.get(cid, []),
            active,
            prep,
            proxy,
        )
        item["target_definitions"] = diagnosed_targets.get(cid, [])
        save(target, item | {"protocol": pin, "phase": partitions[cid]})
    for fam, var, messages, question, labels in histories(
        "synthetic", set(pending), data, catalogue
    ):
        row, prior = pending.pop((fam, var))
        started = perf_counter()
        _, trace = read_control("synthetic", fam, var, protocol["prior_criteria"])
        with open_store(OUT, None, len(messages)) as store:
            store.ingest(messages)
            with store.snapshot() as db:
                bundles, pool, _ = compression(db, question, original_channels(trace), calibration)
        prep = (perf_counter() - started) * 1000
        notes = reviewed_labels(row, messages, labels, reader, annotations)
        item = once(
            row,
            prior,
            messages,
            question,
            bundles,
            pool,
            notes,
            labels,
            trace,
            None,
            calibration,
            [],
            active,
            prep,
            proxy,
        )
        save(dest / f"{row['id']}.json", item | {"protocol": pin, "phase": partitions[row["id"]]})
    require(not pending, "Unmatched authored replay")
    save(OUT / f"{phase}-complete.json", {"protocol": pin, "cases": count, "arms": list(active)})
    print(f"Verified {phase}: {count} cases.", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("phase", choices=("diagnostic", "development", "validation", "full"))
    run(parser.parse_args().phase)
