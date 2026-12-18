"""Choose the routing-addition bounds on FITTING routes only (scalefit), never on dev requests.

For every recorded scalefit route this simulates the two authorized additions against the
wave's actual store contents (base store + the wave's episode histories, in store order):
  A. recent: the last N originals of the request's own conversation (prior only);
  B. expand: originals within +-W store positions of each routed original, inside each
     conversation the route already reached (non-recursive: only original routed hits seed it).
Reports coverage (some accepted option inside the extended route) and the added size.
Labels are read only to score coverage here; the runtime policy never sees them.
"""
import json
import sqlite3
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path("outputs/requirement-binding/natural-v1/scalefit")
plan = json.loads((ROOT / "plan.json").read_text(encoding="utf8"))
episodes = {e["id"]: e for e in plan["episodes"]}
db = sqlite3.connect(ROOT / "base.sqlite3")
base = defaultdict(list)
stamp = {}
for cid, mid, ts in db.execute("SELECT conversation_id,id,timestamp FROM messages ORDER BY sequence"):
    base[cid].append(mid)
    stamp[mid] = ts
wave_of = {}
for n, wave in enumerate(plan["waves"]):
    for i in wave:
        wave_of[i] = n

RECENT = [0, 2, 4, 6, 8, 12]
WIDTH = [0, 1, 2, 3, 5, 8, 1000]
cover = defaultdict(lambda: defaultdict(int))
added = defaultdict(lambda: defaultdict(int))
kinds = defaultdict(int)
total = 0
wave_cache = {}
for path in sorted(ROOT.glob("routes-*.jsonl")):
    for line in path.open(encoding="utf8"):
        r = json.loads(line)
        e = episodes[r["episode"]]
        n = r["wave"]
        if n not in wave_cache:
            wave_cache.clear()
            conv = {c: list(v) for c, v in base.items()}
            for i in plan["waves"][n]:
                for m in episodes[i]["history"]:
                    lst = conv.setdefault(m["conversation_id"], [])
                    if m["id"] not in lst:
                        lst.append(m["id"])
                        stamp[m["id"]] = m["timestamp"]
            pos = {c: {mid: k for k, mid in enumerate(v)} for c, v in conv.items()}
            wave_cache[n] = (conv, pos)
        conv, pos = wave_cache[n]
        q = e["question"]
        routed = {m["id"] for m in r["routed"]}
        options = [set(o) for o in e["options"]]
        total += 1
        kinds[e["kind"]] += 1
        own = [mid for mid in conv.get(q["conversation_id"], [])
               if not (stamp.get(mid) and q["timestamp"] and stamp[mid] > q["timestamp"])
               and mid != q["id"]]
        reached = defaultdict(list)
        for m in r["routed"]:
            if m["id"] in pos.get(m["conversation_id"], {}):
                reached[m["conversation_id"]].append(pos[m["conversation_id"]][m["id"]])
        for nr in RECENT:
            rec = set(own[-nr:]) if nr else set()
            for w in WIDTH:
                ext = set()
                if w:
                    for c, hits in reached.items():
                        seq = conv[c]
                        for h in hits:
                            ext.update(seq[max(0, h - w):h + w + 1])
                full = routed | rec | ext
                ok = any(o <= full for o in options)
                cover[nr, w][e["kind"]] += ok
                cover[nr, w]["ALL"] += ok
                added[nr, w]["ALL"] += len(full - routed)
print("episodes", total, dict(kinds))
print(f"{'recent':>6} {'width':>6} {'cover':>7} {'addedAvg':>9}  " + " ".join(f"{k[:10]:>10}" for k in kinds))
for (nr, w), v in sorted(cover.items()):
    print(f"{nr:>6} {w:>6} {v['ALL']:>7} {added[nr, w]['ALL'] / total:>9.1f}  "
          + " ".join(f"{v[k]:>10}" for k in kinds))
