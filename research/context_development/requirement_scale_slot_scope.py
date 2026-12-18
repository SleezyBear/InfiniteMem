"""Certify rival-free slot dialogues inside scale-routed identifying-value slot rows.

A scale slot row re-routes an inherited Schema-Guided slot row inside a 25,000-original
mixed store. When its request identifies one dialogue by a quoted value ("the flight
request with departure date Thursday next week"), the store holds many other published
dialogues. The scale build leaves almost all of them unlabeled because they share salient
words with the request, so the binder never learns that a same-service dialogue that does
not state the identifying value is out of scope.

This applies the certifier's existing second-conversation rule
(``requirement_certified_exclusions.slot_exclusions``) to every routed published dialogue:
a routed ``sgd:`` dialogue (other than the row's own history conversations) is certified
unnecessary only if

* no value of a quoted field of the primary dialogue occurs literally in any of its turns
  (user or system), and
* none of its publisher-normalized values of those fields, under any of its services,
  equals one of the primary dialogue's, and
* every routed original of it reproduces the published utterance exactly.

Anything else stays unlabeled (possible rivals included). Labels only ever grow; no
accepted option, selected original or existing negative changes. No answering model is
called and no development, protected or evaluation material is read.

usage: python -m research.context_development.requirement_scale_slot_scope SOURCE NAME
  SOURCE: a built scale fitting file (scale-fit-both / scale-fit); writes NAME.json and
  NAME-receipt.json next to it.
"""
import argparse
import hashlib
import json
import re
from collections import Counter, defaultdict
from pathlib import Path

from research.context_selection.data import digest

from .counterfactual_data import source_inputs
from .requirement_certified_exclusions import canonical, category, contains, field_values
from . import state_supervision as sgd

NATURAL = Path("outputs/requirement-binding/natural-v1")
IDENTIFYING = re.compile(r"request with ")


def stream_cases(path):
    """Yield the cases of a {"cases": [...], "pairs": []} file one at a time."""
    decoder = json.JSONDecoder()
    with open(path, "rb") as f:
        head = f.read(1 << 16)
        start = head.index(b"[") + 1
        buffer = head[start:]
        while True:
            data = buffer.lstrip(b" \n\r\t,")
            if data.startswith(b"]"):
                if b'"pairs": []' not in data[:64] and b'"pairs":[]' not in data[:64]:
                    raise ValueError("Pairs are not supported by this rebuild")
                return
            window = 1 << 22
            while True:
                while len(data) < window:
                    more = f.read(window)
                    if not more:
                        break
                    data += more
                text = data.decode("utf8", errors="ignore")
                try:
                    case, end = decoder.raw_decode(text)
                    break
                except json.JSONDecodeError:
                    if len(data) < window:
                        raise
                    window *= 2
            yield case
            buffer = data[len(text[:end].encode("utf8")):]


def source_rows(ids):
    """Inherited roster rows for the given case ids (the scale plan's episode ids)."""
    from .requirement_binding_joint_training import roster
    from .requirement_scale_supervision import NATURAL_FILES

    caps = {"template_phrase": 1500, "sgd_slot": 3500, "authored_self_contained": 900}
    rows, _, _, _, _ = roster(caps, [NATURAL / n for n in NATURAL_FILES], None,
                              NATURAL / "certified-exclusions.json")
    return {r["case_id"]: r for r in rows if r["case_id"] in ids}


def certify(row, source, dialogues, audit):
    if category(source) != "slot" or not source.get("source_dialogues"):
        audit["not_slot_category"] += 1
        return []
    if not IDENTIFYING.search(row["question"]["text"]):
        audit["no_identifying_value"] += 1
        return []
    primary = source["source_dialogues"][0]
    if primary not in dialogues:
        audit["primary_unavailable"] += 1
        return []
    service = source["source_service"]
    turns = dialogues[primary]["turns"]
    values = field_values(turns, service)
    question = sgd.identity(row["question"]["text"])
    quoted = {k for k, vs in values.items() if any(f" {v} " in f" {question} " for v in vs)}
    if not quoted:
        audit["no_quoted_field"] += 1
        return []
    scope_values = set().union(*(values[k] for k in quoted))
    primary_canonical = canonical(turns, service, quoted)
    own = {m["conversation_id"] for m in source["history"]}
    gold = set().union(*map(set, row["accepted_selections"]))
    positives = gold | set(row["required_facts"]) | set(row["supporting_originals"])
    by_conversation = defaultdict(list)
    for m in row["history"]:
        by_conversation[m["conversation_id"]].append(m)
    certified = []
    for conversation, messages in by_conversation.items():
        if not conversation.startswith("sgd:") or conversation in own:
            continue
        audit["routed_slot_dialogues"] += 1
        other = dialogues.get(conversation[4:])
        if other is None:
            audit["dialogue_unavailable"] += 1
            continue
        other_turns = other["turns"]
        exact = True
        for m in messages:
            tail = m["id"].rsplit(":", 1)[-1]
            if (not m["id"].startswith(conversation + ":") or not tail.isdigit()
                    or int(tail) >= len(other_turns)
                    or other_turns[int(tail)]["utterance"] != m["text"]):
                exact = False
                break
        if not exact:
            audit["text_differs_kept_unlabeled"] += 1
            continue
        if any(contains(t["utterance"], v) for t in other_turns for v in scope_values):
            audit["literal_rival_kept_unlabeled"] += 1
            continue
        other_canonical = set().union(*(canonical(other_turns, s, quoted)
                                         for s in other["services"]))
        if other_canonical & primary_canonical:
            audit["canonical_rival_kept_unlabeled"] += 1
            continue
        same_domain = any(s.split("_")[0] == service.split("_")[0] for s in other["services"])
        audit["certified_dialogues_same_domain" if same_domain
              else "certified_dialogues_other_domain"] += 1
        certified.extend(m["id"] for m in messages)
    if set(certified) & positives:
        raise ValueError(f"A certified negative is a positive in {row['case_id']}")
    return certified


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source")
    parser.add_argument("name")
    args = parser.parse_args()
    source_path = Path(args.source)
    target = source_path.parent / f"{args.name}.json"
    receipt_path = source_path.parent / f"{args.name}-receipt.json"
    if target.exists() or receipt_path.exists():
        raise FileExistsError(target)
    wanted = set()
    for plan_file in sorted((NATURAL / "scalefit").glob("plan*.json")):
        plan = json.loads(plan_file.read_text(encoding="utf8"))
        wanted |= {e["id"] for e in plan["episodes"] if e["kind"] == "sgd_slot"}
        del plan
    sources = source_rows(wanted)
    dialogues, _, release = source_inputs("train")
    audit, counts = Counter(), Counter()
    added_by_case = {}
    partial = target.with_suffix(".json.partial")
    with open(partial, "w", encoding="utf8") as out:
        out.write('{"cases": [')
        first = True
        for row in stream_cases(source_path):
            counts["rows"] += 1
            if row.get("distinction") == "scale_sgd_slot":
                counts["slot_rows"] += 1
                source = sources.get(row["source_row"])
                if source is None:
                    audit["source_row_missing"] += 1
                else:
                    certified = certify(row, source, dialogues, audit)
                    prior = set(row["verified_unnecessary"]) | set(row["verified_distractors"])
                    added = sorted(set(certified) - prior)
                    if added:
                        row["verified_unnecessary"] = sorted(set(row["verified_unnecessary"])
                                                             | set(added))
                        added_by_case[row["case_id"]] = len(added)
                        counts["rows_with_added"] += 1
                        counts["added_negatives"] += len(added)
            out.write(("" if first else ", ") + json.dumps(row))
            first = False
        out.write('], "pairs": []}')
    partial.rename(target)
    code = Path(__file__)
    receipt = {
        "sha256": digest(target), "source": str(source_path), "source_sha256": digest(source_path),
        "plan_sha256": digest(NATURAL / "scalefit" / "plan.json"),
        "certified_exclusions_sha256": digest(NATURAL / "certified-exclusions.json"),
        "source_release_sha256": release,
        "code_sha256": hashlib.sha256(code.read_bytes()).hexdigest(),
        "counts": dict(counts), "audit": dict(audit), "added_by_case": added_by_case,
        "answering_calls": 0,
    }
    receipt_path.write_text(json.dumps(receipt, indent=1), encoding="utf8")
    print(json.dumps({k: receipt[k] for k in ("sha256", "counts", "audit")}, indent=1))


if __name__ == "__main__":
    main()
