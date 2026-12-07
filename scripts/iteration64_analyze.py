"""Join exact answer receipts and summarize the frozen token-packing replay."""

from collections import Counter
from math import ceil
from statistics import median

from iteration29_run import encode, read, save, sha
from iteration61_replay import approved_requests
from iteration64_answer_run import PIN, RUN, inventory, preflight
from iteration64_replay import OUT, ROOT, require


def metrics(values):
    ordered = sorted(values)
    return {"median": median(ordered), "p95": ordered[ceil(len(ordered) * .95) - 1],
            "max": ordered[-1], "min": ordered[0]}


def answer_ledger():
    plan, model, requests, controls = preflight()
    new = inventory(requests, model)
    complete = RUN / "complete.json"
    if complete.exists():
        require(read(complete) == {"panel_sha256": PIN, "receipts": new} and len(new) == 3,
                "The approved answer marker differs")
    rows = []
    for row in plan["cases"]:
        key = row["request_sha256"]
        after = read(RUN / f"{key}.json") if key in new else None
        if after:
            require(after["stats"]["input_tokens"] == row["input_tokens"],
                    "Native token count differs")
        rows.append({k: row[k] for k in ("case", "arm", "input_tokens", "request_sha256")} | {
            "control": controls[key], "response": after, "receipt_sha256": new.get(key),
        })
    return rows, new


def archived(new):
    _, _, proof = approved_requests()
    for iteration in (62, 63):
        folder = ROOT / f"iteration{iteration}/verification-answers"
        for key, checksum in read(folder / "complete.json")["receipts"].items():
            proof.setdefault(key, []).append((iteration, folder / f"{key}.json", checksum))
    for key, checksum in new.items():
        proof.setdefault(key, []).append((64, RUN / f"{key}.json", checksum))
    return proof


def matches(key, proof):
    hits = []
    for iteration, file, checksum in proof.get(key, ()):
        require(sha(file.read_bytes()) == checksum, "Matching archive checksum changed")
        row = read(file)
        require(key == row["request_sha256"], "Matching archive request differs")
        hits.append({"iteration": iteration, "receipt": file.as_posix(), "sha256": checksum,
                     "answer": row["answer"], "stats": row["stats"]})
    return hits


def aggregate(rows, fast):
    return {
        "cases": len(rows),
        "exact_question_archives": sum(r["scope"] == "exact_question_archive" for r in rows),
        "cases_changed": sum(bool(r["added"] or r["removed"]) for r in rows),
        "verified_witness_cases_fully_recovered": sum(
            bool(r["missing_witness"]) and not r["omitted_still_missing"] for r in rows
        ),
        "stock_input_tokens": metrics(r["stock_tokens"] for r in rows),
        "token_arm_input_tokens": metrics(r["new_tokens"] for r in rows),
        "reference_input_tokens": metrics(r["reference_tokens"] for r in rows)
        if all(r["reference_tokens"] for r in rows) else None,
        "token_increase": metrics(r["new_tokens"] - r["stock_tokens"] for r in rows),
        "stock_pack_ms": metrics(r["stock_ms"] for r in rows),
        "full_count_pack_ms": metrics(r["token_pack_ms"] for r in rows),
        "segmented_pack_ms": metrics(fast[r["id"]]["token_pack_ms"] for r in rows),
        "segmented_extra_pack_ms": metrics(
            fast[r["id"]]["token_pack_ms"] - fast[r["id"]]["stock_ms"] for r in rows
        ),
        "stock_messages": metrics(len(r["stock_original_ids"]) for r in rows),
        "token_arm_messages": metrics(len(r["new_original_ids"]) for r in rows),
        "complete_pool_fits": sum(r["complete_pool_tokens"] <= 8064 for r in rows),
        "answer_matches": sum(bool(r["answer_reuse"]) for r in rows),
        "total": {k: sum(len(r[k]) for r in rows) for k in (
            "added", "removed", "omitted_recovered", "omitted_still_missing",
            "known_needed_stock_lost", "known_support_stock_lost", "new_broken_reply_dependencies",
            "new_reviewed_old_states",
        )},
    }


def panel(rows, reference, proof):
    by_number = {r["review"]: r for r in rows}
    requests = []
    for ordinal, arm, purpose in (
        (237, "token_arm", "Test recovery with the broad 8,001-token Tokyo and Kyoto context."),
        (109, "token_arm", "Test whether reintroducing the earlier Basic membership hurts the "
                           "previously correct Premium answer."),
        (205, "token_arm", "Test whether indirect 6 PM comments suffice without the firsthand "
                           "switch."),
        (205, "reference", "Test the firsthand 6 PM correction as the only change to stock."),
    ):
        row = by_number[ordinal]
        if arm == "token_arm":
            data = {"request": row["token_arm_request"],
                    "request_sha256": row["token_arm_request_sha256"],
                    "input_tokens": row["new_tokens"]}
        else:
            verified = reference[row["id"]]["plus_omissions"]
            data = {k: verified["exact_request"][k] for k in ("request", "request_sha256")}
            data["input_tokens"] = verified["input_tokens_max"]
        key = data["request_sha256"]
        require(key == sha(encode(data["request"])), "Proposal request differs")
        reuse = matches(key, proof)
        requests.append(data | {
            "case": row["id"], "question": row["question"], "arm": arm, "purpose": purpose,
            "control_request_sha256": row["stock_request_sha256"],
            "reused_answers": reuse, "new_inference_required": not reuse,
        })
    save(OUT / "proposed-answer-panel.json", {
        "authorized": False, "additional_calls": sum(r["new_inference_required"] for r in requests),
        "reuse": "All exact stock receipts, both Mia comparisons, and Kyoto add-only and trimmed "
                 "controls are already archived.", "cases": requests,
    })


def main():
    answers, new = answer_ledger()
    proof = archived(new)
    targets = read(ROOT / "iteration63/capacity-ledger.json")["cases"]
    reference = {r["case"]: r for r in targets}
    rows = []
    for path in sorted((OUT / "cases").glob("*.json")):
        row = read(path)
        target = reference.get(row["id"])
        ref = target["plus_omissions"] if target else {}
        temporal = row["old_current_review"] or {}
        old = {k for k, role in zip(temporal.get("original_ids", ()), temporal.get("roles", ()),
                                    strict=True) if role == "M"}
        row |= {
            "reference_tokens": ref.get("input_tokens_max"),
            "reference_matches": matches((ref.get("exact_request") or {}).get("request_sha256"),
                                         proof),
            "answer_reuse": matches(row["token_arm_request_sha256"], proof),
            "new_reviewed_old_states": sorted(old & row["added"].keys()),
        }
        rows.append(row)
    fast = {p.stem: read(p) for p in (OUT / "segmented-cases").glob("*.json")}
    full_result = read(OUT / "replay-complete.json")
    require(full_result == read(OUT / "segmented-complete.json"), "Packing replays differ")
    require(fast.keys() == {r["id"] for r in rows}, "Packing receipts differ")
    summary = {
        arm: aggregate([r for r in rows if r["stratum"] == arm], fast)
        for arm in ("omission", "stock_success")
    }
    panel(rows, reference, proof)
    save(OUT / "analysis.json", {
        "replay": full_result, "summary": summary, "answers_verified": len(new),
        "unavailable_counts": {arm: Counter(r["reason"] for r in full_result["unavailable"].values()
                                            if r["group"] == arm) for arm in summary},
        "peak_full_count_bytes": max(r["peak_bytes"] for r in rows),
        "peak_segmented_bytes": max(r["peak_bytes"] for r in fast.values()),
        "cases": rows,
    })
    save(OUT / "answer-receipt-ledger.json", {"verified": len(new), "rows": answers})
    print(summary)


if __name__ == "__main__":
    main()
