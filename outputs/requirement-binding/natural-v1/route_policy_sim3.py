"""Third bound study on FITTING routes: recent window R x expansion (+-W around hits; whole conversation when short)."""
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
RS = [8, 16, 24, 32]
# (width, short_len, top) : whole conversation if len<=short_len else +-width; top conversations by hit count
POL = [(0,0,0),(2,0,99),(2,24,99),(2,40,99),(2,24,20),(3,24,20),(4,32,30),(2,32,30),(1,24,99)]
cover = defaultdict(Counter); added = Counter(); total = 0; kinds = Counter(); lens = Counter()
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
        q = e["question"]; routed = {m["id"] for m in r["routed"]}
        options = [set(o) for o in e["options"]]
        total += 1; kinds[e["kind"]] += 1
        own = [mid for mid in conv.get(q["conversation_id"], []) if not (stamp.get(mid) and q["timestamp"] and stamp[mid] > q["timestamp"]) and mid != q["id"]]
        lens[min(len(own)//10*10, 200)] += 1
        reached = defaultdict(list)
        for m in r["routed"]:
            p = pos.get(m["conversation_id"], {}).get(m["id"])
            if p is not None: reached[m["conversation_id"]].append(p)
        order = sorted(reached, key=lambda c: (-len(reached[c]), min(reached[c])))
        exts = {}
        for w, short, top in POL:
            ext = set()
            if w:
                for c in order[:top]:
                    seq = conv[c]
                    if len(seq) <= short: ext.update(seq); continue
                    for h in reached[c]: ext.update(seq[max(0, h - w):h + w + 1])
            exts[w, short, top] = ext
        for R in RS:
            rec = set(own[-R:])
            for p, ext in exts.items():
                full = routed | rec | ext
                ok = any(o <= full for o in options)
                cover[R, p][e["kind"]] += ok; cover[R, p]["ALL"] += ok
                added[R, p] += len(full - routed)
print("episodes", total, "own-conversation prior length histogram", sorted(lens.items()))
print(f"{'R':>3}{'w':>3}{'short':>6}{'top':>5}{'cover':>7}{'added':>8}  " + " ".join(f"{k[:10]:>10}" for k in kinds))
for (R, p), v in sorted(cover.items()):
    print(f"{R:>3}{p[0]:>3}{p[1]:>6}{p[2]:>5}{v['ALL']:>7}{added[R, p]/total:>8.1f}  " + " ".join(f"{v[k]:>10}" for k in kinds))
