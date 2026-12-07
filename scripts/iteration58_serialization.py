"""Measure serialization and prepare a formatting-only panel without model calls."""

import json
from pathlib import Path

from iteration29_run import encode, save, sha
from iteration53 import O52, archived_speakers, historical_cases, key, tokenizer
from iteration53_report import dist
from iteration53_wire import BYTE_CAP, CAP, Wire, compact
from iteration54_diagnose import materialize
from iteration54_run import frozen
from iteration55_answer_run import finished, preflight
from iteration55_formatting import wire_view
from iteration58 import OUT, P53
from iteration58_wire import check_refined, refined

from llm_memory_lab.iteration8 import digest, read
from llm_memory_lab.iteration10 import require
from llm_memory_lab.memory import _serialize


def sizes(proxy, payload):
    return {
        "characters": len(payload),
        "bytes": len(payload.encode("utf-8")),
        "minilm_tokens": len(proxy.encode(payload, add_special_tokens=False).ids),
        "fits": len(payload) <= CAP and len(payload.encode("utf-8")) <= BYTE_CAP,
    }


def source_trace(originals):
    """Recover opaque source identities from chronological position in the refined history."""
    return {
        str(i): {k: m[k] for k in ("id", "conversation_id", "model", "reply_to")}
        for i, m in enumerate(originals, 1)
    }


def bulk(proxy):
    inventory = read(OUT / "panel-complete.json")
    authorized = read(P53 / "summary.json")["receipts"]
    roster = [r for r in read(O52 / "protocol.json")["case_roster"] if r["id"] in authorized]
    natural, _ = historical_cases(roster)
    speaker_pins = read(O52 / "summary.json")["receipt_sha256"]
    rows = []
    for r in roster:
        cid = r["id"]
        if cid not in inventory["receipts"]:
            continue
        path = OUT / "cases" / f"{cid}.json"
        require(digest(path) == inventory["receipts"][cid], "Packing receipt differs")
        case = read(path)
        _, question, _, pool = materialize(natural[key(r)])
        selected = set(case["baseline"]["original_ids"])
        speakers, _ = archived_speakers(r, None, speaker_pins, pool)
        known = {k: v for k, v in speakers.items() if k in selected}
        originals, source_payload = _serialize(question, {k: pool[k] for k in selected})
        originals = list(map(vars, originals))
        wire = Wire(question, pool)
        compact_payload = compact(wire.render(selected)[0])
        rendered = refined(question.text, originals, known)
        check_refined(rendered, originals, known)
        require(rendered["question"] == question.text, "Question text changed")
        rows.append({
            "case": cid,
            "corpus": r["corpus"],
            "originals": len(originals),
            "attributed_originals": len(known),
            "conversations": len(rendered["history"]),
            "original": sizes(proxy, source_payload),
            "compact": sizes(proxy, compact_payload),
            "refined": sizes(proxy, compact(rendered)),
        })
    require(len(rows) == len(inventory["receipts"]), "Serialization scope differs")
    summary = rollup(rows)
    summary["comparison"] = "Identical Compression-delivered originals in every three-way pair."
    save(OUT / "serialization.json", {"summary": summary, "cases": rows})
    return summary


def rollup(rows):
    return {
        "cases": len(rows),
        "arms": {
            name: {
                **{k: dist([row[name][k] for row in rows])
                   for k in ("characters", "bytes", "minilm_tokens")},
                "fits": sum(row[name]["fits"] for row in rows),
                "total_characters": sum(row[name]["characters"] for row in rows),
                "total_minilm_tokens": sum(row[name]["minilm_tokens"] for row in rows),
            }
            for name in ("original", "compact", "refined")
        },
    }


def answer_panel(proxy):
    plan, model, requests55, controls55 = preflight()
    completed55 = finished(requests55, model)
    complete55_path = Path("outputs/iteration55/formatting-answers/complete.json")
    complete54_path = Path("outputs/iteration54/answers/complete.json")
    require(completed55 == read(complete55_path)["receipts"] and len(completed55) == 12,
            "Prior formatting responses differ")
    panel54, pin54, requests54, archived54 = frozen()
    slots = {(s["id"], s["request_sha256"]): s for s in panel54["calls"]}
    rows = []
    for sample in plan["candidates"]:
        case = sample["case"]
        compact_id = sample["reuse_control_request_sha256"]
        original_id = sample["original_stock_request_sha256"]
        original_req = controls55[original_id]
        base_slot = slots[case, compact_id]
        stock_slot = slots[case, original_id]
        archived_response = archived54.get(original_id)
        stock_doc, stock = wire_view(stock_slot)
        compact_doc, originals = wire_view(base_slot)
        require(stock == originals and stock_doc["question"] == compact_doc["question"],
                "Original evidence differs across answer controls")
        names = {
            int(i): name for name, indexes in compact_doc.get(
                "verified_speakers_by_turn", {}
            ).items() for i in indexes
        }
        speakers = {
            original["id"]: names[msg[0]]
            for msg, original in zip(compact_doc["messages"], originals, strict=True)
            if msg[0] in names
        }
        rendered = refined(compact_doc["question"], originals, speakers)
        rendered_text = compact(rendered)
        check_refined(json.loads(rendered_text), originals, speakers)
        request = base_slot["request"] | {"input": rendered_text}
        request_id = sha(encode(request))
        measurements = {
            "original": sizes(proxy, stock_slot["request"]["input"]),
            "compact": sizes(proxy, base_slot["request"]["input"]),
            "refined": sizes(proxy, rendered_text),
            "iteration55": sizes(proxy, sample["request"]["input"]),
        }
        require(measurements["refined"]["fits"], "Refined panel exceeds the fixed allowance")
        require(request_id not in requests54 and request_id not in requests55,
                "Unexpected identical request already present")
        rows.append({
            "case": case,
            "stratum": sample["variant"],
            "question": compact_doc["question"],
            "request": request,
            "request_sha256": request_id,
            "controls": {
                "original": original_id,
                "iteration53_compact": compact_id,
                "iteration55_verified": sample["sha256"],
            },
            "original_response_receipt_is_archived": archived_response is not None,
            "attributed_turns": len(speakers),
            "original_response_recorded_input_tokens": original_req["stats"]["input_tokens"],
            "source_trace": source_trace(originals),
            "question_source_record": sample["trace_sidecar"]["question"],
            **measurements,
        })
    require(len(rows) == len({r["request_sha256"] for r in rows}) == 12,
            "Expected twelve distinct formatting comparisons")
    summary = rollup(rows)
    save(OUT / "proposed-answer-panel.json", {
        "status": "prepared_not_authorized_to_run",
        "new_qwen_requests": len(rows),
        "unique_questions": len({r["case"] for r in rows}),
        "model": model,
        "prior_panel_sha256": pin54,
        "prior_completion_pins": {
            p.as_posix(): digest(p) for p in (complete54_path, complete55_path)
        },
        "serializer_sha256": digest(Path("scripts/iteration58_wire.py")),
        "summary": summary,
        "grading": "Reuse the existing frozen rubric. Blind condition during grading. "
                   "Compare correctness, completeness, grounding, attribution and outdatedness. "
                   "Reuse original, Iteration 53 compact and approved Iteration 55 receipts "
                   "as exact per-case controls. Record actual Qwen tokens only from receipts.",
        "candidates": rows,
    })
    return summary


if __name__ == "__main__":
    proxy = tokenizer()
    measurements = answer_panel(proxy), bulk(proxy)
    print(json.dumps(measurements, indent=2))
