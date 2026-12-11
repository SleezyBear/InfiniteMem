"""Teach explicit subject choice under both possible active conversations."""

from collections import defaultdict
from itertools import combinations

from research.context_selection.data import digest, read

from .counterfactual_data import add_pair, key, literal, write_new
from .counterfactual_request_first import FIT
from .counterfactual_request_scope_data import OUT, joined, write_roster
from .counterfactual_scope_preservation import subject


def verified_confirmations(rows):
    for row in rows:
        if row["distinction"] != "confirmation":
            continue
        name = subject(row)
        if name and not any(literal(m["text"], name) and "confirm" in m["text"].casefold()
                            for m in row["history"][:-1]):
            yield name, row


def compile_cases(rows, limit):
    by_service = defaultdict(list)
    for name, row in verified_confirmations(rows):
        by_service[row["source_service"]].append((name, row))
    cases, edges = [], []
    used = set()
    for candidates in by_service.values():
        candidates.sort(key=lambda pair: key("scope-entity-order", pair[1]["case_id"]))
        for (name_a, a), (name_b, b) in combinations(candidates, 2):
            sessions = a["source_dialogues"][0], b["source_dialogues"][0]
            if sessions[0] == sessions[1] or used.intersection(sessions):
                continue
            if any(literal(m["text"], name_b) for m in a["history"]) or any(
                literal(m["text"], name_a) for m in b["history"]
            ):
                continue
            history = joined(a, b, same_chat=False)
            family = key("scope-explicit-entity", *sessions)
            points = {}
            for target, rival, name in ((a, b, name_a), (b, a, name_b)):
                for active in (a, b):
                    chat = active["question"]["conversation_id"]
                    cid = key(family, target["case_id"], chat)
                    prompt = (
                        f"Can you remind me what you asked me to confirm for {name}?",
                        f"What were the details of the confirmation you sent about {name}?",
                        f"What did the confirmation for {name} say?",
                    )[int(family[:4], 16) % 3]
                    row = target | {
                        "case_id": cid, "family": family, "history": history,
                        "source_dialogues": list(sessions), "synthetic": True,
                        "distinction": "explicit_subject_and_conversation",
                        "verified_distractors": rival["accepted_selections"][0],
                        "question": target["question"] | {
                            "id": cid + "-q", "text": prompt, "conversation_id": chat,
                            "timestamp": "2025-01-01T00:01:00Z", "reply_to": None,
                        },
                    }
                    cases.append(row)
                    points[target["case_id"], active["case_id"]] = row
            for active in (a, b):
                first, second = (points[t["case_id"], active["case_id"]] for t in (a, b))
                add_pair(edges, first, second, "same_history_changed_explicit_subject")
            for target in (a, b):
                first, second = (points[target["case_id"], t["case_id"]] for t in (a, b))
                stable = first["accepted_selections"][0]
                # Incorrect candidates also need stable decisions when only the active chat changes.
                shared = sorted(set(stable) | set(first["verified_distractors"]))
                edges.append({"left": first["case_id"], "right": second["case_id"],
                              "type": "same_question_changed_chat_unchanged_explicit_subject",
                              "stable_necessary": stable, "present_in_both": shared, "aligned": [],
                              "became_necessary": [], "became_unnecessary": [], "mass_delta": 0})
            used.update(sessions)
            if len(cases) >= 4 * limit:
                return cases, edges
    return cases, edges


def run():
    receipt = read(FIT / "published-request-fit-receipt.json")
    for split, pin, limit in (("fit", "sha256", 150),
                              ("development", "development_sha256", 44)):
        source = FIT / f"published-request-{split}.json"
        if digest(source) != receipt[pin]:
            raise ValueError("The verified original source changed")
        rows, edges = compile_cases(read(source)["cases"], limit)
        stem = f"explicit-entity-scope-{split}"
        checksum = write_roster(stem, rows, edges)
        write_new(OUT / f"{stem}-receipt.json", {
            "sha256": checksum, "original_source_sha256": digest(source),
            "controlled_inputs": len(rows), "verified_paired_comparisons": len(edges),
            "answering_calls": 0,
        })
        print(split, len(rows), len(edges), flush=True)


if __name__ == "__main__":
    run()
