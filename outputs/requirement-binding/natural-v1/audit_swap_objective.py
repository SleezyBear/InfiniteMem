"""Diagnose the existing f1 objective on fixed fitting pairs, without updating parameters.

Use the torch environment from the repo root. Read only fitting data and verified
training checkpoints. Report aggregate counts and derivatives at the decision
margins. These are loss diagnostics, not shared-parameter update predictions.
"""

import json
import random
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.extend(
    [str(Path.cwd()), str(Path("src").resolve()), str(Path(".venv/Lib/site-packages").resolve())]
)
import torch

from research.context_development import requirement_binding_joint_training as joint
from research.context_development import requirement_binding_training as train
from research.context_development.requirement_binding import (
    AVAILABLE,
    INACTIVE,
    PARTIAL,
    UNAVAILABLE,
)
from research.context_development.state_supervision import identity

D = Path("outputs/requirement-binding/natural-v1")


def read_pairs():
    path = D / "value-swap-fit.json"
    assert joint.digest(path) == "6de8c3cbf453f014d930e22d82fc93aee1750b75b81079748baef274133d6705"
    data = joint.read(path)
    pairs = data["pairs"]
    rows = data["cases"]
    assert len(joint.audited_pairs(rows, pairs)[0]) == len(pairs) == 653
    by_id = {r["case_id"]: r for r in rows}
    assert len(by_id) == 1306
    copies = [r | {"case_id": r["case_id"] + f"#view{v}"} for r in rows for v in [2, 3]]
    counts = Counter()
    for group, edge in joint.examples_for_pass(rows + copies, pairs, 1):
        counts["paired_views" if edge else "unpaired_views"] += len(group)
    ann, _, sources = joint.prepare_annotations(rows + copies, pairs)
    joint.absolute_exclusions(rows + copies, pairs, ann)
    # Confirm whether the subsequent rehearsal exclusions could affect these cases.
    for kind in ("outside", "within"):
        added = joint.read(D.parent / f"verified-{kind}-scope-exclusions.json")["exclusions"]
        assert not set(ann).intersection(added)
    assert not set(ann).intersection(joint.read(D / "certified-exclusions.json")["exclusions"])
    for edge in pairs:
        a, b = (by_id[edge[k]] for k in ("left", "right"))
        assert a["history"] == b["history"]
        assert all(
            a["question"][k] == b["question"][k] for k in a["question"] if k not in ("id", "text")
        )
        for r, key in [(a, "became_necessary"), (b, "became_unnecessary")]:
            aid = r["case_id"]
            assert all(ann[aid] == ann[aid + f"#view{v}"] for v in (2, 3))
            assert not ann[aid].bindings and len(ann[aid].selections) == 1
            changed = set(edge[key])
            counts["changed_to_excluded"] += len(changed)
            counts["also_absolute"] += len(changed & ann[aid].excluded)
            counts["explicit_reply_edges"] += sum(bool(m.get("reply_to")) for m in r["history"])
    print("roster", json.dumps(dict(counts)), dict(sources), flush=True)
    return by_id, ann, pairs


def literal_ids(q, h):
    m = re.search(
        r"request with (?:departure date|city|destination city|cuisine|origin city|"
        r"location|genre|show date|movie name|return date|time|date|theater name) (.+?), what",
        q.text,
    )
    assert m
    return {msg.id for msg in h if f" {identity(m[1])} " in f" {identity(msg.text)} "}


def summarize(model, by_id, ann, pairs):
    table = defaultdict(Counter)
    totals = Counter()
    for edge in pairs:
        rows = [by_id[edge[k]] for k in ("left", "right")]
        labels = [ann[r["case_id"]] for r in rows]
        evidence = [a.selections[0] for a in labels]
        observed = [joint.observed_row(r) for r in rows]
        literals = [literal_ids(q, h) for q, h in observed]
        terms, margins, results, roles, windows = [], [], [], [], []
        for (q, h), a in zip(observed, labels, strict=True):
            with torch.no_grad():
                state, role, _ = model.scores(q, h)
                scores = state, role, None
                original, inclusion, mapped = train.annotated_loss(model, scores, a, h)
                exact = joint.exactness_loss(scores, a, h, negative_only=True)
                margin = train.binding_decision_margin(state, role)
                active = state[:, [AVAILABLE, PARTIAL]].amax(-1) - state[
                    :, [INACTIVE, UNAVAILABLE]
                ].amax(-1)
                bound = role[:, :, 1:].amax(-1) - role[:, :, 0]
                slot = torch.minimum(active[:, None], bound).argmax(0)
                roles.append((bound[slot, torch.arange(len(h))] <= active[slot]))
            pos = {m.id: i for i, m in enumerate(h)}
            spans = defaultdict(set)
            for j, (_, owners) in enumerate(model.joint.windows(q, h)):
                for owner in set(owners):
                    if owner > 0:
                        spans[h[owner - 1].id].add(j)
            windows.append(spans)
            # Replicate the weak-supervision branch exactly and compare values.
            v = margin.detach().requires_grad_()
            margins.append(v)
            positive = {pos[i] for i in a.selections[0]}
            negative = {pos[i] for i in a.excluded}
            known = train.known_loss(v.sigmoid(), positive, negative)
            strongest = torch.nn.functional.softplus(1 + v[sorted(negative)].max())
            torch.testing.assert_close(known, original)
            torch.testing.assert_close(strongest, exact)
            terms.append(known + 0.5 * strongest)
            results.append((scores, v.sigmoid(), mapped, pos))
        cf = train.counterfactual_loss(*results, edge)
        # F1 applies the endpoint terms three times, the pair term once.
        main_grad = torch.autograd.grad(sum(terms), margins)
        cf_grad = torch.autograd.grad(0.4 * cf, margins)
        totals["pairs"] += 1
        totals["pair_weighted_loss"] += 0.4 * cf.item()
        totals["three_view_endpoint_loss"] += 3 * sum(t.item() for t in terms)
        for i in (0, 1):
            pos = results[i][3]
            v = margins[i].detach()
            loc = set().union(*(windows[i][k] for k in evidence[i] & literals[i]))
            assert loc
            picked = {k for k, idx in pos.items() if v[idx] > 0}
            totals["exact"] += picked == evidence[i]
            totals["complete"] += evidence[i] <= picked
            totals["selects_other_evidence"] += bool(picked & evidence[1 - i])
            for key in sorted(evidence[i] | evidence[1 - i]):
                idx = pos[key]
                positive = key in evidence[i]
                if positive:
                    group = (
                        "literal"
                        if key in literals[i]
                        else ("same_window" if loc & windows[i][key] else "other_window")
                    )
                else:
                    group = "rival_absolute" if key in labels[i].excluded else "rival_relative_only"
                t = table[group]
                t["n"] += 1
                t["selected"] += int(v[idx] > 0)
                t["role_limited"] += int(roles[i][idx])
                t["margin_sum"] += v[idx].item()
                t["endpoint_abs_grad"] += 3 * abs(main_grad[i][idx].item())
                t["pair_abs_grad"] += abs(cf_grad[i][idx].item())
                t["pair_zero_grad"] += int(cf_grad[i][idx] == 0)
                t["endpoint_zero_grad"] += int(main_grad[i][idx] == 0)
                t["wrong_sign"] += int(
                    (main_grad[i][idx] * 3 + cf_grad[i][idx]) * (1 if positive else -1) > 0
                )
    print(json.dumps({"totals": totals, "by_target": table}, sort_keys=True), flush=True)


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
        print(path, flush=True)
        train.load(path, model, opt)
        summarize(model, by_id, ann, sample)


if __name__ == "__main__":
    main()
