"""Summarize only open-dev results. No inference. Run from the repository root."""
import json
import os
import sqlite3
import sys
from pathlib import Path
from functools import lru_cache

os.environ.update(OPENBLAS_NUM_THREADS="1", MKL_NUM_THREADS="1", OMP_NUM_THREADS="1")
sys.path.insert(0, ".")
from e8_recover import D, read
from research.context_development.requirement_binding_fullscale import board_cases, SAMPLE
from llm_memory_lab.store import Message
from llm_memory_lab.iteration8_threshold_eval import source_cost, serialized_cost

cases = {c['case_id']: c for _, c in board_cases(SAMPLE)}
base = sqlite3.connect((D/'fullscale/base.sqlite3').resolve().as_uri()+'?mode=ro',uri=True)
fields = ("id","conversation_id","timestamp","role","text","model","reply_to")
other = {}
for case in cases.values():
    for m in case["history"]:
        other.setdefault(m["id"],m)


@lru_cache(maxsize=None)
def cost(i):
    row = base.execute("select id,conversation_id,timestamp,role,text,model,reply_to from messages where id=?", (i,)).fetchone()
    msg = Message(*row) if row else Message(**{k:other[i].get(k) for k in fields})
    return source_cost(msg)[0]


def summary(tag, ck):
    lines = (D/f"frozenv2-joint-{tag}.log").read_text().splitlines()
    t = [int(x) for x in lines[-1].split()[1:]]
    assert t[:2]==[364,359]
    curve = (D/f"curve-joint-{tag}.log").read_text().splitlines()
    x = [list(map(int,l.split()[2:4])) for l in curve if l.startswith("xdev_")]
    assert len(x)==4
    raw = read(ck/"frozen-routes-both-v2.json")
    assert len(raw)==364 and {r["case_id"] for r in raw}==set(cases)
    fit = too_large = complete = exact = extra = 0
    for r in raw:
        c = cases[r["case_id"]]
        options = list(map(set,c["accepted_selections"]))
        ids = set(r["selected"])
        own = {m["id"]:m for m in c["history"]}
        def price(i):
            if i not in own:
                return cost(i)
            return source_cost(Message(**{k:own[i].get(k) for k in fields}))[0]
        chars = serialized_cost(Message(**c["question"]), {})[0]+sum(price(i) for i in ids)+max(0,len(ids)-1)
        full = any(o <= ids for o in options)
        extra += len(ids-min(options,key=lambda o:(len(o-ids),len(ids-o))))
        fit += full and chars<=6000
        too_large += chars>6000
        complete += full
        exact += ids in options
    assert (exact,complete,extra)==(t[2],t[4],sum(t[6:]))
    xs = "/".join(str(sum(y)) for y in zip(*x))
    probe = ck/"binding-probe-dev.log"
    p = "-"
    if probe.exists():
        v = json.loads(probe.read_text().splitlines()[-1].split(" ",1)[1])
        p = "/".join(str(v[k]) for k in ("gold_only_complete","pair_exact","pair_complete",
                                         "pair_selects_rival","swap_moves_to_rival_only","swap_selection_unchanged"))
    print("|", " | ".join(map(str,[tag,exact,complete,t[5],extra,t[6],too_large,fit,xs,
                                   " ".join(f"{e}/{c}" for e,c in x),p])), "|")


print("| Snapshot | Exact | Complete | Selected | All extras | Store extras | Over 6k | Complete within 6k | xdev E/C | Current, implicit, earlier, joint E/C | Probe |")
print("|---|---|---|---|---|---|---|---|---|---|---|")
summary("e7-avg-002051-006156", D/"joint-e7/avg-002051-006156")
for p in sorted((D/"joint-e8").glob("*/receipt.json"),key=lambda x:read(x)["seen"]):
    n=p.parent.name
    summary("e8-"+("final" if n=="e01" else n.removeprefix("e01-")),p.parent)
base.close()
