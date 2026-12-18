"""Audit the originals a frozen replay selected beyond the closest accepted option (retained, harder).

Evaluation-side diagnosis only: reads development boards and their published SGD dev
dialogues; never writes supervision. Each extra original gets mechanical evidence:
  source       gold dialogue / case's other dialogue / another case's dialogue in the wave
               store / Topical base store
  literal      the request's identifying value appears literally in the original's dialogue
  canonical    the dialogue shares a publisher-canonical value of the identifying field
  fields       which asked or identifying fields the original's own turn states (published spans/actions)
  service      same service / same domain / other
usage: audit_extras.py CHECKPOINT OUT.json
"""
import json
import re
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, ".")
from research.context_development import state_supervision as sgd  # noqa: E402
from research.context_development.counterfactual_data import source_inputs  # noqa: E402
from research.context_development.requirement_binding_fullscale import board_cases  # noqa: E402
from research.context_development.requirement_certified_exclusions import (  # noqa: E402
    canonical, contains, field_values)

ckpt, out = Path(sys.argv[1]), Path(sys.argv[2])
dialogues, schema, _ = source_inputs("dev")
cases = {c["case_id"]: (b, c) for b, c in board_cases(["retained", "harder"])}
all_cases = board_cases(["natural", "new-natural", "harder", "retained", "convomem-dev",
                         "continuation-dev", "continuation-dev2"])
history_of = {}
for _b, _c in all_cases:
    for m in _c["history"]:
        history_of.setdefault(m["id"], m)
import sqlite3
base = {r[0]: {"id": r[0], "conversation_id": r[1], "role": r[2], "text": r[3]} for r in sqlite3.connect(
    "outputs/requirement-binding/natural-v1/fullscale/base.sqlite3").execute(
    "SELECT id, conversation_id, role, text FROM messages")}
sel = {x["case_id"]: set(x["selected"]) for x in json.loads(
    (ckpt / "frozen-routes-both-v2.json").read_text(encoding="utf8")) if x["case_id"] in cases}


def turn_fields(turn, service):
    named = set()
    for frame in turn["frames"]:
        if frame["service"] != service:
            continue
        named |= {s["slot"] for s in frame["slots"]}
        named |= {a["slot"] for a in frame["actions"] if a.get("slot") and a.get("values")}
    return named


records, summary = [], Counter()
for cid, (board, case) in cases.items():
    s = sel[cid]
    options = [set(o) for o in case["accepted_selections"]]
    best = min(options, key=lambda o: (len(o - s), len(s - o)))
    extras = s - best
    if not extras:
        continue
    complete = not (best - s)
    exact = s in options
    sources = case.get("source_dialogues") or (case.get("provenance") or {}).get("dialogues") or []
    primary = sources[0] if sources else None
    service = case.get("source_service") or case["question"]["conversation_id"].split(":", 1)[-1]
    q = sgd.identity(case["question"]["text"])
    values, quoted, prim_canon = {}, set(), set()
    if primary in dialogues:
        values = field_values(dialogues[primary]["turns"], service)
        quoted = {k for k, vs in values.items() if any(f" {v} " in f" {q} " for v in vs)}
        prim_canon = canonical(dialogues[primary]["turns"], service, quoted)
    scope_values = set().union(*(values[k] for k in quoted)) if quoted else set()
    own = {m["id"]: m for m in case["history"]}
    gold_conv = {f"sgd:{d}" for d in sources}
    for i in sorted(extras):
        m = own.get(i) or history_of.get(i)
        in_base = m is None and i in base
        m = m or base.get(i)
        conv = m["conversation_id"] if m else i.rsplit(":", 1)[0]
        rec = {"case_id": cid, "board": board, "status": case.get("status"), "complete": complete,
               "exact": exact, "id": i, "question": case["question"]["text"],
               "quoted_fields": sorted(quoted), "role": m["role"] if m else None,
               "text": (m["text"] if m else None)}
        if conv in gold_conv:
            src = "gold_dialogue"
        elif i in own:
            src = "case_other_dialogue"
        elif not in_base:
            src = "wave_other_case"
        else:
            src = "base_store"
        rec["source"] = src
        if i in set(case.get("verified_distractors") or ()):
            rec["label"] = "verified_distractor"
        if conv.startswith("sgd:") and conv[4:] in dialogues:
            d = dialogues[conv[4:]]
            idx = int(i.rsplit(":", 1)[1])
            rec["text_matches_published"] = d["turns"][idx]["utterance"] == (m or {}).get("text")
            rec["literal_rival"] = any(contains(t["utterance"], v) for t in d["turns"]
                                       for v in scope_values)
            rec["literal_in_turn"] = any(contains(d["turns"][idx]["utterance"], v)
                                         for v in scope_values)
            rec["canonical_rival"] = bool(set().union(*(canonical(d["turns"], sv, quoted)
                                                       for sv in d["services"])) & prim_canon)
            rec["services"] = d["services"]
            rec["relation"] = ("same_service" if service in d["services"] else
                               "same_domain" if any(x.split("_")[0] == service.split("_")[0]
                                                    for x in d["services"]) else "other_domain")
            rec["turn_fields"] = sorted(turn_fields(d["turns"][idx], service))
        else:
            rec["literal_in_turn"] = any(contains(m["text"], v) for v in scope_values) if m else None
        records.append(rec)
        summary[board, src, rec.get("relation", "-"),
                "literal" if rec.get("literal_rival") or rec.get("literal_in_turn") else "no_literal"] += 1
out.write_text(json.dumps(records, indent=1), encoding="utf8")
for k, v in sorted(summary.items(), key=lambda x: -x[1]):
    print(v, *k)
print("extras", len(records))
