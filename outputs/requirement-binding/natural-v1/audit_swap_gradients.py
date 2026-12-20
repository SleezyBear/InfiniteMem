"""Local gradient audit for verified fitting examples. No optimizer step, data addition or export.

Compare analytical directions before Adam and a first-order projection of its
next step. All contrasts use the same four matched pairs per batch. A negative
projected improvement predicts conflict locally, not a causal training result.
"""

import json
import random
import sys
from pathlib import Path

from audit_swap_objective import joint, literal_ids, read_pairs, torch, train


def directions(model, batch, by_id, annotations):
    names = ["positive_other", "absolute", "negative_max", "contrast"]
    vectors = {}
    # Keep only one pair's activations at a time, as in the joint training loop.
    for edge in batch:
        records = []
        terms = {k: [] for k in names}
        for side in ("left", "right"):
            key = edge[side]
            row, annotation = by_id[key], annotations[key]
            q, h = joint.observed_row(row)
            pos = {m.id: i for i, m in enumerate(h)}
            scores = model.scores(q, h)
            endpoint, p, mapped = train.annotated_loss(model, scores, annotation, h)
            assert not mapped
            other = annotation.selections[0] - literal_ids(q, h)
            terms["positive_other"].append(train.known_loss(p, {pos[i] for i in other}, set()))
            terms["absolute"].append(endpoint)
            terms["negative_max"].append(
                0.5 * joint.exactness_loss(scores, annotation, h, negative_only=True)
            )
            records.append((scores, p, mapped, pos))
        terms["contrast"].append(0.4 * train.counterfactual_loss(*records, edge))
        for name in names:
            loss = sum(terms[name])
            if not loss.requires_grad:
                continue
            grads = torch.autograd.grad(loss, model.parameters, retain_graph=name != "contrast")
            if name not in vectors:
                vectors[name] = [g.detach().clone() for g in grads]
            else:
                torch._foreach_add_(vectors[name], grads)
    for gs in vectors.values():
        torch._foreach_div_(gs, 2 * len(batch))
    return vectors


def dot(a, b):
    return sum(float(torch.dot(x.reshape(-1), y.reshape(-1))) for x, y in zip(a, b, strict=True))


def norm(a):
    return dot(a, a) ** 0.5


def cosine(a, b):
    return dot(a, b) / max(norm(a) * norm(b), 1e-20)


@torch.no_grad()
def projected_step(model, optimizer, direction):
    """Return the positive descent vector for the existing Adam settings."""
    scale = min(1.0, 5 / (norm(direction) + 1e-6))
    out = []
    params = []
    for group in optimizer.param_groups:
        assert not (group["weight_decay"] or group["amsgrad"] or group["maximize"])
        b1, b2 = group["betas"]
        for p in group["params"]:
            g = direction[len(out)] * scale
            params.append(p)
            old = optimizer.state[p]
            iteration = int(old["step"]) + 1
            m = old["exp_avg"] * b1 + g * (1 - b1)
            v = old["exp_avg_sq"] * b2 + g.square() * (1 - b2)
            out.append(
                (group["lr"] / (1 - b1**iteration))
                * m
                / ((v / (1 - b2**iteration)).sqrt() + group["eps"])
            )
    assert all(a is b for a, b in zip(params, model.parameters, strict=True))
    return out


def analyze(model, optimizer, vec):
    required = vec["positive_other"]
    results = {}
    for k, v in vec.items():
        results[k] = dict(norm=norm(v), cosine_other=cosine(required, v))
    # Nominal repetitions change contrast weight. Only the paired case is
    # an actual batch in f1. Other combinations are algebraic diagnostics.
    for name, weight, extra in [
        ("paired", 1, 1),
        ("unpaired", 0, 1),
        ("without_max", 1, 0),
        ("nominal_mix", 1 / 3, 1),
    ]:
        g = [
            a + weight * b + extra * c
            for a, b, c in zip(vec["absolute"], vec["contrast"], vec["negative_max"], strict=True)
        ]
        step = projected_step(model, optimizer, g)
        results[name] = dict(
            grad_norm=norm(g),
            cosine_other=cosine(required, g),
            projected_other=dot(required, step),
            projected_contrast=dot(vec["contrast"], step),
            projected_max=dot(vec["negative_max"], step),
        )
    return results


def main():
    torch.set_num_threads(3)
    torch.set_num_interop_threads(1)
    by_id, ann, pairs = read_pairs()
    sample = random.Random(29).sample(pairs, 64)
    model = joint.TrainableJointBinding(9, 3, relation=True)
    opt = torch.optim.Adam(
        [{"params": list(model.head.values())}, {"params": list(model.backbone.native.values())}],
        foreach=True,
    )
    for path in map(Path, sys.argv[1:]):
        train.load(path, model, opt)
        for group, lr in zip(opt.param_groups, (2e-4, 2e-5), strict=True):
            group["lr"] = lr
        for i in range(0, len(sample), 4):
            vec = directions(model, sample[i : i + 4], by_id, ann)
            print(
                json.dumps(
                    dict(checkpoint=str(path), batch=i // 4, results=analyze(model, opt, vec))
                ),
                flush=True,
            )


if __name__ == "__main__":
    main()
