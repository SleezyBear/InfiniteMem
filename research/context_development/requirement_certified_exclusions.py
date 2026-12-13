"""Certify within-scope unnecessary originals from published annotations and exhaustive rescans.

The inherited fitting roster masks every original that is neither selected nor already
certified. For two task families the source itself proves which originals cannot serve
the request, so those can become verified negatives without any judgment call:

* Scoped phrase tasks (Topical-Chat). The request names a speaker and a literal opening,
  and the generator's answer is the exhaustive set of that speaker's sentences with that
  opening. The rescan is repeated here and must reproduce every reviewed selection. An
  original is certified only if it is not by any requested speaker, or if it does not
  contain any requested opening anywhere (questions included). Originals that contain an
  opening stay masked unless they were already certified.
* Schema-Guided slot tasks. The publisher's typed frames record every slot span, action,
  and dialogue-state change of every turn. An original of the primary conversation is
  certified only if none of its spans, actions, or state changes touch a protected field
  and no protected value occurs literally in its text. The protected fields are the
  requested fields, every field named by a value that the request quotes, and every field
  touched by any selected original. A user's yes, no, or choice stays masked whenever the
  preceding system turn touches a protected field. Rewritten originals stay masked. For
  rows that share a history with a second conversation, that conversation is certified
  only if no protected value occurs anywhere in it.

Nothing else is labeled. Unknown originals stay masked.
"""

import argparse
import json
import re
from collections import Counter, defaultdict
from hashlib import sha256
from pathlib import Path

from research.context_selection.data import digest, read

from . import state_supervision as sgd
from .counterfactual_data import source_inputs, write_new
from .counterfactual_scoped_supervision import Request, evidence
from .requirement_binding_training import OUTPUT, additional_fitting
from .requirement_scope_exclusion_training import materialize

DESTINATION = OUTPUT / "natural-v1" / "certified-exclusions.json"
CONSENT = {"AFFIRM", "NEGATE", "SELECT"}
SGD_PREFIXES = ("Restaurants", "Flights", "Movies", "Events", "Services", "Calendar", "Hotels",
                "Buses", "RideSharing", "Homes", "Media", "Music", "Travel", "Weather", "Banks",
                "RentalCars", "Payment", "Trains", "Alarm", "Messaging")


def inherited_rows():
    rows, pairs, _ = materialize(read(OUTPUT / "rehearsal/plan.json"))
    additional_fitting([OUTPUT / "natural-scoped-contrast-fit.json"], rows, pairs, ())
    return rows


def folded(text):
    return " ".join(text.split()).casefold()


def phrase_exclusions(row, audit):
    requests = [Request(**r) for r in row.get("source_requests") or ()]
    if not requests or any(r.mode not in ("first", "all") for r in requests):
        audit["phrase_mode_not_certifiable"] += 1
        return []
    history = row["history"]
    gold = set().union(*map(set, row["accepted_selections"]))
    scopes = [history, [m for m in history if m["conversation_id"] == row["source_row"]]]
    for scope in scopes:
        found = set()
        for request in requests:
            for ids in evidence(scope, request).values():
                found |= set().union(*ids)
        if found == gold:
            break
    else:
        audit["phrase_rescan_disagrees"] += 1
        return []
    roles = defaultdict(list)
    for request in requests:
        roles[request.role].append(request.cue.casefold())
    certified = []
    for message in history:
        if message["id"] in gold:
            continue
        cues = roles.get(message["role"])
        text = folded(message["text"])
        if cues is None or not any(cue in text for cue in cues):
            certified.append(message["id"])
    return certified


def frame_fields(turn, service):
    """Fields a turn touches through spans and actions in the requested service."""
    fields = set()
    for frame in turn["frames"]:
        if frame["service"] != service:
            continue
        fields |= {span["slot"] for span in frame["slots"]}
        fields |= {action["slot"] for action in frame["actions"] if action.get("slot")}
    return fields


def state_changes(turns, service):
    """Fields whose published state value changes at each user turn."""
    previous, changes = {}, {}
    for i, turn in enumerate(turns):
        if turn["speaker"] != "USER":
            continue
        current = {}
        for frame in turn["frames"]:
            if frame["service"] == service:
                current = {k: sorted(map(sgd.identity, v))
                           for k, v in frame["state"]["slot_values"].items()}
        changes[i] = {k for k in current.keys() | previous.keys()
                      if current.get(k) != previous.get(k)}
        previous = current
    return changes


def field_values(turns, service):
    values = defaultdict(set)
    for turn in turns:
        for frame in turn["frames"]:
            if frame["service"] != service:
                continue
            for span in frame["slots"]:
                values[span["slot"]].add(sgd.identity(
                    turn["utterance"][span["start"]:span["exclusive_end"]]))
            for action in frame["actions"]:
                if action.get("slot"):
                    values[action["slot"]] |= set(map(sgd.identity, action.get("values", ())))
            for name, items in frame.get("state", {}).get("slot_values", {}).items():
                values[name] |= set(map(sgd.identity, items))
    return {k: {v for v in vs if v} for k, vs in values.items()}


def canonical(turns, service, fields):
    """Publisher-normalized values, so differently worded equal values still collide."""
    return {
        (action["slot"], sgd.identity(value))
        for turn in turns for frame in turn["frames"] if frame["service"] == service
        for action in frame["actions"] if action.get("slot") in fields
        for value in action.get("canonical_values", ())
    }


def contains(text, value):
    return f" {value} " in f" {sgd.identity(text)} "


def slot_exclusions(row, dialogues, audit):
    primary = row["source_dialogues"][0]
    if primary not in dialogues:
        audit["slot_source_unavailable"] += 1
        return []
    service = row["source_service"]
    turns = dialogues[primary]["turns"]
    stem = f"sgd:{primary}:"
    gold = set().union(*map(set, row["accepted_selections"]))
    question = sgd.identity(row["question"]["text"])
    values = field_values(turns, service)
    requested = set(row["source_row"].rsplit(":", 1)[-1].split("-"))
    if not requested <= values.keys():
        audit["slot_requested_field_unknown"] += 1
        return []
    quoted = {k for k, vs in values.items() if any(f" {v} " in f" {question} " for v in vs)}
    selected = set()
    for identity in gold:
        if not identity.startswith(stem):
            audit["slot_selection_outside_primary"] += 1
            return []
        tail = identity[len(stem):]
        if not tail.isdigit():
            # A rewritten original names its source turn before the rewrite marker.
            tail = tail.split(":", 1)[0]
        selected |= frame_fields(turns[int(tail)], service)
    protected = requested | quoted | selected
    protected_values = set().union(*(values.get(k, set()) for k in protected))
    changes = state_changes(turns, service)
    certified = []
    present = {m["id"]: m for m in row["history"]}
    for identity, message in present.items():
        if identity in gold or not identity.startswith(stem):
            continue
        tail = identity[len(stem):]
        if not tail.isdigit() or turns[int(tail)]["utterance"] != message["text"]:
            audit["slot_rewritten_kept_masked"] += 1
            continue
        i = int(tail)
        turn = turns[i]
        touched = frame_fields(turn, service) | changes.get(i, set())
        if touched & protected or any(contains(turn["utterance"], v) for v in protected_values):
            continue
        if turn["speaker"] == "USER" and i and any(
            action["act"] in CONSENT for frame in turn["frames"] if frame["service"] == service
            for action in frame["actions"]
        ) and frame_fields(turns[i - 1], service) & protected:
            continue
        certified.append(identity)
    if len(row["source_dialogues"]) > 1:
        other = row["source_dialogues"][1]
        others = [m for m in row["history"] if m["conversation_id"] == f"sgd:{other}"]
        scope_values = set().union(*(values.get(k, set()) for k in quoted))
        if other in dialogues and scope_values and not any(
            contains(t["utterance"], v) for t in dialogues[other]["turns"] for v in scope_values
        ) and not (canonical(turns, service, quoted)
                   & canonical(dialogues[other]["turns"], service, quoted)):
            certified.extend(m["id"] for m in others if m["id"] not in gold)
        elif others:
            audit["slot_second_conversation_kept_masked"] += 1
    return certified


def category(row):
    service = row.get("source_service") or ""
    if service == "Topical-Chat human dialogue" and row.get("source_requests"):
        return "phrase"
    if service.startswith(SGD_PREFIXES) and not row.get("distinction") and row.get("verification"):
        return "slot"
    return None


def build(sample):
    rows = inherited_rows()
    dialogues, _, release = source_inputs("train")
    audit, counts, records = Counter(), Counter(), {}
    for row in rows:
        kind = category(row)
        if kind is None:
            continue
        audit[f"{kind}_rows"] += 1
        certified = (phrase_exclusions(row, audit) if kind == "phrase"
                     else slot_exclusions(row, dialogues, audit))
        gold = set().union(*map(set, row["accepted_selections"]))
        if set(certified) & gold:
            raise ValueError(f"A certified negative is a selected original in {row['case_id']}")
        prior = set(row.get("verified_distractors", ())) | set(row.get("verified_unnecessary", ()))
        added = sorted(set(certified) - prior)
        if added:
            records[row["case_id"]] = added
            counts[kind] += len(added)
            counts[f"{kind}_rows_with_added"] += 1
    roster = sha256("\n".join(sorted(r["case_id"] for r in rows)).encode()).hexdigest()
    payload = {"roster_case_ids_sha256": roster, "source_release_sha256": release,
               "counts": dict(counts), "audit": dict(audit), "exclusions": records,
               "answering_calls": 0}
    if sample:
        print(json.dumps({"counts": counts, "audit": audit}, indent=1))
        return rows, records
    write_new(DESTINATION, payload)
    print(json.dumps({"counts": counts, "audit": audit, "sha256": digest(DESTINATION)}, indent=1))
    return rows, records


def show(rows, records, kind, count, seed):
    chosen = [r for r in rows if category(r) == kind and r["case_id"] in records]
    chosen.sort(key=lambda r: sha256((seed + r["case_id"]).encode()).hexdigest())
    for row in chosen[:count]:
        gold = set().union(*map(set, row["accepted_selections"]))
        added = set(records[row["case_id"]])
        print("###", row["question"]["text"])
        for m in row["history"]:
            mark = "GOLD" if m["id"] in gold else ("cert" if m["id"] in added else "    ")
            text = re.sub(r"\s+", " ", m["text"])[:140]
            print(f"  {mark} {m['id'].rsplit(':', 1)[-1]:>3} {m['role'][:4]} {text}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sample", choices=["phrase", "slot"])
    parser.add_argument("--count", type=int, default=3)
    parser.add_argument("--seed", default="audit-1")
    args = parser.parse_args()
    rows, records = build(sample=bool(args.sample))
    if args.sample:
        show(rows, records, args.sample, args.count, args.seed)


if __name__ == "__main__":
    main()
