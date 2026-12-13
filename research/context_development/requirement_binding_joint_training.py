"""Train request-conditioned requirement binding on a rebalanced, verified natural roster.

Starts from the latest relative-surplus weights and Adam state. The roster keeps every
reviewed, verbatim and natural fitting request, keeps bounded samples of the templated
Topical-Chat phrase tasks and the Schema-Guided slot tasks (whole families, so verified
contrast pairs stay intact), and adds persona-separated ConvoMem supervision whose
within-history negatives are mechanically certified. Unknown originals stay masked.
"""

import argparse
import json
from hashlib import sha256
from collections import Counter
from pathlib import Path
from time import perf_counter, time_ns

import numpy as np
import torch
from torch.nn import functional as F

from research.context_selection.data import digest, read

from .counterfactual_data import key, write_new
from .counterfactual_student import GAIN
from .counterfactual_verified_scale import audited_pairs, reason_to_exclude
from .necessity_attention import COSINE, SINE
from .requirement_binding import originals_for
from .requirement_binding_joint import RENDERING, EncodedJointBinding, JointTokens, joined
from .requirement_binding_rehearsal import absolute_exclusions
from .requirement_binding_training import (
    OUTPUT,
    TrainableBinding,
    additional_fitting,
    alternatives_loss,
    annotated_loss,
    binding_decision_margin,
    counterfactual_loss,
    examples_for_pass,
    load,
    observed_row,
    peak_bytes,
)
from .requirement_scope_exclusion_training import materialize
from .requirement_supervision import prepare_annotations
from .requirement_surplus_rehearsal import additional_exclusions

LATEST = OUTPUT / "surplus-verified-relative/e01"
NATURAL = OUTPUT / "natural-v1"
TEMPLATE_KINDS = {"preference", "experience", "joint_facts", "local_chat_fact", "chronology",
                  "historical_prefix"}
SGD_PREFIXES = ("Restaurants", "Flights", "Movies", "Events", "Services", "Calendar", "Hotels",
                "Buses", "RideSharing", "Homes", "Media", "Music", "Travel", "Weather", "Banks",
                "RentalCars", "Payment", "Trains", "Alarm", "Messaging")


def torch_select(values, mask):
    return values[torch.from_numpy(np.asarray(mask))]


class TrainableJointBinding(TrainableBinding):
    """Same backbone, adapted layers and head; the request shares each encoder window."""

    def __init__(self, slots, threads, *, relation=False):
        super().__init__(slots, threads, decision_matched=True)
        self.joint = JointTokens.load()
        self.joint.relation = relation

    def encode(self, question, history):
        prefix = self.backbone.encoder
        windows = list(self.joint.windows(question, history))
        parts = [None] * len(windows)
        for inputs, order in self.joint.batches(windows):
            frozen = prefix.session.run(list(prefix.outputs), inputs)
            state = {k: torch.from_numpy(v) for k, v in zip(prefix.outputs, frozen, strict=True)}
            hidden = state[self.backbone.layers[0].input]
            for layer in self.backbone.layers:
                hidden = layer.forward(hidden, state[COSINE], state[SINE], state[layer.mask],
                                       self.backbone.native)
            hidden = F.layer_norm(hidden, (prefix.width,), self.backbone.native[GAIN], eps=1e-5)
            projected = torch.tanh(hidden @ self.head["tokens"])
            for row, (index, groups) in enumerate(order):
                parts[index] = (projected[row, :len(groups)], groups)
        tokens, size, owners = joined(parts, torch.cat, torch_select)
        return tokens, size, torch.from_numpy(owners)


def category(row):
    service = row.get("source_service") or ""
    if service == "Topical-Chat human dialogue" and row.get("distinction") in TEMPLATE_KINDS:
        return "template_phrase"
    if service.startswith(SGD_PREFIXES):
        return "sgd_slot"
    if row["status"] == "no_history_needed" and not row.get("original_request_verified"):
        return "authored_self_contained"
    return "reviewed_or_natural"


def rebalance(rows, pairs, caps):
    """Keep whole families in a stable hash order up to each category's cap."""
    families = {}
    for row in rows:
        families.setdefault((category(row), row.get("family") or row["case_id"]), []).append(row)
    kept, used = [], Counter()
    for (kind, family), members in sorted(families.items(),
                                         key=lambda kv: key("rebalance-v1", kv[0][1])):
        cap = caps.get(kind)
        if cap is not None and used[kind] >= cap:
            continue
        kept.extend(members)
        used[kind] += len(members)
    identities = {row["case_id"] for row in kept}
    kept_pairs = [p for p in pairs if p["left"] in identities and p["right"] in identities]
    return kept, kept_pairs, dict(used)


def roster(caps, natural_files, emphasis=None, certified=None):
    prior = read(OUTPUT / "rehearsal/plan.json")
    rows, pairs, _ = materialize(prior)
    pairs, pins, _ = additional_fitting([OUTPUT / "natural-scoped-contrast-fit.json"], rows, pairs,
                                        ())
    inherited_ids = sha256("\n".join(sorted(r["case_id"] for r in rows)).encode()).hexdigest()
    before = Counter(category(r) for r in rows)
    rows, pairs, used = rebalance(rows, pairs, caps)
    existing = {r["case_id"] for r in rows}
    added = Counter()
    for path in natural_files:
        receipt = read(path.with_name(f"{path.stem}-receipt.json"))
        if digest(path) != receipt["sha256"]:
            raise ValueError(f"A natural supervision file changed: {path}")
        pins[str(path)] = receipt["sha256"]
        payload = read(path)
        if payload.get("pairs"):
            # Matched counterfactual endpoints in a reviewed file are audited like the
            # inherited pairs: the label change must be verified on both endpoints.
            approved, audit = audited_pairs(payload["cases"], payload["pairs"])
            if len(approved) != len(payload["pairs"]):
                raise ValueError(f"Unverified counterfactual pairs in {path}: {dict(audit)}")
            pairs = [*pairs, *approved]
            added["pairs:" + path.stem] += len(approved)
        for row in payload["cases"]:
            reason = reason_to_exclude(row)
            if reason or row["case_id"] in existing:
                raise ValueError(f"Invalid natural fitting row {row['case_id']}: {reason}")
            rows.append(row)
            existing.add(row["case_id"])
            added[row["distinction"]] += 1
            # A reviewed file may be emphasized: each extra copy is a distinct view of the
            # same verified row, so the pass order and annotations stay per view.
            for copy in range(2, (emphasis or {}).get(path.stem, 1) + 1):
                rows.append(row | {"case_id": f"{row['case_id']}#view{copy}"})
                added[row["distinction"] + "_emphasis"] += 1
    annotations, capacity, sources = prepare_annotations(rows, pairs)
    absolute_exclusions(rows, pairs, annotations)
    outside = read(OUTPUT / "verified-outside-scope-exclusions.json")["exclusions"]
    within = read(OUTPUT / "verified-within-scope-exclusions.json")["exclusions"]
    for case, annotation in annotations.items():
        if case in outside or case in within:
            annotations[case] = additional_exclusions(case, annotation, outside, within)
    certified_added = 0
    if certified is not None:
        record = read(certified)
        if record["roster_case_ids_sha256"] != inherited_ids:
            raise ValueError("The certified exclusions belong to a different inherited roster")
        pins[str(certified)] = digest(certified)
        for case, annotation in annotations.items():
            ids = record["exclusions"].get(case)
            if ids:
                before_count = len(annotation.excluded)
                annotations[case] = additional_exclusions(case, annotation, {case: ids}, {})
                certified_added += len(annotations[case].excluded) - before_count
    accounting = {
        "inherited_by_category": dict(before), "kept_by_category": used,
        "natural_added": dict(added), "fitting_views": len(rows), "fitting_pairs": len(pairs),
        "annotation_sources": dict(sources), "slot_capacity": capacity, "pins": pins,
        "certified_exclusions_added": certified_added,
    }
    return rows, pairs, annotations, capacity, accounting


def export(model, directory):
    graph, head = directory / "model.onnx", directory / "head.npz"
    graph.write_bytes(model.backbone.exported())
    np.savez(head, **{name: value.detach().numpy() for name, value in model.head.items()})
    if model.joint.relation:
        (directory / RENDERING).write_text(json.dumps({"conversation_relation": True}))
    return digest(graph), digest(head)


def parity(model, rows, directory, count=8):
    """Exported CPU inference must reproduce the trainable model's joint decisions."""
    graph, head = directory / "model.onnx", directory / "head.npz"
    cpu = EncodedJointBinding(graph, head, threads=1)
    largest, agreed = 0.0, 0
    with torch.no_grad():
        for row in rows[:count]:
            question, history = observed_row(row)
            train = [None if v is None else v.numpy() for v in model.scores(question, history)]
            deployed = cpu.scores(question, history)
            for a, b in zip(train, deployed, strict=True):
                if a is not None:
                    largest = max(largest, float(np.max(np.abs(a - b))))
            expected = originals_for(train[0], train[1], history)[0]
            agreed += expected == cpu.select(question, history)[0]
    return {"requests": count, "agreed": agreed, "largest_score_difference": largest}


def save(directory, model, optimizer, metrics, *, export_graph=False):
    temporary = directory.with_name(f"{directory.name}-pending-{time_ns()}")
    temporary.mkdir()
    training = temporary / "train.pt"
    torch.save({"native": model.backbone.native, "head": model.head,
                "optimizer": optimizer.state_dict()}, training)
    metrics = metrics | {"state_sha256": digest(training)}
    if export_graph:
        graph, head = export(model, temporary)
        metrics |= {"graph_sha256": graph, "head_sha256": head}
        if model.joint.relation:
            metrics |= {"conversation_relation": True}
    write_new(temporary / "receipt.json", metrics)
    temporary.rename(directory)


def latest_partial(directory, name):
    parts = sorted(directory.glob(f"{name}-[0-9][0-9][0-9][0-9][0-9][0-9]"))
    return parts[-1] if parts else None


def exactness_loss(scores, annotation, history, gamma=1.0, complete_only=False,
                   negative_only=False):
    """Set-level term for the all-or-nothing decision the decoder makes.

    The per-original selection loss averages over originals, so one known negative near
    the boundary (or one weak needed original) carries a small share of the loss although
    it alone breaks an exact selection. For each accepted option this term asks the weakest
    needed original and the strongest known negative to sit on opposite sides of the
    deployed decision threshold with margin gamma; alternatives combine as before.
    Unannotated originals stay outside the loss.

    The positive side is applied only when the row's labels cover every present original:
    only then is the exact set known. Where originals are unlabeled, lifting the weakest
    needed original also lifts its unlabeled neighbours with nothing to hold them back
    (joint-e4 over-selected unlabeled system prompts of slot dialogues this way). The
    negative side only lowers verified negatives and is always applied.
    """
    state, roles = scores[0], scores[1]
    if roles is None:
        return state.new_zeros(())
    margin = binding_decision_margin(state, roles)
    present = {m.id: i for i, m in enumerate(history)}
    exclusion = {present[i] for i in annotation.excluded if i in present}
    certified = frozenset().union(*annotation.selections) if annotation.complete else frozenset()
    labeled = {present[i] for i in frozenset().union(*annotation.selections) if i in present}
    known = len(labeled | exclusion | {present[i] for i in certified if i in present}) == len(present)
    terms = []
    for option in annotation.selections:
        positives = sorted(present[i] for i in option)
        negatives = sorted(exclusion | {present[i] for i in certified - option})
        term = margin.new_zeros(())
        if positives and not negative_only and (known or not complete_only):
            term = term + F.softplus(gamma - margin[positives].min())
        if negatives:
            term = term + F.softplus(gamma + margin[negatives].max())
        terms.append(term)
    return alternatives_loss(terms)


def train(model, optimizer, rows, pairs, annotations, directory, epochs, *, every, start,
          exactness=0.0, exactness_known_only=False, exactness_negative_only=False):
    inherited = read(start / "receipt.json")["updates"]
    for epoch in range(1, epochs + 1):
        target = directory / f"e{epoch:02d}"
        if target.is_dir():
            load(target, model, optimizer)
            continue
        parent = latest_partial(directory, target.name)
        if parent is None and epoch > 1:
            parent = directory / f"e{epoch - 1:02d}"
        previous = read(parent / "receipt.json") if parent else {}
        if parent:
            load(parent, model, optimizer)
        cursor = previous.get("seen", 0) if previous.get("epoch") == epoch else 0
        updates = previous.get("updates", inherited)
        accumulated = previous.get("loss_sum", 0.0) if cursor else 0.0
        seconds = previous.get("training_seconds", 0.0) if cursor else 0.0
        started, seen, batch, paired = perf_counter(), 0, 0, previous.get("paired", 0)
        last = cursor
        optimizer.zero_grad(set_to_none=True)

        def receipt():
            return {"epoch": epoch, "updates": updates, "seen": seen, "paired": paired,
                    "inherited_updates": inherited, "loss_sum": accumulated,
                    "training_seconds": seconds + perf_counter() - started,
                    "peak_training_bytes": peak_bytes(), "answering_calls": 0}

        def step():
            nonlocal batch, updates
            for parameter in model.parameters:
                if parameter.grad is not None:
                    parameter.grad.div_(batch)
            torch.nn.utils.clip_grad_norm_(model.parameters, 5, error_if_nonfinite=True)
            optimizer.step()
            optimizer.zero_grad(set_to_none=True)
            batch = 0
            updates += 1

        for group, edge in examples_for_pass(rows, pairs, epoch):
            seen += len(group)
            if seen <= cursor:
                continue
            results, losses = [], []
            for row in group:
                question, history = observed_row(row)
                scores = model.scores(question, history)
                loss, inclusion, matched = annotated_loss(model, scores,
                                                          annotations[row["case_id"]], history)
                if exactness:
                    loss = loss + exactness * exactness_loss(
                        scores, annotations[row["case_id"]], history,
                        complete_only=exactness_known_only,
                        negative_only=exactness_negative_only)
                losses.append(loss)
                results.append((scores, inclusion, matched,
                                {m.id: i for i, m in enumerate(history)}))
            total = sum(losses)
            if edge:
                total = total + 0.4 * counterfactual_loss(*results, edge)
                paired += 1
            total.backward()
            accumulated += float(total.detach())
            batch += len(group)
            if batch >= 8:
                step()
                if seen - last >= every:
                    save(directory / f"{target.name}-{seen:06d}", model, optimizer, receipt(),
                         export_graph=True)
                    last = seen
                    print(json.dumps(receipt()), flush=True)
        if batch:
            step()
        save(target, model, optimizer, receipt(), export_graph=True)
        print(json.dumps(receipt()), flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--threads", type=int, default=3)
    parser.add_argument("--epochs", type=int, default=1)
    parser.add_argument("--every", type=int, default=2048)
    parser.add_argument("--template-cap", type=int, default=700)
    parser.add_argument("--sgd-cap", type=int, default=2800)
    parser.add_argument("--self-contained-cap", type=int, default=900)
    parser.add_argument("--natural", type=Path, action="append",
                        default=[NATURAL / "convomem-train.json"])
    parser.add_argument("--preflight-only", action="store_true")
    parser.add_argument("--start", type=Path, default=LATEST)
    parser.add_argument("--emphasis", action="append", default=[],
                        help="FILE_STEM=K repeats a reviewed natural file as K distinct views")
    parser.add_argument("--certified", type=Path,
                        help="mechanically certified within-scope exclusions to add")
    parser.add_argument("--head-lr", type=float, default=2e-4)
    parser.add_argument("--native-lr", type=float, default=2e-5)
    parser.add_argument("--conversation-relation", action="store_true",
                        help="render each original's conversation relative to the request")
    parser.add_argument("--exactness-negative-only", action="store_true",
                        help="apply only the verified-negative side of the exactness term")
    parser.add_argument("--exactness-known-only", action="store_true",
                        help="apply the positive exactness side only to fully labeled rows")
    parser.add_argument("--exactness", type=float, default=0.0,
                        help="weight of the set-level exactness term (0 keeps the old loss)")
    args = parser.parse_args()
    torch.set_num_threads(args.threads)
    torch.set_num_interop_threads(1)
    if torch.version.cuda or torch.version.hip:
        raise RuntimeError("Use the pinned CPU training environment")
    caps = {"template_phrase": args.template_cap, "sgd_slot": args.sgd_cap,
            "authored_self_contained": args.self_contained_cap}
    emphasis = {k: int(v) for k, v in (item.split("=") for item in args.emphasis)}
    rows, pairs, annotations, capacity, accounting = roster(caps, args.natural, emphasis,
                                                            args.certified)
    accounting["emphasis"] = emphasis
    args.output.mkdir(parents=True, exist_ok=True)
    code = {name: digest(Path(__file__).with_name(name)) for name in (
        "requirement_binding.py", "requirement_binding_joint.py", "requirement_supervision.py",
        "requirement_binding_training.py", "convomem_supervision.py",
        "requirement_certified_exclusions.py", Path(__file__).name)}
    plan = {"start_checkpoint": str(args.start), "start_state_sha256": read(
        args.start / "receipt.json")["state_sha256"], "caps": caps, "accounting": accounting,
        "code_sha256": code, "threads": args.threads, "head_lr": args.head_lr,
        "native_lr": args.native_lr, "answering_calls": 0}
    if args.exactness:
        plan["exactness"] = args.exactness
    if args.conversation_relation:
        plan["conversation_relation"] = True
    if args.exactness_known_only:
        plan["exactness_known_only"] = True
    if args.exactness_negative_only:
        plan["exactness_negative_only"] = True
    plan_path = args.output / "plan.json"
    if plan_path.exists() and read(plan_path) != plan:
        raise ValueError("The saved joint-binding plan differs from this invocation")
    if not plan_path.exists():
        write_new(plan_path, plan)
    print(json.dumps(accounting, indent=1)[:3000], flush=True)
    model = TrainableJointBinding(capacity, args.threads, relation=args.conversation_relation)
    optimizer = torch.optim.Adam([
        {"params": list(model.head.values()), "lr": args.head_lr},
        {"params": list(model.backbone.native.values()), "lr": args.native_lr},
    ], foreach=True)
    load(args.start, model, optimizer)
    for group, lr in zip(optimizer.param_groups, (args.head_lr, args.native_lr), strict=True):
        group["lr"] = lr
    check = args.output / "preflight.json"
    if not check.exists():
        sample = sorted(rows, key=lambda r: key("joint-preflight", r["case_id"]))[:8]
        begin = perf_counter()
        row = next(r for r in sample if annotations[r["case_id"]].bindings
                   and r["status"] != "no_history_needed")
        question, history = observed_row(row)
        loss, _, _ = annotated_loss(model, model.scores(question, history),
                                    annotations[row["case_id"]], history)
        gradients = torch.autograd.grad(loss, model.parameters)
        reached = sum(bool(g.isfinite().all() and g.norm() > 0) for g in gradients)
        first = args.output / "preflight"
        first.mkdir(exist_ok=True)
        export(model, first)
        result = parity(model, sample, first) | {
            "gradient_tensors_reached": reached, "trainable_tensors": len(gradients),
            "seconds": perf_counter() - begin, "peak_training_bytes": peak_bytes(),
        }
        write_new(check, result)
        print(json.dumps(result), flush=True)
        if result["agreed"] != result["requests"] or result["largest_score_difference"] > 3e-4:
            raise RuntimeError("Joint CPU export differs from the trainable model")
    if args.preflight_only:
        return
    train(model, optimizer, rows, pairs, annotations, args.output, args.epochs,
          every=args.every, start=args.start, exactness=args.exactness,
          exactness_known_only=args.exactness_known_only,
          exactness_negative_only=args.exactness_negative_only)


if __name__ == "__main__":
    main()
