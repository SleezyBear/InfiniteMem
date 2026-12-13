"""Replay request-conditioned binding checkpoints on fixed routes against genuine Compression.

Routes and Compression outputs are captured once per board through the unchanged live
runtime (the same ``ticket`` path that captured the earlier boards) and then frozen. The
model sees only the routed originals and the request; labels are read only for scoring.
"""

import argparse
import json
from collections import Counter, defaultdict
from pathlib import Path
from time import perf_counter

from research.context_selection.data import digest, read

from .counterfactual_data import write_new
from .counterfactual_live import CAPACITIES
from .requirement_binding_evaluation import BOARDS, configuration, replay
from .requirement_binding_joint import EncodedJointBinding

NATURAL = Path("outputs/requirement-binding/natural-v1")
JOINT_BOARDS = {
    **BOARDS,
    "convomem-dev": (NATURAL / "convomem-dev.json", NATURAL / "convomem-dev-routes.json"),
    "continuation-dev": (NATURAL / "continuation-dev.json", NATURAL / "continuation-dev-routes.json"),
    "continuation-dev2": (NATURAL / "continuation-dev2.json",
                          NATURAL / "continuation-dev2-routes.json"),
}


def capture(board, limit=None):
    """Freeze live routes and genuine Compression for a new open development board."""
    from .counterfactual_live import saved_stack, ticket

    source, path = JOINT_BOARDS[board]
    partial = path.with_name(path.stem + "-partial.jsonl")
    roster = read(source)["cases"][:limit] if limit else read(source)["cases"]
    done = set()
    if partial.exists():
        done = {(json.loads(line)["case_id"], json.loads(line)["arm"])
                for line in partial.read_text(encoding="utf8").splitlines() if line.strip()}
    encoders = saved_stack()
    token_capacity = configuration("matched-tokens")
    begin = perf_counter()
    with partial.open("a", encoding="utf8") as handle:
        for row in roster:
            for allowance in CAPACITIES:
                if (row["case_id"], allowance) in done:
                    continue
                record = ticket(row, allowance, token_capacity if allowance == "matched-tokens"
                                else None, encoders, None, {})
                handle.write(json.dumps(record) + "\n")
                handle.flush()
    records = [json.loads(line) for line in partial.read_text(encoding="utf8").splitlines()
               if line.strip()]
    if limit is None:
        write_new(path, {"population": board, "roster_sha256": digest(source),
                         "records": records, "answering_calls": 0})
    print(json.dumps({"captured": len(records), "seconds": perf_counter() - begin}))


def breakdown(source, result):
    cases = {row["case_id"]: row for row in read(source)["cases"]}
    groups = defaultdict(Counter)
    for record in result["records"]:
        row = cases[record["case_id"]]
        delivered = set() if record["capacity_failure"] else set(record["native_union"])
        accepted = [set(a) for a in row["accepted_selections"]]
        kind = row.get("distinction") or row["status"]
        g = groups[(kind, record["arm"])]
        g["requests"] += 1
        g["exact"] += delivered in accepted
        g["complete"] += any(a <= delivered for a in accepted)
        best = min(accepted, key=lambda a: (len(a - delivered), len(delivered - a)))
        g["missing"] += len(best - delivered)
        g["surplus"] += len(delivered - best)
    return {f"{k}|{arm}": dict(v) for (k, arm), v in sorted(groups.items())}


def evaluate(directory, boards, threads):
    receipt = read(directory / "receipt.json") if (directory / "receipt.json").exists() else {}
    graph, head = directory / "model.onnx", directory / "head.npz"
    if receipt and (digest(graph) != receipt.get("graph_sha256")
                    or digest(head) != receipt.get("head_sha256")):
        raise ValueError("The exported checkpoint changed")
    model = EncodedJointBinding(graph, head, threads=threads)
    summary = {}
    for board in boards:
        source, baseline = JOINT_BOARDS[board]
        output = directory / f"joint-replay-{board}.json"
        if output.exists():
            result = read(output)
        else:
            begin = perf_counter()
            result = replay(model, source, baseline)
            result |= {"breakdown": breakdown(source, result),
                       "graph_sha256": digest(graph), "head_sha256": digest(head),
                       "baseline_sha256": digest(baseline), "roster_sha256": digest(source),
                       "elapsed_seconds": perf_counter() - begin, "answering_calls": 0}
            write_new(output, result)
        summary[board] = {
            arm: {name: result[part][arm][name] for part in ("results", "history_results")
                  for name in ("requests", "exact", "complete", "surplus_originals",
                               "missing_originals", "false_empty", "gains", "losses",
                               "capacity_failure", "verified_misleading")
                  if part == "results" or name in ("requests", "exact", "complete")}
            | {"history_exact": result["history_results"][arm]["exact"],
               "history_requests": result["history_results"][arm]["requests"],
               "history_complete": result["history_results"][arm]["complete"]}
            for arm in CAPACITIES
        }
    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--capture", choices=["convomem-dev", "continuation-dev", "continuation-dev2"])
    parser.add_argument("--limit", type=int)
    parser.add_argument("--checkpoint", type=Path)
    parser.add_argument("--boards", nargs="+", default=list(JOINT_BOARDS))
    parser.add_argument("--threads", type=int, default=1)
    args = parser.parse_args()
    if args.capture:
        capture(args.capture, args.limit)
        return
    print(json.dumps(evaluate(args.checkpoint, args.boards, args.threads), indent=1))


if __name__ == "__main__":
    main()
