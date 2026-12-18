"""Evaluate delivered live records separately per allowance, with no model inference.

Run from root: usefulness_live.py CHECKPOINT TAG [--partial] [--xdev].
When partial, use only newline-terminated records. No incomplete population qualifies.
"""
import argparse
import json
import sqlite3
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

sys.path[:0] = [".", "scripts"]
from llm_memory_lab.iteration8_threshold_eval import serialized_cost
from llm_memory_lab.memory import Source
from llm_memory_lab.store import Message
from research.context_development.requirement_binding_evaluation import configuration
from research.context_development.requirement_binding_fullscale import ROOT, SAMPLE, board_cases

ARMS = {"characters": 6000, "matched-tokens": 8064}
GROUPS = ("necessary", "verified_unnecessary", "unverified")
UNITS = ("messages", "chars", "tokens")
FIELDS = ("id", "conversation_id", "timestamp", "role", "text", "model", "reply_to")


def classify(board, case, selected, pool):
    options = [set(o) for o in case["accepted_selections"]]
    best = min(options, key=lambda o: (len(o - selected), len(selected - o)))
    alts = set().union(*options) - best
    support = set(case.get("supporting_originals") or ())
    distractors = set(case.get("verified_distractors") or ())
    related = set(case.get("verified_unnecessary") or ())
    current = case["question"]["conversation_id"]
    own = {m["id"]: m["conversation_id"] for m in case["history"]}
    gold = {own[i] for i in best}
    groups, detail = {}, Counter()
    for i in selected:
        conv = pool[i].message.conversation_id
        if i in best:
            group, label = "necessary", "accepted"
        elif i in alts or i in support:
            group, label = "unverified", "alternative" if i in alts else "supporting"
        elif i in distractors or i in related:
            group, label = "verified_unnecessary", "distractor" if i in distractors else "verified_other"
        elif board.startswith("continuation") and conv != current:
            group, label = "verified_unnecessary", "outside_continuation"
        elif case["status"] == "no_history_needed" and options == [set()]:
            group, label = "verified_unnecessary", "explicit_no_history"
        else:
            group = "unverified"
            label = "store" if i not in own else "same_dialogue" if conv in gold else "other_case_dialogue"
        groups[i] = group
        detail[label] += 1
    return groups, detail, options


def costs(question, pool, groups, capacity):
    meter = capacity.meter(question, pool)
    def cost(ids):
        return (len(ids), serialized_cost(question, {i: pool[i] for i in ids})[0], meter.count(ids))
    empty = previous = cost([])
    amounts = {}
    ids = []
    for group in GROUPS:
        added = [i for i in pool if groups[i] == group]
        ids.extend(added)
        current = cost(ids) if added else previous
        amounts[group] = tuple(x - y for x, y in zip(current, previous))
        previous = current
    amounts["delivered"] = tuple(x - y for x, y in zip(previous, empty))
    amounts["surplus"] = tuple(x - y for x, y in zip(amounts["delivered"], amounts["necessary"]))
    return amounts, previous


def evaluate(r, case, messages, capacity, system):
    binder = system == "binder"
    ids = r["delivered" if binder else "compression"]
    chosen = set(ids)
    failed = binder and r["capacity_failure"]
    if len(ids) != len(chosen) or (failed and ids):
        raise ValueError("duplicate delivery or nonempty refusal")
    pool = {i: Source(k, Message(**{f: messages[i].get(f) for f in FIELDS})) for k, i in enumerate(ids)}
    groups, detail, options = classify(r["board"], case, chosen, pool)
    amounts, full = costs(Message(**case["question"]), pool, groups, capacity)
    arm = r["arm"]
    if not failed and full[1 if arm == "characters" else 2] > ARMS[arm]:
        raise ValueError(("delivery exceeds allowance", r["case_id"], arm, system, full))
    raw, routed = set(r["raw"]), set(r["routed"])
    target = min(options, key=lambda a: (len(a - routed), len(a - raw), len(raw - a)))
    return dict(case_id=r["case_id"], board=r["board"], exact=not failed and chosen in options,
                complete=not failed and any(o <= chosen for o in options),
                sc=case["status"] == "no_history_needed" and options == [set()],
                correct_empty=not failed and not chosen and set() in options, failure=failed,
                packing=len((raw & target) - chosen) if binder and not failed else 0,
                refusal_loss=len(raw & target) if failed else 0, amounts=amounts, detail=detail,
                ms=r["wall_ms" if binder else "compression_ms"])


def quantiles(values):
    median, p95 = np.percentile(values, [50, 95])
    return f"{median:.2f}/{p95:.2f}"


def block(label, rows):
    print(f"    {label} n={len(rows)}")
    if not rows:
        return
    def values(key, k):
        return [x["amounts"][key][k] for x in rows]
    for key in ("delivered", *GROUPS, "surplus"):
        parts = []
        for k, unit in enumerate(UNITS):
            v = values(key, k)
            total = sum(values("delivered", k))
            share = f"{sum(v)/total:.2%}" if total else "n/a"
            parts.append(f"{unit} {sum(v)} ({share}) [{quantiles(v)}]")
        print(f"      {key} " + ", ".join(parts))
    print("      original classes", dict(sum((x["detail"] for x in rows), Counter())))


def report(records, cases, base, capacity, partial):
    waves = defaultdict(dict)
    for r in records:
        for m in cases[r["case_id"]][1]["history"]:
            waves[r["wave"]].setdefault(m["id"], m)
    rows = defaultdict(list)
    seen = set()
    for r in records:
        k = r["case_id"], r["arm"]
        board, case = cases[k[0]]
        if k in seen or k[1] not in ARMS or board != r["board"] or r["routing"] != "both":
            raise ValueError(("unexpected or duplicate record", k))
        seen.add(k)
        ids = set(r["delivered"]) | set(r["compression"])
        messages = {i: (base.get(i) or waves[r["wave"]].get(i)) for i in ids}
        if not all(messages.values()):
            if not partial:
                raise ValueError("unresolved wave original")
            # A partial stream may reference later cases from the same wave.
            for _, other in cases.values():
                for m in other["history"]:
                    if m["id"] in messages and messages[m["id"]] is None:
                        messages[m["id"]] = m
        for system in ("binder", "Compression"):
            rows[k[1], system].append(evaluate(r, case, messages, capacity, system))
    if not partial and seen != {(i, a) for i in cases for a in ARMS}:
        raise ValueError("incomplete evaluation, use --partial for a smoke test")
    print("PARTIAL - diagnostic only" if partial else "Full open development evaluation")
    print("Content excludes the empty prompt. Groups are marginal costs in necessary, verified unnecessary,"
          " unverified order. Surplus includes both extra groups. Brackets give per-request median/p95."
          " Alternatives and support outside the closest option stay unverified.")
    for arm, limit in ARMS.items():
        b, c = rows[arm, "binder"], rows[arm, "Compression"]
        if not b:
            continue
        print(f"\n=== {arm} {limit} | {len(b)} requests")
        for metric in ("exact", "complete"):
            gains = sum(x[metric] and not y[metric] for x, y in zip(b, c, strict=True))
            losses = sum(y[metric] and not x[metric] for x, y in zip(b, c, strict=True))
            print(f"  paired binder vs Compression {metric} gains {gains} losses {losses}")
        for system, items in (("binder", b), ("Compression", c)):
            sc = [x for x in items if x["sc"]]
            print(f"  {system} exact {sum(x['exact'] for x in items)} complete {sum(x['complete'] for x in items)}"
                  f" self-contained empty {sum(x['correct_empty'] for x in sc)}/{len(sc)}"
                  f" latency ms median/p95 {quantiles([x['ms'] for x in items])}")
            if system == "binder":
                print(f"    capacity failures {sum(x['failure'] for x in items)}"
                      f" evidence lost in packing {sum(x['packing'] for x in items)}"
                      f" evidence withheld by refusal {sum(x['refusal_loss'] for x in items)}")
            else:
                print("    Compression returns a packed context. No separate refusal or prepacking evidence trace.")
            block("all", items)
            block("complete", [x for x in items if x["complete"]])
            block("complete but imperfect", [x for x in items if x["complete"] and not x["exact"]])
            for board in sorted({x["board"] for x in items}):
                sub = [x for x in items if x["board"] == board]
                print(f"    {board} n={len(sub)} exact {sum(x['exact'] for x in sub)}"
                      f" complete {sum(x['complete'] for x in sub)}")
    print("Combined live process peak bytes", max(r["peak_bytes"] for r in records))
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("checkpoint", type=Path)
    parser.add_argument("tag")
    parser.add_argument("--partial", action="store_true")
    parser.add_argument("--xdev", action="store_true")
    args = parser.parse_args()
    with (args.checkpoint / f"fullscale-{args.tag}.jsonl").open(encoding="utf8") as f:
        records = [json.loads(line) for line in f if line.strip() and (not args.partial or line.endswith("\n"))]
    if not records:
        raise ValueError("no records")
    cases = {c["case_id"]: (b, c) for b, c in board_cases(["xconv-dev"] if args.xdev else SAMPLE)}
    db = sqlite3.connect((ROOT / "base.sqlite3").resolve().as_uri() + "?mode=ro", uri=True)
    try:
        base = {r[0]: dict(zip(FIELDS, r)) for r in db.execute(f"SELECT {', '.join(FIELDS)} FROM messages")}
    finally:
        db.close()
    capacity = configuration("matched-tokens")
    if capacity.limit != ARMS["matched-tokens"]:
        raise ValueError("unexpected matched token limit")
    report(records, cases, base, capacity, args.partial)


if __name__ == "__main__":
    main()
