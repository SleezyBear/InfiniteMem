"""Direct-first replay on the exact permitted Iteration 53 case inventory."""

import argparse
from collections import Counter, defaultdict
from pathlib import Path
from time import perf_counter

import psutil
from iteration22_perf import check_ram, compression
from iteration29_run import save, sha
from iteration46_run import Review
from iteration53 import (
    O45,
    O52,
    archived_speakers,
    historical_cases,
    key,
    labels_from,
    result,
    tokenizer,
)
from iteration53_evidence import read_corrected
from iteration53_wire import CAP, Wire, compact, unit_parents
from iteration54_diagnose import materialize
from iteration54_trace import packing_trace, participation
from iteration55_packing import direct_first

from llm_memory_lab.iteration8 import digest, read
from llm_memory_lab.iteration8_checkpoint3 import histories
from llm_memory_lab.iteration8_runner import open_store
from llm_memory_lab.iteration9 import read_control
from llm_memory_lab.iteration9_scoring import original_channels
from llm_memory_lab.iteration10 import load_inputs, require

OUT = Path("outputs/iteration55")
P53 = OUT.parent / "iteration53"
P54 = OUT.parent / "iteration54"
FIELDS = ("groups", "direct", "support", "background", "irrelevant", "broken", "reply_breaks")


def routes(events, seeds, bad):
    totals = Counter()
    original_routes = {}
    for event in events:
        for mid in event["added"]:
            if event["phase"] == "whole_bundle":
                if mid == event["trigger"]:
                    role = "direct"
                elif mid in event["members"]:
                    role = "bundle_neighbour"
                else:
                    role = "mandatory_dependency"
            elif mid != event["trigger"]:
                role = "mandatory_dependency"
            else:
                role = "direct" if event["phase"] in {"seed", "direct"} else "optional_neighbour"
            original_routes[mid] = role
            if mid in bad:
                totals[f"{role}|{'seed_eligible' if mid in seeds else 'expansion_only'}"] += 1
    return dict(totals), original_routes


def known_support(mid, review, wire):
    edges = defaultdict(set)
    for child, parent in review["dependencies"]:
        edges[child].add(parent)
    todo, accepted = [mid], {mid}
    while todo:
        child = todo.pop()
        native = unit_parents(child, wire.pool) if child in wire.pool else None
        others = (edges[child] | (native or set())) - accepted
        accepted.update(others)
        todo.extend(others)
    return accepted - {mid}


def remaining_trace(mid, support, wire, events, base, attributed, review, seeds):
    selected = set(base)
    need = unit_parents(mid, wire.pool)
    need = need | {mid} if need is not None else None
    crossing = None
    own_offer = None
    for idx, event in enumerate(events, 1):
        if event["trigger"] == mid:
            own_offer = {"event": idx, **event}
        if crossing is None and need is not None and event["added"]:
            fits_before = wire.fits(selected | need, attributed)
            if fits_before and not wire.fits(selected | set(event["added"]) | need, attributed):
                crossing = {
                    "event": idx,
                    **event,
                    "need_before": wire.measure(selected | need, attributed),
                    "need_after": wire.measure(selected | need | set(event["added"]), attributed),
                }
        selected.update(event["added"])
        if own_offer is not None:
            break

    def labels(k):
        return [
            label
            for label in ("direct", "support", "background", "irrelevant", "separate")
            if k in review[label]
        ] or ["unreviewed"]

    if need is None:
        verdict = "mandatory_parent_unavailable"
    elif not wire.fits(set(base) | need, attributed):
        verdict = "capacity_with_baseline"
    elif mid not in seeds:
        verdict = "optional_only_crowding"
    elif (
        wire.fits(set(base) | {mid}, attributed)
        and own_offer
        and (wire.fits(selected | {mid}, attributed))
    ):
        verdict = "mandatory_unit_crowded_after_earlier_direct"
    else:
        verdict = "earlier_direct_crowding"
    return {
        "classification": verdict,
        "offer": own_offer,
        "crossing": crossing,
        "baseline": wire.measure(base, attributed),
        "known_support_available": support <= wire.pool.keys(),
        "known_support_baseline_union": wire.measure(set(base) | support | {mid}, attributed)
        if support <= wire.pool.keys()
        else None,
        "competitors": {
            k: {"message": vars(wire.pool[k].message), "review": labels(k)}
            for k in sorted(selected - set(base))
        },
    }


def evaluate(
    case,
    row,
    messages,
    question,
    bundles,
    pool,
    labels,
    notes,
    speakers,
    model,
    retrieval_ms,
    frozen_targets,
):
    a, b = (row["arms"][name] for name in ("A", "C"))
    base = set(a["original_ids"])
    require(len(pool) == row["candidate_count"] and base <= pool.keys(), "Candidate scope drift")
    start = perf_counter()
    wire = Wire(question, pool, speakers)
    prep_ms = (perf_counter() - start) * 1000
    b_ids, b_events = packing_trace(wire, bundles, base, False)
    doc, _ = wire.render(b_ids)
    require(
        sorted(b_ids, key=wire.aliases.__getitem__) == b["original_ids"]
        and sha(compact(doc).encode()) == b["payload_sha256"],
        "Iteration 53 compact expansion parity failed",
    )
    seeds, _ = participation(bundles)
    outcomes = {"A": a, "B": b}
    route_data = {}
    bad = set(b["irrelevant"]) - set(a["irrelevant"])
    route_data["B"], _ = routes(b_events, seeds, bad)
    require(sum(route_data["B"].values()) == len(bad), "B admission routes missed sources")
    c_details = {}
    origin_routes = {}
    order = {}
    for name in ("C", "D"):
        attribution = name == "D" and bool(speakers) and wire.fits(base, True)
        if name == "D" and not attribution:
            outcomes["D"] = outcomes["C"]
            route_data["D"] = route_data["C"]
            order["D"] = order["C"]
            origin_routes["D"] = origin_routes["C"]
            continue
        started = perf_counter()
        selected, _ = direct_first(wire, bundles, base, attribution)
        elapsed = (perf_counter() - started) * 1000
        checked, events = direct_first(wire, bundles, base, attribution, audit=True)
        require(
            base <= selected <= pool.keys()
            and selected == checked
            and wire.fits(selected, attribution),
            "Baseline, scope or budget differs",
        )
        current = result(wire, selected, attribution, labels, notes, model, elapsed)
        require(set(a["groups"]) <= set(current["groups"]), "Required baseline groups lost")
        outcomes[name] = current
        bad = set(current["irrelevant"]) - set(a["irrelevant"])
        route_data[name], origin_routes[name] = routes(events, seeds, bad)
        require(sum(route_data[name].values()) == len(bad), "Admission routes missed sources")
        order[name] = (attribution, events, selected)
    for mid in frozen_targets:
        supports = known_support(mid, notes, wire)
        details = {
            "target": vars(pool[mid].message),
            "seed_rank": seeds.get(mid),
            "known_support": sorted(supports),
            "original_support": {
                k: vars(wire.pool[k].message) for k in sorted(supports & pool.keys())
            },
            "arms": {},
        }
        for name in ("C", "D"):
            attributed, events, selected = order[name]
            lost = b_ids - selected
            optional_lost = lost - seeds.keys()
            details["arms"][name] = {
                "delivered": mid in selected,
                "support_present": sorted(supports & selected),
                "support_missing": sorted(supports - selected),
                "lost_direct": sorted(set(b["direct"]) - set(outcomes[name]["direct"])),
                "lost_optional_neighbours": {
                    k: vars(pool[k].message) for k in sorted(optional_lost)
                },
                "classification": origin_routes[name].get(mid) if mid in selected else None,
                "remaining_failure": remaining_trace(
                    mid, supports, wire, events, base, attributed, notes, seeds
                )
                if mid not in selected
                else None,
            }
        c_details[mid] = details
    check_ram()
    return {
        "id": case["id"],
        "corpus": case["corpus"],
        "fold": case["fold"],
        "track": case["track"],
        "strict": case["strict"],
        "history": row["history_messages"],
        "pool_count": len(pool),
        "groups": len(labels.groups),
        "origins": "replayed",
        "retrieval_ms": retrieval_ms,
        "wire_ms": prep_ms,
        "peak_working_set_bytes": psutil.Process().memory_info().peak_wset,
        "arms": outcomes,
        "irrelevant_by_route": route_data,
        "crowding": c_details,
    }


def equivalent(case, row):
    prior = row["arms"]
    a, b = prior["A"], prior["C"]
    require(
        a["original_ids"] == b["original_ids"] and len(a["original_ids"]) == row["candidate_count"],
        "A must cover the entire pool for equivalence",
    )
    unchanged = {k: v for k, v in b.items() if k not in {"selection_ms", "serialize_verify_ms"}}
    return {
        "id": case["id"],
        "corpus": case["corpus"],
        "fold": case["fold"],
        "track": case["track"],
        "strict": case["strict"],
        "history": row["history_messages"],
        "pool_count": row["candidate_count"],
        "groups": row["labels"],
        "origins": "baseline_covers_pool",
        "arms": {"A": a, "B": b, "C": unchanged, "D": unchanged},
        "irrelevant_by_route": {"B": {}, "C": {}, "D": {}},
        "crowding": {},
    }


def reviewed_labels(case, messages, labels, reader, annotations):
    notes = reader.get(case, messages, labels)
    if annotation := annotations.get(key(case)):
        for mid, item in annotation["source_labels"].items():
            role = {
                "essential_support": "support",
                "useful_background": "background",
                "irrelevant": "irrelevant",
                "essential": "direct",
            }.get(item["label"])
            if role:
                notes[role].add(mid)
        notes["dependencies"].update(map(tuple, annotation["reviewed_dependencies"]))
    return notes


def run(phase):
    OUT.mkdir(exist_ok=True)
    dest = OUT / "cases"
    dest.mkdir(exist_ok=True)
    s53 = read(P53 / "summary.json")
    lineage = s53["receipts"]
    evidence_correction = read(P53 / "evidence-correction.json")["receipts"]
    scope = read(P53 / "attribution-scope-correction.json")
    registry, data, catalogue, previous, selection = load_inputs()
    rows = read(O52 / "protocol.json")["case_roster"]
    require(set(lineage) <= {x["id"] for x in rows}, "Unregistered case")
    calibration = selection["calibration"]["individual"]
    artifacts, annotations = historical_cases(rows)
    annotations = {key(x): x for x in annotations.values()}
    targets = {
        r["id"]: [
            item["source_id"]
            for item in r["originals"]
            if item["classification"] == "fit_with_a_but_displaced_by_prior_candidates"
        ]
        for r in read(P53 / "remaining-selection-audit.json")["cases"]
    }
    targets = {cid: ids for cid, ids in targets.items() if ids}
    require(
        sum(map(len, targets.values())) == 46
        and len(targets) == read(P54 / "crowding-totals.json")["questions"],
        "Expected the frozen crowding scope",
    )
    refs = read(O45 / "analysis-source-evidence.json")
    speakers_pins = read(O52 / "summary.json")["receipt_sha256"]
    model = tokenizer()
    review = Review()
    files = [
        P53 / "summary.json",
        P53 / "evidence-correction.json",
        P53 / "attribution-scope-correction.json",
        P53 / "remaining-selection-audit.json",
        P54 / "crowding-totals.json",
        O52 / "protocol.json",
        Path("scripts/iteration55_packing.py"),
        Path(__file__),
    ]
    require(registry["population"] == "A", "Only Set A is permitted")
    manifest = {
        "budget": CAP,
        "inputs": {p.as_posix(): digest(p) for p in files},
        "cases": len(lineage),
    }
    pinfile = OUT / "protocol.json"
    if pinfile.exists():
        require(read(pinfile) == manifest, "Frozen protocol differs")
    else:
        save(pinfile, manifest)
    pin = digest(pinfile)

    def from_archive(cid):
        path = P53 / "cases" / f"{cid}.json"
        require(digest(path) == lineage[cid], "Prior case receipt differs")
        return read_corrected(path, evidence_correction, scope)

    pending = {}
    scope_count = 0
    for case in rows:
        cid = case["id"]
        if cid not in lineage or (phase == "pilot" and cid not in targets):
            continue
        scope_count += 1
        path = dest / f"{cid}.json"
        if path.exists():
            require(read(path)["protocol"] == pin, "Resume receipt differs")
            continue
        row = from_archive(cid)
        if case["track"] == "synthetic":
            if len(row["arms"]["A"]["original_ids"]) == row["candidate_count"]:
                save(path, equivalent(case, row) | {"protocol": pin})
            else:
                pending[key(case)] = case, row
            continue
        start = perf_counter()
        card = artifacts[key(case)]
        messages, question, bundles, pool = materialize(card)
        retrieval_ms = (perf_counter() - start) * 1000
        native = card["evaluation_only"]
        labels = labels_from(native)
        if any(isinstance(k, int) for g in labels.groups for k in g):
            labels = labels_from(
                native
                | {
                    "groups": [
                        x["registered_units"] for x in refs[case["iteration45_id"]]["groups"]
                    ]
                }
            )
        notes = reviewed_labels(case, messages, labels, review, annotations)
        speakers, _ = archived_speakers(case, None, speakers_pins, pool)
        receipt = evaluate(
            case,
            row,
            messages,
            question,
            bundles,
            pool,
            labels,
            notes,
            speakers,
            model,
            retrieval_ms,
            targets.get(cid, []),
        )
        save(path, receipt | {"protocol": pin})
    count = 0
    for fam, var, messages, question, labels in histories(
        "synthetic", set(pending), data, catalogue
    ):
        case, row = pending.pop((fam, var))
        start = perf_counter()
        _, trace = read_control("synthetic", fam, var, previous["prior_criteria"])
        with open_store(OUT, None, len(messages)) as store:
            store.ingest(messages)
            with store.snapshot() as db:
                bundles, pool, _ = compression(db, question, original_channels(trace), calibration)
        retrieval_ms = (perf_counter() - start) * 1000
        notes = reviewed_labels(case, messages, labels, review, annotations)
        receipt = evaluate(
            case, row, messages, question, bundles, pool, labels, notes, {}, model, retrieval_ms, []
        )
        save(dest / f"{case['id']}.json", receipt | {"protocol": pin})
        count += 1
        if count % 100 == 0:
            print(f"Evaluated {count} expandable authored cases", flush=True)
    require(not pending, "Unmatched authored case")
    save(OUT / f"{phase}-complete.json", {"protocol": pin, "cases": scope_count})
    print(f"Verified Iteration 55 {phase}, {scope_count} questions", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("phase", choices=["pilot", "full"])
    run(parser.parse_args().phase)
