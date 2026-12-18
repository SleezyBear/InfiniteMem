"""Print request, gold, selection and differences for one board's replay records."""
import json, sys
sys.path.insert(0, ".")
from research.context_development.requirement_binding_joint_evaluation import JOINT_BOARDS
ckpt, board = sys.argv[1], sys.argv[2]
limit = int(sys.argv[3]) if len(sys.argv) > 3 else 99
only = sys.argv[4] if len(sys.argv) > 4 else None
src = JOINT_BOARDS[board][0]
rows = {r["case_id"]: r for r in json.load(open(src, encoding="utf8"))["cases"]}
rep = json.load(open(f"{ckpt}/joint-replay-{board}.json", encoding="utf8"))
shown = 0
for rec in rep["records"]:
    if rec["arm"] != "characters":
        continue
    row = rows[rec["case_id"]]
    if only and only not in (row.get("distinction", "") + row.get("status", "")):
        continue
    sel = set(rec["native_union"])
    opts = [set(o) for o in row["accepted_selections"]]
    if any(sel == o for o in opts):
        continue
    best = min(opts, key=lambda o: len(o ^ sel))
    hist = {m["id"]: m for m in row["history"]}
    mis = set(row.get("verified_distractors", []))
    print("=" * 100)
    print(rec["case_id"], "|", row.get("distinction"), "|", row.get("status"))
    print("Q:", row["question"]["text"][:300])
    for mid in sorted(best | sel, key=lambda m: list(hist).index(m) if m in hist else -1):
        tag = ("GOLD+SEL" if mid in best and mid in sel else "MISSING " if mid in best else
               "MISLEAD " if mid in mis else "SURPLUS ")
        m = hist.get(mid, {})
        print(f"  {tag} {mid[-28:]:>28} {m.get('role','?'):9} {m.get('text','')[:150]!r}")
    shown += 1
    if shown >= limit:
        break
