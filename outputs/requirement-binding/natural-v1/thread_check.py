"""Does the replay depend on ONNX thread count? Scores the first N board-v2 routed requests
of one checkpoint at 1 and at T threads; reports max score difference and selection agreement.
usage: thread_check.py CKPT N T"""
import json, sqlite3, sys
from pathlib import Path
import numpy as np
sys.path.insert(0, ".")
from llm_memory_lab.store import Message
from research.context_development.requirement_binding import AVAILABLE, EXCLUDE, PARTIAL
from research.context_development.requirement_binding_fullscale import board_cases
from research.context_development.requirement_binding_joint import EncodedJointBinding
D = Path("outputs/requirement-binding/natural-v1")
BOARDS = ["natural", "new-natural", "harder", "retained", "convomem-dev", "continuation-dev", "continuation-dev2"]
ckpt, N, T = Path(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3])
recs = [json.loads(l) for l in (D / "fullscale/routes-both-v2.jsonl").read_text(encoding="utf8").splitlines() if l.strip()]
recs = [r for r in recs if r["arm"] == "characters"]
cases = {c["case_id"]: (b, c) for b, c in board_cases(BOARDS)}
fields = ("id", "conversation_id", "timestamp", "role", "text", "model", "reply_to")
db = sqlite3.connect(D / "fullscale/base.sqlite3")
base = {row[0]: dict(zip(fields, row)) for row in db.execute(f"SELECT {', '.join(fields)} FROM messages")}
others = {}
for b, c in cases.values():
    for m in c["history"]:
        others.setdefault(m["id"], m)
# spread over boards: every k-th record
recs = recs[:: max(1, len(recs) // N)][:N]
def run(threads):
    model = EncodedJointBinding(ckpt / "model.onnx", ckpt / "head.npz", threads=threads)
    out = []
    for r in recs:
        b, case = cases[r["case_id"]]
        own = {m["id"]: m for m in case["history"]}
        hist = [Message(**{f: (own.get(i) or base.get(i) or others[i]).get(f) for f in fields}) for i in r["routed"]]
        st, roles, _ = model.scores(Message(**case["question"]), hist)
        binds = np.isin(st.argmax(axis=-1), (AVAILABLE, PARTIAL))
        if roles is None or not binds.any() or not hist:
            sel, keep = [], None
        else:
            keep = np.max(np.delete(roles, EXCLUDE, axis=-1), axis=-1) - roles[..., EXCLUDE]
            sel = [m.id for m, v in zip(hist, keep[binds].max(axis=0)) if v > 0]
        out.append((st, roles, sel))
    return out
a, b = run(1), run(T)
d = 0.0; same = 0
for (s1, r1, x1), (s2, r2, x2) in zip(a, b):
    d = max(d, float(np.abs(s1 - s2).max()))
    if r1 is not None and r2 is not None:
        d = max(d, float(np.abs(r1 - r2).max()))
    same += x1 == x2
print(f"requests {len(recs)}  max|diff| {d:.2e}  identical selections {same}/{len(recs)}")
