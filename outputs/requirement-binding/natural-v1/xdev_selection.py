"""Whole-history selection on the cross-conversation dev board (no routing).

Isolates whether a checkpoint has learned a conversation bias: for each scenario it counts
exact selections, gold evidence rejected in the request's own conversation versus in other
conversations, and surplus in each. Labels are used only for scoring.
usage: xdev_selection.py checkpoint [checkpoint ...]
"""
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

sys.path.insert(0, ".")
from research.context_development.requirement_binding import AVAILABLE, EXCLUDE, PARTIAL
from research.context_development.requirement_binding_joint import EncodedJointBinding
from research.context_development.requirement_binding_evaluation import Message  # noqa

BOARD = Path("outputs/requirement-binding/natural-v1/xconv-dev.json")
cases = json.load(open(BOARD, encoding="utf8"))["cases"]
for ckpt in map(Path, sys.argv[1:]):
    out = ckpt / "xdev-selection.json"
    if not out.exists():
        model = EncodedJointBinding(ckpt / "model.onnx", ckpt / "head.npz", threads=3)
        records = []
        for row in cases:
            question = Message(**row["question"])
            history = [Message(**m) for m in row["history"]]
            status, roles, _ = model.scores(question, history)
            binds = np.isin(status.argmax(axis=-1), (AVAILABLE, PARTIAL))
            if roles is None or not binds.any():
                margins = [-1e9] * len(history)
            else:
                keep = np.max(np.delete(roles, EXCLUDE, axis=-1), axis=-1) - roles[..., EXCLUDE]
                margins = keep[binds].max(axis=0).tolist()
            records.append({"case_id": row["case_id"], "ids": [m.id for m in history],
                            "margins": margins})
        out.write_text(json.dumps({"records": records}), encoding="utf8")
    margins = {r["case_id"]: r for r in json.loads(out.read_text(encoding="utf8"))["records"]}
    table = defaultdict(Counter)
    for row in cases:
        r = margins[row["case_id"]]
        q = row["question"]["conversation_id"]
        conv = {m["id"]: m["conversation_id"] for m in row["history"]}
        sel = {i for i, m in zip(r["ids"], r["margins"]) if m > 0}
        opts = [set(o) for o in row["accepted_selections"]]
        best = min(opts, key=lambda o: (len(o - sel), len(sel - o)))
        t = table[row["distinction"]]
        t["n"] += 1
        t["exact"] += sel == best
        t["complete"] += not (best - sel)
        for i in best - sel:
            t["miss_current" if conv[i] == q else "miss_other"] += 1
        for i in sel - best:
            t["sur_current" if conv[i] == q else "sur_other"] += 1
        t["gold_current"] += sum(conv[i] == q for i in best)
        t["gold_other"] += sum(conv[i] != q for i in best)
    print(ckpt)
    cols = ["n", "exact", "complete", "gold_current", "miss_current", "gold_other", "miss_other",
            "sur_current", "sur_other"]
    print(f"{'scenario':24s}" + "".join(f"{c:>13s}" for c in cols))
    for k in sorted(table):
        print(f"{k:24s}" + "".join(f"{table[k][c]:>13}" for c in cols))
