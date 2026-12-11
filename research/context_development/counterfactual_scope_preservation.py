"""Verify that an active conversation marker can coexist with cross-conversation recall."""

from collections import Counter, defaultdict

from research.context_selection.data import digest, read

from .counterfactual_data import key, literal, write_new
from .counterfactual_request_first import FIT
from .counterfactual_request_scope_data import OUT, joined
from .counterfactual_verified_scale import reason_to_exclude

SUBJECT_FIELDS = ("restaurant_name", "event_name", "dentist_name", "hotel_name", "stylist_name")


def subject(row):
    proof = row["source_check"]
    for slot in SUBJECT_FIELDS:
        values = proof.get(slot)
        if values:
            return max(values, key=lambda v: (len(v), v))
    return None


def compile_views(rows):
    by_service = defaultdict(list)
    for row in rows:
        if row["distinction"] == "confirmation" and subject(row) is not None:
            by_service[row["source_service"]].append(row)
    result, stable = [], []
    for peers in by_service.values():
        for row in peers:
            name = subject(row)
            earlier = row["history"][:-1]
            if any(literal(m["text"], name) and "confirm" in m["text"].casefold()
                   for m in earlier):
                continue
            candidates = [candidate for candidate in peers
                          if candidate["case_id"] != row["case_id"]
                          and candidate["question"]["conversation_id"]
                          != row["question"]["conversation_id"]
                          and not any(literal(m["text"], name) for m in candidate["history"])]
            if not candidates:
                continue
            anchor_id = row["case_id"]
            donor = min(candidates, key=lambda p: key("cross-chat-donor", anchor_id, p["case_id"]))
            text = (
                f"What were the details in the confirmation you sent for {name}?",
                f"Can you pull up the confirmation details about {name}?",
                f"Remind me what you asked me to confirm about {name}.",
            )[int(key("cross-chat-wording", row["case_id"])[:2], 16) % 3]
            family = key("preserve-cross-scope", row["case_id"], donor["case_id"])
            history = joined(row, donor, same_chat=False)
            endpoints = []
            for anchor in (row, donor):
                sid = anchor["question"]["conversation_id"]
                cid = key(family, sid)
                endpoints.append(row | {
                    "case_id": cid, "family": family, "history": history,
                    "question": row["question"] | {
                        "id": cid + "-q", "text": text, "timestamp": "2025-01-01T00:01:00Z",
                        "conversation_id": sid, "reply_to": None,
                    },
                    "source_dialogues": sorted(set(row["source_dialogues"]) | {
                        item for item in donor["source_dialogues"]
                    }),
                    "synthetic": True, "distinction": "explicit_cross_conversation_recall",
                    "verified_distractors": donor["accepted_selections"][0],
                })
            a, b = endpoints
            result.extend(endpoints)
            required = row["accepted_selections"][0]
            stable.append({
                "left": a["case_id"], "right": b["case_id"],
                "type": "same_question_same_evidence_other_active_conversation",
                "became_necessary": [], "became_unnecessary": [], "stable_necessary": required,
                "present_in_both": required, "aligned": [], "mass_delta": 0,
            })
    if any(reason_to_exclude(row) for row in result):
        raise ValueError("Cross-conversation examples failed the reference check")
    return result, stable


def run():
    data = read(FIT / "published-request-fit-receipt.json")
    for split, pin in (("fit", "sha256"), ("development", "development_sha256")):
        source = FIT / f"published-request-{split}.json"
        if digest(source) != data[pin]:
            raise ValueError("Published request source changed")
        rows, pairs = compile_views(read(source)["cases"])
        path = OUT / f"cross-scope-{split}.json"
        write_new(path, {"cases": rows, "pairs": pairs, "answering_calls": 0})
        write_new(path.with_name(path.stem + "-receipt.json"), {
            "sha256": digest(path), "source_sha256": digest(source), "interventions": len(rows),
            "source_services": Counter(r["source_service"] for r in rows), "answering_calls": 0,
        })
        print(split, len(pairs), flush=True)


if __name__ == "__main__":
    run()
