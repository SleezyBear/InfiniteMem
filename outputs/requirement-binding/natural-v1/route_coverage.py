"""Measured route coverage per routing configuration (actual executed routes, both allowances).

usage: route_coverage.py LABEL [BOARDS...]
Reads fullscale/routes-{config}-{LABEL}.jsonl. Coverage = some accepted selection inside the
routed history. Also checks (1) the unchanged configuration against e3's recorded live routes
(parity), (2) that no configuration drops an original the unchanged route delivered,
(3) no duplicate ids and no originals of the request's conversation timestamped after it.
"""
import json, sys
from collections import Counter, defaultdict
from pathlib import Path
sys.path.insert(0, ".")
from research.context_development.requirement_binding_fullscale import ROOT, board_cases, SAMPLE
label = sys.argv[1]
boards = sys.argv[2:] or list(SAMPLE)
cases = {c["case_id"]: (b, c) for b, c in board_cases(boards)}
reference_file = Path("outputs/requirement-binding/natural-v1/joint-e3/e01") / f"fullscale-{label}.jsonl"
ref = {}
if reference_file.exists():
    for line in reference_file.read_text(encoding="utf8").splitlines():
        if line.strip():
            r = json.loads(line); ref[r["case_id"], r["arm"]] = r["routed"]
configs = ["unchanged", "recent", "expand", "both"]
routes = {}
for cfg in configs:
    path = ROOT / f"routes-{cfg}-{label}.jsonl"
    if path.exists():
        routes[cfg] = {(r["case_id"], r["arm"]): r for r in map(json.loads, path.read_text(encoding="utf8").splitlines()) if r and r["case_id"] in cases}
print(f"{'config':10s}{'arm':16s}" + "".join(f"{b[:12]:>13s}" for b in boards) + f"{'TOTAL':>8s}{'n':>6s}{'avgRouted':>10s}{'avgSec':>8s}")
for cfg, recs in routes.items():
    for arm in ("characters", "matched-tokens"):
        cov, n, size, sec = Counter(), Counter(), 0, 0
        for (cid, a), r in recs.items():
            if a != arm: continue
            b, c = cases[cid]
            routed = set(r["routed"])
            n[b] += 1; size += len(routed); sec += r["seconds"]
            cov[b] += any(set(o) <= routed for o in c["accepted_selections"])
        tot = sum(n.values())
        if tot:
            print(f"{cfg:10s}{arm:16s}" + "".join(f"{cov[b]:>6}/{n[b]:<6}" for b in boards) + f"{sum(cov.values()):>8}{tot:>6}{size/tot:>10.0f}{sec/tot:>8.1f}")
# integrity checks
issues = Counter()
for cfg, recs in routes.items():
    for key, r in recs.items():
        b, c = cases[key[0]]
        ids = r["routed"]
        if len(ids) != len(set(ids)): issues[cfg, "duplicate_ids"] += 1
        q = c["question"]; stamp = {m["id"]: m["timestamp"] for m in c["history"]}
        if any(i == q["id"] or (stamp.get(i) and q["timestamp"] and stamp[i] > q["timestamp"]) for i in ids):
            issues[cfg, "future_or_request"] += 1
        base = routes.get("unchanged", {}).get(key)
        if base is not None and cfg != "unchanged":
            lost = set(base["routed"]) - set(ids)
            if lost: issues[cfg, "lost_unchanged_originals"] += len(lost)
        if cfg == "unchanged" and key in ref:
            issues[cfg, "parity_match" if ref[key] == ids else "parity_mismatch"] += 1
print("checks:", dict(sorted(issues.items())))
