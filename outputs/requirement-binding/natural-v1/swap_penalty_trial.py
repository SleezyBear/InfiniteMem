"""Fitting-only test of the strongest-negative penalty on an identical swap stream.

No checkpoint writes. Evaluation families are disjoint from the short intervention,
but belong to the original fitting roster. Do not report as generalization.
"""

import json
import random
import sys
from collections import Counter
from pathlib import Path

from audit_swap_objective import joint, literal_ids, read_pairs, torch, train


@torch.no_grad()
def measure(model, by_id, ann, pairs):
    t = Counter()
    for edge in pairs:
        keys = edge["left"], edge["right"]
        gold = [ann[k].selections[0] for k in keys]
        scores = []
        for i, k in enumerate(keys):
            q, h = joint.observed_row(by_id[k])
            state, role, _ = model.scores(q, h)
            margins = train.binding_decision_margin(state, role)
            scores.append({m.id: float(v) for m, v in zip(h, margins, strict=True)})
            selected = set(joint.originals_for(state.numpy(), role.numpy(), h)[0])
            needed = gold[i]
            literal = needed & literal_ids(q, h)
            t["n"] += 1
            t["literal_n"] += len(literal)
            t["nonliteral_n"] += len(needed - literal)
            t["literal"] += len(literal & selected)
            t["nonliteral"] += len((needed - literal) & selected)
            t["exact"] += selected == needed
            t["complete"] += needed <= selected
            t["with_rival_evidence"] += bool(selected & gold[1 - i])
            t["surplus"] += len(selected - needed)
            t["verified_extras"] += len(selected & ann[k].excluded)
            t["selected"] += len(selected)
        for i in (0, 1):
            for msg in gold[i] - gold[1 - i]:
                yes, no = scores[i][msg], scores[1 - i][msg]
                t["changed"] += 1
                t["direction_correct"] += yes > no
                t["crosses_boundary"] += yes > 0 >= no
    return dict(t)


def fit(model, opt, by_id, ann, edges, weight):
    assert len(edges) % 4 == 0
    for j, edge in enumerate(edges):
        args = []
        total = 0
        for k in (edge["left"], edge["right"]):
            q, h = joint.observed_row(by_id[k])
            scores = model.scores(q, h)
            loss, p, mapped = train.annotated_loss(model, scores, ann[k], h)
            total = (
                total + loss + weight * joint.exactness_loss(scores, ann[k], h, negative_only=True)
            )
            args.append((scores, p, mapped, {m.id: i for i, m in enumerate(h)}))
        (total + 0.4 * train.counterfactual_loss(*args, edge)).backward()
        if j % 4 == 3:
            for p in model.parameters:
                if p.grad is not None:
                    p.grad.div_(8)
            torch.nn.utils.clip_grad_norm_(model.parameters, 5, error_if_nonfinite=True)
            opt.step()
            opt.zero_grad(set_to_none=True)


def main():
    torch.set_num_threads(3)
    torch.set_num_interop_threads(1)
    by_id, ann, pairs = read_pairs()
    interventions = random.Random(29).sample(pairs, 64)

    def groups(edges):
        return {
            (tag, k)
            for e in edges
            for s in ("left", "right")
            for r in [by_id[e[s]]]
            for tag, items in (("family", [r["family"]]), ("dialog", r["source_dialogues"]))
            for k in items
        }

    used = groups(interventions)
    remaining = [e for e in pairs if not used & groups([e])]
    test = random.Random(71).sample(remaining, 64)
    assert not used & groups(test)
    model = joint.TrainableJointBinding(9, 3, relation=True)
    opt = torch.optim.Adam(
        [{"params": list(model.head.values())}, {"params": list(model.backbone.native.values())}],
        foreach=True,
    )
    start = Path(sys.argv[1])
    for weight in (0.5, 0.0):
        train.load(start, model, opt)
        opt.zero_grad(set_to_none=True)
        for group, lr in zip(opt.param_groups, (2e-4, 2e-5), strict=True):
            group["lr"] = lr
        if weight == 0.5:
            print("initial", json.dumps(measure(model, by_id, ann, test)), flush=True)
        fit(model, opt, by_id, ann, interventions, weight)
        print("negative_max", weight, json.dumps(measure(model, by_id, ann, test)), flush=True)


if __name__ == "__main__":
    main()
