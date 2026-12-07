"""Replay immediate fallback using only authenticated, scoped Set A archives."""

import argparse
from dataclasses import asdict
from pathlib import Path
from time import perf_counter

from iteration22_perf import compression
from iteration29_run import save
from iteration46_run import Review
from iteration53 import O41, O45, O52, historical_cases, key, labels_from, result, tokenizer
from iteration53_evidence import read_corrected
from iteration53_wire import BYTE_CAP, CAP, Wire
from iteration54_diagnose import materialize
from iteration55 import reviewed_labels
from iteration57_priority import priorities
from iteration58_packing import pack

from llm_memory_lab.iteration8 import digest, read
from llm_memory_lab.iteration8_checkpoint3 import histories
from llm_memory_lab.iteration8_runner import open_store
from llm_memory_lab.iteration9 import read_control
from llm_memory_lab.iteration9_scoring import original_channels
from llm_memory_lab.iteration10 import load_inputs, require
from llm_memory_lab.iteration10_experiment import peak
from llm_memory_lab.iteration11_rules import original_admission

OUT = Path("outputs/iteration58")
P53 = OUT.parent / "iteration53"
P57 = OUT.parent / "iteration57"
ARMS = "ABCD"
PLATEAU = "B_semantic_plateau"
LUNGO = "e821b3e164a2cc07bfa0ee210a7adc4a"


def audit_pack(wire, bundles, protected):
    audit = {}
    selected = pack(wire, bundles, protected, immediate=False, audit=audit)
    opportunities = {k: v for k, v in audit.items() if v["fits"]}
    wasted = {k: v for k, v in opportunities.items() if k not in selected}
    require(all(v["later_unit"] for v in wasted.values()), "Deferred unit not offered")
    return selected, audit, opportunities, wasted


def evaluate(case, question, bundles, pool, prior, old, labels, notes, proxy, order):
    wire = Wire(question, pool)
    foundation = set(prior["arms"]["A"]["original_ids"])
    by_seq = {b.seed.sequence: b for b in bundles}
    require(len(order) == len(bundles) and set(order) == set(by_seq), "Seed membership changed")
    reordered = [by_seq[i] for i in order]
    targets = old.get("target_definitions", []) if old else []
    actual, outcomes, audits = {}, {}, {}
    for name, offers in (("A", bundles), ("C", reordered)):
        immediate = chr(ord(name) + 1)
        for arm, flag in ((name, False), (immediate, True)):
            start = perf_counter()
            selected = pack(wire, offers, foundation, immediate=flag)
            ms = (perf_counter() - start) * 1000
            require(foundation <= selected <= pool.keys() and wire.fits(selected), "Packing scope")
            actual[arm] = selected
            outcomes[arm] = result(wire, selected, False, labels, notes, proxy, ms)
        selected, trace, feasible, wasted = audit_pack(wire, offers, foundation)
        require(actual[name] == selected, "Audit changed packing")
        audits[name] = {
            "opportunities": len(feasible),
            "wasted": len(wasted),
            "wasted_ids": sorted(wasted),
            "wasted_recovered": sorted(wasted.keys() & actual[immediate]),
            "target_traces": {
                t["original"]: trace[t["original"]]
                for t in targets if t["original"] in trace
            },
        }

    for arm, archived in (
        ("A", prior["arms"]["C"]),
        ("C", old["arms"][PLATEAU] if old else None),
    ):
        if archived:
            for field in ("original_ids", "payload_sha256", "groups"):
                require(outcomes[arm][field] == archived[field], f"Control differs: {arm}/{field}")
    extra = None
    if any(t["original"] == LUNGO for t in targets):
        combined = [by_seq[i] for i in old["seed_orders"]["D_combined"]]
        selected, trace, _, _ = audit_pack(wire, combined, foundation)
        require(selected == set(old["arms"]["D_combined"]["original_ids"]), "Combined differs")
        fixed = pack(wire, combined, foundation, immediate=True)
        extra = {
            "trace": trace[LUNGO],
            "delivered_before": LUNGO in selected,
            "delivered_after": LUNGO in fixed,
            "added": sorted(fixed - selected),
            "removed": sorted(selected - fixed),
            "outcome_before": old["arms"]["D_combined"],
            "outcome_after": result(wire, fixed, False, labels, notes, proxy, 0),
        }
    # Only replayed case material enters the inspection ledger.
    changes = set.union(*actual.values()) - set.intersection(*actual.values())
    if extra:
        changes.update(extra["added"] + extra["removed"] + [LUNGO])
    losses = {
        arm: sorted(set(outcomes["A"]["groups"]) - set(outcomes[arm]["groups"]))
        for arm in "BCD"
    }
    relevant_sessions = set(losses["C"]) if labels.sessions else set()
    if relevant_sessions:
        changes.update(
            k for k in actual["A"] | actual["C"] if labels.sessions.get(k) in relevant_sessions
        )
    focus = any(
        "la fitness" in pool[k].message.text.casefold() for k in actual["A"] | actual["C"]
    )
    if focus:
        changes.update(
            k for k in set.union(*actual.values())
            if any(
                term in pool[k].message.text.casefold()
                for term in ("la fitness", "rock gym", "membership")
            )
        )
    peak_bytes = peak()
    require(peak_bytes <= 500_000_000, "500 MB ceiling exceeded")
    return {
        "question": question.text,
        "labels": len(labels.groups),
        "registered_groups": labels.groups,
        "baseline": prior["arms"]["A"],
        "arms": outcomes,
        "targets": targets,
        "audits": audits,
        "combined_lungo_diagnostic": extra,
        "lost_groups_vs_A": losses,
        "changed_originals": {
            k: asdict(pool[k].message) | {
                "sequence": pool[k].sequence,
                "review": [field for field in ("direct", "support", "background", "irrelevant")
                           if k in notes[field]],
                "registered_session": labels.sessions.get(k) if labels.sessions else None,
            }
            for k in sorted(changes, key=wire.aliases.get)
        },
        "peak_bytes": peak_bytes,
    }


def run(phase):
    OUT.mkdir(exist_ok=True)
    plan57 = read(P57 / "protocol.json")
    summary57 = read(P57 / "summary.json")
    pins53 = read(P53 / "summary.json")["receipts"]
    reserve_path = O41 / "completed/final-reserve.json"
    reserve = set(read(reserve_path)["components"]["set_a_components"])
    roster = [r for r in read(O52 / "protocol.json")["case_roster"] if r["id"] in pins53]
    require(len(roster) == len(pins53) and not any(r["cluster"] in reserve for r in roster),
            "Unapproved replay roster")
    ordered_phases = {"diagnostic", "development", "validation"}
    phases = plan57["partitions"]
    if phase == "panel":
        roster = [r for r in roster if phases[r["id"]] in ordered_phases]
        require(len(roster) == len(summary57["receipts"]) == 121, "Panel scope differs")
    else:
        gate = read(OUT / "summary.json")
        require(gate["qualifying"], "No configuration qualifies for expansion")
    src = [
        P53 / "summary.json", P53 / "evidence-correction.json",
        P53 / "attribution-scope-correction.json", P57 / "protocol.json",
        P57 / "summary.json", O52 / "protocol.json", reserve_path, Path(__file__),
        Path("scripts/iteration58_packing.py"), Path("scripts/iteration53_wire.py"),
        Path("scripts/iteration57_priority.py"), O45 / "analysis-source-evidence.json",
    ]
    manifest = {
        "pins": {p.as_posix(): digest(p) for p in src},
        "arms": {
            "A": "ordinary compact", "B": "ordinary compact with immediate fallback",
            "C": "Iteration 57 semantic plateau", "D": "plateau with immediate fallback",
        },
        "budget": [CAP, BYTE_CAP],
        "panel": {i: p for i, p in phases.items() if p in ordered_phases},
        "gate": "Gain registered evidence on development and validation vs A; lose zero "
                "registered groups, reviewed direct, essential support or useful background "
                "and add zero reviewed or reply dependency breaks vs A and own matched control "
                "across all three panels. Preserve all Compression originals.",
    }
    protocol_file = OUT / "protocol.json"
    if protocol_file.exists():
        require(read(protocol_file) == manifest, "Protocol differs")
    else:
        require(phase == "panel", "Freeze panel before expansion")
        save(protocol_file, manifest)
    pin = digest(protocol_file)
    dest = OUT / "cases"
    dest.mkdir(exist_ok=True)
    natural, reviewed = historical_cases(
        [r for r in read(O52 / "protocol.json")["case_roster"] if r["id"] in pins53]
    )
    annotations = {key(r): r for r in reviewed.values()}
    correction = read(P53 / "evidence-correction.json")["receipts"]
    scope = read(P53 / "attribution-scope-correction.json")
    refs = read(O45 / "analysis-source-evidence.json")
    reader = Review()
    proxy = tokenizer()
    pending = {}
    if phase == "full":
        registry, data, catalogue, previous, settings = load_inputs()
        require(registry["population"] == "A", "Replay must be from Set A")
        calibration = settings["calibration"]["individual"]

        def trace_for(row):
            _, trace = read_control(
                row["track"], row["family"], row["variant"], previous["prior_criteria"]
            )
            return original_channels(trace)

        def plateau(bundles, channels):
            fused, _ = original_admission(channels, calibration)
            seeds = [b.seed.sequence for b in bundles]
            return priorities(seeds, fused, channels, calibration, {}, {})[0][PLATEAU]

    def finish(row, prior, messages, question, bundles, pool, labels, old, order):
        notes = reviewed_labels(row, messages, labels, reader, annotations)
        report = evaluate(row, question, bundles, pool, prior, old, labels, notes, proxy, order)
        save_case(row, report)

    def save_case(row, report):
        cid = row["id"]
        save(dest / f"{cid}.json", report | {
            "protocol": pin, "id": cid, "phase": phases[cid],
            "cluster": row["cluster"], "corpus": row["corpus"],
        })

    for row in roster:
        cid = row["id"]
        output = dest / f"{cid}.json"
        if output.exists():
            require(read(output)["protocol"] == pin, "Case receipt pin differs")
            continue
        source = P53 / "cases" / f"{cid}.json"
        require(digest(source) == pins53[cid], "Iteration 53 receipt differs")
        prior = read_corrected(source, correction, scope)
        if row["track"] == "synthetic":
            if len(prior["arms"]["A"]["original_ids"]) == prior["candidate_count"]:
                require(prior["arms"]["A"]["original_ids"] == prior["arms"]["C"]["original_ids"],
                        "Equivalent case differs")
                save_case(row, {
                    "equivalent": True, "baseline": prior["arms"]["A"], "labels": prior["labels"],
                    "arms": dict.fromkeys(ARMS, {
                        k: v for k, v in prior["arms"]["C"].items()
                        if k not in {"selection_ms", "serialize_verify_ms"}
                    }),
                })
            else:
                pending[key(row)] = row, prior
            continue
        card = natural[key(row)]
        messages, question, bundles, pool = materialize(card)
        label_data = card["evaluation_only"]
        if any(isinstance(k, int) for g in label_data["groups"] for k in g):
            label_data = label_data | {
                "groups": [g["registered_units"] for g in refs[row["iteration45_id"]]["groups"]]
            }
        old = None
        if cid in summary57["receipts"]:
            route = P57 / "cases" / f"{cid}.json"
            require(digest(route) == summary57["receipts"][cid], "Iteration 57 receipt differs")
            old = read(route)
            order = old["seed_orders"][PLATEAU]
        else:
            order = plateau(bundles, trace_for(row))
        finish(row, prior, messages, question, bundles, pool, labels_from(label_data), old, order)

    if pending:
        for fam, var, messages, question, labels in histories("synthetic", set(pending), data,
                                                            catalogue):
            row, prior = pending.pop((fam, var))
            channels = trace_for(row)
            with open_store(OUT, None, len(messages)) as store:
                store.ingest(messages)
                with store.snapshot() as db:
                    bundles, pool, _ = compression(db, question, channels, calibration)
            finish(row, prior, messages, question, bundles, pool, labels, None,
                   plateau(bundles, channels))
        require(not pending, "Missing authored replay")
    receipts = {r["id"]: digest(dest / f"{r['id']}.json") for r in roster}
    save(OUT / f"{phase}-complete.json", {"protocol": pin, "receipts": receipts})
    print(f"Verified {len(receipts)} {phase} receipts. Peak {peak() / 1e6:.1f} MB.", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("phase", choices=("panel", "full"))
    run(parser.parse_args().phase)

