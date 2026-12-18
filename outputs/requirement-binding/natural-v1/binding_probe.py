"""Controlled probe: does the binder tie the request's identifying value to one dialogue?

Evaluation-side, development boards only (retained); no supervision is written.
For each retained request that identifies its SGD dialogue G by a quoted value V of field F,
pick a same-service rival dialogue R from another retained request whose turns state no
literal or canonical value of F equal to V (so R cannot be the identified dialogue) and that
states a value W of F in a user turn. Score three histories with the checkpoint:
  gold_only   G alone
  pair        R then G (both in one history, R older)
  swapped     the same pair, question with V replaced by W: R is now the identified dialogue
Reported per condition: exact on G (gold_only, pair), selected R originals (pair), and for
swapped the share of selected originals in R vs G. A binder that uses the identifying value
moves its selection from G to R when V becomes W; one that selects by service and field
keeps selecting both.
usage: binding_probe.py CHECKPOINT [CHECKPOINT ...]
"""
import json
import re
import sys
from collections import Counter
from pathlib import Path

import numpy as np

sys.path.insert(0, ".")
from llm_memory_lab.store import Message  # noqa: E402
from research.context_development import state_supervision as sgd  # noqa: E402
from research.context_development.counterfactual_data import source_inputs  # noqa: E402
from research.context_development.requirement_binding import AVAILABLE, EXCLUDE, PARTIAL  # noqa: E402
from research.context_development.requirement_binding_fullscale import board_cases  # noqa: E402
from research.context_development.requirement_binding_joint import EncodedJointBinding  # noqa: E402

FIELDS = ("id", "conversation_id", "timestamp", "role", "text", "model", "reply_to")
import os
SPLIT = os.environ.get("PROBE_SPLIT", "dev")
dialogues, _, _ = source_inputs(SPLIT)


def field_values(turns, service):
    values = {}
    for t in turns:
        if t["speaker"] != "USER":
            continue
        for fr in t["frames"]:
            if fr["service"] != service:
                continue
            for s in fr["slots"]:
                values.setdefault(s["slot"], []).append(t["utterance"][s["start"]:s["exclusive_end"]])
    return values


def canon(turns, service, field):
    return {sgd.identity(v) for t in turns for fr in t["frames"] if fr["service"] == service
            for a in fr["actions"] if a.get("slot") == field for v in a.get("canonical_values", ())}


def select(model, question, history):
    status, roles, _ = model.scores(question, history)
    binds = np.isin(status.argmax(axis=-1), (AVAILABLE, PARTIAL))
    if roles is None or not binds.any() or not history:
        return set()
    keep = np.max(np.delete(roles, EXCLUDE, axis=-1), axis=-1) - roles[..., EXCLUDE]
    return {m.id for m, v in zip(history, keep[binds].max(axis=0)) if v > 0}


if SPLIT == "dev":
    cases = [c for _, c in board_cases(["retained"]) if c.get("status") == "sufficient"]
else:
    # Fitting rows (train split): inherited slot rows of the e8 roster, same question form.
    from research.context_development.requirement_binding_joint_training import roster
    from research.context_development.requirement_scale_supervision import NATURAL_FILES
    NAT = Path("outputs/requirement-binding/natural-v1")
    rows = roster({"template_phrase": 1500, "sgd_slot": 3500, "authored_self_contained": 900},
                  [NAT / n for n in NATURAL_FILES], None, NAT / "certified-exclusions.json")[0]
    cases = []
    for r in rows:
        if not (r.get("source_service", "").startswith(("Flights", "Restaurants"))
                and r.get("source_dialogues") and re.search(r"request with ", r["question"]["text"])
                and not r.get("distinction")):
            continue
        conv = "sgd:" + r["source_dialogues"][0]
        hist = [m for m in r["history"] if m["conversation_id"] == conv]
        gold = set().union(*map(set, r["accepted_selections"]))
        if not gold or not gold <= {m["id"] for m in hist}:
            continue
        cases.append({**r, "history": hist})
    cases = [c for c in cases if c["source_dialogues"][0] in dialogues][:120]
probes = []
for case in cases:
    g = case["source_dialogues"][0]
    service = case["source_service"]
    gv = field_values(dialogues[g]["turns"], service)
    q = case["question"]["text"]
    quoted = [(f, v) for f, vs in gv.items() for v in vs
              if re.search(r"\bwith " + re.escape(f.replace("_", " ")) + r" " + re.escape(v) + r"\b", q,
                           re.I)]
    if not quoted:
        continue
    field, value = quoted[0]
    gcanon = canon(dialogues[g]["turns"], service, field)
    for other in cases:
        r = other["source_dialogues"][0]
        if r == g or other["source_service"] != service:
            continue
        rt = dialogues[r]["turns"]
        if any(f" {sgd.identity(value)} " in f" {sgd.identity(t['utterance'])} " for t in rt):
            continue
        if canon(rt, service, field) & gcanon:
            continue
        rv = field_values(rt, service).get(field)
        if not rv:
            continue
        w = rv[0]
        if any(f" {sgd.identity(w)} " in f" {sgd.identity(t['utterance'])} "
               for t in dialogues[g]["turns"]):
            continue
        probes.append((case, other, field, value, w))
        break
print(json.dumps({"retained_sufficient": len(cases), "probes": len(probes)}))


def history_of(case):
    return [Message(**{f: m.get(f) for f in FIELDS}) for m in case["history"]]


for ckpt in map(Path, sys.argv[1:]):
    model = EncodedJointBinding(ckpt / "model.onnx", ckpt / "head.npz", threads=1)
    t = Counter()
    for case, other, field, value, w in probes:
        q = Message(**case["question"])
        G = history_of(case)
        R = [Message(**{**vars(m), "timestamp": "2024-12-01" + m.timestamp[10:]})
             for m in history_of(other)]
        gid, rid = {m.id for m in G}, {m.id for m in R}
        options = [set(o) for o in case["accepted_selections"]]
        s0 = select(model, q, G)
        s1 = select(model, q, R + G)
        qs = Message(**{**case["question"], "text": re.sub(re.escape(value), w, case["question"]["text"],
                                                           count=1, flags=re.I)})
        s2 = select(model, qs, R + G)
        t["n"] += 1
        t["gold_only_exact"] += s0 in options
        t["gold_only_complete"] += any(o <= s0 for o in options)
        t["pair_exact"] += s1 in options
        t["pair_complete"] += any(o <= s1 for o in options)
        t["pair_selects_rival"] += bool(s1 & rid)
        t["pair_rival_originals"] += len(s1 & rid)
        t["pair_gold_originals"] += len(s1 & gid)
        t["swap_rival_originals"] += len(s2 & rid)
        t["swap_gold_originals"] += len(s2 & gid)
        t["swap_moves_to_rival_only"] += bool(s2 & rid) and not (s2 & gid)
        t["swap_still_selects_gold"] += bool(s2 & gid)
        t["swap_selection_unchanged"] += s2 == s1
    print(ckpt, json.dumps(dict(t)))
