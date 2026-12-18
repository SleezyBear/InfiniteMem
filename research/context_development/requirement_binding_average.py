"""Uniform weight average of snapshots of one joint-binding run (same architecture and plan).

Snapshot-to-snapshot oscillation is large on the open and full-scale boards. Averaging the
adapted layers and the head of consecutive snapshots of the same run is a standard way to
reduce that variance; it changes no architecture, data or objective. The optimizer state of
the latest snapshot is kept so the result can also serve as a training start. Writes
train.pt, model.onnx, head.npz (and the relation rendering marker) plus a receipt naming
every source snapshot and hash.

usage: python run_module.py research.context_development.requirement_binding_average \
           OUTPUT_DIR SNAPSHOT [SNAPSHOT ...]
"""
import argparse
import json
from pathlib import Path

import torch

from research.context_selection.data import digest, read

from .counterfactual_data import write_new
from .requirement_binding_joint_training import TrainableJointBinding, export


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("snapshots", type=Path, nargs="+")
    parser.add_argument("--threads", type=int, default=2)
    args = parser.parse_args()
    if args.output.exists():
        raise FileExistsError(args.output)
    receipts = [read(s / "receipt.json") for s in args.snapshots]
    plans = {str(s.parent / "plan.json") for s in args.snapshots}
    if len(plans) != 1:
        raise ValueError("Average snapshots of one run only")
    plan = read(Path(next(iter(plans))))
    relation = bool(plan.get("conversation_relation"))
    if any(bool(r.get("conversation_relation")) != relation for r in receipts):
        raise ValueError("Snapshots disagree on relation rendering")
    states = []
    for snapshot, receipt in zip(args.snapshots, receipts, strict=True):
        if digest(snapshot / "train.pt") != receipt["state_sha256"]:
            raise ValueError(f"{snapshot} does not match its receipt")
        states.append(torch.load(snapshot / "train.pt", weights_only=True, map_location="cpu"))
    model = TrainableJointBinding(plan["accounting"]["slot_capacity"], args.threads,
                                  relation=relation)
    with torch.no_grad():
        for part, values in (("native", model.backbone.native), ("head", model.head)):
            for name, value in values.items():
                value.copy_(torch.stack([s[part][name].float() for s in states]).mean(0)
                            .to(value.dtype))
    latest = max(range(len(receipts)), key=lambda i: receipts[i]["seen"])
    pending = args.output.with_name(args.output.name + "-pending")
    pending.mkdir(parents=True)
    torch.save({"native": model.backbone.native, "head": model.head,
                "optimizer": states[latest]["optimizer"]}, pending / "train.pt")
    graph, head = export(model, pending)
    receipt = {k: receipts[latest][k] for k in ("epoch", "updates", "seen", "paired",
                                                "inherited_updates")} | {
        "average_of": [str(s) for s in args.snapshots],
        "source_state_sha256": [r["state_sha256"] for r in receipts],
        "state_sha256": digest(pending / "train.pt"), "graph_sha256": graph,
        "head_sha256": head, "answering_calls": 0}
    if relation:
        receipt["conversation_relation"] = True
    write_new(pending / "receipt.json", receipt)
    pending.rename(args.output)
    print(json.dumps(receipt, indent=1))


if __name__ == "__main__":
    main()
