"""Count exact stock and diagnostic Qwen inputs without running the model."""
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path

from iteration22_perf import compression
from iteration29_run import encode, read, save, sha
from iteration45_run import CAPACITY, MAX_PROMPT_BYTES, frozen, prompt, schedule
from iteration53 import O41, O52, historical_cases, key
from iteration60_trace import stock_size
from iteration61_packing import baseline
from iteration63_tokens import build, formatted

from llm_memory_lab.iteration8 import digest
from llm_memory_lab.iteration8_runner import open_store
from llm_memory_lab.iteration9 import CP2, read_control
from llm_memory_lab.iteration9_scoring import original_channels
from llm_memory_lab.memory import Message

ROOT = Path("outputs")
OUT = ROOT / "iteration63"
ANSWER = ROOT / "iteration45/answers"
TRACEABLE = {
    "omitted_direct", "omitted_update", "omitted_support", "omitted_constraint",
}


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def measure_model():
    tok, config, metadata = build()
    frozen_cases, _, protocol, pin = frozen()
    model = read(ANSWER / "run.json")["model"]
    requests, slots = schedule(frozen_cases, model["instance"])
    proof = read(ANSWER / "verification.json")
    require(pin == proof["protocol"] and set(requests) == proof["receipt_sha256"].keys(),
            "Frozen requests and receipt availability differ")
    disagreements = Counter()
    lengths = {}
    for k, request in requests.items():
        path = ANSWER / f"{k}.json"
        require(digest(path) == proof["receipt_sha256"][k], "A frozen receipt differs")
        count = read(path)["stats"]["input_tokens"]
        predicted = len(tok.encode(formatted(request), add_special_tokens=False).ids)
        lengths[k] = count
        if predicted != count:
            disagreements[predicted-count] += 1
    require(not disagreements, f"Exact Qwen counts did not match frozen receipts: {disagreements}")
    from iteration63_answer_run import RUN, inventory, preflight
    _, latest_model, latest_requests, _ = preflight()
    latest = inventory(latest_requests, latest_model)
    require(latest_model == model and len(latest) == 4, "Four current receipts required")
    for k, request in latest_requests.items():
        count = read(RUN / f"{k}.json")["stats"]["input_tokens"]
        require(
            len(tok.encode(formatted(request), add_special_tokens=False).ids) == count,
            "Exact Qwen count differs on a current receipt",
        )
    require(model["config"]["context_length"] == CAPACITY == protocol["answering"]["capacity"],
            "Active model context length differs")
    require(config["tokenizer.ggml.pre"] == metadata["tokenization"]
            and "enable_thinking is false" in config["tokenizer.chat_template"],
            "Installed tokenizer/template differs")
    limit = CAPACITY - protocol["answering"]["answer_tokens"]
    return tok, {
        "model": model, "gguf": metadata, "full_request_parity": len(lengths),
        "current_follow_up_parity": len(latest),
        "disagreements": disagreements, "configured_context": CAPACITY,
        "reserved_output_tokens": CAPACITY-limit, "maximum_input_tokens": limit,
        "notes": "Templated text-only system/user requests, byte-level BPE from installed GGUF. "
                 "Only metadata read. No weights, logits or remote inference.",
    }, lengths, requests, slots, {r["id"]: r for r in frozen_cases}


def archive_scope(trace):
    roster = read(O52 / "protocol.json")["case_roster"]
    reserved = set(read(O41 / "completed/final-reserve.json")["components"]["set_a_components"])
    by_id = {r["iteration45_id"]: r for r in roster if r["iteration45_id"]
             and r["cluster"] not in reserved}
    cards, _ = historical_cases(roster)
    families = defaultdict(list)
    for (family, _), card in cards.items():
        families[family].append(card)
    criteria = digest(CP2 / "criteria.json")
    proto = read(ROOT / "iteration9/protocol.json")
    selection = read(ROOT / "iteration9/selection.json")
    require(proto["population"] == "A" and proto["prior_criteria"] == criteria
            and selection["plan"] == digest(ROOT / "iteration9/protocol.json")
            and trace["score_pin"] == criteria, "Score archive pins differ")
    return by_id, cards, families, criteria, selection["calibration"]["individual"]


def full_pool(row, case, archived, scope):
    by_id, cards, families, criteria, calibration = scope
    if not archived["exact_replay"]:
        return None
    info = by_id[row["id"]]
    want = cards.get(key(info))
    options = [want] if want else families[info["family"]]
    for source in options:
        source_turns = source["turns"][:info["history"]]
        past = {m["id"]: m for m in source_turns}
        if len(source_turns) != info["history"] or any(
            past.get(k) != m for k, m in case["messages"].items()
        ):
            continue
        history = [Message(**m) for m in source_turns]
        question = Message(**case["question"])
        channel_record, trace = read_control(info["track"], *key(info), criteria)
        require(channel_record["trace_sha256"] == archived["exact_replay"]["archived_trace_sha256"],
                "Exact scope differs from Iteration 60")
        with open_store(OUT, None, len(history)) as store:
            store.ingest(history)
            with store.snapshot() as db:
                bundles, pool, _ = compression(db, question, original_channels(trace), calibration)
        stock, _, _ = baseline(question, bundles, pool)
        require(
            len(pool) == archived["exact_replay"]["pool_count"]
            and [m.id for m in stock.evidence] == case["arms"]["compression"],
            "Complete stock pool fails delivery parity",
        )
        return history, pool
    raise ValueError("The verified same-question or same-family source could not be recovered")


def timestamp(value):
    for style in ("%Y/%m/%d (%a) %H:%M", "%I:%M %p on %d %B, %Y"):
        try:
            return datetime.strptime(value, style)
        except ValueError:
            continue
    if value:
        return datetime.fromisoformat(value).replace(tzinfo=None)
    return None


def chronological_orders(base, reviewed, messages):
    """Enumerate only interleavings permitted by both source lists and known timestamps."""
    words = set(base) | set(reviewed)
    if all(k.startswith("D") and ":" in k for k in words):
        def coords(k):
            return tuple(map(int, k.removeprefix("D").split(":")))

        doc = sorted(words, key=coords)
        require([i for i in doc if i in base] == base
                and [i for i in doc if i in reviewed] == reviewed,
                "Dialogue ordinals contradict the archived order")
        yield doc
        return
    stamps = {i: timestamp(messages[i]["timestamp"]) for i in words}
    real = all(v is not None for v in stamps.values())

    def step(left, right, seq):
        if not left and not right:
            yield seq
            return
        next_opts = set()
        if left and (not right or left[0] == right[0] or left[0] not in right):
            next_opts.add(left[0])
        if right and (not left or right[0] == left[0] or right[0] not in left):
            next_opts.add(right[0])
        if real:
            earliest = min(stamps[k] for k in set(left) | set(right))
            next_opts = {k for k in next_opts if stamps[k] == earliest}
        for k in sorted(next_opts):
            yield from step(
                left[1:] if left and left[0] == k else left,
                right[1:] if right and right[0] == k else right,
                [*seq, k],
            )

    yield from step(base, reviewed, [])


def exact_options(tok, case, base, witness, native_order, frozen_request, receipts):
    orders = [native_order] if native_order is not None else chronological_orders(
        base, witness, case["messages"]
    )
    counts = set()
    shapes = set()
    order_count = 0
    only = None
    for order in orders:
        require(set(order) == set(base) | set(witness), "An original changed in the merge")
        req = frozen_request | {"input": prompt(case, order)}
        k = sha(encode(req))
        n = len(tok.encode(formatted(req), add_special_tokens=False).ids)
        counts.add(n)
        chars = stock_size(Message(**case["question"]), case["messages"], order)
        nbytes = len(req["input"].encode())
        shapes.add((chars, nbytes))
        order_count += 1
        if order_count == 1:
            only = {
                "request": req, "request_sha256": k, "original_ids": order,
                "archive_reuse": receipts.get(k, []),
                "stock_serializer_chars": chars,
                "answering_input_bytes": nbytes,
                "above_stock_prompt_byte_guard": nbytes > MAX_PROMPT_BYTES,
            }
        else:
            only = None
    require(bool(counts), "No order agrees with the authorized source records")
    require(len(shapes) == 1, "Message order unexpectedly changed the envelope size")
    chars, nbytes = shapes.pop()
    return {
        "input_tokens_min": min(counts), "input_tokens_max": max(counts),
        "verified_order_count": order_count, "exact_request": only,
        "stock_serializer_chars": chars, "answering_input_bytes": nbytes,
    }


def main():
    OUT.mkdir(exist_ok=True)
    tok, model, counts, requests, slots, cases = measure_model()
    trace = read(ROOT / "iteration60/trace-ledger.json")
    by_case = {r["id"]: r for r in trace["cases"]}
    scope = archive_scope(trace)
    ledger = read(ROOT / "iteration59/case-diagnostics.json")
    selected = [
        r for r in ledger["cases"] if r["diagnosis"] == "confirmed"
        and (r["cause"] in TRACEABLE or r["review_ordinal"] in (48, 162))
    ]
    require(len(selected) == 26, "Confirmed discovery-to-delivery cohort differs")
    roster = []
    from iteration61_replay import approved_requests
    _, _, reusable = approved_requests()
    kyoto = ROOT / "iteration62/kyoto-verification.json"
    kyoto_info = read(kyoto)
    kyoto_key = kyoto_info["verified_reservation"]["request_sha256"]
    kpath = kyoto.parent / "verification-answers" / f"{kyoto_key}.json"
    require(digest(kpath) == kyoto_info["receipt_sha256"], "Kyoto receipt differs")
    reusable.setdefault(kyoto_key, []).append((62, kpath, kyoto_info["receipt_sha256"]))
    archived_receipts = {
        k: [{"iteration": i, "file": p.as_posix(), "sha256": h} for i, p, h in r]
        for k, r in reusable.items()
    }

    for row in selected:
        identity = row["id"]
        source = by_case[identity]
        case = cases[identity]
        before = case["arms"]["compression"]
        schedule_for_case = dict(slots[identity])
        k = schedule_for_case["compression"]
        stock_tokens = counts[k]
        require(row["compression"]["input_tokens"] == stock_tokens, "Stock token receipt differs")
        pool = full_pool(row, case, source, scope)
        messages = row["full_originals_for_primary_comparison"].copy()
        if pool:
            history, found = pool
            messages |= {m.id: vars(m) for m in history}
        stock_case = case | {"messages": messages}
        witness = list(case["arms"]["necessary"])
        if row["review_ordinal"] == 258:
            # Later recovery added many topic neighbours. The actual hairstyle turn is the
            # relevant fact; Dev's identity is already established in the stock context.
            witness = ["12d155d0abcc75374784c08061d6cdfa"]
        for mid in row["reviewed_support_missing_ids"]:
            if mid not in witness:
                witness.append(mid)
        for i in list(witness):
            parent = messages[i]["reply_to"]
            while parent and parent not in before and parent not in witness:
                require(parent in messages, "Mandatory reply is outside available scoped originals")
                witness.insert(witness.index(i), parent)
                parent = messages[parent]["reply_to"]
        union = set(before) | set(witness)
        known_order = [m.id for m in history if m.id in union] if pool else None
        plus = exact_options(tok, stock_case, before, witness, known_order, requests[k],
                             archived_receipts)
        full = None
        if pool:
            order = sorted(found.keys(), key=lambda j: found[j].sequence)
            full = exact_options(tok, stock_case, [], order, order, requests[k], archived_receipts)
        roster.append({
            "case": identity, "review": row["review_ordinal"], "dataset": row["dataset"],
            "question": row["question"], "answer_need": row["review_note"],
            "stock_actual_api_input_tokens": stock_tokens,
            "no_history_actual_api_input_tokens": counts[schedule_for_case["no_memory"]],
            "available_input_headroom": model["maximum_input_tokens"] - stock_tokens,
            "stock_request_sha256": k, "stock_original_ids": before,
            "missing_needed_or_support_ids": [i for i in witness if i not in before],
            "added_exact_originals": {i: messages[i] for i in witness if i not in before},
            "plus_omissions": plus, "complete_pool": full,
            "full_candidate_count": len(found) if pool else None,
            "support_scope": "Source-reviewed witness and known support only.",
            "stock_answer": row["compression"]["answer"],
        })

    save(OUT / "capacity-ledger.json", {
        "token_accounting": model,
        "source_pins": {"iteration59": digest(ROOT / "iteration59/case-diagnostics.json"),
                        "iteration60": digest(ROOT / "iteration60/trace-ledger.json")},
        "cases": roster,
    })
    print(f"Verified {model['full_request_parity']} exact native-input receipts.")
    for row in roster:
        plus = row["plus_omissions"]
        pool = row["complete_pool"]
        print(row["review"], row["stock_actual_api_input_tokens"], plus["input_tokens_max"],
              plus["verified_order_count"], pool and pool["input_tokens_max"])


if __name__ == "__main__":
    main()
