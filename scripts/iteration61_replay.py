"""Replay verified correction reservations and audit existing automatic relations."""
from collections import Counter
from pathlib import Path
from time import perf_counter

from iteration22_perf import compression
from iteration29_run import encode, save, sha
from iteration35_reference import CHANGE, DESTINATION
from iteration45_run import MAX_PROMPT_BYTES, prompt
from iteration53 import O41, O52, historical_cases, key
from iteration58_answer_run import preflight as preflight58
from iteration60_answer_run import preflight as preflight60
from iteration61_answer_run import RUN, inventory, preflight
from iteration61_packing import CAP, baseline, reserve

from llm_memory_lab.iteration8 import digest, read
from llm_memory_lab.iteration8_runner import open_store
from llm_memory_lab.iteration9 import CP2, read_control
from llm_memory_lab.iteration9_scoring import original_channels
from llm_memory_lab.iteration10_experiment import peak
from llm_memory_lab.memory import _serialize
from llm_memory_lab.store import Message

ROOT = Path("outputs")
OUT = ROOT / "iteration61"


def require(condition, note):
    if not condition:
        raise ValueError(note)


def links_at(history, row):
    old, new = row["states"]
    support = []
    for seq, related, note in row["source_support_review"]:
        require(1 <= seq <= len(history) and 1 <= related <= len(history), "Support outside scope")
        # Folder locations are reviewed navigation background. The other reviewed turns
        # establish the event/record identity or the fact of cancellation.
        essential = row["family"] != "0c654b77a02bee0040cb6de367fca993"
        support.append({
            "id": history[seq - 1].id, "linked_turn": history[related - 1].id,
            "note": note, "essential": essential,
        })
    dependencies = dict.fromkeys(
        s["id"] for s in support if s["essential"] and s["id"] not in (old, new)
    )
    return (old, new, *dependencies), support


def audit_automatic(rows, existing):
    reviews = read(ROOT / "iteration35/source-review.json")
    edge_counts = Counter()
    exact = []
    filtered = []
    for pair, result in existing.items():
        require(result["protocol"] == reviews["protocol"], "Archived link review differs")
        for edge in result["edges"]:
            judgment = reviews["judgments"][edge["id"]]["verdict"]
            edge_counts[judgment] += 1
            indexed = {item["seq"]: item for item in edge["original_turns"]}
            old, new = (indexed[i] for i in (edge["older"], edge["newer"]))
            state = rows.get(pair)
            is_exact = bool(state and state["states"] == [old["id"], new["id"]])
            if is_exact:
                exact.append({"family": pair[0], "older": old["id"], "newer": new["id"]})
            # Audit a pre-existing replacement cue on pre-existing edges. It cannot create a link.
            marker = CHANGE.search(new["text"])
            narrow = (
                new["role"] == "user" and bool(marker)
                and bool(DESTINATION.search(new["text"])
                         or marker.group().casefold().startswith("cancel"))
            )
            if narrow:
                filtered.append({
                    "family": pair[0], "older": old, "newer": new,
                    "exact_reviewed_state_pair": is_exact,
                    "judgment": judgment,
                    "reason": reviews["judgments"][edge["id"]]["reason"],
                })
    return {"counts": edge_counts, "exact_state_pairs": exact, "cue_subset": filtered,
            "cue_counts": Counter(r["judgment"] for r in filtered)}


def approved_requests():
    # Inference-free receipt joins only. Complete request SHA is the join key.
    prior45 = read(ROOT / "iteration45/answers/verification.json")["receipt_sha256"]
    prior38 = read(ROOT / "iteration38/answers/complete.json")["receipts"]
    prior54 = read(ROOT / "iteration54/answers/complete.json")["receipts"]
    _, _, requests58, _ = preflight58()
    prior55 = read(ROOT / "iteration55/formatting-answers/complete.json")["receipts"]
    prior58 = read(ROOT / "iteration58/formatting-answers/complete.json")["receipts"]
    _, _, req60, _ = preflight60()
    prior60 = read(ROOT / "iteration60/verification-answers/complete.json")["receipts"]
    panel, model, req61, _ = preflight()
    latest = inventory(req61, model)
    archives = (
        (45, ROOT / "iteration45/answers", prior45), (38, ROOT / "iteration38/answers", prior38),
        (54, ROOT / "iteration54/answers", prior54), (55, ROOT / "iteration55/formatting-answers",
                                                     prior55),
        (58, ROOT / "iteration58/formatting-answers", prior58),
        (60, ROOT / "iteration60/verification-answers", prior60), (61, RUN, latest),
    )
    require(set(requests58) == prior58.keys() and set(req60) == prior60.keys(),
            "Prior answering controls differ")
    proof = {}
    for iteration, path, receipts in archives:
        for k, checksum in receipts.items():
            proof.setdefault(k, []).append((iteration, path / f"{k}.json", checksum))
    template = panel["cases"][0]["request"]
    return model, template, proof


def request_delta(archive, case, before, after, pool):
    _, template, checksums = archive
    originals = {i: vars(pool[i].message) for i in set(before) | set(after)}
    record = {"question": case["question"], "messages": originals}
    result = {}
    for name, ids in (("before", before), ("after", after)):
        payload = prompt(record, ids)
        req = template | {"input": payload}
        rid = sha(encode(req))
        reused = []
        for iteration, path, checksum in checksums.get(rid, ()):
            require(digest(path) == checksum, "Matching answer receipt modified")
            item = read(path)
            require(item["request_sha256"] == rid, "Answer hash differs")
            reused.append({"iteration": iteration, "path": path.as_posix(),
                           "answer": item["answer"], "sha256": checksum})
        result[name] = {
            "request_sha256": rid, "request": req, "reused": reused,
            "fits_answer_byte_guard": len(payload.encode()) <= MAX_PROMPT_BYTES,
        }
    return result


def main():
    OUT.mkdir(exist_ok=True)
    from iteration45_run import frozen
    _, _, _, pin45 = frozen()
    proof45 = read(ROOT / "iteration45/answers/verification.json")
    require(proof45["protocol"] == pin45, "Frozen baseline changed")
    roster = read(O52 / "protocol.json")["case_roster"]
    reserved = set(read(O41 / "completed/final-reserve.json")["components"]["set_a_components"])
    index = {key(r): r for r in roster if r["cluster"] not in reserved}
    cards, _ = historical_cases(roster)
    initial = read(ROOT / "iteration32/replay.json")
    changed = {(r["family"], r["variant"]): r for r in initial["rows"] if r["states"]}
    negative = read(ROOT / "iteration34/negative-review.json")["rows"]
    negatives = {(r["family"], r["variant"]) for r in negative}
    comparisons = {(r["family"], r["variant"]): r for r in initial["rows"]}
    cases = sorted((changed.keys() | negatives) & cards.keys() & index.keys())
    score_protocol = read(ROOT / "iteration9/protocol.json")
    criteria = digest(CP2 / "criteria.json")
    scores = read(ROOT / "iteration9/selection.json")
    require(
        score_protocol["prior_criteria"] == criteria and score_protocol["population"] == "A"
        and scores["plan"] == digest(ROOT / "iteration9/protocol.json"),
        "Reconstruction does not match frozen Set A scores",
    )
    plan = {
        "cases": cases, "budget": CAP, "diagnostic": "Verified directed change links only",
        "registered_changes_without_scoped_history": sorted(changed.keys() - set(cases)),
        "negative_controls": sorted(negatives & set(cases)),
        "inputs": {str(path): digest(path) for path in (
            ROOT / "iteration32/replay.json", ROOT / "iteration34/negative-review.json",
            O52 / "protocol.json", ROOT / "iteration9/selection.json",
            Path(__file__), Path("scripts/iteration61_packing.py"),
        )},
    }
    save(OUT / "packing-plan.json", plan)
    archive = approved_requests()
    existing = {}
    for file in (ROOT / "iteration35").glob("*/*.json"):
        if file.parent.name in ("diagnostic", "fresh"):
            r = read(file)
            existing[r["family"], r["variant"]] = r
    relationship = audit_automatic(changed, existing)
    save(OUT / "relationship-audit.json", relationship)
    dest = OUT / "cases"
    dest.mkdir(exist_ok=True)
    records = []
    historical = []
    for case_key in cases:
        card, info = cards[case_key], index[case_key]
        before = card["baseline"]
        history = [Message(**m) for m in card["turns"]]
        question = Message(**card["question"])
        receipt, trace = read_control(info["track"], *case_key, criteria)
        channels = original_channels(trace)
        del trace
        with open_store(OUT, None, len(history)) as store:
            store.ingest(history)
            with store.snapshot() as db:
                bundles, pool, _ = compression(db, question, channels, scores["calibration"][
                    "individual"
                ])
        require(len(history) == info["history"] and set(pool) == set(card["pool"]),
                "Frozen candidate scope differs")
        started = perf_counter()
        stock, order, measure = baseline(question, bundles, pool)
        stock_ms = (perf_counter() - started) * 1000
        require(
            [m.id for m in stock.evidence] == before,
            f"Stock delivery differs {case_key[0]}",
        )
        if case_key in comparisons:
            require(stock.characters == comparisons[case_key]["before"]["chars"],
                    "Iteration 32 payload length differs")
        r32 = changed.get(case_key)
        unit, support = links_at(history, r32) if r32 else ((), [])
        # No reviewed negative pair or annotation enters this packer.
        started = perf_counter()
        selected, reason, mandatory = reserve(
            question, pool, stock, order, measure, [unit] if unit else []
        )
        extra_ms = (perf_counter() - started) * 1000
        ids = sorted(selected, key=lambda k: pool[k].sequence)
        added = [k for k in ids if k not in before]
        removed = [k for k in before if k not in selected]
        registered = card["evaluation_only"]["groups"]
        sessions = card["evaluation_only"]["sessions"]
        bset = {sessions[i] for i in before if i in sessions} if sessions else set(before)
        aset = {sessions[i] for i in selected if i in sessions} if sessions else selected
        groups_before = {i for i, group in enumerate(registered) if set(group) & bset}
        groups_after = {i for i, group in enumerate(registered) if set(group) & aset}
        answer = request_delta(archive, card, before, ids, pool) if added or removed else None
        original_support = {
            s["id"] for s in support if s["id"] in before
        }
        offered_support = {s["id"] for s in support if s["id"] in selected}
        r = {
            "id": info["id"], "iteration45_id": info["iteration45_id"],
            "family": case_key[0], "variant": case_key[1], "query": question.text,
            "negative_control": case_key in negatives, "reference_unit": unit,
            "support": support, "original_pair_delivered": len(unit) >= 2
            and set(unit[:2]) <= set(before),
            "proposed_pair_delivered": len(unit) >= 2 and set(unit[:2]) <= selected,
            "groups_gained": sorted(groups_after-groups_before),
            "groups_lost": sorted(groups_before-groups_after),
            "reviewed_support_gained": sorted(offered_support - original_support),
            "reviewed_support_lost": sorted(original_support - offered_support),
            "occupied_chars_before": stock.characters, "occupied_chars_after": measure(selected),
            "required_reservation": mandatory, "reason": reason,
            "original_ids": before, "proposed_ids": ids,
            "added": {i: vars(pool[i].message) for i in added},
            "removed": {i: vars(pool[i].message) for i in removed},
            "unit_source": {i: vars(pool[i].message) for i in unit if i in pool},
            "answers": answer,
            "stock_ms": stock_ms, "incremental_ms": extra_ms,
            "peak_bytes": peak(),
        }
        require(r["peak_bytes"] <= 500_000_000, "Measured peak exceeds the hard ceiling")
        save(dest / f"{info['id']}.json", r)
        # Replay two historical-question controls with the same fixed candidate pool and order.
        if added and any(word in question.text.lower() for word in ("yoga class", "city in japan")):
            history_text = ("What time was the yoga class originally registered for?"
                            if "yoga class" in question.text.lower()
                            else "What city did the original Japan itinerary name?")
            alternate = Message(question.id, question.conversation_id, question.timestamp,
                                question.role, history_text, question.model, question.reply_to)
            hb, ho, hm = baseline(alternate, bundles, pool)
            hp, why, _ = reserve(alternate, pool, hb, ho, hm, [unit])
            _, wire = _serialize(alternate, {k: pool[k] for k in hp})
            hbefore = [m.id for m in hb.evidence]
            hafter = sorted(hp, key=lambda i: pool[i].sequence)
            historical.append({
                "question": history_text, "source_case": info["id"], "same_fixed_pool": True,
                "baseline_original_ids": hbefore,
                "proposed_original_ids": hafter,
                "old_state_preserved": unit[0] in hp, "new_state_present": unit[1] in hp,
                "chars": len(wire), "reason": why,
                "answers": request_delta(
                    archive, {"question": vars(alternate)}, hbefore, hafter, pool
                ),
            })
        records.append(r)
    save(OUT / "packing-results.json", {
        "changes": [r for r in records if r["added"] or r["removed"]],
        "all": [{k: v for k, v in r.items() if k not in {"answers", "unit_source"}}
                for r in records],
        "historical_question_checks": historical,
    })
    print(len(records), "cases; changes", sum(bool(r["added"] or r["removed"]) for r in records))
    print(Counter(r["reason"] for r in records))
    print(Counter(r["reason"] for r in records if r["negative_control"]))
    print("Automatic cue filter:", relationship["cue_counts"])


if __name__ == "__main__":
    main()
