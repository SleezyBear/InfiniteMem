"""Record per-original selection margins of a checkpoint on open development boards.

For each request (characters arm, frozen live route) the margin of an original is the best,
over requirement slots whose decided status binds (AVAILABLE or PARTIAL), of
max(FACT, SUPPORT) - EXCLUDE. The deployed decoder selects an original exactly when its
margin is positive, so the margins reproduce the replayed selection and allow an offline
study of the decision boundary. No labels are used at inference; gold is stored only for
scoring.
"""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, ".")
from research.context_development.requirement_binding import AVAILABLE, EXCLUDE, PARTIAL
from research.context_development.requirement_binding_joint import EncodedJointBinding
from research.context_development.requirement_binding_joint_evaluation import JOINT_BOARDS
from research.context_development.requirement_binding_evaluation import Message  # noqa

checkpoint = Path(sys.argv[1])
boards = sys.argv[2:]
model = EncodedJointBinding(checkpoint / "model.onnx", checkpoint / "head.npz", threads=3)
for board in boards:
    out = checkpoint / f"margins-{board}.json"
    if out.exists():
        continue
    source, baseline = JOINT_BOARDS[board]
    routes = {(r["case_id"], r["arm"]): r for r in json.load(open(baseline, encoding="utf8"))["records"]}
    records = []
    for row in json.load(open(source, encoding="utf8"))["cases"]:
        question = Message(**row["question"])
        originals = {m["id"]: Message(**m) for m in row["history"]}
        history = [originals[mid] for mid in routes[row["case_id"], "characters"]["routed"]]
        status, roles, _ = model.scores(question, history)
        states = status.argmax(axis=-1)
        binds = (states == AVAILABLE) | (states == PARTIAL)
        if roles is None or not binds.any():
            margins = [-1e9] * len(history)
        else:
            keep = np.max(np.delete(roles, EXCLUDE, axis=-1), axis=-1) - roles[..., EXCLUDE]
            margins = keep[binds].max(axis=0).tolist()
        records.append({"case_id": row["case_id"], "ids": [m.id for m in history],
                        "roles": [m.role for m in history], "margins": margins,
                        "accepted": row["accepted_selections"], "status": row["status"],
                        "active": int(binds.sum())})
    out.write_text(json.dumps({"board": board, "records": records}), encoding="utf8")
    print(board, len(records), flush=True)
