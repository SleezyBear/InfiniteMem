"""Assemble the Iteration 59 answer-driven audit from already completed receipts."""

import csv
import json
import sys
from collections import Counter
from pathlib import Path

from iteration29_run import encode, read, save, sha
from iteration38_run import RUN as RUN38
from iteration38_run import frozen as freeze38
from iteration38_run import schedule as schedule38
from iteration45_run import MAX_PROMPT_BYTES, prompt
from iteration54_run import frozen as freeze54
from iteration54_run import inventory as inventory54
from iteration55_formatting import wire_view
from iteration58_answer_run import inventory as inventory58
from iteration58_answer_run import preflight as preflight58

OUT = Path("outputs/iteration59")
BASE = OUT.parent / "iteration45"
sys.path.insert(0, str(BASE.resolve()))


def require(condition, note):
    if not condition:
        raise ValueError(note)


def good(grade):
    return (
        grade["correctness"] == "correct"
        and grade["completeness"] == "all necessary facts"
        and grade["outdated"] != "yes"
        and grade["grounding"] != "unsupported claims"
    )


def later(rows, model):
    roster = {
        r["id"]: r["iteration45_id"]
        for r in read(OUT.parent / "iteration52/protocol.json")["case_roster"]
        if r["iteration45_id"] in rows
    }
    found = {k: [] for k in rows}
    panel54, pin54, req54, archived54 = freeze54()
    verified54 = inventory54(req54, archived54, panel54, pin54)
    result54 = read(OUT.parent / "iteration54/answer-results.json")
    require(result54["panel"] == pin54, "Iteration 54 grading pin differs")
    slots54 = {(s["id"], s["request_sha256"]): s for s in panel54["calls"]}
    for cid, arms in result54["cases"].items():
        if cid not in roster and cid not in rows:
            continue
        for name, answer in arms.items():
            k = answer["request"]
            require(k in verified54 or k in archived54, "Unverified Iteration 54 answer")
            slot = slots54[cid, k]
            q, originals = wire_view(slot)
            receipt = archived54[k][0] if k in archived54 else read(
                OUT.parent / "iteration54/answers" / f"{k}.json"
            )
            require(receipt["answer"] == answer["answer"], "Iteration 54 answer differs")
            row = rows[roster.get(cid, cid)]
            require(q["question"] == row["question"], "Later question differs")
            found[row["id"]].append({
                "iteration": 54, "arm": name, "receipt": k,
                "answer": answer["answer"], "grade": answer["quality"],
                "grounded": answer["grounding"] == "S" and answer["outdated"] == "N",
                "original_ids": [m["id"] for m in originals],
                "originals": {m["id"]: m for m in originals},
                "format": "original" if "history" in q else
                          "compact_with_attribution" if "verified_speakers_by_turn" in q
                          else "compact",
            })

    panel58, model58, requests58, _ = preflight58()
    require(model == model58, "Iteration 58 model differs")
    verified58 = inventory58(requests58, model)
    result58 = read(OUT.parent / "iteration58/formatting-answer-results.json")
    require(verified58 == result58["receipts"], "Iteration 58 receipts differ")
    source58 = {c["request_sha256"]: c for c in panel58["candidates"]}
    for item in result58["slots"]:
        cid = item["case"]
        if cid not in roster and cid not in rows:
            continue
        row = rows[roster.get(cid, cid)]
        for name, iteration in (("refined", 58), ("iteration55", 55)):
            answer = item["results"][name]
            probe = source58[item["results"]["refined"]["request_sha256"]]
            compact_slot = slots54[cid, probe["controls"]["iteration53_compact"]]
            _, originals = wire_view(compact_slot)
            found[row["id"]].append({
                "iteration": iteration, "arm": item["stratum"] + "/" + name,
                "receipt": answer["request_sha256"],
                "answer": answer["answer"], "grade": answer["quality"],
                "grounded": answer["grounding"] == "S" and answer["outdated"] == "N",
                "original_ids": [m["id"] for m in originals],
                "originals": {m["id"]: m for m in originals},
                "format": name,
            })

    inputs38, _, pin38 = freeze38()
    complete38 = read(RUN38 / "complete.json")
    graded38 = read(RUN38 / "graded-results.json")
    require(
        complete38["protocol"] == pin38
        and graded38["complete_sha256"] == sha((RUN38 / "complete.json").read_bytes()),
        "Iteration 38 completion differs",
    )
    by_id = {case["id"]: case for case in inputs38}
    grades = {g["id"]: g["conditions"] for g in graded38["rows"]}
    by_q = {r["question"]: r for r in rows.values()}
    requests38 = schedule38(inputs38, model["instance"])
    for key, text in requests38.items():
        for use in text["uses"]:
            case = by_id[use["case"]]
            row = by_q.get(case["question"]["text"])
            if not row:
                continue
            expected = row["conditions"]["compression"]
            if case["arms"]["compression"] != expected["supplied_original_ids"]:
                continue
            # A question match alone is insufficient. Verify same original records and settings.
            require(
                all(case["messages"][i] == row["original_messages"][i]
                    for i in case["arms"]["compression"]),
                "Iteration 38 shared originals differ",
            )
            path = RUN38 / f"{key}.json"
            require(sha(path.read_bytes()) == complete38["receipts"][key],
                    "Iteration 38 receipt differs")
            answer = read(path)
            g = grades[case["id"]][use["arm"]]
            require(
                sha(encode(answer["answer"])) == g["answer_sha256"]
                or sha(answer["answer"].encode()) == g["answer_sha256"],
                "Iteration 38 grade does not match answer",
            )
            originals = case["arms"][use["arm"]]
            found[row["id"]].append({
                "iteration": 38, "arm": use["arm"], "receipt": key,
                "answer": answer["answer"], "grade": "C" if g["verdict"] == "complete" else
                g["verdict"],
                "grounded": g["grounded"] and not (g["unsupported"] or g["outdated"]),
                "original_ids": originals,
                "originals": {i: case["messages"][i] for i in originals},
                "format": "original",
            })
    return found


def needs(r):
    grade = r["conditions"]["compression"]["grade"]
    if grade["self_contained"]:
        return "self_contained"
    if "abstention" in r["question_type"].lower():
        return "insufficient_history_answer_or_qualified_abstention"
    if r["question_type"] in {"insufficient", "uncertain", "clarification"}:
        return "qualified_answer_or_clarification"
    if r["question_type"] in {"preference_evidence", "accepted_proposal"}:
        return "history_for_personalization_generic_answer_possible"
    return "history_required_for_archived_target"


def diagnostic(r, review, followups):
    c = r["conditions"]["compression"]
    ordinal = c["grade"]["blind_question"]
    held = c["supplied_original_ids"]
    failure = r["compression_failure"]
    adv = {}
    for name, a in r["conditions"].items():
        if name != "compression" and good(a["grade"]):
            grade = a["grade"]
            adv[name] = {
                "request": a["request_sha256"], "answer": a["answer"],
                "grounding_archive": grade["grounding"],
                "same_request": a["request_sha256"] == c["request_sha256"],
                "original_ids": a["supplied_original_ids"],
            }
    for a in followups:
        a["same_ordered_originals_as_compression"] = held == a["original_ids"]
        a["same_request_as_compression"] = c["request_sha256"] == a["receipt"]
        a["differences"] = {
            "added": [i for i in a["original_ids"] if i not in held],
            "removed": [i for i in held if i not in a["original_ids"]],
        }
    exact_review = [a for a in followups if a["same_request_as_compression"]
                    and a["grade"] == "C" and a["grounded"]]
    category, cause, comparator, note = review if review else (None, None, None, None)
    witness = None
    if category == "confirmed":
        if comparator == "i54_C":
            matches = [a for a in followups if a["iteration"] == 54 and a["arm"] == "C"]
            require(len(matches) == 1 and matches[0]["grounded"] and matches[0]["grade"] == "C",
                    "No verified later witness")
            rendering = [a for a in followups if a["iteration"] == 54 and a["arm"] == "B"]
            require(len(rendering) == 1 and rendering[0]["same_ordered_originals_as_compression"]
                    and rendering[0]["grade"] == "W", "Formatting control differs")
            witness = matches[0] | {"holding_format_fixed_control": rendering[0]["receipt"]}
        else:
            # A source-reviewed diagnosis can accept a grounded opening fact plus a conditional
            # recommendation and exclude claims that failed the frozen answer rubric.
            require(comparator in adv, f"Missing qualifying alternate {r['question']}")
            a = adv[comparator]
            require(not a["same_request"], "Identical request cannot establish a context effect")
            witness = {
                "iteration": 45, "arm": comparator, "receipt": a["request"],
                "answer": a["answer"], "original_ids": a["original_ids"],
                "grounded_by_iteration59_source_review": True,
            }
        original_ids = witness["original_ids"]
        added = [i for i in original_ids if i not in held]
        removed = [i for i in held if i not in original_ids]
        stages = {item["id"]: item["found"] for item in failure["omitted_reference_originals"]}
        witness = witness | {
            "added": added, "removed": removed,
            "added_exact_discovery": {i: stages.get(i) for i in added},
            "shared_in_order": [i for i in original_ids if i in held],
            "holding_other_originals_fixed": not removed and bool(added),
            "group_observations": failure["omitted_registered_groups"],
        }
        if cause in {"omitted_direct", "omitted_support", "omitted_update",
                     "omitted_constraint"}:
            require(any(stages.get(i) is True for i in added), "Packing attribution unverified")
        if cause == "context_reduction":
            require(not added and bool(removed), "Removal-only comparison differs")

    grounded = good(c["grade"]) and c["grade"]["grounding"] == "supported"
    if category == "defect" and exact_review:
        sufficient, appropriate = "yes", "yes"
    elif category == "defect" and cause == "speaker_reference" and ordinal == 233:
        sufficient, appropriate = "undetermined_under_corrected_reference", "review_source_target"
    elif category == "defect":
        sufficient, appropriate = "against_source_not_registered_target", "review_source_target"
    elif category == "confirmed":
        if cause == "context_reduction":
            sufficient, appropriate = "yes_for_qualified_answer", "demonstrably_less_effective"
        elif cause in {"multiple_context_changes", "source_priority_with_equivalent"}:
            sufficient, appropriate = "yes_for_qualified_answer", "demonstrably_less_effective"
        else:
            sufficient, appropriate = "missing_verified_material", "insufficient_for_full_answer"
    elif category == "possible":
        sufficient, appropriate = "possible_missing_material", "undetermined"
    elif category == "model":
        sufficient, appropriate = "yes", "no_demonstrated_context_defect"
    elif category == "unresolved":
        sufficient, appropriate = "undetermined", "undetermined"
    elif grounded or exact_review:
        sufficient, appropriate = "yes", "yes"
    else:
        sufficient, appropriate = "undetermined", "undetermined"
    background = set(r["conditions"]["background"]["background_ids"]) - set(c["background_ids"])
    support = sorted(set(r["conditions"]["background"]["support_ids"]) - set(c["support_ids"]))
    relevant = {i for a in r["conditions"].values() for i in a["supplied_original_ids"]}
    if witness:
        relevant.update(witness["original_ids"])
    messages = {k: r["original_messages"][k] for k in relevant if k in r["original_messages"]}
    if witness and witness["iteration"] == 54:
        messages.update(witness["originals"])
    for a in followups:
        a.pop("originals", None)
    return {
        "id": r["id"], "review_ordinal": ordinal,
        "dataset": r["dataset"], "family": r["family"], "question": r["question"],
        "history_need": needs(r), "reference": r["reference"]["expected"],
        "reference_scope": r["reference_method"],
        "sufficiency": sufficient, "appropriateness": appropriate,
        "ideal_context": "not_established",
        "reviewed_background_missing_ids": sorted(background),
        "reviewed_support_missing_ids": support,
        "recorded_broken_dependencies": c["broken_dependencies"],
        "temporal_review": r["temporal_review"],
        "compression": c,
        "other_archived_answers": {
            name: {field: a[field] for field in ("answer", "grade", "request_sha256",
                                                  "supplied_original_ids")}
            for name, a in r["conditions"].items() if name != "compression"
        },
        "archived_failure": failure,
        "diagnosis": category, "cause": cause, "review_note": note,
        "comparison_candidates": adv, "later_comparisons": followups,
        "verified_recovery": witness, "full_originals_for_primary_comparison": messages,
    }


def prepare_panel(rows, cases, requests):
    # Each baseline is the exact existing necessary-reference request. Keep originals and
    # request settings intact. Add only source-verified identity, using reviewed source roles.
    # This is a diagnostic annotation to an answering input, never an operational feature.
    proposed = []
    by_n = {r["review_ordinal"]: r for r in rows}
    probes = read(OUT.parent / "iteration58/proposed-answer-panel.json")["candidates"]
    for n, name in ((180, "Koki"), (213, "Yusaku"), (194, None), (6, None)):
        row = by_n[n]
        case = cases[row["id"]]
        ref_ids = case["arms"]["necessary"]
        k = row["verified_recovery"]
        require(k is None and len(ref_ids) == (2 if n == 6 else 1), "Control scope differs")
        request = requests[row["id"], "necessary"]
        key = sha(encode(request))
        base = prompt(case, ref_ids)
        require(request["input"] == base, "Baseline prompt differs")
        if name:
            doc = json.loads(base)
            conversation = doc["history"][0]["conversation_id"]
            require(doc["history"][0]["role"] == "user", "Expected a source-verified user turn")
            matching_speaker_probe = next(
                p for p in probes
                if p["stratum"] == "inline_verified_speaker"
                and any(x["conversation_id"] == conversation for x in p["source_trace"].values())
                and any(
                    m.get("verified speaker") == name and m["role"] == "user"
                    for block in json.loads(p["request"]["input"])["history"]
                    for m in block["messages"]
                )
            )
            doc["history"][0]["verified speaker"] = name
            payload = json.dumps(doc, ensure_ascii=False, separators=(",", ":"))
            change = "Add only the verified speaker field to the existing original."
            identity_witness = matching_speaker_probe["request_sha256"]
            selected = ref_ids
        elif n == 194:
            earlier = "D1:1"
            require(case["messages"][earlier]["role"] == case["messages"][ref_ids[0]]["role"]
                    == "speaker:Nate", "Name witness differs")
            selected = [earlier, *ref_ids]
            payload = prompt(case, selected)
            change = "Add Nate's earlier greeting to Joanna before his existing 'Hey Jo' turn."
            identity_witness = earlier
        else:
            paraphrases = ["1e4e55153db087b54d27cad5b966b934",
                           "21e1c957716a80c76202358ca1d549ac"]
            selected = [i for i in case["arms"]["production"] if i in ref_ids + paraphrases]
            require(len(selected) == 4 and [i for i in selected if i in ref_ids] == ref_ids,
                    "Travel chronology differs")
            payload = prompt(case, selected)
            change = "Add only the two immediate assistant reflections to the firsthand turns."
            identity_witness = None
        new = request | {"input": payload}
        new_key = sha(encode(new))
        require(new not in requests.values() and len(new["input"]) <= 6000
                and len(new["input"].encode()) <= MAX_PROMPT_BYTES, "Panel cap or identity differs")
        proposed.append({
            "case": row["id"], "question": row["question"], "review_ordinal": n,
            "baseline_receipt": key, "original_ids": selected,
            "change": change, "identity_witness": identity_witness,
            "request": new, "request_sha256": new_key,
        })
    return {"status": "proposed_only", "new_calls": len(proposed), "cases": proposed}


def main():
    from finalize_analysis import verified

    cases, _, _, mapping, proof = verified()
    original = read(BASE / "case-results.json")
    rows = {r["id"]: r for r in original["cases"]}
    require(proof["questions"] == len(rows) == 258, "Iteration 45 scope differs")
    require(all(rows[i["case"]]["conditions"][arm]["request_sha256"] == i["request"]
                for i in mapping.values() for arm in i["arms"]), "Answer join differs")
    with (OUT / "review.tsv").open(encoding="utf-8-sig", newline="") as f:
        reviews = {int(n): (cat, cause, arm, note)
                   for n, cat, cause, arm, note in csv.reader(f, delimiter="\t")}
    require(
        set(reviews) == {r["conditions"]["compression"]["grade"]["blind_question"]
                         for r in rows.values() if r["compression_failure"]},
        "Failure review does not cover all frozen failures",
    )
    followup = later(rows, proof["model"])
    all_rows = sorted(
        (diagnostic(r, reviews.get(r["conditions"]["compression"]["grade"]["blind_question"]),
                    followup[r["id"]]) for r in rows.values()),
        key=lambda r: r["review_ordinal"],
    )
    counts = {
        "questions": len(all_rows), "failures": len(reviews),
        "classification": Counter(r["diagnosis"] for r in all_rows if r["diagnosis"]),
        "confirmed_causes": Counter(r["cause"] for r in all_rows if r["diagnosis"] == "confirmed"),
        "sufficiency": Counter(r["sufficiency"] for r in all_rows),
        "appropriateness": Counter(r["appropriateness"] for r in all_rows),
        "jointly_sufficient_and_appropriate": sum(
            r["sufficiency"] == r["appropriateness"] == "yes" for r in all_rows
        ),
        "need": Counter(r["history_need"] for r in all_rows),
        "later_exact_answer_support": sum(
            any(a["same_request_as_compression"] and a["grade"] == "C" and a["grounded"]
                for a in r["later_comparisons"]) for r in all_rows
        ),
    }
    from iteration45_run import schedule
    requests, groups = schedule(cases, proof["model"]["instance"])
    req = {
        (i, arm): requests[key] for i, pairs in groups.items() for arm, key in pairs
    }
    panel = prepare_panel(all_rows, {c["id"]: c for c in cases}, req)
    pins = {p.as_posix(): sha(p.read_bytes()) for p in (
        BASE / "case-results.json", OUT / "review.tsv", Path(__file__),
        OUT.parent / "iteration38/answers/graded-results.json",
        OUT.parent / "iteration54/answer-results.json",
        OUT.parent / "iteration58/formatting-answer-results.json",
    )}
    save(OUT / "case-diagnostics.json", {
        "integrity": proof, "analysis_inputs": pins, "summary": counts, "cases": all_rows,
    })
    save(OUT / "summary.json", counts)
    save(OUT / "proposed-answer-panel.json", panel)
    print(counts)


if __name__ == "__main__":
    main()

