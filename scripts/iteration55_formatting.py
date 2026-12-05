"""Compare frozen answering requests and prepare formatting-only follow-up calls."""

from collections import Counter
from pathlib import Path

from iteration29_run import encode, save, sha
from iteration53 import tokenizer
from iteration53_wire import BYTE_CAP, CAP, compact, rehydrate
from iteration54_run import frozen

from llm_memory_lab.iteration8 import digest, read
from llm_memory_lab.iteration10 import require

OUT = Path("outputs/iteration55")
P54 = OUT.parent / "iteration54"
GRADES = ("quality", "grounding", "attribution", "outdated")
OVERLOOKED = {
    "04cd41dd25019bf6da16bc02": "Mia's favourite character",
    "2491616d1e874a09acb4e35e": "Koki's favourite player",
    "52a33f296dc657874e144372": "Keiko's hobbies",
    "e55484302c87a1634c09c8d7": "Keiko's Thailand plan",
    "f76ff0838704e652feb609c0": "Watanabe's ramen",
}
POSITIVE = {
    "876bd8daab9e92a3da7bd9e6": "Yusaku's authors",
    "24df655211a0932a1b228749": "Ethan's favourite champion",
}
FULL_REPLACEMENTS = {
    "24df655211a0932a1b228749": "Adds that Ethan no longer plays. The favourite is unchanged.",
    "e55484302c87a1634c09c8d7": "Turns assistant sightseeing suggestions into Keiko's plans.",
    "f6dfde0c3305a5cd855ad41d": "Adds personal preferences beyond the supported occupation.",
    "f76ff0838704e652feb609c0": "Substitutes Ankimo for Jiro despite the same original text.",
    "52a33f296dc657874e144372": "Selects climbing over the original's stated third hobby.",
}


def wire_view(slot):
    import json

    content = json.loads(slot["request"]["input"])
    if "history" in content:
        return content, content["history"]
    return content, [vars(m) for m in rehydrate(content, slot["trace_sidecar"])]


def object_format(original):
    named = []
    for seq, conversation, stamp, role, text, *reply in original["messages"]:
        message = {
            "turn": seq,
            "conversation": conversation,
            "timestamp_index": stamp,
            "role": role,
            "text": text,
        }
        if reply:
            message["reply_to"] = reply[0]
        named.append(message)
    return {k: v for k, v in original.items() if k != "columns"} | {"messages": named}


def inline_format(original):
    speakers = {
        i: name for name, rows in original["verified_speakers_by_turn"].items() for i in rows
    }
    columns = [*original["columns"][:4], "verified speaker", *original["columns"][4:]]
    messages = [row[:4] + [speakers.get(row[0])] + row[4:] for row in original["messages"]]
    return {k: v for k, v in original.items() if k != "verified_speakers_by_turn"} | {
        "columns": columns,
        "messages": messages,
    }


def run():
    OUT.mkdir(exist_ok=True)
    old_panel, pin, requests, archived = frozen()
    report = read(P54 / "answer-results.json")
    completed = read(P54 / "answers/complete.json")
    require(report["panel"] == pin == completed["panel_sha256"], "Answer provenance differs")
    for req, hash_value in completed["receipts"].items():
        require(digest(P54 / "answers" / f"{req}.json") == hash_value, "Receipt differs")
    slots = {(r["id"], r["request_sha256"]): r for r in old_panel["calls"]}
    comparisons = []
    shape_checks = Counter()
    for name, comparison in report["comparisons"].items():
        for case, acard, bcard in comparison["pairs"]:
            answers = {item["card"]: item for item in report["cases"][case].values()}
            a, b = answers[acard], answers[bcard]
            left = slots[case, a["request"]]
            right = slots[case, b["request"]]
            ldoc, lmsg = wire_view(left)
            rdoc, rmsg = wire_view(right)
            originals_equal = lmsg == rmsg
            range_a = len({m["conversation_id"] for m in lmsg})
            range_b = len({m["conversation_id"] for m in rmsg})
            if name != "recovery":
                require(originals_equal, f"Formatting pair changed originals: {case}")
            if name == "attribution":
                require(
                    {k: v for k, v in rdoc.items() if k != "verified_speakers_by_turn"} == ldoc,
                    "Speaker attribution changed other fields",
                )
            shape_checks[name] += 1
            if not any(a[k] != b[k] for k in GRADES):
                continue
            comparisons.append(
                {
                    "case": case,
                    "question": ldoc["question"],
                    "comparison": name,
                    "old": a,
                    "new": b,
                    "originals_equal": originals_equal,
                    "original_count": [len(lmsg), len(rmsg)],
                    "conversation_count": [range_a, range_b],
                    "speaker_map_only_change": name == "attribution",
                    "inline_role_to_positional_role": "history" in ldoc and "messages" in rdoc,
                    "clock_values_unchanged": [m["timestamp"] for m in lmsg]
                    == [m["timestamp"] for m in rmsg],
                    "note": FULL_REPLACEMENTS.get(case)
                    if name == "same_originals"
                    else (
                        "Different delivered originals. Not a format-only comparison."
                        if name == "recovery"
                        else "Same underlying content. A correct fact can still be assigned to an "
                        "unnamed speaker, and verified identity does not disambiguate an episode."
                    ),
                }
            )
    cases = report["cases"]
    missed = {}
    for case in OVERLOOKED:
        arms = cases[case]
        named = arms["compact necessary reference with attribution"]
        short = arms["compact necessary reference"]
        stock = arms["A / archived Compression"]
        doc, original = wire_view(slots[case, named["request"]])
        short_doc, _ = wire_view(slots[case, short["request"]])
        full, _ = wire_view(slots[case, stock["request"]])
        names = {nm for nm in doc["verified_speakers_by_turn"]}
        missed[case] = {
            "question": doc["question"],
            "named": named,
            "short_unattributed": short,
            "stock": stock,
            "exact_named_payload": doc,
            "exact_unnamed_payload": short_doc,
            "original": original,
            "stock_turns_naming_speaker": [
                msg
                for msg in full["history"]
                if any(n.casefold() in msg["text"].casefold() for n in names)
            ],
        }
    save(
        OUT / "serialization-audit.json",
        {
            "panel_sha256": pin,
            "answer_sha256": digest(P54 / "answer-results.json"),
            "shape_checks": shape_checks,
            "changed_pairs": comparisons,
            "overlooked_names": missed,
        },
    )

    scorer = tokenizer()
    proposals = []
    for mode, ids, placement, transform in (
        (
            "labeled_compact_messages",
            FULL_REPLACEMENTS,
            "B / compact same Compression memory",
            object_format,
        ),
        (
            "inline_verified_speaker",
            OVERLOOKED | POSITIVE,
            "compact necessary reference with attribution",
            inline_format,
        ),
    ):
        for case in ids:
            base = cases[case][placement]
            slot = slots[case, base["request"]]
            doc, originals = wire_view(slot)
            alternative = transform(doc)
            payload = compact(alternative)
            if mode == "labeled_compact_messages":
                restored = [m["text"] for m in alternative["messages"]]
            else:
                restored = [row[5] for row in alternative["messages"]]
            require(restored == [m["text"] for m in originals], "Formatting changed original text")
            request = slot["request"] | {"input": payload}
            request_id = sha(encode(request))
            legacy = next(
                item
                for name, item in cases[case].items()
                if name
                == (
                    "A / archived Compression"
                    if mode == "labeled_compact_messages"
                    else "archived necessary reference"
                )
            )
            stock_slot = slots[case, legacy["request"]]
            tokens = [
                len(scorer.encode(text, add_special_tokens=False).ids)
                for text in (stock_slot["request"]["input"], slot["request"]["input"], payload)
            ]
            proposals.append(
                {
                    "case": case,
                    "variant": mode,
                    "request": request,
                    "sha256": request_id,
                    "reuse_control_request_sha256": base["request"],
                    "original_stock_request_sha256": legacy["request"],
                    "trace_sidecar": slot["trace_sidecar"],
                    "chars": len(payload),
                    "utf8_bytes": len(payload.encode()),
                    "proxy_minilm_tokens_stock_control_proposal": tokens,
                    "eligible": len(payload) <= CAP and len(payload.encode()) <= BYTE_CAP,
                    "matches_prior_request": request_id in requests,
                }
            )
    count = len(
        {r["sha256"] for r in proposals if r["eligible"] and not r["matches_prior_request"]}
    )
    save(
        OUT / "proposed-answer-panel.json",
        {
            "status": "prepared_not_authorized_to_run",
            "prior_panel_sha256": pin,
            "new_requests": count,
            "eligible_slots": sum(r["eligible"] for r in proposals),
            "candidates": proposals,
            "method": "Hold original text, order, timestamps, source links and generation settings "
            "fixed. Reuse exact Iteration 54 controls. Grade blinded before comparing.",
        },
    )
    print(f"Prepared {count} new requests without executing inference.", flush=True)


if __name__ == "__main__":
    run()
