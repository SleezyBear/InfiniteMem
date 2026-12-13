"""Reviewed natural wordings of verified fit-side Topical-Chat phrase requests.

The inherited fitting roster teaches content pointing only through template wording
("What did the second speaker explicitly write after 'I like' ..."), while users ask in
ordinary words ("What warning about curling irons did you like?"). Each authored request
here asks, in conversational words, for content that one or two verified source rows
prove. Its gold is the union of those rows' verified original sets; the request is only
authored when the proven completion itself states what is asked, so no other original is
needed to answer it.

Negatives are the source rows' certified within-scope exclusions
(``requirement_certified_exclusions``, validated gold-blind), intersected across sources,
minus every original the author masked after reviewing the originals that share content
words with the request. Self-contained requests (transforms of quoted text) need no
history, so every original is unnecessary by construction; their quoted text is taken
from the conversation so the request overlaps memory lexically without needing it.

Only fit-side rows are used: the inherited roster is disjoint from every development
board by construction (``counterfactual_independent_natural.prepare`` enforces it).
"""

import argparse
import json
import re
from collections import Counter
from hashlib import sha256
from pathlib import Path

from research.context_selection.data import digest, read

NATURAL = Path("outputs/requirement-binding/natural-v1")
SOURCES = NATURAL / "natural-request-sources.json"
LABELS = NATURAL / "natural-request-labels.json"
CERTIFIED = NATURAL / "certified-exclusions.json"
STOP = set("""a an the and or but if of to in on at for with about from by as is are was were be
been being do did does done have has had i you me my your we our us he she it they them their his
her its this that these those what which who whom whose when where why how did said say tell told
mention mentioned talk talked talking like liked really just so very also too any some one two
can could would should will was not no yes than then there here into out up down over again
whether either both more most other such only own same few each all many much get got going
know think thought""".split())


def stable(*parts):
    return sha256("\x1f".join(parts).encode()).hexdigest()


def words(text):
    return {w for w in re.findall(r"[a-z0-9']+", text.lower()) if w not in STOP and len(w) > 2}


def export():
    """Write the eligible fit-side phrase sources (run in the training environment)."""
    from .requirement_certified_exclusions import inherited_rows

    rows = inherited_rows()
    certified = read(CERTIFIED)
    ids = sha256("\n".join(sorted(r["case_id"] for r in rows)).encode()).hexdigest()
    if certified["roster_case_ids_sha256"] != ids:
        raise ValueError("The certified exclusions belong to a different inherited roster")
    sources, skipped = {}, Counter()
    for row in rows:
        if "Topical" not in str(row.get("source_service")) or not row.get("source_requests"):
            continue
        reason = None
        if row.get("synthetic"):
            reason = "synthetic_history"
        elif len(row["source_dialogues"]) != 1 or len(row["accepted_selections"]) != 1:
            reason = "not_one_conversation_one_option"
        elif not certified["exclusions"].get(row["case_id"]):
            reason = "no_certified_exclusions"
        if reason:
            skipped[reason] += 1
            continue
        key = row["case_id"][:12]
        if key in sources:
            raise ValueError(f"Source key collision: {key}")
        sources[key] = {
            "case_id": row["case_id"], "conversation": row["source_dialogues"][0],
            "distinction": row["distinction"], "requests": row["source_requests"],
            "proof": [{"speaker": p["speaker"], "opening": p["opening"],
                       "completion": p["completion"]} for p in row["source_proof"]],
            "gold": sorted(row["accepted_selections"][0]),
            "certified": sorted(certified["exclusions"][row["case_id"]]),
            "history": row["history"],
        }
    SOURCES.write_text(json.dumps({
        "roster_case_ids_sha256": ids, "certified_sha256": digest(CERTIFIED),
        "skipped": dict(skipped), "sources": sources, "answering_calls": 0}), encoding="utf8")
    print(json.dumps({"sources": len(sources), "skipped": dict(skipped)}))


def overlap(text, source_rows, gold):
    """Originals outside the gold that share content words with the request text."""
    asked = words(text)
    flagged = {}
    for row in source_rows:
        for m in row["history"]:
            shared = asked & words(m["text"])
            if m["id"] not in gold and shared:
                flagged[m["id"]] = sorted(shared)
    return flagged


def assemble(entry, sources):
    """Turn one authored label into a fitting row (raises on any inconsistency)."""
    keys = entry["sources"]
    text = entry["text"].strip()
    if not text:
        raise ValueError("An authored request has no text")
    if not keys:
        row = sources[entry["history_from"]]
        history = row["history"]
        gold, unnecessary = [], [m["id"] for m in history]
        status, kind = "no_history_needed", "self_contained"
        conversation = row["conversation"]
        quoted = re.findall(r"[\"“]([^\"”]+)[\"”]", text)
        if not quoted:
            raise ValueError(f"A self-contained transform quotes nothing: {text}")
    else:
        rows = [sources[k] for k in keys]
        conversation = rows[0]["conversation"]
        if any(r["conversation"] != conversation for r in rows):
            raise ValueError("Joint sources come from different conversations")
        history = rows[0]["history"]
        gold = sorted(set().union(*(r["gold"] for r in rows)))
        certified = set.intersection(*(set(r["certified"]) for r in rows))
        masked = set(entry.get("masked", []))
        if masked & set(gold):
            raise ValueError("A gold original was masked")
        unnecessary = sorted(certified - set(gold) - masked)
        unreviewed = set(overlap(text, rows, set(gold))) & set(unnecessary)
        reviewed = set(entry.get("reviewed", []))
        if unreviewed - reviewed:
            raise ValueError(f"Overlapping originals were not reviewed: {sorted(unreviewed - reviewed)}")
        status = "sufficient"
        kind = "joint_facts" if len(rows) > 1 else rows[0]["distinction"]
    family = stable("natural-request", conversation)
    case = stable("natural-request-row-v1", conversation, text)
    question = {"id": f"{case}-q", "conversation_id": conversation, "timestamp": "",
                "role": "user", "text": text, "model": None, "reply_to": None}
    return {
        "case_id": case, "family": family, "source_dialogues": [conversation],
        "source_service": "Topical-Chat reviewed natural request",
        "source_row": ",".join(sources[k]["case_id"] for k in keys) or entry["history_from"],
        "question": question, "history": history,
        "required_facts": gold, "supporting_originals": [], "verified_distractors": [],
        "verified_unnecessary": unnecessary, "masked_possible_restatements": [],
        "accepted_selections": [gold], "status": status,
        "distinction": "reviewed_natural_request", "request_kind": kind, "synthetic": False,
        "original_request_verified": True,
    }


def build(name="natural-requests-fit"):
    record = read(SOURCES)
    if record["certified_sha256"] != digest(CERTIFIED):
        raise ValueError("The certified exclusions changed after the sources were exported")
    sources = record["sources"]
    labels = read(LABELS)
    rows, kinds = [], Counter()
    for entry in labels.values():
        row = assemble(entry, sources)
        rows.append(row)
        kinds[row["request_kind"]] += 1
    if len({r["case_id"] for r in rows}) != len(rows):
        raise ValueError("Two authored requests are identical")
    path = NATURAL / f"{name}.json"
    if path.exists():
        raise FileExistsError(path)
    path.write_text(json.dumps({"cases": rows, "answering_calls": 0}), encoding="utf8")
    receipt = {"sha256": digest(path), "rows": len(rows), "by_kind": dict(kinds),
               "sources_sha256": digest(SOURCES), "labels_sha256": digest(LABELS),
               "conversations": len({r["source_dialogues"][0] for r in rows}),
               "answering_calls": 0}
    path.with_name(f"{name}-receipt.json").write_text(json.dumps(receipt, indent=1),
                                                     encoding="utf8")
    print(json.dumps(receipt))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=["export", "build"])
    parser.add_argument("--name", default="natural-requests-fit")
    args = parser.parse_args()
    export() if args.action == "export" else build(args.name)


if __name__ == "__main__":
    main()
