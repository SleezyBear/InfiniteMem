"""Analyze the residual crowding and explicitly irrelevant additions in Iteration 53."""

from collections import Counter
from pathlib import Path

from iteration22_perf import compression
from iteration29_run import save, sha
from iteration46_run import Review
from iteration53 import O45, O52, archived_speakers, historical_cases, key, labels_from
from iteration53_evidence import read_corrected
from iteration53_wire import Wire, compact
from iteration54_trace import (
    categorize,
    classify_failures,
    packing_trace,
    participation,
    scores_for,
)

from llm_memory_lab.iteration8 import digest, read
from llm_memory_lab.iteration8_checkpoint3 import histories
from llm_memory_lab.iteration8_runner import open_store
from llm_memory_lab.iteration9 import read_control
from llm_memory_lab.iteration9_scoring import original_channels
from llm_memory_lab.iteration10 import load_inputs, require
from llm_memory_lab.iteration11_rules import original_admission
from llm_memory_lab.memory import Bundle, Expansion, Source
from llm_memory_lab.store import Message

OUT = Path("outputs/iteration54")
P53 = OUT.parent / "iteration53"


def materialize(card):
    messages = [Message(**m) for m in card["turns"]]
    question = Message(**card["question"])
    sources = {m.id: Source(i, m) for i, m in enumerate(messages, 1) if m.id in card["pool"]}
    bundles = [
        Bundle(sources[mid], tuple(Expansion(sources[k], reason) for k, reason in edges), ())
        for mid, edges in card["bundles"]
    ]
    return messages, question, bundles, sources


def audited_natural(case, card, row, targets, reference, archived, previous, calibration):
    messages, question, bundles, pool = materialize(card)
    _, control = read_control(
        case["track"], case["family"], case["variant"], previous["prior_criteria"]
    )
    raw = original_channels(control)
    fused, _ = original_admission(raw, calibration)
    for mid, item in card["pool"].items():
        supplied = item.get("fused") if isinstance(item, dict) else None
        if supplied is not None:
            require(fused[pool[mid].sequence] == supplied, "Frozen fused score differs")
    model, _ = archived_speakers(case, None, archived, pool)
    wire = Wire(question, pool, model)
    base = set(row["arms"]["A"]["original_ids"])
    d = row["arms"]["D"]
    attributed = bool(d["attribution"])
    ids, events = packing_trace(wire, bundles, base, attributed)
    payload, _ = wire.render(ids, attributed)
    require(
        sorted(ids, key=wire.aliases.__getitem__) == d["original_ids"]
        and wire.measure(ids, attributed)[0] == d["chars"]
        and sha(compact(payload).encode()) == d["payload_sha256"],
        "Exact D delivery parity failed",
    )
    cards = scores_for(pool, raw, fused)
    raw_lexical = {seq: score for seq, score in control["bm25"]}
    anchors = {hits[0][0]: anchor for anchor, hits in control["anchors"] if len(hits) == 1}
    for mid, source in pool.items():
        cards[mid]["bm25_raw_sqlite"] = raw_lexical.get(source.sequence)
        cards[mid]["unique_anchor"] = anchors.get(source.sequence)
    seeds, links = participation(bundles)
    native = card["evaluation_only"]
    labels = labels_from(native)
    original = reference.get(case["iteration45_id"], {})
    if any(isinstance(k, int) for group in labels.groups for k in group):
        labels = labels_from(
            native | {"groups": [r["registered_units"] for r in original["groups"]]}
        )
    review = Review().get(case, messages, labels)
    notes = {}
    if target := targets.get(key(case)):
        notes = target["source_labels"]
        review["dependencies"].update(map(tuple, target["reviewed_dependencies"]))
    for name in ("direct", "support", "background", "irrelevant", "separate"):
        review[name].update(k for a in row["arms"].values() for k in a[name])
    contextual = {
        m.id
        for m in messages
        if labels.sessions and any(labels.sessions[m.id] in group for group in labels.groups)
    }
    verdict = classify_failures(
        row,
        targets["residual"],
        wire,
        base,
        attributed,
        events,
        cards,
        seeds,
        links,
        review,
        messages,
        original,
        notes,
    )
    initial = wire.measure(base, attributed)
    used = {mid for e in events for mid in e["added"]}
    details = {
        mid: {
            "original": vars(pool[mid].message),
            "scores": cards[mid],
            "status": categorize(mid, review, bool(labels.sessions), contextual),
            "annotation": notes.get(mid),
            "seed_position": seeds.get(mid),
            "links": links.get(mid, []),
        }
        for mid in used | {e["trigger"] for e in events}
    }
    for target in verdict:
        removed = target["id"]
        crossover = target["crossover"]["event"]
        target["crossing_originals"] = [
            {**details[k], "id": k} for k in events[crossover - 1]["added"]
        ]
        target["competitor_status_counts"] = dict(
            Counter(
                status
                for e in events[:crossover]
                for k in e["added"]
                for status in details[k]["status"]
            )
        )
        target["fitting_without_preceding_optional_neighbours"] = wire.fits(
            (
                base
                | set(target["missing_with_reviewed_support"])
                | {removed}
                | {k for e in events[:crossover] for k in e["added"] if k in seeds}
            ),
            attributed,
        )
    return {
        "id": row["id"],
        "corpus": row["corpus"],
        "question": question.text,
        "initial": initial,
        "events": events,
        "originals": details,
        "misses": verdict,
    }, (messages, question, wire, events, pool, raw, fused, seeds, links, labels)


def irrelevant_attribution(row, events, pool, channels, fused, seeds, links, tags=None):
    base = row["arms"]["A"]
    after = row["arms"]["D"]
    added = set(after["original_ids"]) - set(base["original_ids"])
    irrelevant = set(after["irrelevant"]) - set(base["irrelevant"])
    required_added = set(after["direct"]) - set(base["direct"])
    essential_support = set(after["support"]) - set(base["support"])
    entrants = {mid: e for e in events for mid in e["added"]}
    tally = Counter()
    patterns = Counter()
    records = []
    for mid in added:
        event = entrants[mid]
        source = pool[mid]
        seq = source.sequence
        signals = (
            "+".join(k for k in ("bm25", "anchors", "semantic") if seq in channels[k]) or "none"
        )
        status = (
            "irrelevant"
            if mid in irrelevant
            else "required"
            if mid in required_added
            else ("essential_support" if mid in essential_support else "other")
        )
        as_seed = mid in seeds
        direct = event["trigger"] == mid and event["phase"] in ("whole_bundle", "seed")
        route = event["phase"]
        tally[status, route, "admitted_seed" if as_seed else "expansion_only"] += 1
        patterns[status, signals, "admitted_seed" if as_seed else "expansion_only"] += 1
        if mid in irrelevant:
            records.append(
                {
                    "id": mid,
                    "sequence": seq,
                    "phase": route,
                    "admitted_seed": as_seed,
                    "offered_as_direct": direct,
                    "signals": signals,
                    "trigger": event["trigger"],
                    "fused": fused.get(seq),
                    "links": links.get(mid, []),
                }
            )
    return {
        "id": row["id"],
        "corpus": row["corpus"],
        "tags": tags,
        "records": sorted(records, key=lambda v: v["sequence"]),
        "tally": {"|".join(k): v for k, v in tally.items()},
        "patterns": {"|".join(k): v for k, v in patterns.items()},
    }


def run():
    OUT.mkdir(exist_ok=True)
    out = OUT / "expansion-cases"
    out.mkdir(exist_ok=True)
    prior_summary = read(P53 / "summary.json")
    scores_pin = prior_summary["receipts"]
    eligible = read(O52 / "protocol.json")["case_roster"]
    sources, review = historical_cases(eligible)
    review = {key(r): r for r in review.values()}
    proof = read(O52 / "summary.json")["receipt_sha256"]
    refs = read(O45 / "analysis-source-evidence.json")
    corrections = read(P53 / "evidence-correction.json")["receipts"]
    scope = read(P53 / "attribution-scope-correction.json")
    miss = read(P53 / "remaining-selection-audit.json")["cases"]
    targets = {
        r["id"]: [
            i["source_id"]
            for i in r["originals"]
            if i["classification"] == "fit_with_a_but_displaced_by_prior_candidates"
        ]
        for r in miss
    }
    targets = {k: v for k, v in targets.items() if v}
    _, data, catalogue, previous, selection = load_inputs()
    cal = selection["calibration"]["individual"]
    receipts = {}
    cases = {c["id"]: c for c in eligible}
    for cid, pinned in scores_pin.items():
        path = P53 / "cases" / f"{cid}.json"
        require(digest(path) == pinned, "A case receipt changed")
        row = read_corrected(path, corrections, scope)
        if cid in targets or set(row["arms"]["D"]["original_ids"]) != set(
            row["arms"]["A"]["original_ids"]
        ):
            receipts[cid] = row
    details = []
    for cid, row in receipts.items():
        if row["track"] == "synthetic":
            continue
        case = cases[cid]
        targets_for_case = dict(review)
        targets_for_case["residual"] = targets.get(cid, [])
        result, pieces = audited_natural(
            case, sources[key(case)], row, targets_for_case, refs, proof, previous, cal
        )
        if cid in targets:
            details.append(result)
        _, _, _, events, pool, raw, fused, seeds, links, _ = pieces
        save(
            out / f"{cid}.json", irrelevant_attribution(row, events, pool, raw, fused, seeds, links)
        )
    require(sum(len(r["misses"]) for r in details) == 46, "Need all 46 residual originals")
    save(OUT / "crowding-cases.json", {"cases": details})
    print(f"Verified exact 46-opportunity trace across {len(details)} questions.", flush=True)

    pending = {
        key(r): r
        for r in receipts.values()
        if r["track"] == "synthetic" and not (out / f"{r['id']}.json").is_file()
    }
    count = 0
    for fam, var, messages, question, _ in histories("synthetic", set(pending), data, catalogue):
        row = pending.pop((fam, var))
        _, control = read_control("synthetic", fam, var, previous["prior_criteria"])
        raw = original_channels(control)
        with open_store(OUT, None, len(messages)) as store:
            store.ingest(messages)
            with store.snapshot() as db:
                bundles, pool, fused = compression(db, question, raw, cal)
        wire = Wire(question, pool)
        final, events = packing_trace(wire, bundles, row["arms"]["A"]["original_ids"], False)
        require(
            final == set(row["arms"]["D"]["original_ids"])
            and wire.measure(final)[0] == row["arms"]["D"]["chars"],
            "Authored replay differs",
        )
        seeds, links = participation(bundles)
        save(
            out / f"{row['id']}.json",
            irrelevant_attribution(row, events, pool, raw, fused, seeds, links, fam),
        )
        count += 1
        if count % 100 == 0:
            print(f"Audited {count} authored expansion cases", flush=True)
    require(not pending, "Missing authored expansion cases")
    summary = {}
    for path in out.glob("*.json"):
        row = read(path)
        case = summary.setdefault(
            row["corpus"],
            {
                "cases": 0,
                "irrelevant_cases": 0,
                "tally": Counter(),
                "patterns": Counter(),
                "examples": [],
            },
        )
        case["cases"] += 1
        case["irrelevant_cases"] += bool(row["records"])
        case["tally"].update(row["tally"])
        case["patterns"].update(row["patterns"])
        if row["records"] and len(case["examples"]) < 5:
            case["examples"].append({"id": row["id"], "records": row["records"][:2]})
    total = sum(
        sum(v for k, v in row["tally"].items() if k.startswith("irrelevant|"))
        for row in summary.values()
    )
    require(total == 12204, "Additional explicitly irrelevant inventory differs")
    save(OUT / "expansion-summary.json", summary)


if __name__ == "__main__":
    run()
