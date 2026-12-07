"""Learn where a question's requested detail is expressed in an original."""

import argparse
import sqlite3
from collections import Counter, defaultdict
from contextlib import closing

import numpy as np

from research.context_interaction.model import Network, token_query
from research.context_interaction.tokens import TokenMemory
from research.context_selection.data import digest, read, write
from research.context_selector.data import witnesses

from .data import OUT, key
from .distill import clone_cache
from .selector import Model
from .train import roster

MODEL = OUT / "token-grounding.npz"
ROLE_MODEL = OUT / "query-role.npz"
PREPARED = OUT / "token-grounding-prepared.json"


def check_prepared(manifest, parts):
    """Reject a training run whose token feature population is incomplete or changed."""
    record = read(manifest)
    names = {p.name for p in parts}
    if names != set(record["written"]):
        missing = sorted(set(record["written"]) - names)
        extra = sorted(names - set(record["written"]))
        raise ValueError(
            f"Prepared token population mismatch: missing={missing[:5]} extra={extra[:5]}"
        )
    if any(p.name.endswith(".next.npz") for p in parts):
        raise ValueError("A staged token feature file cannot enter training")
    if record.get("digest") != key("".join(digest(p) for p in sorted(parts))).hex():
        raise ValueError("Prepared token feature bytes changed after materialization")
    return record


def unambiguous_range(ids, probe):
    n = len(probe)
    if not 0 < n <= len(ids):
        return None
    candidates = np.lib.stride_tricks.sliding_window_view(ids, n)
    positions = np.flatnonzero(np.all(candidates == probe, axis=1))
    return (int(positions[0]), int(positions[0] + n)) if len(positions) == 1 else None


def wordpieces(encoder, text):
    result = encoder.encode(text, add_special_tokens=False)
    return np.asarray(result.ids, dtype=int)


def token_profile(vector):
    n = len(vector)
    position = np.arange(n, dtype="f") / max(1, n - 1)
    return np.column_stack((vector, position, 1 - position))


def tokens_features(query, source, roles=None):
    qid, q = query
    sid, raw = source
    doc = raw.astype("f") / 127
    if not len(q) or not len(doc):
        return np.zeros((0, 103), dtype="f")
    related = doc @ q.T
    literal = sid[:, None] == qid[None, :]
    all_winners = related.argmax(axis=1)
    strengths = related[np.arange(len(doc)), all_winners]
    registered = roles if roles is not None else np.ones((len(q), 2), dtype="f")
    value = q[all_winners]
    profile = token_profile(doc)
    return np.column_stack(
        (
            profile,
            value,
            doc * value,
            strengths,
            literal.any(axis=1),
            (related * registered[:, 0]).max(axis=1),
            (related * registered[:, 1]).max(axis=1),
            (literal * registered[:, 0]).max(axis=1),
        )
    ).astype("f")


def labels_and_roles(case, memory):
    prompt = case["question"]["text"]
    qid, q = token_query(memory, memory.packets([prompt])[0])
    roles = np.full((len(q), 2), -1, dtype="f")
    focus = np.zeros(len(q), dtype=bool)
    side = np.zeros(len(q), dtype=bool)
    quote = case.get("source_anchor", {}).get("text")
    if quote is None and case["family"].startswith("ccpe-title:"):
        quote = case["family"].split(":", 1)[1]
    if quote:
        encoder = memory.encoder.tokenizer
        aligned = unambiguous_range(qid, wordpieces(encoder, quote))
        if aligned:
            side[slice(*aligned)] = True
            roles[side] = [0, 1]
        if case["cohort"] == "sgd-human-paraphrased-task":
            sig = case["case_id"].rsplit(":", 1)[1]
            fields = sig.split("-")
            for field in fields:
                if field.isdigit():
                    continue
                spot = unambiguous_range(qid, wordpieces(encoder, field.replace("_", " ")))
                if spot:
                    focus[slice(*spot)] = True
            roles[focus & ~side] = [1, 0]
    return (qid, q), roles


def probe_pairs(case, memory, role_model=None):
    admissible = set().union(*witnesses(case))
    rival = set(case.get("distractors", ())) - admissible
    current = {m["id"]: m["text"] for m in case["history"]}
    candidates = sorted(admissible | rival)
    q, annotation = labels_and_roles(case, memory)
    if not len(q[1]):
        return token_profile(q[1]), annotation, [], []
    roles = role_model.probabilities(token_profile(q[1])) if role_model else None
    rows, targets = [], []
    spans = [
        wordpieces(memory.encoder.tokenizer, text)
        for text in case.get("witness_quotes", ())
        if isinstance(text, str) and text.strip()
    ]
    for i, packet in zip(candidates, memory.packets([current[i] for i in candidates]), strict=True):
        x = tokens_features(q, packet, roles)
        if not len(x):
            continue
        marked = [unambiguous_range(packet[0], span) for span in spans]
        hit = {a for interval in marked if interval for a in range(*interval)}
        answer = np.full(len(x), -1, dtype="f")
        if i in admissible and hit:
            answer[:] = 0
            answer[sorted(hit)] = 1
        kind = "witness" if i in admissible else "rival"
        rows.append((i, x, kind))
        targets.append(answer)
    return token_profile(q[1]), annotation, rows, targets


def populations():
    splits = roster()
    for scope in ("fit", "development"):
        for label in ("ccpe-reasons", "sgd-states-expanded-verified"):
            p = OUT / f"{label}-{scope}.json"
            if digest(p) != read(OUT / f"{label}-pin.json")["splits"][scope]["sha256"]:
                raise ValueError("Token supervision source changed")
            splits[scope].extend(read(p))
    return splits


def roles_for(data, memory):
    rows, target = [], []
    for c in data:
        (_, x), y = labels_and_roles(c, memory)
        if (y >= 0).any():
            used = y[:, 0] >= 0
            rows.append(token_profile(x)[used])
            target.append(y[used])
    x, y = np.concatenate(rows), np.concatenate(target)
    model = Model(Network.create(x, 2, 998))
    model.network.fit(x, y, 120)
    model.save(ROLE_MODEL)
    return model


def prepare():
    inventories = populations()
    directory = OUT / "token-grounding-parts"
    directory.mkdir(exist_ok=True)
    local = OUT / "token-grounding.sqlite3"
    clone_cache(OUT / "compact-tokens.sqlite3", local)
    written, skipped = {}, []
    with closing(sqlite3.connect(local)) as db:
        memory = TokenMemory(db)
        reader = (
            Model.load(ROLE_MODEL) if ROLE_MODEL.exists() else roles_for(inventories["fit"], memory)
        )
        for scope, data in inventories.items():
            for j, c in enumerate(data, 1):
                target = directory / f"{scope}-{key(c['case_id']).hex()}.npz"
                if target.exists():
                    written[target.name] = target
                    continue
                _, _, members, label = probe_pairs(c, memory, reader)
                if not members:
                    skipped.append(target.name)
                    continue
                ids, feature, classes = zip(*members, strict=True)
                lengths = np.asarray([len(x) for x in feature], dtype="int32")
                staging = target.with_suffix(".next.npz")
                np.savez_compressed(
                    staging,
                    cases=c["case_id"],
                    identities=ids,
                    classes=classes,
                    lens=lengths,
                    x=np.concatenate(feature),
                    y=np.concatenate(label),
                )
                db.commit()
                staging.replace(target)
                written[target.name] = target
                if j % 100 == 0:
                    print("Token grounding supervision", scope, j, flush=True)
    parts = sorted(written.values())
    for path in parts:
        with np.load(path, allow_pickle=False) as part:
            if not {"x", "y", "lens", "classes"} <= set(part.keys()):
                raise ValueError(f"Prepared token feature {path.name} lacks required arrays")
            if len(part["x"]) != len(part["y"]):
                raise ValueError(f"Prepared token feature {path.name} row counts disagree")
    record = {
        "written": sorted(written),
        "skipped": sorted(skipped),
        "digest": key("".join(digest(p) for p in parts)).hex(),
        "fit": len([p for p in parts if p.name.startswith("fit-")]),
        "development": len([p for p in parts if p.name.startswith("development-")]),
        "staged_ignored": sorted(p.name for p in directory.glob("*.next.npz")),
    }
    write(PREPARED, record)
    print(
        "Prepared token features",
        record["fit"],
        "fit",
        record["development"],
        "development",
        len(skipped),
        "skipped",
        flush=True,
    )


def cases(split):
    for p in sorted((OUT / "token-grounding-parts").glob(f"{split}-*.npz")):
        if p.name.endswith(".next.npz"):
            continue
        with np.load(p, allow_pickle=False) as record:
            yield record["x"], record["y"], record["lens"], record["classes"]


def data():
    examples, labels, pairs, weights = [], [], [], []
    offset = 0
    for x, y, lengths, kinds in cases("fit"):
        slices = np.cumsum(lengths) - lengths
        matched = defaultdict(list)
        identifiers = set()
        for start, size, kind in zip(slices, lengths, kinds, strict=True):
            stop = start + size
            bounded = y[start:stop]
            for index in np.flatnonzero(bounded >= 0):
                identifiers.add(start + int(index))
            # A competing original can use the same phrasing. Take the
            # strongest aligned words as explicit contrasts on that task.
            index = np.argsort(-x[start:stop, -5], kind="stable")
            if kind == "rival":
                matched[kind].append(int(start + index[0]))
            matched["span"].extend(start + i for i in np.flatnonzero(bounded == 1))
        identifiers.update(matched["rival"])
        if not identifiers:
            continue
        chosen = sorted(identifiers)
        positions = {i: off + offset for off, i in enumerate(chosen)}
        offset += len(chosen)
        pairs.extend(
            (positions[positive], positions[negative])
            for positive in matched["span"]
            for negative in matched["rival"]
        )
        examples.append(x[chosen])
        labels.append(y[chosen])
        weights.append(np.full(len(chosen), 1 / len(chosen), dtype="f"))
    return np.concatenate(examples), np.concatenate(labels)[:, None], pairs, np.concatenate(weights)


def train(*, allow_unverified=False):
    reports = OUT / "token-grounding-parts"
    parts = sorted(p for p in reports.glob("*.npz") if not p.name.endswith(".next.npz"))
    if not PREPARED.exists():
        if not allow_unverified:
            raise ValueError(
                f"Missing {PREPARED.name}; run with --prepare-only or pass "
                "--allow-unverified-prepared for a legacy artifact"
            )
    else:
        check_prepared(PREPARED, parts)
    x, y, pairs, w = data()
    registered = key(
        "".join(
            digest(f) for f in sorted(reports.glob("*.npz")) if not f.name.endswith(".next.npz")
        )
    ).hex()
    state = OUT / "token-grounding-progress.npz"
    completed = 0
    model = Model(Network.create(x, 1, 2076))
    if state.exists():
        model = Model.load(state)
        with np.load(state, allow_pickle=False) as store:
            if str(store["registered"]) != registered:
                raise ValueError("Quoted token training materials changed")
            completed = int(store["epochs"])
    for epoch in range(completed, 100, 20):
        model.network.fit(x, y, 20, w, pairs)
        draft = state.with_suffix(".next.npz")
        np.savez_compressed(draft, **vars(model.network), registered=registered, epochs=epoch + 20)
        draft.replace(state)
        print("Token grounding epochs", epoch + 20, flush=True)
    stats = Counter()
    for feature, expected, length, source in cases("development"):
        reading = model.network.forward(feature)[0][:, 0]
        packets = np.split(reading, np.cumsum(length)[:-1])
        raw_tokens = np.split(feature[:, -5], np.cumsum(length)[:-1])
        truth = np.split(expected, np.cumsum(length)[:-1])
        strongest = defaultdict(list)
        stock = defaultdict(list)
        for probability, score, y, role in zip(packets, raw_tokens, truth, source, strict=True):
            stats["reviewed_originals"] += bool((y >= 0).any())
            stats["exact_highest_in_verified_span"] += bool(y[np.argmax(probability)] == 1)
            stats["untrained_exact_highest_in_verified_span"] += bool(y[np.argmax(score)] == 1)
            strongest[role].append(float(np.max(probability)))
            stock[role].append(float(np.max(score)))
        if strongest["witness"] and strongest["rival"]:
            stats["competing_questions"] += 1
            stats["correct_over_best_rival"] += max(strongest["witness"]) > max(strongest["rival"])
            stats["untrained_correct_over_best_rival"] += max(stock["witness"]) > max(
                stock["rival"]
            )
    model.save(MODEL)
    write(
        OUT / "token-grounding-receipt.json",
        {
            "weights": digest(MODEL),
            "query_roles": digest(ROLE_MODEL),
            "prepared_sources": registered,
            "source_comparisons": len(pairs),
            "token_rows": len(x),
            "development": dict(stats),
            "parameters": sum(
                int(getattr(model.network, k).size) for k in ("first", "bias", "last", "final")
            ),
            "answering_calls": 0,
        },
    )
    print(dict(stats), flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--reuse-prepared", action="store_true")
    p.add_argument("--prepare-only", action="store_true")
    p.add_argument("--allow-unverified-prepared", action="store_true")
    args = p.parse_args()
    if args.prepare_only:
        prepare()
    else:
        if not args.reuse_prepared:
            prepare()
        train(allow_unverified=args.allow_unverified_prepared)
