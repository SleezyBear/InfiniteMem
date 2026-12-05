"""Four-arm parser graph replay with fixed retrieval and early partner packing."""

import msvcrt
from collections import Counter, defaultdict, deque
from contextlib import contextmanager
from pathlib import Path
from time import perf_counter

from iteration22_perf import check_ram, compression, parity, peak
from iteration29_run import save, sha
from iteration46_run import Review, delivery
from iteration47 import CAP, read_exact
from iteration49_graph import distances, graph_index, traverse
from iteration51_parser import ROOT, ParserIndex, features, frozen, load_parser, shared_role

from llm_memory_lab.assembly import assemble_provenance
from llm_memory_lab.iteration8 import digest, read
from llm_memory_lab.iteration8_checkpoint3 import histories
from llm_memory_lab.iteration8_runner import open_store
from llm_memory_lab.iteration9 import read_control
from llm_memory_lab.iteration9_scoring import original_channels
from llm_memory_lab.iteration10 import load_inputs, require
from llm_memory_lab.iteration10_admission import CUTOFF
from llm_memory_lab.iteration12 import char_measure
from llm_memory_lab.iteration13 import archive, pins
from llm_memory_lab.memory import assemble

BASE = ROOT.parent
REFERENCE = BASE / "iteration50"
PRIOR = BASE / "iteration47"
ARMS = ("A", "B", "C", "D")
GRID = [(mode, low) for mode in ("leading", "all") for low in (2, 3, 4)]


@contextmanager
def lock():
    with (ROOT / "runner.lock").open("a+b") as stream:
        stream.seek(0)
        try:
            msvcrt.locking(stream.fileno(), msvcrt.LK_NBLCK, 1)
        except OSError as error:
            raise ValueError("The Iteration 51 runner already holds its lock") from error
        try:
            yield
        finally:
            stream.seek(0)
            msvcrt.locking(stream.fileno(), msvcrt.LK_UNLCK, 1)


def freeze():
    original = read(REFERENCE / "audit.json")
    prior = read(REFERENCE / "protocol.json")
    require(original["protocol"] == digest(REFERENCE / "protocol.json"), "Iteration 50 pin differs")
    require(
        {r["id"] for r in original["rows"]} == set(prior["ids"]),
        "Archived audit scope differs",
    )
    allowed = read(PRIOR.parent / "iteration46/expansion.json")["cases"]
    permitted = {r["id"]: r for r in allowed}
    names = ("id", "track", "family", "variant", "cluster", "fold", "corpus")
    require(
        all(all(r[k] == permitted[r["id"]][k] for k in names) for r in original["rows"]),
        "Audit contains an unregistered case",
    )
    dev = {r["cluster"] for r in original["rows"] if r["fold"] == "dev"}
    val = {r["cluster"] for r in original["rows"] if r["fold"] == "validation"}
    require(not dev & val, "Development and validation families overlap")
    paths = (
        REFERENCE / "audit.json",
        REFERENCE / "protocol.json",
        PRIOR / "summary.json",
        Path("scripts/iteration51.py"),
        Path("scripts/iteration51_parser.py"),
        ROOT / "parser-install.json",
        ROOT / "wheels/en_core_web_sm-3.8.0-py3-none-any.whl",
        BASE / "iteration49/continuity.sqlite3",
    )
    protocol = {
        "pins": {p.as_posix(): digest(p) for p in paths},
        "roster": sorted(prior["ids"]),
        "grid": [list(x) for x in GRID],
        "cap": CAP,
        "development_selection": "Common grid setting chosen on dev-only results across all four "
        "arms by required/essential-support losses, gains and visit count.",
        "expansion": "Two required message-level gains in two validation components with no "
        "required or essential-support loss or new dependency break on the pilot.",
    }
    path = ROOT / "protocol.json"
    if path.exists():
        require(read(path) == protocol, "Pinned Iteration 51 settings differ")
    else:
        save(path, protocol)
    return original["rows"], digest(path)


def parser_graph(existing, records):
    graph = {
        node: {other: v for other, v in incident.items() if v[0] == "explicit_reply"}
        for node, incident in existing.items()
    }
    for newer, older, kind, _ in records:
        graph.setdefault(newer, {})[older] = (kind, None)
        graph.setdefault(older, {})[newer] = (kind, None)
    return {k: v for k, v in graph.items() if v}


def tuned_signals(fused, anchors, stored, question, scope="both"):
    def useful(node):
        return fused.get(node, 0.0) >= CUTOFF or node in anchors

    def existing(_, node):
        return fused[node] >= CUTOFF if node in fused else None

    if question is None:
        return existing, useful
    matches = {}
    q_contents = question["content"]
    for key, row in stored.items():
        shared = q_contents & row["content"]
        q_action = question["actions"] & row["actions"]
        identity = question["anchors"] & row["anchors"]
        role = shared_role(question, row)
        matches[key] = bool(
            (identity and (q_action or role))
            or (q_action and role and len(shared) > 1)
            or (question["question_role"] == "why" and row["cues"]["reason"] and identity)
        )

    def continued(step, node):
        if useful(node) or matches[node]:
            return True
        prior, current = stored[step.node], stored[node]
        if shared_role(prior, current) and prior["anchors"] & current["anchors"]:
            return True
        return existing(step, node)

    keep = useful if scope == "path" else lambda node: useful(node) or matches[node]
    return (existing if scope == "node" else continued), keep


def owners(roots, observed):
    """Assign encountered partners to the first shortest witnessed seed path."""
    graph = defaultdict(list)
    for before, after in observed:
        graph[before].append(after)
    mapping = {root: root for root in roots}
    pending = deque(roots)
    while pending:
        before = pending.popleft()
        for after in graph[before]:
            if after not in mapping:
                mapping[after] = mapping[before]
                pending.append(after)
    return mapping


def pack(question, bundles, pool, base, first, measure, roots, selected, observed, sources, fused):
    if not first.omitted_ids:
        return base, 0
    origin = owners(roots, observed)
    already = {m.id for m in base.evidence}
    early = defaultdict(list)
    for seq in sorted(selected, key=lambda n: (-fused.get(n, 0.0), n)):
        identity = sources[seq].message.id
        if seq in origin and origin[seq] != seq and identity in pool and identity not in already:
            early[origin[seq]].append(identity)
    if not early:
        return base, 0
    priority = []
    for bundle in bundles:
        priority.append(("seed_exchange", bundle.seed.message.id))
        priority.extend(("linked_partner", p) for p in early[bundle.seed.sequence])
    for phase, graph in (("structural", False), ("graph", True)):
        priority.extend(
            (phase, edge.source.message.id)
            for bundle in bundles
            for edge in bundle.expansions
            if bool(edge.evidence) == graph
        )
    candidate = assemble_provenance(
        question,
        bundles,
        CAP,
        baseline=first,
        measure=measure,
        fallback_priority=priority,
    )
    return candidate, sum(map(len, early.values()))


def compared_links(reference, records, edges, messages):
    annotated = {
        tuple(sorted((r["a"]["seq"], r["b"]["seq"]))): r["kind"] for r in reference["links"]
    }
    wrong = {
        tuple(sorted((r["older"], r["newer"]))): r["decision"] for r in reference["known_negative"]
    }
    proposed = {(older, newer): kind for newer, older, kind, _ in records}
    old_graph = {(a, b): kind for a, row in edges.items() for b, (kind, _) in row.items() if a < b}
    accuracy = {}
    for name, graph in (("existing", old_graph), ("parsed", proposed)):
        current = {
            k: v
            for k, v in graph.items()
            if messages[k[0] - 1].conversation_id != messages[k[1] - 1].conversation_id
        }
        positives = {
            k: typ
            for k, typ in annotated.items()
            if messages[k[0] - 1].conversation_id != messages[k[1] - 1].conversation_id
        }
        shared = current.keys() & positives.keys()
        type_hits = sum(
            current[k] in {"corrects", "supersedes"} for k in shared if positives[k] == "change"
        )
        accuracy[name] = {
            "cross": len(current),
            "reviewed_exact": len(shared),
            "reviewed_missed": len(positives.keys() - current.keys()),
            "known_wrong": sum(wrong.get(k) == "X" for k in current),
            "known_uncertain": sum(wrong.get(k) == "U" for k in current),
            "unreviewed_cross": len(current.keys() - positives.keys() - wrong.keys()),
            "types": dict(Counter(graph.values())),
            "correct_change_type": type_hits,
            "reviewed_change_type": sum(positives[k] == "change" for k in shared),
        }
    cross_examples = [
        {
            "older": older,
            "newer": newer,
            "kind": kind,
            "witness": witness,
            "older_text": messages[older - 1].text,
            "newer_text": messages[newer - 1].text,
            "reviewed": annotated.get((older, newer)),
            "negative": wrong.get((older, newer)),
        }
        for newer, older, kind, witness in records
        if messages[older - 1].conversation_id != messages[newer - 1].conversation_id
    ]
    return accuracy, cross_examples


def one(
    row,
    history,
    question,
    labels,
    index,
    parser,
    calibration,
    earlier,
    ancestry,
    chosen,
    review,
    prior,
):
    # All historical inference and link construction occurs before any query parse.
    stored, links, update = index.prepare(row["id"], history)
    track, family, variant = (row[k] for k in ("track", "family", "variant"))
    _, trace = read_control(track, family, variant, earlier["prior_criteria"])
    channels = original_channels(trace)
    reference = archive(track, family, variant, ancestry)
    with open_store(ROOT, None, len(history)) as store:
        store.ingest(history)
        with store.snapshot() as db:
            t = perf_counter()
            bundles, pool, fused = compression(db, question, channels, calibration)
            base_ms = (perf_counter() - t) * 1000
            t = perf_counter()
            sources, graph = graph_index(db, history)
            graph_ms = (perf_counter() - t) * 1000
    t = perf_counter()
    baseline = parity(bundles, pool, reference, question, labels)
    base_ms += (perf_counter() - t) * 1000
    reviewed = review.get(row, history, labels)
    compression_result = delivery(baseline, labels, reviewed)
    require(compression_result == prior["outcomes"]["compression"], "Compression receipt differs")
    measure = char_measure(question, pool)
    first = assemble(question, bundles, CAP, measure=measure)
    roots = [b.seed.sequence for b in bundles]
    leading = [n for n in roots if fused[n] == fused[roots[0]]] if roots else []
    t = perf_counter()
    revised = parser_graph(graph, links)
    revised_ms = (perf_counter() - t) * 1000
    allowed = {source.sequence for source in pool.values()}
    seed_options = {"leading": leading, "all": roots}
    runs = defaultdict(dict)
    signals = None
    question_ms = 0.0
    arms = (
        ("A", graph, None),
        ("B", revised, None),
        ("C", graph, "both"),
        ("D", revised, "both"),
        ("C-node", graph, "node"),
        ("C-path", graph, "path"),
        ("D-node", revised, "node"),
        ("D-path", revised, "path"),
    )
    for arm, current, scope in arms:
        if arm == "C":
            t = perf_counter()
            signals = frozen(features(parser(question.text)))
            question_ms = (perf_counter() - t) * 1000
        t = perf_counter()
        classify, keep = tuned_signals(
            fused, channels["anchors"], stored, signals if scope else None, scope
        )
        signal_ms = (perf_counter() - t) * 1000
        for mode, low in chosen:
            seeds = seed_options[mode]
            t = perf_counter()
            seen, selected, counts, observed = traverse(current, seeds, classify, low, keep)
            packed, offered = pack(
                question,
                bundles,
                pool,
                baseline,
                first,
                measure,
                seeds,
                selected,
                observed,
                sources,
                fused,
            )
            elapsed = (perf_counter() - t) * 1000
            require(
                all(m.id in pool for m in packed.evidence) and packed.characters <= CAP,
                "A selection broke original-pool or budget parity",
            )
            outcome = delivery(packed, labels, reviewed)
            reach = labels.hits(labels.support(sources[n].message for n in seen))
            full = labels.hits(
                labels.support(sources[n].message for n in distances(current, seeds))
            )
            known = set(compression_result["groups"])
            delta = set(outcome["groups"]) - known
            delivered = set(outcome["original_ids"])
            gains = [
                {"seq": n, "text": sources[n].message.text}
                for n in sorted(seen & allowed)
                if sources[n].message.id in delivered
                and labels.hits(labels.support([sources[n].message])) & delta
            ][:3]
            runs[f"{mode}/{low}"][arm] = {
                "outcome": outcome,
                "ms": elapsed + signal_ms,
                "indexed_ms": elapsed
                + signal_ms
                + base_ms
                + graph_ms
                + (revised_ms if arm[0] in "BD" else 0)
                + (question_ms if scope else 0),
                "visited": len(seen),
                "skipped": len(seen - selected),
                "selected": len(selected),
                "partners_offered": offered,
                "reachable": sorted(reach),
                "early_stop_misses": sorted(full - reach),
                "counters": counts,
                "gains": gains,
            }
    scores, examples = compared_links(row, links, graph, history)
    check_ram()
    return {
        "id": row["id"],
        "family": family,
        "variant": variant,
        "cluster": row["cluster"],
        "fold": row["fold"],
        "corpus": row["corpus"],
        "question": question.text,
        "annotation": row["annotation"],
        "total_groups": len(labels.groups),
        "strict": row["strict"],
        "baseline": compression_result,
        "runs": dict(runs),
        "question_parse_ms": question_ms,
        "base_ms": base_ms,
        "update": update,
        "accuracy": scores,
        "cross_examples": examples,
        "pool_groups": sorted(labels.hits(labels.support(s.message for s in pool.values()))),
        "peak_bytes": peak(),
    }


def phase(name, subject, choices, db, model, data, catalogue, prev, cal, ancestry, pin):
    folder = ROOT / name
    folder.mkdir(exist_ok=True)
    earlier = read(PRIOR / "summary.json")["case_receipts"]
    count = 0
    review = Review()
    for track in ("convomem", "conversational", "synthetic"):
        pending = {}
        for row in subject:
            if row["track"] != track:
                continue
            existing = folder / f"{row['id']}.json"
            if existing.exists():
                require(read(existing)["protocol"] == pin, "Resume receipt uses another protocol")
                count += 1
            else:
                pending[row["family"], row["variant"]] = row
        for family, variant, history, question, labels in (
            histories(track, set(pending), data, catalogue) if pending else ()
        ):
            row = pending.pop((family, variant))
            old = read_exact(PRIOR / "cases", row["id"], earlier)
            value = one(
                row,
                history,
                question,
                labels,
                db,
                model,
                cal,
                prev,
                ancestry,
                choices,
                review,
                old,
            )
            save(folder / f"{row['id']}.json", value | {"protocol": pin})
            count += 1
            if count % 10 == 0 or count == len(subject):
                print(f"Iteration 51 {name}: {count}/{len(subject)}", flush=True)
        require(not pending, "Some cases are missing from this phase")
    require(count == len(subject), "Phase did not close")
    receipt = {
        "protocol": pin,
        "cases": len(subject),
        "receipts": {r["id"]: sha((folder / f"{r['id']}.json").read_bytes()) for r in subject},
    }
    marker = ROOT / f"{name}-complete.json"
    if marker.exists():
        require(read(marker) == receipt, "Completed receipts changed")
    else:
        save(marker, receipt)
    return [read_exact(folder, row["id"], receipt["receipts"]) for row in subject]


def choose(rows):
    choices = {}
    for mode, low in GRID:
        name = f"{mode}/{low}"
        losses = gains = visits = 0
        for row in rows:
            base = row["baseline"]
            for arm in ARMS:
                run = row["runs"][name][arm]
                outcome = run["outcome"]
                losses += sum(len(set(base[k]) - set(outcome[k])) for k in ("groups", "support"))
                gains += len(set(outcome["groups"]) - set(base["groups"]))
                visits += run["visited"]
        choices[name] = [losses, -gains, visits]
    return {"choice": min(choices, key=lambda key: (*choices[key], key)), "development": choices}


def main():
    ROOT.mkdir(exist_ok=True)
    with lock():
        rows, pin = freeze()
        _, data, catalogue, prev, setup = load_inputs()
        calibration = setup["calibration"]["individual"]
        ancestry = pins()[0]
        parser, load_ms = load_parser()
        sample = frozen(
            features(parser("Azure Support cancelled the November migration because it failed."))
        )
        require("cancel" in sample["actions"] and sample["cues"]["reason"], "Parser fixture failed")
        qualification = ROOT / "qualification.json"
        if not qualification.exists():
            save(
                qualification,
                {"load_ms": load_ms, "components": parser.pipe_names, "peak_bytes": peak()},
            )
        with ParserIndex(ROOT / "index.sqlite3", parser) as db:
            dev = [r for r in rows if r["fold"] == "dev"]
            val = [r for r in rows if r["fold"] == "validation"]
            require(len(dev) + len(val) == len(rows), "Unexpected Set A fold")
            selected = choose(
                phase(
                    "development",
                    dev,
                    GRID,
                    db,
                    parser,
                    data,
                    catalogue,
                    prev,
                    calibration,
                    ancestry,
                    pin,
                )
            )
            marker = ROOT / "development-choice.json"
            if marker.exists():
                require(read(marker) == selected, "Development choice differs")
            else:
                save(marker, selected)
            mode, low = selected["choice"].split("/")
            phase(
                "validation",
                val,
                [(mode, int(low))],
                db,
                parser,
                data,
                catalogue,
                prev,
                calibration,
                ancestry,
                pin,
            )


if __name__ == "__main__":
    main()
