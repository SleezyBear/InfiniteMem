"""Second bound study on FITTING routes: expansion limited by per-conversation hit count / top conversations.
Recent window fixed at 8. Also classifies the residual misses."""
import json, sqlite3
from collections import defaultdict, Counter
from pathlib import Path
ROOT = Path("outputs/requirement-binding/natural-v1/scalefit")
plan = json.loads((ROOT / "plan.json").read_text(encoding="utf8"))
episodes = {e["id"]: e for e in plan["episodes"]}
db = sqlite3.connect(ROOT / "base.sqlite3")
base = defaultdict(list); stamp = {}
for cid, mid, ts in db.execute("SELECT conversation_id,id,timestamp FROM messages ORDER BY sequence"):
    base[cid].append(mid); stamp[mid] = ts
NR = 8
# (width, min_hits, top_conversations)
POL = [(0,0,0),(1,1,99),(2,2,99),(3,2,99),(1000,2,99),(1000,3,99),(1000,2,5),(1000,2,10),(1000,1,5),(1000,1,10),(1000,1,20),(3,1,10),(5,1,10),(5,2,10),(1000,2,20),(8,1,20)]
cover = defaultdict(Counter); added = Counter(); total = 0; residual = Counter(); kinds = Counter()
cur = None
for path in sorted(ROOT.glob("routes-*.jsonl")):
    for line in path.open(encoding="utf8"):
        r = json.loads(line); e = episodes[r["episode"]]; n = r["wave"]
        if cur != n:
            cur = n
            conv = {c: list(v) for c, v in base.items()}
            for i in plan["waves"][n]:
                for m in episodes[i]["history"]:
                    lst = conv.setdefault(m["conversation_id"], [])
                    if m["id"] not in lst:
                        lst.append(m["id"]); stamp[m["id"]] = m["timestamp"]
            pos = {c: {mid: k for k, mid in enumerate(v)} for c, v in conv.items()}
            where = {mid: c for c, v in conv.items() for mid in v}
        q = e["question"]; routed = {m["id"] for m in r["routed"]}
        options = [set(o) for o in e["options"]]
        total += 1; kinds[e["kind"]] += 1
        own = [mid for mid in conv.get(q["conversation_id"], []) if not (stamp.get(mid) and q["timestamp"] and stamp[mid] > q["timestamp"]) and mid != q["id"]]
        rec = set(own[-NR:])
        reached = defaultdict(list)
        for m in r["routed"]:
            p = pos.get(m["conversation_id"], {}).get(m["id"])
            if p is not None: reached[m["conversation_id"]].append(p)
        order = sorted(reached, key=lambda c: (-len(reached[c]), min(reached[c])))
        for w, k, top in POL:
            ext = set()
            if w:
                for c in [c for c in order if len(reached[c]) >= k][:top]:
                    seq = conv[c]
                    for h in reached[c]:
                        ext.update(seq[max(0, h - w):h + w + 1])
            full = routed | rec | ext
            ok = any(o <= full for o in options)
            cover[w, k, top][e["kind"]] += ok; cover[w, k, top]["ALL"] += ok
            added[w, k, top] += len(full - routed)
            if (w, k, top) == (1000, 1, 1000) or (w, k, top) == POL[-1]:
                pass
        full = routed | rec
        if not any(o <= full for o in options):
            best = min(options, key=lambda o: len(o - full))
            miss = best - full
            cs = {where.get(i) for i in miss}
            tag = ("own-conv-older" if cs == {q["conversation_id"]} else
                   "reached-conv" if cs <= set(reached) else
                   "unreached-conv" if not (cs & (set(reached) | {q["conversation_id"]})) else "mixed")
            residual[e["kind"], tag] += 1
print("episodes", total)
print(f"{'w':>5}{'minHit':>7}{'top':>5}{'cover':>7}{'added':>8}  " + " ".join(f"{k[:10]:>10}" for k in kinds))
for p in POL:
    v = cover[p]
    print(f"{p[0]:>5}{p[1]:>7}{p[2]:>5}{v['ALL']:>7}{added[p]/total:>8.1f}  " + " ".join(f"{v[k]:>10}" for k in kinds))
print("residual misses after recent-8 (kind, where):")
for k, v in sorted(residual.items()): print(" ", k, v)
