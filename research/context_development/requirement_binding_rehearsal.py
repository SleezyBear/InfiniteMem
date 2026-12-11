"""Continue trained binding weights on verified natural requests and dependencies."""

import argparse
from collections import Counter, OrderedDict
from dataclasses import replace
from hashlib import sha256
from pathlib import Path
from shutil import copyfile

import torch

from research.context_selection.data import digest, read

from .counterfactual_data import key, write_new
from .counterfactual_deep_training import pin, roster
from .requirement_binding import originals_for
from .requirement_binding_training import (
    OUTPUT,
    TrainableBinding,
    additional_fitting,
    load,
    observed_row,
    preflight,
    train,
)
from .requirement_supervision import prepare_annotations
from .requirement_verified_slots import restore

SUPPLEMENTS = (
    "natural-reviewed-fit", "reviewed-reply-fitting", "meeting-reviewed-fit",
    "earlier-verified-diverse-fit", "natural-followup-reviewed-fit",
    "earlier-verified-distinct-fit", "meeting-binding-followup-fit",
)
REQUEST_INTERVENTIONS = {
    "same_history_changed_requirement", "same_history_different_question",
    "same_history_reviewed_meaning_change", "same_history_requested_fact_vs_supplied_fact",
    "question_resolves_referent", "same_history_changed_time",
}


class FrozenPrefixMemo:
    """Reuse only identical inputs to the immutable ONNX encoder prefix."""

    def __init__(self, session, limit=16 * 2**20):
        self.session = session
        self.limit = limit
        self.bytes = self.hits = self.misses = 0
        self.active = OrderedDict()

    def run(self, outputs, inputs):
        ids, mask = inputs["input_ids"], inputs["attention_mask"]
        key = (tuple(outputs), ids.shape, sha256(ids.tobytes() + mask.tobytes()).digest())
        if key in self.active:
            self.hits += 1
            self.active.move_to_end(key)
            return self.active[key][0]
        self.misses += 1
        result = self.session.run(outputs, inputs)
        size = sum(a.nbytes for a in result)
        if size <= self.limit:
            while self.bytes + size > self.limit:
                _, (_, previous) = self.active.popitem(last=False)
                self.bytes -= previous
            self.active[key] = (result, size)
            self.bytes += size
        return result


def absolute_exclusions(rows, pairs, annotations):
    """Keep verified transition negatives even when absolute admission is high."""
    by_id = {row["case_id"]: row for row in rows}
    counts, records = Counter(), []
    for edge in pairs:
        if edge["type"] not in REQUEST_INTERVENTIONS:
            continue
        left, right = by_id[edge["left"]], by_id[edge["right"]]
        if left["history"] != right["history"]:
            continue
        a, b = (annotations[row["case_id"]] for row in (left, right))
        if not (a.bindings and b.bindings and a.complete and b.complete):
            continue
        for row, annotation, ids in (
            (left, a, edge["became_necessary"]), (right, b, edge["became_unnecessary"]),
        ):
            certified = frozenset(ids)
            if certified & frozenset().union(*annotation.selections):
                raise ValueError("A scoped transition negative is an accepted alternative")
            current = annotations[row["case_id"]]
            added = certified - current.excluded
            if not added:
                continue
            counts[edge["type"]] += len(added)
            annotations[row["case_id"]] = replace(current, excluded=current.excluded | added)
            records.append({
                "case_id": row["case_id"], "source_pair": [edge["left"], edge["right"]],
                "type": edge["type"], "verified_excluded": sorted(added),
            })
    return counts, records


def fitting_probe(model, rows, annotations):
    """Measure fit on the same source-verified examples before and after training."""
    observed = set()
    groups = {status: [] for status in ("sufficient", "insufficient", "no_history_needed")}
    for row in sorted(rows, key=lambda item: key("binding-fit-probe-v1", item["case_id"])):
        stage = row["status"]
        annotation = annotations[row["case_id"]]
        identities = set(row["source_dialogues"])
        if (len(groups[stage]) >= 24 or not annotation.bindings or identities & observed):
            continue
        groups[stage].append(row)
        observed.update(identities)
    totals, records = {}, []
    with torch.no_grad():
        for status, examples in groups.items():
            counts = Counter()
            for row in examples:
                question, history = observed_row(row)
                states, roles, _ = model.scores(question, history)
                delivered, _ = originals_for(states.numpy(), roles.numpy() if roles is not None
                                             else None, history)
                selected = frozenset(delivered)
                targets = annotations[row["case_id"]].selections
                closest = min(targets, key=lambda t: (len(t - selected), len(selected - t)))
                counts.update({
                    "requests": 1, "exact": selected in targets,
                    "complete": closest <= selected, "extra": len(selected - closest),
                    "missing": len(closest - selected),
                    "false_empty": not selected and bool(closest),
                })
                records.append({"case_id": row["case_id"], "selected": list(delivered)})
            totals[status] = dict(counts)
    return {"fitting_only": True, "totals": totals, "records": records, "answering_calls": 0}


def run(args):
    original_plan = read(args.parent.parent / "plan.json")
    previous = read(args.parent / "receipt.json")
    if previous["seen"] != original_plan["fitting_views"]:
        raise ValueError("Start the expanded rehearsal from a completed fitting pass")
    rows, pairs, scope, replies, inherited = roster()
    if original_plan["inherited_roster"] != inherited:
        raise ValueError("The original verified training inventory differs")
    source_pin, restored = restore(rows, inherited)
    paths = [OUTPUT / (name + ".json") for name in SUPPLEMENTS]
    pairs, pins, new = additional_fitting(paths, rows, pairs, scope + replies)
    annotations, capacity, counts = prepare_annotations(rows, pairs)
    if capacity != original_plan["slot_capacity"]:
        raise ValueError(f"Verified requirement capacity changed to {capacity}")
    exclusions, exclusion_records = absolute_exclusions(rows, pairs, annotations)
    source_files = {name: Path(__file__).with_name(name) for name in (
        "requirement_binding.py", "requirement_binding_training.py",
        "requirement_supervision.py", "requirement_verified_slots.py", Path(__file__).name,
    )}
    record = {
        "prior_checkpoint_sha256": digest(args.parent / "receipt.json"),
        "encoder_parent": original_plan["encoder_parent"],
        "slot_capacity": capacity, "inherited_roster": inherited,
        "additional_training_sha256": pins, "fitting_views": len(rows),
        "fitting_pairs": len(pairs), "verified_verbatim_supplement": new,
        "restored_typed_source_bindings": restored, "typed_source_binding_sha256": source_pin,
        "annotation_sources": dict(counts), "optimizer_updates_before_this_phase":
        previous["updates"], "decision_matched": True, "threads": args.threads,
        "verified_absolute_transition_exclusions": dict(exclusions),
        "profiling_cache": "bounded 16 MiB exact frozen training prefix only",
        "code_sha256": {name: digest(path) for name, path in source_files.items()},
        "answering_calls": 0,
    }
    if args.audit_only:
        write_new(args.output, record)
        return
    directory = args.output
    directory.mkdir(parents=True, exist_ok=True)
    pin(directory / "plan.json", record)
    code = directory / "code"
    code.mkdir(exist_ok=True)
    for name, source in source_files.items():
        saved = code / name
        if not saved.exists():
            copyfile(source, saved)
        elif digest(saved) != record["code_sha256"][name]:
            raise ValueError(f"The saved fitting implementation changed: {name}")
    pin(directory / "verified-transition-exclusions.json", {
        "records": exclusion_records, "answering_calls": 0,
    })
    model = TrainableBinding(capacity, args.threads, decision_matched=True)
    encoder = model.backbone.encoder
    memo = FrozenPrefixMemo(encoder.session)
    encoder.session = memo
    optimizer = torch.optim.Adam([
        {"params": list(model.head.values()), "lr": 2e-4},
        {"params": list(model.backbone.native.values()), "lr": 2e-5},
    ], foreach=True)
    load(args.parent, model, optimizer)
    receipt = directory / "preflight.json"
    if not receipt.exists():
        write_new(receipt, preflight(model, rows, annotations, directory))
    before = directory / "fitting-probe-before.json"
    if not before.exists():
        write_new(before, fitting_probe(model, rows, annotations))
    train(model, optimizer, rows, pairs, annotations, directory, args.epochs)
    after = directory / f"fitting-probe-after-{args.epochs:02d}.json"
    if not after.exists():
        write_new(after, fitting_probe(model, rows, annotations))
    usage = directory / f"training-prefix-reuse-{args.epochs:02d}.json"
    if not usage.exists():
        write_new(usage, {"hits": memo.hits, "misses": memo.misses, "bytes": memo.bytes,
                          "limit_bytes": memo.limit, "answering_calls": 0})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("parent", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--threads", type=int, default=3)
    parser.add_argument("--epochs", type=int, default=1)
    parser.add_argument("--audit-only", action="store_true")
    args = parser.parse_args()
    torch.set_num_threads(args.threads)
    torch.set_num_interop_threads(1)
    run(args)
