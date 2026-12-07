"""Join approved answers, source-exact interference pairs and unexecuted proposals."""
from iteration29_run import encode, save, sha
from iteration45_run import MAX_PROMPT_BYTES, prompt
from iteration60_trace import stock_size
from iteration62_answer_run import KEY, OUT, PIN, RUN, inventory, preflight, require
from iteration62_replay import ROOT

from llm_memory_lab.iteration8 import read
from llm_memory_lab.memory import search_terms
from llm_memory_lab.store import Message


def summary(receipt):
    stats = receipt["stats"]
    return {
        "request_sha256": receipt["request_sha256"], "answer": receipt["answer"],
        "input_tokens": stats["input_tokens"], "output_tokens": stats["total_output_tokens"],
        "remote_ms": receipt["remote_ms"], "ttft_seconds": stats.get("time_to_first_token_seconds"),
    }


def run():
    case, model, req, old = preflight()
    hashes = inventory(req, model)
    require(hashes.keys() == {KEY}
            and read(RUN / "complete.json") == {"panel_sha256": PIN, "receipts": hashes},
            "Expected the single completed Kyoto receipt")
    receipt = read(RUN / f"{KEY}.json")
    save(OUT / "kyoto-verification.json", {
        "case": case["id"], "question": case["query"], "receipt_sha256": hashes[KEY],
        "control": summary(old) | {"quality": "partial", "outdated": True,
                                  "reason": "Treats the later choice as additive."},
        "verified_reservation": summary(receipt) | {
            "quality": "complete", "grounding": "supported", "outdated": False,
            "reason": "Kyoto replaces Tokyo, as stated explicitly in the later original.",
        },
        "originals": case["unit_source"], "additional_inference_calls": 1,
    })
    p61 = read(ROOT / "iteration61/verification-results.json")
    prior_pairs = {(r["review_ordinal"], r["variant"]): r for r in p61["pairs"]}
    t60 = {r["review"]: r for r in read(ROOT / "iteration60/trace-ledger.json")["cases"]}
    replay = read(OUT / "tentative-replay.json")
    known_answers = {x for r in p61["pairs"] for x in
                     (r["after"]["receipt"], r["before"]["receipt"])}
    known_answers.update(read(ROOT / "iteration45/answers/verification.json")["receipt_sha256"])
    known_answers.add(KEY)
    worlds = {r["id"]: r for r in read(ROOT / "iteration45/inputs.json")}
    frozen_grades = {
        r["id"]: r["compression"]["request_sha256"]
        for r in read(ROOT / "iteration59/case-diagnostics.json")["cases"]
    }
    audit = []
    proposals = []
    for n, xid, keep, name in (
        (87, "41a193bba67b1f306ca39132fff3cd8f", "11693cd1335efdb9f667191e8a7dcfdd",
         "Restore the business order-tracking turn"),
        (251, "D7:16", "D7:11", "Restore Dave's Boston venue comment"),
    ):
        case = t60[n]
        test = prior_pairs[n, name]
        require(test["added"] == [xid] and not test["removed"], "Single-turn contrast differs")
        supplied = {m["id"]: m for m in case["baseline_positions"]}
        require({xid, keep} <= supplied.keys(), "Turn absent from stock context")
        terms = set(search_terms(case["question"]))
        distractor, direct = (supplied[i] for i in (xid, keep))
        audit.append({
            "case": case["id"], "question": case["question"],
            "single_addition_pair": test,
            "distractor": distractor, "necessary": direct,
            "literal_query_terms_in_distractor": sorted(
                terms.intersection(search_terms(distractor["text"]))
            ),
            "literal_query_terms_in_necessary": sorted(
                terms.intersection(search_terms(direct["text"]))
            ),
            "same_conversation": distractor["conversation_id"] == direct["conversation_id"],
            "exact_historical_admission_route_available": False,
        })
        stock_req = dict(req[KEY])
        original_case = worlds[case["id"]]
        ids = original_case["arms"]["compression"]
        remaining = [i for i in ids if i != xid]
        # Keep the exact stock decoder input shape and settings, only remove the candidate.
        stock_req["input"] = prompt(original_case, remaining)
        payload = stock_req["input"]
        require(all(original_case["messages"][i]["reply_to"] != xid for i in remaining),
                "Deletion would break an explicit reply")
        require(len(payload.encode()) <= MAX_PROMPT_BYTES and stock_size(
            Message(**original_case["question"]), original_case["messages"], remaining
        ) <= 6000, "Deletion exceeded stock envelope")
        proposals.append({
            "case": case["id"], "question": case["question"],
            "reason": "Test whether removing only this turn fixes the full stock context.",
            "request": stock_req, "request_sha256": sha(encode(stock_req)),
            "control_request_sha256": frozen_grades[case["id"]],
            "removed": [xid],
        })
    f = t60[32]
    e = f["exact_replay"]
    ids = ["3958c86c8094332a38eb849546c7f22e", "7d88f701f18a7685448e9e8b1331ad25"]
    stock = {m["id"]: m for m in f["baseline_positions"]}
    element = {
        "older_originals": [stock[i] | {"scores": e["source_scores"][i]} for i in ids],
        "newer_trace": e["targets"]["227bdf9960eea908be2719b925255e74"],
        "paired_results": [r for r in p61["pairs"] if r["review_ordinal"] == 32],
    }
    save(OUT / "interference-audit.json", {"single_additions": audit, "element_financial": element})
    onedrive, = [r for r in replay["cases"] if r["case"] == "971caf2bd7c7291502b8a04b"]
    for condition, row in onedrive["answers"].items():
        if not row["reused"]:
            require(row["fits_answer_byte_guard"], "OneDrive exceeds answer envelope")
            proposals.append({
                "case": onedrive["case"], "question": onedrive["question"], "arm": condition,
                "reason": "Establish the causal answer comparison for the shorter OneDrive offer.",
                "request": row["request"], "request_sha256": row["request_sha256"],
            })
    ids = {r["request_sha256"] for r in proposals}
    require(len(proposals) == len(ids) == 4 and not ids & known_answers,
            "Follow-up counts or reuse identity differ")
    require(all(sha(encode(r["request"])) == r["request_sha256"] for r in proposals),
            "Proposed request differs")
    save(OUT / "proposed-answer-panel.json", {
        "status": "proposed_only_not_authorized_to_run",
        "new_calls": 4,
        "priority": "Two OneDrive calls establish the answer effect of the automatic policy. "
                    "Two removal-only calls test the single sources in the full contexts.",
        "rows": proposals,
    })
    print("Verified Kyoto plus three interference contrasts, prepared four unexecuted requests.")
    for i in audit:
        print(i["case"], i["literal_query_terms_in_distractor"],
              i["literal_query_terms_in_necessary"])


if __name__ == "__main__":
    run()
