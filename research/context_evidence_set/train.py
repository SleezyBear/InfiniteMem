"""Learn source roles, typed links and alternative-aware next-evidence actions."""

import sqlite3
from collections import Counter
from contextlib import closing
from dataclasses import dataclass

import numpy as np

from research.context_interaction.model import Network, cards
from research.context_interaction.tokens import TokenMemory
from research.context_selection.data import digest, read, rows, write
from research.context_selection.train import Cache
from research.context_selection_phase2.model import Frame
from research.context_selection_phase2.train import frame_for
from research.context_selector.data import witnesses

from .data import OUT, REP
from .model import EDGES, Evidence, Model, node_inputs, pack


@dataclass
class Example:
    case: dict
    frame: Frame
    bank: np.ndarray
    complete: list
    negative: set
    support: set
    typed: dict
    partial: list


def compact(case, previous):
    # Retain recorded competing proposals, known contrasts, and the original
    # antecedents. Unjudged members retain an unknown target throughout.
    options = [x for x in previous["options"] if x["origin"] == "constructor"] if previous else []
    matches = set().union(
        *witnesses(case),
        case.get("background", ()),
        case.get("known_support", ()),
        case.get("distractors", ()),
    )
    scoped = (
        [frozenset(previous["history"][i]["id"] for i in o["indices"]) for o in options]
        if previous
        else []
    )
    if len(case["history"]) <= 100:
        return case, scoped
    originals = {m["id"]: m for m in case["history"]}
    for m in sorted(matches):
        item = originals[m]
        visited = {m}
        while item["reply_to"] in originals and item["reply_to"] not in visited:
            item = originals[item["reply_to"]]
            visited.add(item["id"])
        matches.update(visited)
    return case | {"history": [m for m in case["history"] if m["id"] in matches]}, scoped


def examples(part):
    corpus = OUT / f"{part}.json"
    if digest(corpus) != read(OUT / "populations.json")["hashes"][part]:
        raise ValueError("Source population changed")
    mined = {r["case_id"]: r for r in rows(REP / f"mined-{part}.jsonl")}
    with (
        closing(sqlite3.connect(OUT / "training-token-cache.sqlite3")) as db,
        closing(sqlite3.connect(OUT / "training-pooled-cache.sqlite3")) as pooled,
    ):
        token = TokenMemory(db)
        sem = Cache(pooled, token)
        for i, case in enumerate(read(corpus), 1):
            scoped, real = compact(case, mined.get(case["case_id"]))
            frame = frame_for(scoped, sem)
            all_choices = witnesses(case)
            exact = [frozenset(frame.ids[k] for k in w) for w in all_choices]
            negative = {frame.ids[k] for k in case.get("distractors", ()) if k in frame.ids}
            support = set(case.get("known_support", ()))
            typed = {}
            for src, tgt, rel in case.get("typed_edges", ()):
                typed.setdefault((frame.ids[src], frame.ids[tgt]), set()).add(rel)
                if rel == "support":
                    support.add(tgt)
            for src, relations in case.get("dependencies", {}).items():
                for tgt in relations:
                    typed.setdefault((frame.ids[src], frame.ids[tgt]), set()).add("support")
                    support.add(tgt)
            support = {frame.ids[k] for k in support if k in frame.ids}
            direct = set().union(*exact)
            partials = list(
                dict.fromkeys(frozenset(frame.ids[k] for k in o if k in frame.ids) for o in real)
            )
            partials = list(dict.fromkeys(p & (direct | negative | support) for p in partials))
            bank = cards(token, frame.question, frame.history, ("token",))["token"]
            yield Example(case, frame, bank, exact, negative - direct, support, typed, partials)
            if i % 60 == 0:
                db.commit()
                print(part, "feature packets", i, flush=True)
        db.commit()


def node_fit(data, *, supervised_support=False):
    x, y, pairs = [], [], []
    for e in data:
        needed = set().union(*e.complete)
        indices = {}
        bank = node_inputs(e.bank)
        for i in sorted(needed | e.negative | e.support):
            indices[i] = len(x)
            x.append(bank[i])
            y.append(
                (
                    1 if i in needed and i not in e.support else 0,
                    1 if i in e.support else 0 if i in e.negative and supervised_support else -1,
                    int(i in e.negative),
                )
            )
        pairs.extend(
            (indices[a], indices[b]) for a in sorted(needed - e.support) for b in sorted(e.negative)
        )
    x = np.stack(x)
    return Network.create(x, 3, 219).fit(x, np.asarray(y), 225, match=pairs), len(y), len(pairs)


def relation_targets(e):
    needed = set().union(*e.complete)
    for (a, b), typed in e.typed.items():
        opposed = set()
        if {"support", "supersedes", "equivalent"} & typed:
            opposed.add("separate")
        if "separate" in typed:
            opposed.update(("support", "equivalent", "supersedes"))
        if "equivalent" in typed:
            opposed.update(("support", "complement", "supersedes"))
        if "supersedes" in typed and (b, a) not in e.typed:
            yield (b, a), [-1, -1, -1, 0, 0]
        yield (a, b), [1 if t in typed else 0 if t in opposed else -1 for t in EDGES]
    for w in e.complete:
        for a in sorted(w):
            for b in sorted(w - {a}):
                if (a, b) not in e.typed:
                    linked = e.frame.history[a].reply_to == e.frame.history[b].id
                    yield (a, b), [1 if linked else -1, 1, 0, -1, -1]
            for b in sorted(e.negative):
                # A judged competitor is a complement counterexample. It
                # may still be genuinely related, so other heads are masked.
                if (a, b) not in e.typed:
                    yield (a, b), [0, 0, 0, -1, -1]
    for i, left in enumerate(e.complete):
        for right in e.complete[i + 1 :]:
            first, other = left - right, right - left
            if len(first) == len(other) == 1:
                a, b = next(iter(first)), next(iter(other))
                if (a, b) not in e.typed:
                    yield (a, b), [0, 0, 1, -1, -1]
    for b in sorted(e.support - needed):
        for a in sorted(needed):
            if (a, b) in e.typed:
                continue
            if e.frame.history[a].reply_to == e.frame.history[b].id:
                yield (a, b), [1, 1, -1, 0, -1]


def edge_fit(data, nodes):
    x, y = [], []
    for e in data:
        ev = Evidence(e.frame, e.bank, Model(nodes, None, None))
        for (a, b), target in relation_targets(e):
            x.append(ev.pair(a, b))
            y.append(target)
    x = np.stack(x)
    target = np.asarray(y)
    return (
        Network.create(x, len(EDGES), 221).fit(x, target, 155),
        {k: [int((target[:, i] == a).sum()) for a in (1, 0)] for i, k in enumerate(EDGES)},
    )


def actions(e, all_alternatives):
    choices = e.complete if all_alternatives else e.complete[:1]
    known = set().union(*e.complete)
    partials = {frozenset(), *e.partial}
    for witness in choices:
        partials.add(witness)
        partials.update(witness - {k} for k in witness)
        partials.update(frozenset([k]) for k in witness)
    for selected in sorted(partials, key=lambda s: (len(s), sorted(s))):
        complete = any(w <= selected for w in choices)
        # Keep each inclusion-minimal path, including longer interchangeable
        # alternatives. A completed path never requires another alternative.
        missing = [w - selected for w in choices]
        next_items = set().union(*(s for s in missing if not any(t < s for t in missing)))
        negative = (e.negative | (known - next_items)) - selected
        yield selected, next_items, negative, complete


def action_fit(data, model, *, all_alternatives=True, contextual=True, residual=False):
    features, target, pairs, weights = [], [], [], []
    actual = 0
    for e in data:
        ev = Evidence(e.frame, e.bank, model, contextual=contextual)
        for partial, remaining, wrong, stop in actions(e, all_alternatives):
            frame = ev.actions(partial, residual=residual)
            candidates = sorted(remaining | wrong) + [len(frame) - 1]
            accepted = remaining if not stop else {len(frame) - 1}
            start = len(target)
            features.extend(frame[candidates])
            target.extend([int(i in accepted)] for i in candidates)
            weights.extend([1 / max(1, len(candidates))] * len(candidates))
            yes = [start + j for j, i in enumerate(candidates) if i in accepted]
            no = [start + j for j, i in enumerate(candidates) if i not in accepted]
            pairs.extend((i, j) for i in yes for j in no)
            actual += partial in e.partial
    x = np.stack(features)
    return (
        Network.create(x, 1, 223).fit(x, np.asarray(target), 230, np.asarray(weights), pairs),
        {"rows": len(x), "contrasts": len(pairs), "mined_partial_states": actual},
    )


def validation(data, model, *, contextual=True):
    stats = Counter()
    for e in data:
        ev = Evidence(e.frame, e.bank, model, contextual=contextual)
        found, _, _ = pack(ev, ())
        stats["cases"] += 1
        stats["complete_core"] += any(w <= found for w in e.complete)
        stats["known_wrong_in_core"] += bool(found & e.negative)
        stats["empty_core"] += not bool(found)
    return dict(stats)


def main():
    training = list(examples("train"))
    development = list(examples("validation"))
    node, count, contrasts = node_fit(training, supervised_support=True)
    edge, links = edge_fit(training, node)
    models = {}
    for name, alternatives, contextual, residual in (
        ("joint", True, True, True),
        ("independent-actions", True, False, False),
        ("single-reference", False, True, True),
        ("without-residual", True, True, False),
    ):
        proto = Model(node, edge, None)
        step, receipt = action_fit(
            training, proto, all_alternatives=alternatives, contextual=contextual, residual=residual
        )
        model = Model(node, edge, step, residual=residual)
        artifact = OUT / f"{name}.npz"
        model.save(artifact)
        models[name] = receipt | {
            "sha256": digest(artifact),
            "validation": validation(development, model, contextual=contextual),
        }
        print(name, models[name], flush=True)
    write(
        OUT / "training.json",
        {
            "primary": "joint",
            "models": models,
            "node_rows": count,
            "matched_node_pairs": contrasts,
            "typed_links_positive_negative": links,
            "populations": digest(OUT / "populations.json"),
            "train_cases": len(training),
            "validation_cases": len(development),
            "answering_calls": 0,
        },
    )


if __name__ == "__main__":
    main()
