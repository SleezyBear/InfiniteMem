"""How much of a raw frozen-replay selection is necessary, by request group and content class.

usage: usefulness.py CHECKPOINT [CHECKPOINT ...]
Reads CHECKPOINT/frozen-routes-both-v2.json (raw selections, characters-arm routes, board v2).
Classes per selected original (first match wins):
  necessary            in the accepted option closest to the selection
  redundant            in another accepted option only (a labelled alternative restatement)
  supporting           supporting_originals, not required
  misleading           verified_distractors
  related_verified     verified_unnecessary
  irrelevant_scope     other conversation under a continuation scope (verified out of scope)
  unverified_gold_conv / unverified_case_other / unverified_store   everything else
Characters: the characters allowance's own per-message cost (serialized JSON length + 1 separator).
Tokens: the matched-tokens allowance's own Qwen count-only meter; unnecessary tokens =
meter(selection) - meter(necessary part); content tokens = meter(selection) - meter(empty).
"""
import json
import sqlite3
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

sys.path.insert(0, ".")
sys.path.insert(0, "scripts")
from llm_memory_lab.store import Message  # noqa: E402
from llm_memory_lab.memory import Source  # noqa: E402
from llm_memory_lab.iteration8_threshold_eval import source_cost  # noqa: E402
from research.context_development.requirement_binding_fullscale import board_cases  # noqa: E402
from research.context_development.requirement_binding_evaluation import configuration  # noqa: E402

BOARDS = ["natural", "new-natural", "harder", "retained", "convomem-dev", "continuation-dev",
          "continuation-dev2"]
FIELDS = ("id", "conversation_id", "timestamp", "role", "text", "model", "reply_to")
UNNEEDED = ["redundant", "supporting", "misleading", "related_verified", "irrelevant_scope",
            "unverified_gold_conv", "unverified_case_other", "unverified_store"]

cases = {c["case_id"]: (b, c) for b, c in board_cases(BOARDS)}
store = sqlite3.connect("outputs/requirement-binding/natural-v1/fullscale/base.sqlite3")
base = {r[0]: dict(zip(FIELDS, r)) for r in store.execute(
    f"SELECT {', '.join(FIELDS)} FROM messages")}
capacity = configuration("matched-tokens")
others = {}
for _b, _c in cases.values():
    for _m in _c["history"]:
        others.setdefault(_m["id"], _m)


def message(i, own):
    return Message(**{f: (own.get(i) or base.get(i) or others[i]).get(f) for f in FIELDS})


def analyse(ckpt):
    rows = []
    for item in json.loads((ckpt / "frozen-routes-both-v2.json").read_text(encoding="utf8")):
        board, case = cases[item["case_id"]]
        own = {m["id"]: m for m in case["history"]}
        sel = set(item["selected"])
        options = [set(o) for o in case["accepted_selections"]]
        best = min(options, key=lambda o: (len(o - sel), len(sel - o)))
        alts = set().union(*options) - best
        support = set(case.get("supporting_originals") or ())
        misleading = set(case.get("verified_distractors") or ())
        related = set(case.get("verified_unnecessary") or ())
        gold_conv = {own[i]["conversation_id"] for i in best if i in own}
        cont = board.startswith("continuation")
        current = case["question"]["conversation_id"]
        cls = {}
        for i in sel:
            if i in best:
                c = "necessary"
            elif i in alts:
                c = "redundant"
            elif i in support:
                c = "supporting"
            elif i in misleading:
                c = "misleading"
            elif i in related:
                c = "related_verified"
            elif cont and (own[i]["conversation_id"] if i in own else None) != current:
                c = "irrelevant_scope"
            elif i not in own:
                c = "unverified_store"
            elif own[i]["conversation_id"] in gold_conv:
                c = "unverified_gold_conv"
            else:
                c = "unverified_case_other"
            cls[i] = c
        msgs = {i: message(i, own) for i in sel}
        chars = {i: source_cost(m)[0] + 1 for i, m in msgs.items()}
        q = Message(**case["question"])
        meter = capacity.meter(q, {i: Source(k, m) for k, (i, m) in enumerate(msgs.items())})
        need = [i for i in sel if cls[i] == "necessary"]
        empty = meter.count([])
        tok_all = meter.count(list(sel)) - empty if sel else 0
        tok_need = meter.count(need) - empty if need else 0
        tok_cls = Counter()
        for i in sel:
            tok_cls[cls[i]] += meter.count([i]) - empty
        rows.append({
            "board": board, "exact": sel in options, "complete": not (best - sel),
            "n": len(sel), "cls": Counter(cls.values()),
            "chars_all": sum(chars.values()),
            "chars_un": sum(v for i, v in chars.items() if cls[i] != "necessary"),
            "chars_cls": Counter({c: sum(v for i, v in chars.items() if cls[i] == c)
                                 for c in set(cls.values())}),
            "tok_all": tok_all, "tok_un": tok_all - tok_need, "tok_cls": tok_cls,
        })
    return rows


def report(name, rows):
    if not rows:
        print(f"  {name}: none")
        return
    n = sum(r["n"] for r in rows)
    cls = sum((r["cls"] for r in rows), Counter())
    un = n - cls["necessary"]
    ca, cu = sum(r["chars_all"] for r in rows), sum(r["chars_un"] for r in rows)
    ta, tu = sum(r["tok_all"] for r in rows), sum(r["tok_un"] for r in rows)
    per_msgs = np.array([r["n"] - r["cls"]["necessary"] for r in rows])
    per_chars = np.array([r["chars_un"] for r in rows])
    per_toks = np.array([r["tok_un"] for r in rows])
    pct = lambda a, b: f"{100 * a / b:.1f}%" if b else "n/a"
    print(f"  {name}: requests {len(rows)}, selected {n}, necessary {cls['necessary']} "
          f"({pct(cls['necessary'], n)}), unnecessary {un} ({pct(un, n)})")
    print(f"    unnecessary chars {cu:,}/{ca:,} ({pct(cu, ca)}); "
          f"unnecessary tokens {tu:,}/{ta:,} ({pct(tu, ta)})")
    print(f"    per request unnecessary: originals median {np.median(per_msgs):.0f} "
          f"p95 {np.percentile(per_msgs, 95):.0f}; chars median {np.median(per_chars):,.0f} "
          f"p95 {np.percentile(per_chars, 95):,.0f}; tokens median {np.median(per_toks):,.0f} "
          f"p95 {np.percentile(per_toks, 95):,.0f}")
    cc = sum((r["chars_cls"] for r in rows), Counter())
    print("    by class (originals / chars): " + "; ".join(
        f"{c} {cls[c]} / {cc[c]:,}" for c in UNNEEDED if cls[c]))


for ckpt in map(Path, sys.argv[1:]):
    rows = analyse(ckpt)
    print(ckpt)
    exact = [r for r in rows if r["exact"]]
    imperfect = [r for r in rows if r["complete"] and not r["exact"]]
    incomplete = [r for r in rows if not r["complete"]]
    report("complete (all)", exact + imperfect)
    report("exact", exact)
    report("complete but imperfect", imperfect)
    report("incomplete", incomplete)
    report("entire population", rows)
    print("  complete-but-imperfect by board: " + ", ".join(
        f"{b} {sum(1 for r in imperfect if r['board'] == b)}" for b in BOARDS))
    by = defaultdict(list)
    for r in imperfect:
        by[r["board"]].append(r)
    for b in BOARDS:
        report(f"imperfect/{b}", by[b])
