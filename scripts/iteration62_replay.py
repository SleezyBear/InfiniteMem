"""Replay the archived cue subset as optional, one-hop packing offers."""
from collections import Counter
from pathlib import Path
from statistics import median
from time import perf_counter

from iteration22_perf import compression
from iteration29_run import save
from iteration53 import O41, O52, historical_cases, key
from iteration61_packing import CAP, baseline, reply_components
from iteration61_replay import approved_requests, request_delta, require
from iteration62_answer_run import KEY, RUN, inventory, preflight

from llm_memory_lab.iteration8 import digest, read
from llm_memory_lab.iteration8_runner import open_store
from llm_memory_lab.iteration9 import CP2, read_control
from llm_memory_lab.iteration9_scoring import original_channels
from llm_memory_lab.iteration10_experiment import peak
from llm_memory_lab.memory import _serialize
from llm_memory_lab.store import Message

OUT = Path("outputs/iteration62")
ROOT = OUT.parent


def tentative(originals, candidates, pool=None, accepted=None, measure=None):
    """Only an old state present in the stock selection can trigger an optional offer."""
    stock = set(originals)
    actionable = [(old, new, carrier) for old, new, carrier in candidates
                  if old in stock and new not in stock]
    if not actionable:
        return stock, []
    events = []
    pending = {}
    replies = reply_components(pool)
    for old, new, carrier in actionable:
        required = {old, new} | ({carrier} if carrier else set())
        if not required <= pool.keys():
            events.append({"earlier": old, "candidate": new, "status": "outside_pool"})
            continue
        group = set().union(*(replies.get(k, {k}) for k in required))
        if measure(group) > CAP:
            events.append({"earlier": old, "candidate": new, "status": "unit_over_budget"})
            continue
        pending.setdefault(old, []).append((new, group))
    if not pending:
        return stock, events
    selected = set()
    for unit in accepted:
        accepted_before = selected.copy()
        proposal = selected.union(unit)
        if measure(proposal) > CAP:
            continue
        selected = proposal
        for old in unit:
            if old in accepted_before:
                continue
            for new, candidate in pending.get(old, ()):
                combined = selected | candidate
                spent = measure(combined)
                if spent <= CAP:
                    selected = combined
                events.append({
                    "earlier": old, "candidate": new, "unit": sorted(candidate),
                    "proposed_chars": spent,
                    "status": "accepted" if spent <= CAP else "no_room_at_offer",
                })
    # Failed optional offers cannot cause an otherwise unmatched replay to diverge.
    if not any(e["status"] == "accepted" for e in events):
        return stock, events
    return selected, events


def original_edge(candidate):
    path = ROOT / "iteration35/diagnostic"
    source, = path.glob(f"{candidate['family']}.*.json")
    record = read(source)
    older, newer = (candidate[k]["seq"] for k in ("older", "newer"))
    edge, = [e for e in record["edges"] if (e["older"], e["newer"]) == (older, newer)]
    seq = {r["seq"]: r["id"] for r in edge["original_turns"]}
    carrier = edge["carrier"]
    require(carrier is None or carrier in seq, "Archived contextual carrier missing")
    return (record["family"], record["variant"]), (
        seq[older], seq[newer], seq.get(carrier)
    )


def replay():
    OUT.mkdir(exist_ok=True)
    archive = approved_requests()
    kyoto, model, requests, _ = preflight()
    if KEY in (receipts := inventory(requests, model)):
        archive[2].setdefault(KEY, []).append((62, RUN / f"{KEY}.json", receipts[KEY]))
    verified = read(ROOT / "iteration61/packing-results.json")
    panel = [r for r in verified["all"] if r["reference_unit"]]
    require(len(panel) == 104, "Expected the same Iteration 61 change-case panel")
    reviewed = read(ROOT / "iteration61/relationship-audit.json")["cue_subset"]
    # Review verdicts below are auditing data. The offer logic never receives them.
    by_key, audit = {}, {}
    for candidate in reviewed:
        k, edge = original_edge(candidate)
        by_key.setdefault(k, []).append(edge)
        audit.setdefault(k, []).append(candidate)
    panel_keys = {(r["family"], r["variant"]) for r in panel}
    (negative_key,) = [k for k in by_key if k not in panel_keys]
    negative, = [x for x in read(ROOT / "iteration50/audit.json")["rows"]
                 if (x["family"], x["variant"]) == negative_key]
    require(len(by_key) == 6 and len(audit[negative_key]) == 1, "Cue panel differs")
    neg_before = negative["compression"]["original_ids"]
    neg_choice, neg_events = tentative(neg_before, by_key[negative_key])
    require(neg_choice == set(neg_before) and not neg_events, "Negative was not gated")

    roster = read(O52 / "protocol.json")["case_roster"]
    reserve = read(O41 / "completed/final-reserve.json")
    excluded = set(reserve["components"]["set_a_components"])
    lookup = {key(r): r for r in roster if r["cluster"] not in excluded}
    cards, _ = historical_cases(roster)
    criteria = digest(CP2 / "criteria.json")
    protocol = read(ROOT / "iteration9/protocol.json")
    selection = read(ROOT / "iteration9/selection.json")
    require(protocol["population"] == "A" and protocol["prior_criteria"] == criteria
            and selection["plan"] == digest(ROOT / "iteration9/protocol.json"), "Score pins differ")
    calibration = selection["calibration"]["individual"]
    results = []
    for row in panel:
        pair = row["family"], row["variant"]
        before = row["original_ids"]
        candidates = by_key.get(pair, [])
        actionable = any(old in before and new not in before for old, new, _ in candidates)
        stock = pool = accepted = measure = None
        if actionable:
            info = lookup[pair]
            card = cards[pair]
            history = [Message(**m) for m in card["turns"]]
            question = Message(**card["question"])
            _, trace = read_control(info["track"], *pair, criteria)
            with open_store(OUT, None, len(history)) as store:
                store.ingest(history)
                with store.snapshot() as db:
                    channels = original_channels(trace)
                    bundles, pool, _ = compression(db, question, channels, calibration)
            stock, accepted, measure = baseline(question, bundles, pool)
            require(set(pool) == set(card["pool"])
                    and [m.id for m in stock.evidence] == before
                    and stock.characters == row["occupied_chars_before"],
                    "Stock packing, score pool or character count differs")
        started = perf_counter()
        selected, events = tentative(before, candidates, pool, accepted, measure)
        ms = (perf_counter() - started) * 1000
        require(peak() <= 500_000_000, "Replay exceeded hard RAM limit")
        after = (
            before if selected == set(before)
            else sorted(selected, key=lambda i: pool[i].sequence)
        )
        change = after != before
        essentials = {s["id"] for s in row["support"] if s["essential"]}
        candidate_record = {
            "case": row["id"], "family": pair[0], "variant": pair[1], "question": row["query"],
            "stock_ids": before, "verified_ids": row["proposed_ids"], "tentative_ids": after,
            "verified_pair": row["reference_unit"][:2], "reviewed_support": row["support"],
            "tentative_pair_delivered": set(row["reference_unit"][:2]) <= selected,
            "verified_pair_delivered": row["proposed_pair_delivered"],
            "stock_pair_delivered": row["original_pair_delivered"],
            "lost_delivered_essential_support": sorted((essentials & set(before)) - selected),
            "automatic_edges": audit.get(pair, []), "events": events, "packing_ms": ms,
            "peak_bytes": peak(), "reconstructed_stock": actionable,
        }
        if change:
            original = set(before)
            require(measure(selected) <= CAP and
                    len(_serialize(question, {k: pool[k] for k in after})[1]) == measure(selected),
                    "Tentative candidate changed serialization accounting")
            labels = card["evaluation_only"]["groups"]
            sessions = card["evaluation_only"]["sessions"]
            old_labels = {sessions[k] for k in original if k in sessions} if sessions else original
            new_labels = {sessions[k] for k in selected if k in sessions} if sessions else selected
            prior_groups = {i for i, group in enumerate(labels) if old_labels.intersection(group)}
            next_groups = {i for i, group in enumerate(labels) if new_labels.intersection(group)}
            candidate_record |= {
                "chars_before": measure(original), "chars_after": measure(selected),
                "registered_gains": sorted(next_groups - prior_groups),
                "registered_losses": sorted(prior_groups - next_groups),
                "added": {i: vars(pool[i].message) for i in selected - original},
                "removed": {i: vars(pool[i].message) for i in original - selected},
                "reviewed_originals": {
                    i: vars(pool[i].message) for i in row["reference_unit"] if i in pool
                },
                "answers": request_delta(archive, card, before, after, pool),
            }
        results.append(candidate_record)
    counts = Counter()
    for row in results:
        for k in ("stock_pair_delivered", "verified_pair_delivered", "tentative_pair_delivered"):
            counts[k] += row[k]
        counts["automatic_case"] += bool(row["automatic_edges"])
        counts["changed"] += row["stock_ids"] != row["tentative_ids"]
        counts["lost_essential_support"] += len(row["lost_delivered_essential_support"])
    times = sorted(r["packing_ms"] for r in results)
    active = sorted(r["packing_ms"] for r in results if r["reconstructed_stock"])
    save(OUT / "tentative-replay.json", {
        "archive_pins": {
            name: digest(ROOT / name) for name in (
                "iteration61/packing-results.json", "iteration61/relationship-audit.json",
                "iteration50/audit.json",
            )
        },
        "method": "Use the archived Iteration 61 narrow cue subset. After an older selected stock "
                  "offer, give its candidate one optional offer with existing reply closure and "
                  "the archived carrier if present. No evaluator labels enter this decision.",
        "counts": counts, "kyoto_expected_tentative": kyoto["proposed_ids"],
        "timing": {
            "median_ms": median(times), "p95_ms": times[(95*len(times)+99)//100-1],
            "max_ms": times[-1], "active_ms": active,
            "peak_bytes": max(r["peak_bytes"] for r in results),
        },
        "negative": {
            "case": negative["id"], "question": negative["question"], "stock_ids": neg_before,
            "edges": audit[negative_key], "earlier_selected": False, "emitted": False,
            "reason": "Archived stock hair question did not select the earlier sociology original.",
            "older_text_chars": len(audit[negative_key][0]["older"]["text"]),
            "newer_text_chars": len(audit[negative_key][0]["newer"]["text"]),
        },
        "cases": results,
    })
    print(counts)


if __name__ == "__main__":
    replay()
