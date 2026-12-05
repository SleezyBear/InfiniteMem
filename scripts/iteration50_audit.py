"""Offline source and verified-edge audit. No inference or operational changes."""

from collections import Counter, defaultdict, deque
from datetime import datetime
from hashlib import sha256
from pathlib import Path

from iteration22_perf import compression, parity
from iteration29_run import save
from iteration46_run import Review, delivery
from iteration47 import CAP, read_exact
from iteration47 import freeze as permitted_roster
from iteration49_graph import contexts, distances, graph_index, traverse

from llm_memory_lab.external_data import opaque, pinned_file
from llm_memory_lab.iteration8 import digest, read
from llm_memory_lab.iteration8_checkpoint3 import histories
from llm_memory_lab.iteration8_external import SPLIT_SEED
from llm_memory_lab.iteration8_external import rows as raw_rows
from llm_memory_lab.iteration8_runner import open_store
from llm_memory_lab.iteration9 import read_control
from llm_memory_lab.iteration9_scoring import original_channels
from llm_memory_lab.iteration10 import load_inputs, require
from llm_memory_lab.iteration10_admission import CUTOFF
from llm_memory_lab.iteration13 import archive, pins

OUT = Path("outputs/iteration50")
BASE = OUT.parent
P47 = BASE / "iteration47"
P49 = BASE / "iteration49"
PAIRS = BASE / "iteration32/replay.json"
NEGATIVE = BASE / "iteration34/negative-review.json"
LOCAL = BASE / "iteration36/assembly-audit.json"
RULES = {"leading/1": ("leading", 1), "leading/2": ("leading", 2), "all/2": ("all", 2)}


def key(row):
    return row["family"], row["variant"]


def schema(items):
    fields, values = Counter(), Counter()
    for item in items:
        fields.update(item.keys())
        values.update(k for k, v in item.items() if v is not None and v != "")
    return {"rows": sum(1 for _ in items), "keys": dict(fields), "nonempty": dict(values)}


def inspect_metadata(panel, data):
    by_corpus = defaultdict(set)
    for row in panel:
        by_corpus[row["corpus"]].add(key(row))
    lufy = by_corpus["lufy"]
    families = {family for family, _ in lufy}
    turns, questions = [], []
    for name, target in (("turns.jsonl", turns), ("qa.jsonl", questions)):
        source, _ = pinned_file("lufy", name)
        for i, row in enumerate(raw_rows(source)):
            owner = opaque(SPLIT_SEED, "lufy", row["user_name"])
            family = opaque(owner, row["conversation_id"])
            if family in families and (
                name == "turns.jsonl" or (family, opaque(family, "qa", i)) in lufy
            ):
                target.append(row)
    result = {"lufy": {"turns": schema(turns), "questions": schema(questions)}}
    require(len(questions) == len(lufy), "Raw LUFY references did not match the permitted roster")
    source, _ = pinned_file("rumba", "rumba-en.jsonl")
    rumba = defaultdict(dict)
    for row in raw_rows(source):
        family = opaque(SPLIT_SEED, "rumba", row["conversation_idx"])
        identity = (family, opaque(family, "qa", row["id"]))
        if identity in by_corpus["rumba"]:
            rumba[family][identity] = row
    require(sum(map(len, rumba.values())) == len(by_corpus["rumba"]), "Raw RUMBA match differs")
    rumba_questions, sessions, turns = [], [], []
    for records in rumba.values():
        rumba_questions.extend(records.values())
        sample = max(records.values(), key=lambda r: datetime.fromisoformat(r["question_date"]))
        cutoff = datetime.fromisoformat(sample["question_date"])
        selected = [
            s
            for s in sample["conversation"]
            if datetime.fromisoformat(s["session_datetime"]) < cutoff
        ]
        sessions.extend(selected)
        turns.extend(m for session in selected for m in session["conversation"])
    result["rumba"] = {
        "questions": schema(rumba_questions),
        "sessions": schema(sessions),
        "turns": schema(turns),
    }
    conv = data["convomem"]
    rows, sessions, turns = [], [], []
    selected = by_corpus["convomem"]
    paths = defaultdict(list)
    for case in conv["assignments"]["A"]:
        if (case["key"], case["key"]) in selected:
            paths[case["source"]].append(case["row"])
    for path, indices in paths.items():
        require(digest(Path(path)) == conv["files"][path], "Raw ConvoMem pin differs")
        records = read(Path(path))["evidence_items"]
        for index in indices:
            row = records[index]
            rows.append(row)
            sessions.extend(row["conversations"])
            turns.extend(m for session in row["conversations"] for m in session["messages"])
    require(len(rows) == len(selected), "Raw ConvoMem match differs")
    result["convomem"] = {
        "questions": schema(rows),
        "sessions": schema(sessions),
        "turns": schema(turns),
    }
    return result


def path(edges, a, b):
    waiting = deque([a])
    parents = {a: None}
    while waiting:
        node = waiting.popleft()
        if node == b:
            route = []
            while parents[node] is not None:
                previous = parents[node]
                route.append((previous, node, edges[previous][node][0]))
                node = previous
            return route[::-1]
        for other in edges.get(node, ()):
            if other not in parents:
                parents[other] = node
                waiting.append(other)
    return None


def edge_set(edges, additions):
    new = {a: row.copy() for a, row in edges.items()}
    for a, b, kind in additions:
        new.setdefault(a, {}).setdefault(b, (kind, None))
        new.setdefault(b, {}).setdefault(a, (kind, None))
    return new


def change_groups(labels, sources, nodes):
    return sorted(labels.hits(labels.support(sources[i].message for i in nodes)))


def excerpt(sources, i):
    message = sources[i].message
    return {
        "seq": i,
        "id": message.id,
        "conversation": message.conversation_id,
        "role": message.role,
        "text": message.text,
    }


def collect_candidates(case, sources, edges):
    candidates = []
    for newer, links in edges.items():
        head = sources[newer].message
        for older, (kind, weight) in links.items():
            if (
                kind == "explicit_reply"
                or older >= newer
                or head.role != "user"
                or sources[older].message.role != "user"
            ):
                continue
            nodes = [older, newer]
            nearby = [
                i
                for i in range(max(1, older - 1), min(newer + 2, len(sources) + 1))
                if sources[i].message.conversation_id == head.conversation_id
            ]
            candidates.append(
                {
                    "case": case["id"],
                    "corpus": case["corpus"],
                    "nodes": nodes,
                    "strength": weight,
                    "turns": [excerpt(sources, i) for i in nearby],
                }
            )
    return candidates


def graph_comparison(
    case,
    sources,
    edges,
    bundles,
    pool,
    fused,
    baseline,
    channels,
    question,
    labels,
    reviewed,
    verified,
):
    allowed = {s.sequence: s for s in pool.values()}
    roots = [b.seed.sequence for b in bundles]
    leading = [i for i in roots if fused[i] == fused[roots[0]]] if roots else []
    conditions = {
        "existing": edges,
        "verified_cross": edge_set(edges, verified["cross"]),
        "verified_with_support": edge_set(edges, verified["cross"] + verified["support"]),
    }

    def classify(_, node):
        return fused[node] >= CUTOFF if node in fused else None

    def keep(node):
        return node in allowed and (fused.get(node, 0.0) >= CUTOFF or node in channels["anchors"])

    def rank(seq):
        return -fused.get(seq, 0.0), seq

    result = {}
    for name, graph in conditions.items():
        variants = {}
        for setting, (start, limit) in RULES.items():
            seeds = leading if start == "leading" else roots
            seen, chosen, _, _ = traverse(graph, seeds, classify, limit, keep)
            independent, alongside = contexts(
                question, bundles, allowed, pool, baseline, chosen, rank, CAP
            )
            require(
                all(m.id in pool for pack in (independent, alongside) for m in pack.evidence),
                "Verified overlay changed the source pool",
            )
            variants[setting] = {
                "visited": len(seen),
                "reachable_in_pool": change_groups(labels, sources, seen & allowed.keys()),
                "selected": len(chosen),
                "independent": delivery(independent, labels, reviewed),
                "alongside": delivery(alongside, labels, reviewed),
            }
        result[name] = {
            "reachable": change_groups(
                labels, sources, distances(graph, roots).keys() & allowed.keys()
            ),
            "variants": variants,
        }
    return result


def one(
    case,
    history,
    question,
    labels,
    pack_review,
    earlier,
    cal,
    ancestry,
    baseline_receipt,
    graph_receipt,
    old_review,
    local_review,
    negatives,
):
    track, family, variant = (case[k] for k in ("track", "family", "variant"))
    _, trace = read_control(track, family, variant, earlier["prior_criteria"])
    channels = original_channels(trace)
    ref = archive(track, family, variant, ancestry)
    with open_store(OUT, None, len(history)) as store:
        store.ingest(history)
        with store.snapshot() as db:
            bundles, pool, fused = compression(db, question, channels, cal)
            sources, edges = graph_index(db, history)
    base = parity(bundles, pool, ref, question, labels)
    reviewed = pack_review.get(case, history, labels)
    existing = delivery(base, labels, reviewed)
    require(existing == baseline_receipt["outcomes"]["compression"], "Archived baseline differs")
    if graph_receipt:
        require(existing == graph_receipt["compression"], "Iteration 49 baseline differs")
    cross = old_review["proposed"] if old_review else []
    supports = {}
    for a, b, note in (old_review or {}).get("source_support_review", []):
        supports[(a, b)] = note
    if local_review:
        for parent in local_review["all_reviewed_support"]:
            supports[(local_review["newer"], parent)] = (
                "Reviewed local identifying or useful support"
            )
            if parent not in local_review["reference_support"]:
                continue
            reviewed["support"].add(sources[parent].message.id)
            reviewed["dependencies"].add(
                (sources[local_review["newer"]].message.id, sources[parent].message.id)
            )
    existing = delivery(base, labels, reviewed)
    available = {s.sequence for s in pool.values()}
    central = {b.seed.sequence for b in bundles}
    roots = distances(edges, central)
    diagnostics, verified = [], {"cross": [], "support": []}
    for name, proposals in (
        ("cross", cross),
        ("support", [(a, b, "reviewed_support", note) for (a, b), note in supports.items()]),
    ):
        for a, b, kind, note in proposals:
            eligible = {a, b} <= available
            if eligible:
                verified[name].append((a, b, kind))
            diagnostics.append(
                {
                    "type": name,
                    "kind": kind,
                    "note": note,
                    "eligible": eligible,
                    "a": excerpt(sources, a),
                    "b": excerpt(sources, b),
                    "existing_path": path(edges, a, b),
                    "one_endpoint_reached": a in roots or b in roots,
                    "fused": [fused.get(a), fused.get(b)],
                }
            )
    audited_negative = [
        r
        | {
            "existing_path": path(edges, r["older"], r["newer"]),
            "a": excerpt(sources, r["older"]),
            "b": excerpt(sources, r["newer"]),
        }
        for r in negatives
    ]
    comparisons = (
        graph_comparison(
            case,
            sources,
            edges,
            bundles,
            pool,
            fused,
            base,
            channels,
            question,
            labels,
            reviewed,
            verified,
        )
        if any(verified.values())
        else {}
    )
    augmented = edge_set(edges, verified["cross"] + verified["support"])
    for row in diagnostics:
        row["augmented_path"] = path(augmented, row["a"]["seq"], row["b"]["seq"])
    return {
        **case,
        "question": question.text,
        "total_groups": len(labels.groups),
        "compression": existing,
        "annotation": "session" if labels.sessions is not None else "message",
        "edges": sum(map(len, edges.values())) // 2,
        "explicit_replies": sum(m.reply_to is not None for m in history),
        "history_messages": len(history),
        "links": diagnostics,
        "known_negative": audited_negative,
        "archived_link_priority": (
            {
                k: old_review[k]
                for k in (
                    "before",
                    "after",
                    "states_before",
                    "states_after",
                    "delta",
                    "support",
                    "new_reviewed_breaks",
                    "fixed_reviewed_breaks",
                    "added_ids",
                    "removed_ids",
                )
            }
            if old_review
            else None
        ),
        "comparison": comparisons,
    }, collect_candidates(case, sources, edges) if graph_receipt else []


def main():
    OUT.mkdir(exist_ok=True)
    registry, data, catalogue, earlier, setup = load_inputs()
    all_cases, *_ = permitted_roster(registry)
    previous = read(P47 / "summary.json")
    completed = read(P49 / "graph-complete.json")
    require(completed["protocol"] == digest(P49 / "protocol.json"), "Iteration 49 protocol differs")
    review_rows = {key(row): row for row in read(PAIRS)["rows"]}
    local = {key(row): row for row in read(LOCAL)["cases"]}
    negative = defaultdict(list)
    for row in read(NEGATIVE)["rows"]:
        negative[key(row)].append(row)
    subjects = [
        case
        for case in all_cases
        if case["id"] in completed["receipts"]
        or key(case) in (review_rows.keys() | local.keys() | negative.keys())
    ]
    roster = {
        "files": {str(p): digest(p) for p in (PAIRS, LOCAL, NEGATIVE, P49 / "graph-complete.json")},
        "ids": [case["id"] for case in subjects],
        "panel_ids": sorted(completed["receipts"]),
        "audit_source": digest(Path(__file__)),
    }
    save(OUT / "protocol.json", roster)
    metadata = inspect_metadata(
        [case for case in subjects if case["id"] in completed["receipts"]], data
    )
    save(OUT / "source-metadata.json", metadata)
    receipts = []
    samples = defaultdict(dict)
    pack_review = Review()
    ancestry = pins()[0]
    calibration = setup["calibration"]["individual"]
    for track in ("convomem", "conversational", "synthetic"):
        pending = {key(r): r for r in subjects if r["track"] == track}
        if not pending:
            continue
        for family, variant, messages, question, labels in histories(
            track, set(pending), data, catalogue
        ):
            case = pending.pop((family, variant))
            ident = case["id"]
            audit, candidates = one(
                case,
                messages,
                question,
                labels,
                pack_review,
                earlier,
                calibration,
                ancestry,
                read_exact(P47 / "cases", ident, previous["case_receipts"]),
                read_exact(P49 / "graph", ident, completed["receipts"])
                if ident in completed["receipts"]
                else None,
                review_rows.get((family, variant)),
                local.get((family, variant)),
                negative.get((family, variant), []),
            )
            receipts.append(audit)
            for item in candidates:
                pair = tuple(t["text"] for t in item["turns"] if t["seq"] in item["nodes"])
                samples[(item["corpus"], item["strength"] == 1)].setdefault(pair, item)
            if len(receipts) % 25 == 0:
                print(f"Iteration 50 verified {len(receipts)}/{len(subjects)} cases", flush=True)
        require(not pending, "Iteration 50 audited cases were not all materialized")
    require(len(receipts) == len(subjects), "Iteration 50 audited scope differs")
    cue_sample = []
    for cell, values in sorted(samples.items()):
        entries = sorted(values, key=lambda t: sha256(repr(t).encode()).hexdigest())[:4]
        cue_sample.extend(
            values[entry] | {"candidate_count_in_cell": len(values)} for entry in entries
        )
    save(OUT / "cue-sample.json", {"rows": cue_sample})
    save(OUT / "audit.json", {"protocol": digest(OUT / "protocol.json"), "rows": receipts})
    print(f"Iteration 50 complete: {len(receipts)} audited cases.", flush=True)


if __name__ == "__main__":
    main()
