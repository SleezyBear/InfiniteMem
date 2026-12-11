"""Train scoped requirement activation and evidence links with matched examples."""

import argparse
import json
from collections import Counter
from functools import lru_cache
from pathlib import Path
from time import perf_counter, time_ns

import numpy as np
import psutil
import torch
from torch.nn import functional as F

from llm_memory_lab.store import Message
from research.context_selection.data import digest, read

from .counterfactual_data import key, write_new
from .counterfactual_deep_encoder import DeepNecessity
from .counterfactual_deep_training import AdaptationAdam, pin, restore, roster, warm_model
from .counterfactual_recency_training import fitting_source
from .counterfactual_student import GAIN
from .counterfactual_training import material_signature
from .counterfactual_verified_scale import audited_pairs, reason_to_exclude
from .necessity_attention import COSINE, SINE
from .requirement_binding import (
    AVAILABLE,
    EXCLUDE,
    FACT,
    INACTIVE,
    PARTIAL,
    SUPPORT,
    TOKENIZER,
    UNAVAILABLE,
    BindingTokens,
    EncodedBinding,
    binding_scores,
    direct_scores,
    initial_weights,
    originals_for,
    relation_score,
    request_metadata,
)
from .requirement_supervision import prepare_annotations

OUTPUT = Path("outputs/requirement-binding")
PARENT = Path("outputs/deep-encoder/d4/e01")


class TorchOps:
    tanh = staticmethod(torch.tanh)

    @staticmethod
    def mean(values):
        return values.mean(dim=0)

    @staticmethod
    def request_owners(length, owners):
        return torch.cat((owners.new_zeros(length), owners + 1))

    @staticmethod
    def softmax(scores):
        return torch.softmax(scores, dim=-1)

    @staticmethod
    def grouped_tokens(scores, tokens, owners, count):
        index = owners.expand(len(scores), -1)
        peak = scores.new_full((len(scores), count), -torch.inf)
        peak = peak.scatter_reduce(1, index, scores.detach(), reduce="amax")
        mass = (scores - peak[:, owners]).exp()
        totals = scores.new_zeros(peak.shape).scatter_add(1, index, mass)
        attention = mass / totals[:, owners]
        values = torch.stack([
            tokens.new_zeros((count, tokens.shape[1])).index_add(
                0, owners, weight[:, None] * tokens,
            )
            for weight in attention
        ])
        return values

    @staticmethod
    def with_exclusion(scores):
        return torch.cat((torch.zeros_like(scores[..., :1]), scores), dim=-1)

    @staticmethod
    def stack_roles(fact, support):
        return torch.stack((fact, support), dim=-1)

    @staticmethod
    def mixture(probabilities, values):
        return (probabilities[..., None] * values).sum(dim=1, keepdim=True)


class TrainableBinding:
    def __init__(self, slots, threads, *, direct=False, decision_matched=False):
        self.backbone = DeepNecessity(warm_model(), 4, threads)
        parent = read(PARENT / "receipt.json")
        restore(self.backbone, AdaptationAdam(self.backbone), PARENT, parent)
        self.tokenizer = BindingTokens.load()
        self.direct = direct
        self.decision_matched = decision_matched
        head = self.backbone.weights if direct else initial_weights(slots, self.backbone.weights)
        self.head = {
            name: torch.from_numpy(value).requires_grad_()
            for name, value in head.items()
            if not name.startswith("native_")
        }
        self.parameters = tuple(self.head.values()) + tuple(self.backbone.native.values())

    def encode(self, question, history):
        prefix = self.backbone.encoder
        records = [self.tokenizer.record(question, request=True)]
        records.extend(self.tokenizer.record(m) for m in history)
        chunks = [piece for record in records for piece in record]
        ordered = [None] * len(chunks)
        for inputs, order in self.tokenizer.batches(chunks):
            frozen = prefix.session.run(list(prefix.outputs), inputs)
            state = {k: torch.from_numpy(v) for k, v in zip(prefix.outputs, frozen, strict=True)}
            hidden = state[self.backbone.layers[0].input]
            for layer in self.backbone.layers:
                hidden = layer.forward(hidden, state[COSINE], state[SINE], state[layer.mask],
                                       self.backbone.native)
            hidden = F.layer_norm(hidden, (prefix.width,), self.backbone.native[GAIN], eps=1e-5)
            projected = torch.tanh(hidden @ self.head["tokens"])
            for row, (position, stop) in enumerate(order):
                ordered[position] = projected[row, 1:stop]
        sizes = [sum(map(len, record)) for record in records]
        owners = torch.repeat_interleave(torch.arange(len(history)), torch.tensor(sizes[1:]).long())
        return torch.cat(ordered), sizes[0], owners

    def scores(self, question, history):
        projected, size, owners = self.encode(question, history)
        if self.direct:
            return direct_scores(projected, size, owners, len(history), self.head, TorchOps)
        metadata, parents = request_metadata(question, history)
        return binding_scores(projected, size, owners, torch.from_numpy(metadata),
                              torch.from_numpy(parents), self.head, TorchOps)


def assignment(cost):
    """Match requirements to distinct slots using an exact rectangular assignment."""
    requirements, slots = cost.shape
    if requirements > slots:
        raise ValueError(f"Requirement capacity exceeded: {requirements} > {slots}")

    @lru_cache(None)
    def best(row, used):
        if row == requirements:
            return 0.0, ()
        options = []
        for slot in range(slots):
            if not used & (1 << slot):
                loss, path = best(row + 1, used | (1 << slot))
                options.append((loss + cost[row, slot], (slot, *path)))
        return min(options)

    return best(0, 0)[1]


def known_loss(prob, positive, negative):
    terms = []
    if positive:
        terms.append(-prob[sorted(positive)].clamp_min(1e-6).log().mean())
    if negative:
        terms.append(-torch.log1p(-prob[sorted(negative)].clamp_max(1 - 1e-6)).mean())
    return sum(terms, start=prob.new_zeros(()))


def alternatives_loss(losses):
    alternatives = torch.stack(losses)
    return np.log(len(alternatives)) - torch.logsumexp(-alternatives, dim=0)


def binding_decision_margin(state, roles):
    """Score the same any-active-slot and fact-or-support test as inference."""
    if roles is None:
        return state.new_empty((0,))
    active = state[:, [AVAILABLE, PARTIAL]].amax(dim=-1)
    inactive = state[:, [INACTIVE, UNAVAILABLE]].amax(dim=-1)
    bound = roles[..., [FACT, SUPPORT]].amax(dim=-1) - roles[..., EXCLUDE]
    # A message needs at least one slot where both categorical decisions agree.
    return torch.minimum((active - inactive)[:, None], bound).amax(dim=0)


def annotated_loss(model, scores, annotation, history):
    if model.direct:
        empty, admission = scores
        probability = (torch.minimum(-empty, admission).sigmoid() if model.decision_matched
                       else (-empty).sigmoid() * admission.sigmoid())
        terms, positions = [], {m.id: i for i, m in enumerate(history)}
        certified = frozenset().union(*annotation.selections) if annotation.complete else set()
        for option in annotation.selections:
            excluded = annotation.excluded | (certified - option)
            terms.append(known_loss(
                probability, {positions[mid] for mid in option},
                {positions[mid] for mid in excluded if mid in positions},
            ))
        return alternatives_loss(terms) + F.softplus(
            -empty if annotation.no_history else empty,
        ), probability, {}
    state, roles, context = scores
    state_log = state.log_softmax(-1)
    present = {m.id: i for i, m in enumerate(history)}
    exclusion = {present[i] for i in annotation.excluded if i in present}
    if roles is None:
        role_log = state.new_zeros((len(state), 0, 3))
    else:
        role_log = roles.log_softmax(-1)
    if getattr(model, "decision_matched", False):
        inclusion = binding_decision_margin(state, roles).sigmoid()
    else:
        available = state_log[:, AVAILABLE].exp() + state_log[:, PARTIAL].exp()
        inclusion = 1 - (1 - available[:, None] * (1 - role_log[..., EXCLUDE].exp())).prod(dim=0)
    base = -state_log[:, INACTIVE]
    certified = frozenset().union(*annotation.selections) if annotation.complete else frozenset()
    selections, extra_by_option = [], {}
    for option in annotation.selections:
        if not option <= present.keys():
            raise ValueError("Training cannot label a reference outside the supplied history")
        # Another reviewed selection's originals are redundant once this whole
        # option suffices. Unknown originals are still outside the loss.
        negatives = exclusion | {present[i] for i in certified - option}
        extra_by_option[option] = negatives
        selections.append(known_loss(inclusion, {present[i] for i in option}, negatives))
    if not annotation.bindings:
        # Weak supervision supplies evidence sets. It makes no claims about
        # requirement count or the roles of individually unjudged originals.
        return alternatives_loss(selections), inclusion, {}
    variants = []
    for binding in annotation.bindings:
        if len(binding) > len(state):
            raise ValueError("Source requirements exceed the pinned slot capacity")
        option = frozenset().union(*(req.facts | req.support for req in binding))
        optional = extra_by_option[option]
        roles_for_requirements = []
        for req in binding:
            cost = -state_log[:, req.status]
            for role, targets in ((FACT, req.facts), (SUPPORT, req.support), (EXCLUDE, optional)):
                columns = sorted(targets if role == EXCLUDE else (present[i] for i in targets))
                if columns:
                    cost = cost - role_log[:, columns, role].mean(dim=1)
            roles_for_requirements.append(cost)
        if roles_for_requirements:
            costs = torch.stack(roles_for_requirements)
            match = assignment((costs - base).detach().numpy())
            loss = base.sum() + (costs - base)[torch.arange(len(match)), list(match)].sum()
        else:
            match, loss = (), base.sum()
        mapped = {}
        for req, slot in zip(binding, match, strict=True):
            mapped[req.name] = (slot, req)
            for supporting, fact in req.dependencies:
                if supporting not in present or fact not in present:
                    raise ValueError("A verified relationship has an unavailable endpoint")
                link = relation_score(context, model.head, slot, present[supporting], present[fact])
                # Only a checked competing original can serve as a negative link.
                negatives = [
                    relation_score(context, model.head, slot, competitor, present[fact])
                    for competitor in sorted(exclusion)
                ]
                loss = loss + F.softplus(-link) / max(1, len(req.dependencies))
                if negatives:
                    loss = loss + F.softplus(torch.stack(negatives) - link).mean()
        joint = loss / len(state) + selections[annotation.selections.index(option)]
        variants.append((joint, mapped))
    losses = [entry[0] for entry in variants]
    best = min(range(len(losses)), key=lambda i: float(losses[i].detach()))
    return alternatives_loss(losses), inclusion, variants[best][1]


def counterfactual_loss(before, after, edge):
    left_scores, left_inclusion, left_match, left_positions = before
    right_scores, right_inclusion, right_match, right_positions = after
    changes = []
    left_logits = left_inclusion.clamp(1e-5, 1 - 1e-5).logit()
    right_logits = right_inclusion.clamp(1e-5, 1 - 1e-5).logit()
    aligned = {(i, i) for i in left_positions.keys() & right_positions.keys()}
    aligned.update(map(tuple, edge.get("aligned") or ()))
    gained, lost = set(edge["became_necessary"]), set(edge["became_unnecessary"])
    for old, new in sorted(aligned):
        increase = new in gained and old not in lost
        decrease = old in lost and new not in gained
        if increase or decrease:
            delta = right_logits[right_positions[new]] - left_logits[left_positions[old]]
            changes.append(F.softplus(0.5 - delta if increase else 0.5 + delta))
    for name in left_match.keys() & right_match.keys():
        a, left = left_match[name]
        b, right = right_match[name]
        if left.status != right.status:
            old, new = left_scores[0][a], right_scores[0][b]
            change = new[right.status] - new[left.status] - old[right.status] + old[left.status]
            changes.append(F.softplus(0.5 - change))

        def role_at(identity, requirement, excluded):
            if identity in requirement.facts:
                return FACT
            if identity in requirement.support:
                return SUPPORT
            return EXCLUDE if excluded else None

        for old, new in sorted(aligned):
            # A gained original is verified excluded on the earlier endpoint
            # and a lost original on the later endpoint.
            previous_role = role_at(old, left, old == new and new in gained)
            next_role = role_at(new, right, old == new and old in lost)
            if previous_role is not None and next_role is not None and previous_role != next_role:
                old_roles = left_scores[1][a, left_positions[old]]
                new_roles = right_scores[1][b, right_positions[new]]
                delta = (new_roles[next_role] - new_roles[previous_role]
                         - old_roles[next_role] + old_roles[previous_role])
                changes.append(F.softplus(0.5 - delta))
    return torch.stack(changes).mean() if changes else left_inclusion.new_zeros(())


def observed_row(row):
    return Message(**row["question"]), [Message(**message) for message in row["history"]]


def examples_for_pass(rows, pairs, epoch):
    """Keep verified contrasting endpoints adjacent without duplicating the roster."""
    by_id = {r["case_id"]: r for r in rows}
    mates = {}
    for edge in sorted(pairs, key=lambda p: key(str(epoch), p["left"], p["right"])):
        a, b = edge["left"], edge["right"]
        if a not in mates and b not in mates:
            mates[a], mates[b] = (b, edge), (a, edge)
    used = set()
    for identity in sorted(by_id, key=lambda i: key(str(epoch), i)):
        if identity in used:
            continue
        if identity in mates:
            other, edge = mates[identity]
            yield (by_id[edge["left"]], by_id[edge["right"]]), edge
            used.update((identity, other))
        else:
            yield (by_id[identity],), None
            used.add(identity)


def peak_bytes():
    memory = psutil.Process().memory_info()
    return getattr(memory, "peak_wset", memory.rss)


def save(directory, model, optimizer, metrics, *, export=False):
    temporary = directory.with_name(f"{directory.name}-pending-{time_ns()}")
    temporary.mkdir()
    training = temporary / "train.pt"
    torch.save({
        "native": model.backbone.native, "head": model.head, "optimizer": optimizer.state_dict(),
    }, training)
    metrics = metrics | {"state_sha256": digest(training)}
    if export:
        graph, head = temporary / "model.onnx", temporary / "head.npz"
        graph.write_bytes(model.backbone.exported())
        np.savez(head, **{name: value.detach().numpy() for name, value in model.head.items()})
        metrics |= {"graph_sha256": digest(graph), "head_sha256": digest(head)}
    write_new(temporary / "receipt.json", metrics)
    temporary.rename(directory)


def load(directory, model, optimizer):
    metrics = read(directory / "receipt.json")
    training = directory / "train.pt"
    if digest(training) != metrics["state_sha256"]:
        raise ValueError("Saved binding training state changed")
    state = torch.load(training, weights_only=True, map_location="cpu")
    with torch.no_grad():
        for name, values in (("native", model.backbone.native), ("head", model.head)):
            if set(state[name]) != values.keys():
                raise ValueError("Saved binding tensors do not match the pinned training plan")
            for label, value in values.items():
                value.copy_(state[name][label])
    optimizer.load_state_dict(state["optimizer"])
    return metrics


def preflight(model, rows, annotations, directory, *, loss_function=annotated_loss):
    row = next(
        item for item in rows
        if any(req.dependencies for option in annotations[item["case_id"]].bindings
               for req in option)
    )
    question, history = observed_row(row)
    scores = model.scores(question, history)
    loss, _, _ = loss_function(model, scores, annotations[row["case_id"]], history)
    gradients = torch.autograd.grad(loss, model.parameters)
    if any(not gradient.isfinite().all() or gradient.norm() == 0 for gradient in gradients):
        raise RuntimeError("Requirement supervision did not reach every chosen trainable tensor")
    artifact, head = directory / "preflight.onnx", directory / "preflight.npz"
    if not artifact.exists():
        artifact.write_bytes(model.backbone.exported())
    if not head.exists():
        np.savez(head, **{name: value.detach().numpy() for name, value in model.head.items()})
    cpu = EncodedBinding(artifact, head)
    max_error = 0.0
    with torch.no_grad():
        test_rows = [row, *rows[:7]]
        for item in test_rows:
            q, history = observed_row(item)
            train = [value.numpy() for value in model.scores(q, history)]
            if model.direct:
                projected, length, owners = cpu.encode(q, history)
                deployed = direct_scores(projected, length, owners, len(history), cpu.weights)
                empty, membership = train
                expected = tuple(m.id for m, score in zip(history, membership, strict=True)
                                 if empty < 0 and score >= 0)
            else:
                deployed = cpu.scores(q, history)
                expected = originals_for(*train[:2], history)[0]
            for a, b in zip(train, deployed, strict=True):
                max_error = max(max_error, float(np.max(np.abs(a - b))))
            if expected != cpu.select(q, history)[0]:
                raise RuntimeError("CPU binding differs from the trainable model")
        if not model.direct:
            train_empty, *_ = model.scores(question, [])
            cpu_empty, *_ = cpu.scores(question, [])
            np.testing.assert_allclose(train_empty.numpy(), cpu_empty, atol=3e-4, rtol=0)
    if max_error > 3e-4:
        raise RuntimeError(f"CPU binding score parity exceeded tolerance: {max_error}")
    return {
        "requests": len(test_rows), "largest_score_difference": max_error,
        "native_gradient_tensors": len(model.backbone.native),
        "scorer_gradient_tensors": len(model.head), "training_peak_bytes": peak_bytes(),
        "answering_calls": 0,
    }


def train(model, optimizer, rows, pairs, annotations, directory, epochs, continuation=None,
          *, loss_function=annotated_loss):
    updates = 0
    origin_updates = read(continuation / "receipt.json")["updates"] if continuation else 0
    for epoch in range(1, epochs + 1):
        target = directory / f"e{epoch:02d}"
        if target.is_dir():
            updates = load(target, model, optimizer)["updates"]
            continue
        parts = sorted(directory.glob(f"{target.name}-[0-9][0-9][0-9][0-9][0-9]"))
        parent = parts[-1] if parts else continuation if epoch == 1 else None
        previous = load(parent, model, optimizer) if parent else {}
        updates = previous.get("updates", updates)
        cursor = previous.get("seen", 0)
        started, accumulated = perf_counter(), previous.get("loss_sum", 0.0)
        seen, batch, paired = 0, 0, previous.get("paired", 0)
        optimizer.zero_grad(set_to_none=True)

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

        def receipt():
            seconds = previous.get("training_seconds", 0.0) + perf_counter() - started
            return {
                "epoch": epoch, "updates": updates, "seen": seen, "paired": paired,
                "loss_sum": accumulated,
                "training_seconds": seconds,
                "decision_matched_updates": (updates - origin_updates
                                             if model.decision_matched else 0),
                "peak_training_bytes": peak_bytes(), "answering_calls": 0,
            }

        last = cursor
        for group, edge in examples_for_pass(rows, pairs, epoch):
            seen += len(group)
            if seen <= cursor:
                continue
            results, losses = [], []
            for row in group:
                question, history = observed_row(row)
                scores = model.scores(question, history)
                loss, inclusion, matched = loss_function(
                    model, scores, annotations[row["case_id"]], history,
                )
                losses.append(loss)
                positions = {m.id: i for i, m in enumerate(history)}
                results.append((scores, inclusion, matched, positions))
            total = sum(losses)
            if edge:
                total = total + 0.4 * counterfactual_loss(*results, edge)
                paired += 1
            total.backward()
            accumulated += float(total.detach())
            batch += len(group)
            if batch >= 8:
                step()
                if seen - last >= 256:
                    save(directory / f"{target.name}-{seen:05d}", model, optimizer, receipt())
                    last = seen
                    print(json.dumps(receipt()), flush=True)
        if batch:
            step()
        save(target, model, optimizer, receipt(), export=True)


def additional_fitting(paths, rows, links, held):
    pins, new = {}, 0
    signatures = {material_signature(r) for r in rows}
    held_sources = {sid for row in held for sid in row["source_dialogues"]}
    for path in paths:
        data = fitting_source(path, path.with_name(f"{path.stem}-receipt.json"))
        for row in data["cases"]:
            if (reason_to_exclude(row) or held_sources.intersection(row["source_dialogues"])):
                raise ValueError(f"A supplement has a non-fitting or invalid training row: {path}")
            signature = material_signature(row)
            if signature not in signatures:
                new += bool(row.get("original_request_verified"))
                rows.append(row)
                signatures.add(signature)
        links.extend(data["pairs"])
        pins[str(path)] = digest(path)
    pairs, _ = audited_pairs(rows, links)
    return pairs, pins, new


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--threads", type=int, default=3)
    parser.add_argument("--epochs", type=int, default=1)
    parser.add_argument("--preflight", action="store_true")
    parser.add_argument("--output", type=Path, default=OUTPUT / "initial")
    parser.add_argument("--direct-control", action="store_true")
    parser.add_argument("--additional-fit", type=Path, action="append", default=[])
    parser.add_argument("--decision-matched", action="store_true")
    parser.add_argument("--continue-epoch-from", type=Path)
    args = parser.parse_args()
    torch.set_num_threads(args.threads)
    torch.set_num_interop_threads(1)
    if torch.version.cuda or torch.version.hip:
        raise RuntimeError("Use the pinned CPU training environment")
    args.output.mkdir(parents=True, exist_ok=True)
    rows, pairs, scope, replies, inherited = roster()
    if args.additional_fit:
        pairs, added, new = additional_fitting(args.additional_fit, rows, pairs, scope + replies)
    else:
        added, new = {}, 0
    annotations, capacity, counts = prepare_annotations(rows, pairs)
    parent_pin = None
    if args.continue_epoch_from:
        origin = read(args.continue_epoch_from.parent / "plan.json")
        if (origin["inherited_roster"] != inherited or origin["fitting_views"] != len(rows)
                or origin["additional_training_sha256"] != added
                or origin["slot_capacity"] != capacity
                or read(args.continue_epoch_from / "receipt.json")["epoch"] != 1):
            raise ValueError("An in-epoch continuation requires the same pinned fitting plan")
        parent_pin = digest(args.continue_epoch_from / "receipt.json")
    pin(args.output / "plan.json", {
        "inherited_roster": inherited,
        "encoder_parent": read(PARENT / "receipt.json")["weights_sha256"],
        "tokenizer_sha256": digest(TOKENIZER), "slot_capacity": capacity,
        "annotation_sources": dict(counts), "status": dict(Counter(r["status"] for r in rows)),
        "matched_arm": "direct_control" if args.direct_control else "requirement_binding",
        "fitting_views": len(rows), "fitting_pairs": len(pairs),
        "additional_training_sha256": added, "new_verbatim_requests": new,
        "decision_matched": args.decision_matched,
        "continue_epoch_checkpoint_sha256": parent_pin,
        "code": {name: digest(Path(__file__).with_name(name)) for name in (
            "requirement_binding.py", "requirement_supervision.py", Path(__file__).name,
        )},
        "threads": args.threads, "answering_calls": 0,
    })
    model = TrainableBinding(capacity, args.threads, direct=args.direct_control,
                             decision_matched=args.decision_matched)
    check = args.output / "preflight.json"
    if not check.is_file():
        write_new(check, preflight(model, rows, annotations, args.output))
    if not args.preflight:
        optimizer = torch.optim.Adam([
            {"params": list(model.head.values()), "lr": 2e-4},
            {"params": list(model.backbone.native.values()), "lr": 2e-5},
        ], foreach=True)
        train(model, optimizer, rows, pairs, annotations, args.output, args.epochs,
              args.continue_epoch_from)


if __name__ == "__main__":
    main()
