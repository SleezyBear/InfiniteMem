"""Scale probe: replay the recorded full-scale routes through any checkpoint.

The live route is computed before selection and does not depend on the binder, so the
routed histories recorded by `requirement_binding_fullscale run` (e3, characters arm) are
the histories any checkpoint would receive. This replays them in routed order (texts from
the base store and the cases' own histories) and scores the raw selection (before reply
closure and packing): exact, complete, surplus from the store, the case's other
conversations and the gold conversation. It is a fast proxy; the full run remains the
reported measurement.
usage: fullscale_frozen.py ROUTES.jsonl checkpoint [checkpoint ...]
"""
import json
import os
import hashlib
import sqlite3
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

sys.path.insert(0, ".")
from llm_memory_lab.store import Message  # noqa: E402
from research.context_development.requirement_binding import AVAILABLE, EXCLUDE, PARTIAL  # noqa: E402
from research.context_development.requirement_binding_fullscale import board_cases  # noqa: E402
from research.context_development.requirement_binding_joint import EncodedJointBinding  # noqa: E402

BOARDS = ["natural", "new-natural", "harder", "retained", "convomem-dev", "continuation-dev",
          "continuation-dev2"]
routes = Path(sys.argv[1])
records = [json.loads(line) for line in routes.read_text(encoding="utf8").splitlines()
           if line.strip()]
records = [r for r in records if r["arm"] == "characters"]
cases = {c["case_id"]: (b, c) for b, c in board_cases(BOARDS)}
store = sqlite3.connect("outputs/requirement-binding/natural-v1/fullscale/base.sqlite3")
fields = ("id", "conversation_id", "timestamp", "role", "text", "model", "reply_to")
base = {row[0]: dict(zip(fields, row)) for row in store.execute(
    f"SELECT {', '.join(fields)} FROM messages")}
others = {}
for b, c in cases.values():
    for m in c["history"]:
        others.setdefault(m["id"], m)
for ckpt in map(Path, sys.argv[2:]):
    out = ckpt / f"frozen-{routes.stem}.json"
    if not out.exists():
        model = EncodedJointBinding(ckpt / "model.onnx", ckpt / "head.npz",
                                    threads=int(__import__("os").environ.get("FROZEN_THREADS", "3")))
        # An interrupted replay can reuse only a validated prefix of this same run.
        progress = out.with_suffix(".resume")
        def publish(path, data):
            temp = path.with_suffix(path.suffix + ".tmp")
            with temp.open("w", encoding="utf8") as f:
                json.dump(data, f)
                f.flush()
                os.fsync(f.fileno())
            os.replace(temp, path)

        key = hashlib.sha256()
        for src in (routes, ckpt / "model.onnx", ckpt / "head.npz", Path(__file__),
                    Path("outputs/requirement-binding/natural-v1/fullscale/base.sqlite3"),
                    Path("research/context_development/requirement_binding_joint.py")):
            with src.open("rb") as f:
                key.update(hashlib.file_digest(f, "sha256").digest())
        key.update(json.dumps(cases, sort_keys=True).encode())
        result = []
        if progress.exists():
            saved = json.loads(progress.read_text(encoding="utf8"))
            result = saved["rows"]
            if (saved["key"] != key.hexdigest() or len(result) > len(records)
                    or any(x["case_id"] != r["case_id"] or x["board"] != cases[r["case_id"]][0]
                           or not set(x["selected"]) <= set(r["routed"])
                           for x, r in zip(result, records))):
                raise ValueError("Replay prefix validation failed")
        for r in records[len(result):]:
            board, case = cases[r["case_id"]]
            own = {m["id"]: m for m in case["history"]}
            history = [Message(**{f: (own.get(i) or base.get(i) or others[i]).get(f)
                                  for f in fields}) for i in r["routed"]]
            status, roles, _ = model.scores(Message(**case["question"]), history)
            binds = np.isin(status.argmax(axis=-1), (AVAILABLE, PARTIAL))
            if roles is None or not binds.any() or not history:
                selected = []
            else:
                keep = np.max(np.delete(roles, EXCLUDE, axis=-1), axis=-1) - roles[..., EXCLUDE]
                selected = [m.id for m, v in zip(history, keep[binds].max(axis=0)) if v > 0]
            result.append({"case_id": r["case_id"], "board": board, "selected": selected})
            publish(progress, {"key": key.hexdigest(), "rows": result})
        publish(out, result)
        if progress.exists():
            progress.unlink()
    table = defaultdict(Counter)
    for item in json.loads(out.read_text(encoding="utf8")):
        board, case = cases[item["case_id"]]
        r = next(x for x in records if x["case_id"] == item["case_id"])
        routed = set(r["routed"])
        own = {m["id"]: m["conversation_id"] for m in case["history"]}
        sel = set(item["selected"])
        options = [set(o) for o in case["accepted_selections"]]
        best = min(options, key=lambda o: (len(o - sel), len(sel - o)))
        t = table[board]
        t["n"] += 1
        routable = any(o <= routed for o in options)
        t["routable"] += routable
        t["exact"] += sel in options
        t["exact_routable"] += routable and sel in options
        t["complete"] += not (best - sel)
        gold_conversations = {own[i] for i in best if i in own}
        for i in sel - best:
            if i not in own:
                t["surplus_store"] += 1
            elif own[i] in gold_conversations:
                t["surplus_gold_conversation"] += 1
            else:
                t["surplus_case_other_conversation"] += 1
        t["selected"] += len(sel)
    print(ckpt)
    cols = ["n", "routable", "exact", "exact_routable", "complete", "selected", "surplus_store",
            "surplus_case_other_conversation", "surplus_gold_conversation"]
    short = ["n", "routable", "exact", "exR", "complete", "selected", "surStore", "surCaseOther",
             "surGoldConv"]
    print(f"{'board':20s}" + "".join(f"{c:>13s}" for c in short))
    total = Counter()
    for board in BOARDS:
        total.update(table[board])
        print(f"{board:20s}" + "".join(f"{table[board][c]:>13}" for c in cols))
    print(f"{'TOTAL':20s}" + "".join(f"{total[c]:>13}" for c in cols))
