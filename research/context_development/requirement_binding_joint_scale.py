"""Selection quality of the deployed route when an open board sits inside 25,000 originals.

Open development cases are appended to a copy of the registered 25,000-original snapshot
(one shared store; original ids are unique), and each request runs through the unchanged
live route with the joint binder. Scoring uses only the case's own reviewed labels:

- routing recall: whether some accepted option was fully routed;
- in-case exact: the selection restricted to the case's own originals equals an option;
- foreign: selected originals from outside the case's history. They are reported as an
  unverified count and are never counted as misleading or as correct;
- strict exact: in-case exact with no foreign selection.

No labels reach the route or the binder; zero answering-model calls.
"""

import argparse
import json
import sqlite3
import sys
from contextlib import closing
from pathlib import Path
from time import perf_counter

from llm_memory_lab.store import Message
from research.context_selection.data import digest, read

from .counterfactual_data import DESTINATION, write_new
from .requirement_binding_evaluation import configuration
from .requirement_binding_joint import EncodedJointBinding
from .requirement_binding_joint_evaluation import JOINT_BOARDS
from .requirement_binding_live import BindingCapacityFailure, live_binding
from .requirement_binding_resources import MAP, SCALE, peak_set, snapshot_copy


def run(args):
    sys.path.insert(0, str(Path("scripts").resolve()))
    from .audit_live_inputs import load_settings
    from .bounded_runtime import BatchStockRuntime
    from .semantic_features import MappedSemanticFeatures

    args.output.mkdir(parents=True, exist_ok=True)
    tag = "+".join(args.boards)
    result_path = args.output / f"scale-{tag}-{args.allowance}.json"
    partial = result_path.with_suffix(".partial.jsonl")
    cases = []
    for board in args.boards:
        cases += [(board, row) for row in read(JOINT_BOARDS[board][0])["cases"]]
    store = args.output / f"store-{tag}.sqlite3"
    originals = {}
    for _, row in cases:
        for m in row["history"]:
            if m["id"] in originals and originals[m["id"]] != m:
                raise ValueError(f"Two boards disagree about original {m['id']}")
            originals[m["id"]] = m
    if not store.exists():
        snapshot_copy(SCALE / "natural.sqlite3", store)
        snapshot_copy(SCALE / "natural.tokens.sqlite3", store.with_suffix(".tokens.sqlite3"))
        with closing(sqlite3.connect(store)) as db:
            stored = {r[0]: r[1:] for r in db.execute(
                "SELECT id, conversation_id, timestamp, role, text, model, reply_to FROM messages")}
        fields = ("conversation_id", "timestamp", "role", "text", "model", "reply_to")
        # Some open-board conversations are themselves registered originals. Identical
        # originals are reused as stored; any other id clash is refused.
        for i, m in originals.items():
            if i in stored and stored[i] != tuple(m.get(f) for f in fields):
                raise ValueError(f"Board original differs from the registered one: {i}")
        missing = [Message(**m) for i, m in originals.items() if i not in stored]
        with BatchStockRuntime(store, token_capacity=configuration(args.allowance)) as runtime:
            runtime.extend(missing)
    done = set()
    if partial.exists():
        done = {json.loads(line)["case_id"] for line in partial.read_text(encoding="utf8").splitlines()}
    capacity = configuration(args.allowance)
    settings = load_settings(read(DESTINATION.parent / "takeover-qaconv-freeze.json"))
    graph, head = args.checkpoint / "model.onnx", args.checkpoint / "head.npz"
    model = EncodedJointBinding(graph, head, threads=args.threads)
    with BatchStockRuntime(store, token_capacity=capacity) as runtime, \
            partial.open("a", encoding="utf8") as handle:
        semantic = MappedSemanticFeatures(MAP, runtime.encoder.encoder, canonical_spans=True)
        for board, row in cases:
            if row["case_id"] in done:
                continue
            question = Message(**row["question"])
            begin = perf_counter()
            try:
                out = live_binding(runtime, question, settings, capacity, semantic, model,
                                   matched_tokens=args.allowance == "matched-tokens")
                record = {"routed": list(out.get("routed", ())), "raw": list(out.get("raw_union", ())),
                          "delivered": list(out["delivered"]), "capacity_failure": False}
            except BindingCapacityFailure as error:
                record = {"routed": list(error.routed), "raw": list(error.originals),
                          "delivered": [], "capacity_failure": True}
            record |= {"case_id": row["case_id"], "board": board,
                       "wall_ms": (perf_counter() - begin) * 1000}
            handle.write(json.dumps(record) + "\n")
            handle.flush()
    records = {json.loads(l)["case_id"]: json.loads(l)
               for l in partial.read_text(encoding="utf8").splitlines() if l.strip()}
    summary = {}
    for board, row in cases:
        r = records[row["case_id"]]
        own = {m["id"] for m in row["history"]}
        options = [set(o) for o in row["accepted_selections"]]
        raw = set(r["raw"])
        inside, foreign = raw & own, raw - own
        s = summary.setdefault(board, {"requests": 0, "routing_recall": 0, "in_case_exact": 0,
                                       "strict_exact": 0, "foreign_originals": 0,
                                       "requests_with_foreign": 0, "capacity_failures": 0,
                                       "routed_originals": 0})
        s["requests"] += 1
        s["routing_recall"] += any(o <= set(r["routed"]) for o in options)
        s["in_case_exact"] += any(inside == o for o in options)
        s["strict_exact"] += any(inside == o for o in options) and not foreign
        s["foreign_originals"] += len(foreign)
        s["requests_with_foreign"] += bool(foreign)
        s["capacity_failures"] += r["capacity_failure"]
        s["routed_originals"] += len(r["routed"])
    for s in summary.values():
        s["routed_originals_mean"] = s.pop("routed_originals") / s["requests"]
    write_new(result_path, {
        "checkpoint": str(args.checkpoint), "allowance": args.allowance, "summary": summary,
        "board_originals": len(originals), "peak_bytes": peak_set(),
        "rosters": {b: digest(JOINT_BOARDS[b][0]) for b in args.boards},
        "model_receipt_sha256": digest(args.checkpoint / "receipt.json"), "answering_calls": 0,
    })
    print(json.dumps(summary, indent=1))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("checkpoint", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("boards", nargs="+")
    parser.add_argument("--allowance", default="characters", choices=("characters", "matched-tokens"))
    parser.add_argument("--threads", type=int, default=1)
    run(parser.parse_args())
