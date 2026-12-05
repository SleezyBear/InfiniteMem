"""Audit the fixed Iteration 45 delivery and prepare answer calls without sending them."""

from collections import Counter
from graphlib import TopologicalSorter
from time import perf_counter

from iteration29_run import ANSWER, ANSWER_LIMIT, SETTINGS, encode, save, sha
from iteration45_run import prompt
from iteration53 import O45, O52, OUT, historical_cases, key, q45_records, tokenizer
from iteration53_evidence import read_corrected
from iteration53_wire import Wire, compact, payload_cost, rehydrate, unit_parents

from llm_memory_lab.iteration8 import digest, read
from llm_memory_lab.iteration10 import require
from llm_memory_lab.memory import Source, _serialize
from llm_memory_lab.store import Message


def pool45(case, archive_order=None):
    sorter = TopologicalSorter()
    for ids in case["arms"].values():
        for i, mid in enumerate(ids):
            sorter.add(mid, *ids[i - 1 : i] if i else ())
    ids = archive_order if archive_order is not None else list(sorter.static_order())
    return {mid: Source(i, Message(**case["messages"][mid])) for i, mid in enumerate(ids, 1)}


def prompt_record(model, supplied):
    return SETTINGS | {
        "model": model["instance"],
        "system_prompt": ANSWER,
        "max_output_tokens": ANSWER_LIMIT,
        "input": supplied,
    }


def archive_audit():
    inputs, ledger = q45_records()
    qwen = read(O45 / "answers/run.json")["model"]
    archived = read(O45 / "answers/verification.json")["receipt_sha256"]
    roster = read(O52 / "protocol.json")["case_roster"]
    indexed = {r["iteration45_id"]: r for r in roster if r["iteration45_id"] is not None}
    attribution = read(O52 / "attribution-strata.json")["disagreements"]
    local, _ = historical_cases(roster)
    natural = {c["iteration45_id"]: c for c in roster if c["iteration45_id"] and key(c) in local}
    examined, pending = [], []
    corrections = read(OUT / "evidence-correction.json")["receipts"]
    scope = read(OUT / "attribution-scope-correction.json")
    proxy = tokenizer()

    def task(case_id, condition, supplied, sidecar=None):
        request = prompt_record(qwen, supplied)
        identity = sha(encode(request))
        reuse = None
        if identity in archived:
            path = O45 / "answers" / f"{identity}.json"
            require(digest(path) == archived[identity], "Archived answering receipt changed")
            reuse = {"path": path.as_posix(), "sha256": archived[identity]}
        pending.append(
            {
                "id": case_id,
                "condition": condition,
                "request": request,
                "request_sha256": identity,
                "existing_response": reuse,
                "trace_sidecar": sidecar,
            }
        )

    for case_id, case in inputs.items():
        q = Message(**case["question"])
        row = ledger[case_id]
        pool = pool45(case)
        original = case["arms"]["compression"]
        same = {mid: pool[mid] for mid in original}
        only = Wire(q, same)
        begin = perf_counter()
        old = _serialize(q, same)[1]
        old_ms = (perf_counter() - begin) * 1000
        require(len(old) == case["serialized_chars"]["compression"], "Original A changed")
        begin = perf_counter()
        minimal, trace = only.render(original)
        supplied_b = compact(minimal)
        b_ms = (perf_counter() - begin) * 1000
        require(
            rehydrate(minimal, trace) == [pool[k].message for k in original],
            "Lossless A/B originals differ",
        )
        actual_prompt = prompt(case, original)
        v = row["conditions"]["compression"]
        require(
            sha(encode(prompt_record(qwen, actual_prompt))) == v["request_sha256"],
            "Archived Qwen request hash differs",
        )
        item = {
            "id": case_id,
            "dataset": row["dataset"],
            "origin": row["origin"],
            "history": row["history_messages"],
            "question": q.text,
            "a_chars": len(old),
            "b_chars": len(supplied_b),
            "a_bytes": len(old.encode()),
            "b_bytes": len(supplied_b.encode()),
            "a_reference_prompt_chars": len(actual_prompt),
            "proxy_a_tokens": len(proxy.encode(actual_prompt, add_special_tokens=False).ids),
            "proxy_b_tokens": len(proxy.encode(supplied_b, add_special_tokens=False).ids),
            "qwen_a_tokens": v["input_tokens"],
            "partition": payload_cost(q, same),
            "a_serialize_ms": old_ms,
            "b_serialize_ms": b_ms,
            "trace_map_bytes": len(compact(trace).encode()),
        }
        if case_id in attribution:
            reg = indexed[case_id]
            proof = read(O52 / "cases" / f"{reg['id']}.json")["forensic"]
            verified = {k: s["speaker"] for k, s in proof["originals"].items() if s["speaker"]}
            attribution_wire = Wire(q, pool, verified)
            short = case["arms"]["necessary"]
            with_name, name_trace = attribution_wire.render(short, True)
            without, without_trace = attribution_wire.render(short)
            item["attribution_audit"] = {
                "name": proof["participant"],
                "with_name_chars": len(compact(with_name)),
                "without_name_chars": len(compact(without)),
                "restored": bool(with_name.get("verified_speakers_by_turn")),
                "exact_a_b_originals": True,
                "full_pool_available": case_id in natural,
            }
            task(case_id, "A / archived Compression", actual_prompt)
            task(case_id, "B / compact same Compression memory", supplied_b, trace)
            task(case_id, "archived necessary reference", prompt(case, short))
            task(case_id, "compact necessary reference", compact(without), without_trace)
            task(
                case_id,
                "compact necessary reference with attribution",
                compact(with_name),
                name_trace,
            )
        failure = row["compression_failure"] or {}
        if failure.get("primary") == "selection_verified":
            asked = {r["id"] for r in failure["omitted_reference_originals"]} & pool.keys()
            verified_reference = set(case["arms"]["background"])
            union = set(original) | verified_reference
            witness = Wire(q, pool)
            full_a = _serialize(q, {k: pool[k] for k in union})[1]
            reg = natural.get(case_id)
            replay = (
                read_corrected(OUT / "cases" / f"{reg['id']}.json", corrections, scope)
                if reg is not None
                else None
            )
            item["selection_audit"] = {
                "expected": row["reference"]["expected"],
                "found_status": (failure["omitted_reference_originals"]),
                "original_union_chars": len(full_a),
                "compact_union_cost": witness.measure(union),
                "compact_union_fits": witness.fits(union),
                "reference_originals": sorted(asked),
                "full_pool_available": reg is not None,
                "selected_by": {
                    arm: sorted(asked & set(replay["arms"][arm]["original_ids"])) for arm in "CDE"
                }
                if replay
                else None,
                "new_originals": {k: pool[k].message.text for k in sorted(asked)},
                "reference_answer_previously_corrected": (
                    failure["necessary_reference_corrected"]
                    or failure["background_reference_corrected"]
                ),
            }
        examined.append(item)

    # Pick one replay per corpus with a recovered required group. Prefer a known
    # selection failure and then a crowded candidate pool. Keep the rubric offline.
    natural_receipts = [
        read_corrected(OUT / "cases" / f"{case['id']}.json", corrections, scope)
        for case in roster
        if key(case) in local
    ]
    residual = []
    proof = read(O52 / "summary.json")["receipt_sha256"]
    from iteration53 import archived_speakers

    for row in natural_receipts:
        source = local[key(row)]
        q = Message(**source["question"])
        pool = {
            m["id"]: Source(i, Message(**m))
            for i, m in enumerate(source["turns"], 1)
            if m["id"] in source["pool"]
        }
        speakers, _ = archived_speakers(row, None, proof, pool)
        wire = Wire(q, pool, speakers)
        d = row["arms"]["D"]
        delivered = set(d["original_ids"])
        ordered = []
        for mid, fits in row["missing_original_fit"].items():
            if mid in delivered:
                classification = "recovered"
            else:
                parents = unit_parents(mid, pool)
                if parents is None:
                    classification = "unverified_or_unavailable_parent"
                elif wire.fits(delivered | parents | {mid}, bool(d["attribution"])):
                    classification = "fits_after_d_but_omitted"
                elif fits:
                    classification = "fit_with_a_but_displaced_by_prior_candidates"
                else:
                    classification = "does_not_fit_even_with_a"
            ordered.append({"source_id": mid, "classification": classification})
        residual.append({"id": row["id"], "question": row["question"], "originals": ordered})

    save(
        OUT / "remaining-selection-audit.json",
        {
            "cases": residual,
            "counts": dict(Counter(i["classification"] for r in residual for i in r["originals"])),
            "note": "Reviewed omitted message-level evidence in the archived candidate pool. "
            "Session-level groups do not identify an individually necessary turn.",
        },
    )
    for dataset in sorted({r["corpus"] for r in natural_receipts}):
        candidates = [
            r
            for r in natural_receipts
            if r["corpus"] == dataset
            and set(r["arms"]["D"]["groups"]) - set(r["arms"]["A"]["groups"])
        ]
        if not candidates:
            continue
        selection_failures = {r["id"] for r in examined if "selection_audit" in r}
        chosen = max(
            candidates,
            key=lambda r: (
                r["iteration45_id"] in selection_failures,
                r["candidate_count"],
                r["id"],
            ),
        )
        src = local[key(chosen)]
        question = Message(**src["question"])
        sources = {
            m["id"]: Source(i, Message(**m))
            for i, m in enumerate(src["turns"], 1)
            if m["id"] in src["pool"]
        }
        speakers, _ = archived_speakers(chosen, None, proof, sources)
        wire = Wire(question, sources, speakers)
        ids = chosen["arms"]["A"]["original_ids"]
        stock = {
            "question": dict(vars(question)),
            "messages": {k: vars(sources[k].message) for k in ids},
        }
        task(chosen["id"], "A / archived Compression", prompt(stock, ids))
        for arm in "BCDE":
            out = chosen["arms"][arm]
            document, sidecar = wire.render(out["original_ids"], bool(out["attribution"]))
            supplied = compact(document)
            require(sha(supplied.encode()) == out["payload_sha256"], "Selected prompt changed")
            task(chosen["id"], arm, supplied, sidecar)

    new_calls = {r["request_sha256"] for r in pending if r["existing_response"] is None}
    save(
        OUT / "answer-verification-panel.json",
        {
            "status": "prepared_only",
            "model": qwen,
            "unique_new_calls": len(new_calls),
            "question_count": len({r["id"] for r in pending}),
            "condition_slots": len(pending),
            "calls": pending,
            "grading": "Blind to condition. Score correctness, completeness and grounding. Score "
            "attribution and current versus superseded facts with the Iteration 45 rubric. "
            "Report token counts for the exact answering requests.",
        },
    )
    save(
        OUT / "iteration45-audit.json",
        {
            "cases": examined,
            "case_count": len(examined),
            "datasets": dict(Counter(r["dataset"] for r in examined)),
            "tokenizer": "Pinned MiniLM tokenizer only. Qwen tokens are archived A receipts.",
        },
    )


if __name__ == "__main__":
    archive_audit()
