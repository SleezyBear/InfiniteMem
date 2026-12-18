"""Classify each non-exact selection: surplus-only, missing-only or both, with role of surplus."""
import json, sys
from collections import Counter
sys.path.insert(0, ".")
from research.context_development.requirement_binding_joint_evaluation import JOINT_BOARDS
ckpt = sys.argv[1]
for board in sys.argv[2:]:
    rows = {r["case_id"]: r for r in json.load(open(JOINT_BOARDS[board][0], encoding="utf8"))["cases"]}
    rep = json.load(open(f"{ckpt}/joint-replay-{board}.json", encoding="utf8"))
    c = Counter(); size = Counter()
    for rec in rep["records"]:
        if rec["arm"] != "characters": continue
        row = rows[rec["case_id"]]
        sel = set(rec["native_union"]); opts = [set(o) for o in row["accepted_selections"]]
        best = min(opts, key=lambda o: (len(o - sel), len(sel - o)))
        hist = {m["id"]: m for m in row["history"]}
        qc = row["question"].get("conversation_id")
        miss, sur = best - sel, sel - best
        kind = "exact" if not miss and not sur else "surplus" if not miss else "missing" if not sur else "both"
        c[kind] += 1
        for s in sur:
            m = hist.get(s, {})
            same = (m.get("conversation_id") == qc) if qc else None
            size["sur_" + m.get("role", "?")] += 1
            size["sur_gold_conv" if any(s.rsplit(":",1)[0] == g.rsplit(":",1)[0] for g in best) else "sur_other_conv"] += 1
        if not best: size["gold_empty"] += 1; size["gold_empty_exact"] += not sel
        size["sur_count_" + ("1" if len(sur) == 1 else "2-3" if len(sur) <= 3 else "4+")] += bool(sur)
    print(board, dict(c), dict(size))
