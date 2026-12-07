"""Prepare narrow answer-context counterfactuals. This script never dispatches requests."""
from iteration29_run import encode, read, save, sha
from iteration45_run import MAX_PROMPT_BYTES, frozen, prompt, schedule
from iteration60_trace import CAP, OUT, ROOT, require, stock_size

from llm_memory_lab.store import Message


def run():
    rows = {r["review"]: r for r in read(OUT / "trace-ledger.json")["cases"]}
    cases, _, _, _ = frozen()
    model = read(ROOT / "iteration45/answers/run.json")["model"]
    requests, slots = schedule(cases, model["instance"])
    cases = {r["id"]: r for r in cases}
    ready = []
    variant_keys = {}

    def record(n, name, compare, selected, explanation):
        row = rows[n]
        c = cases[row["id"]]
        key = dict(slots[c["id"]])[compare] if compare in dict(slots[c["id"]]) else compare
        base = c["arms"][compare] if compare in c["arms"] else variant_keys[key]
        # Every remaining original with a previously included parent retains that parent.
        for i in selected:
            parent = c["messages"][i]["reply_to"]
            require(parent not in base or parent in selected, "A native reply was separated")
        payload = prompt(c, selected)
        chars = stock_size(Message(**c["question"]), c["messages"], selected)
        ref = requests[key] if key in requests else next(
            item["request"] for item in ready if item["request_sha256"] == key
        )
        req = ref | {"input": payload}
        pin = sha(encode(req))
        require(pin not in requests and pin not in variant_keys, "Already answered input")
        require(chars <= CAP and len(payload.encode()) <= MAX_PROMPT_BYTES,
                "Proposed context exceeds the original caps")
        ready.append({
            "review_ordinal": n, "case": c["id"], "variant": name,
            "control_request_sha256": key, "requires_new_control": key not in requests,
            "hypothesis": explanation, "original_ids": selected,
            "added": [i for i in selected if i not in base],
            "removed": [i for i in base if i not in selected],
            "characters": chars, "prompt_bytes": len(payload.encode()),
            "request": req, "request_sha256": pin,
        })
        variant_keys[pin] = selected
        return pin

    def order(row, included):
        # The archived Compression order fixes the relative order for any common originals.
        return [m["id"] for m in row["baseline_positions"] if m["id"] in included]

    def drop_conversation(n, key, label, reason):
        r = rows[n]
        case = cases[r["id"]]
        conv = case["messages"][key]["conversation_id"]
        selected = [i for i in case["arms"]["compression"] if
                    case["messages"][i]["conversation_id"] != conv]
        keep = set(case["arms"]["necessary"])
        require(keep <= set(selected), "Trim lost the established answer source")
        record(n, label, "compression", selected, reason)

    drop_conversation(
        21, "8957147074faa31fe6c117a9197b4ad0", "Remove outreach rehearsal",
        "Is the separate role-play about strategic communication driving the generic reply?",
    )
    drop_conversation(
        75, "69141c07014add7966f4955602f7ce70", "Remove pricing negotiation",
        "Does the distinct procurement episode pull the answer toward aggressive negotiation?",
    )
    for n, extra, label in (
        (77, "47c853216623e617eaf21bbf9c3c1f52", "Restore the earlier Aperture endorsement"),
        (87, "41a193bba67b1f306ca39132fff3cd8f", "Restore the business order-tracking turn"),
        (197, "29fbe5aaed7194eead9fefa88c19e96e", "Restore the later peperoncino plan"),
        (251, "D7:16", "Restore Dave's Boston venue comment"),
    ):
        r = rows[n]
        c = cases[r["id"]]
        selected = order(r, set(c["arms"]["necessary"]) | {extra})
        record(n, label, "necessary", selected,
               "Test whether this turn alone reverses the archived grounded smaller answer.")

    r = rows[68]
    selected = [m["id"] for m in r["baseline_positions"]
                if m["id"] != "64ac24a59618474bdf86ba9c71fccb86"]
    require(len(selected) == 7, "Expected removal of one tennis schedule")
    record(68, "Remove the analogous tennis frequency", "compression", selected,
           "Test the false transfer of tennis frequency while keeping other retrieved context.")

    r = rows[32]
    c = cases[r["id"]]
    stale = {"3958c86c8094332a38eb849546c7f22e", "7d88f701f18a7685448e9e8b1331ad25"}
    rest = [i for i in c["arms"]["compression"] if i not in stale]
    trimmed = record(32, "Remove the two explicit old 8.0 state statements", "compression", rest,
                     "Can the two already delivered 9.0 corroborations suffice without 8.0?")
    newer = "227bdf9960eea908be2719b925255e74"
    after = "739bcf19821dc1cb6e1e0c9e9de8133f"
    pos = rest.index(after) + 1
    record(32, "Restore the firsthand 9.0 update", trimmed, [*rest[:pos], newer, *rest[pos:]],
           "Hold the two disruptions removed and isolate the added firsthand update.")

    r = rows[130]
    c = cases[r["id"]]
    left = set(c["arms"]["compression"])
    selected = [i for i in c["arms"]["production"] if i in left]
    record(130, "Keep just the three shared preference turns", "production", selected,
           "Can short context still yield useful Chicago options without the two added replies?")

    # The layout for yoga is fixed by the archived same-history source sequence.
    r = rows[205]
    c = cases[r["id"]]
    remove = "dd0ee5f09784"
    rest = [i for i in c["arms"]["compression"] if not i.startswith(remove)]
    require(len(rest) == len(c["arms"]["compression"]) - 1, "Expected one yoga mat turn")
    trim = record(205, "Remove the yoga mat brand recommendation", "compression", rest,
                  "Quantify whether removing this one related but non-time-specific turn helps.")
    target = next(iter(r["targets"]))
    seq = r["exact_replay"]["targets"][target]["sequence"]
    order_in_store = r["exact_replay"]["source_scores"]
    pos = next(
        (i for i, mid in enumerate(rest) if order_in_store[mid]["sequence"] > seq), len(rest)
    )
    record(205, "Restore the actual 6 PM switch", trim, [*rest[:pos], target, *rest[pos:]],
           "Hold the mat turn removal fixed, preserve 7 AM history, and add only the update.")
    save(OUT / "proposed-context-comparisons.json", {
        "status": "proposed_only_not_authorized_to_run",
        "planned_calls": len(ready), "executed_calls": 0, "cases": ready,
    })
    print(f"Prepared {len(ready)} separate, unexecuted comparison requests.")


if __name__ == "__main__":
    run()
