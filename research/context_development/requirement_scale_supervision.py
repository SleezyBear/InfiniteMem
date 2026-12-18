"""Verified fitting rows routed inside realistic 25,000-original mixed-source stores.

At full scale the live route hands the binder about 230 originals per request, drawn from
Topical-Chat conversations, slot-filling dialogues and personal-fact conversations. Every
existing fitting row (except the cross-conversation episodes) has a small single-source
history, so the binder never learned to reject, say, a booking turn for a question about a
cat. This module re-routes a sample of the already verified fitting rows inside such a
store and keeps their verified labels:

* the row's accepted options, restricted to routed originals (rows whose route misses every
  option are dropped and counted);
* the row's own verified exclusions that were routed;
* a store original (not part of the row's own history) is a certified negative only when
  the row is verified self-contained (nothing can be needed), when the row is a
  continuation of its own conversation (the precedent of the cross-conversation episodes),
  or when it shares no salient content with the request and its evidence. Every other
  store original stays unlabeled.

The store holds only fitting-side material: the cross-conversation distractor
conversations and the histories of fitting rows that are not sampled. No development board,
protected population or evaluation store original enters it (asserted). No answering model
is called; routing is the unchanged live route.

Steps: ``plan`` (pinned CPU training environment, reads the training roster), then
``capture --worker i --workers n`` and ``build`` (evaluation environment).
"""
import argparse
import hashlib
import json
import shutil
import sys
from collections import Counter, defaultdict
from pathlib import Path
from time import perf_counter

from research.context_selection.data import digest, read

from .counterfactual_data import DESTINATION, key, write_new
from .counterfactual_verified_scale import reason_to_exclude
from .requirement_cross_conversation import (ROOT as XCONV, Recorder, content, disjoint,
                                             original, topical)

NATURAL = Path("outputs/requirement-binding/natural-v1")
ROOT = NATURAL / "scalefit"
FIELDS = ("id", "conversation_id", "timestamp", "role", "text", "model", "reply_to")
WAVE_EPISODES = 60
SAMPLE = {"sgd_slot": 900, "template_phrase": 250, "authored_self_contained": 150,
          "convomem": 900, "continuation": 400, "natural": 400, "reviewed_other": 100}
POOL = {"topical": 13_000, "sgd_slot": 8_000, "convomem": 7_000}
NATURAL_FILES = ("convomem-train.json", "continuation-fit2.json", "natural-requests-fit.json")


def message(m):
    return {f: m.get(f) for f in FIELDS} | {"timestamp": m.get("timestamp") or ""}


def kind(row, category):
    distinction = row.get("distinction") or ""
    if distinction.startswith("convomem_"):
        return "convomem"
    if distinction == "reviewed_continuation":
        return "continuation"
    if distinction == "reviewed_natural_request":
        return "natural"
    c = category(row)
    return "reviewed_other" if c == "reviewed_or_natural" else c


def fingerprint(messages):
    return frozenset((m["id"], hashlib.sha256(m["text"].encode()).hexdigest()) for m in messages)


def board_ids():
    from .requirement_binding_joint_evaluation import JOINT_BOARDS
    ids, conversations = set(), set()
    sources = [source for source, _ in JOINT_BOARDS.values()] + [NATURAL / "xconv-dev.json"]
    for source in sources:
        for row in read(source)["cases"]:
            for m in row["history"]:
                ids.add(m["id"])
                conversations.add(m["conversation_id"])
            ids.add(row["question"]["id"])
    base = read(NATURAL / "fullscale" / "base.json")
    conversations |= set(base["conversation_of"].values())
    ids |= set(base["conversation_of"])
    return ids, conversations


def plan():
    from .requirement_binding_joint_training import category, roster

    caps = {"template_phrase": 1500, "sgd_slot": 3500, "authored_self_contained": 900}
    rows, _, annotations, _, _ = roster(caps, [NATURAL / n for n in NATURAL_FILES], None,
                                        NATURAL / "certified-exclusions.json")
    blocked_ids, blocked_conversations = board_ids()
    by_kind = defaultdict(dict)
    for row in rows:
        family = row.get("family") or row["case_id"]
        by_kind[kind(row, category)].setdefault(family, []).append(row)
    episodes, used_conversations, skipped = [], set(), Counter()
    for k, cap in SAMPLE.items():
        families = sorted(by_kind.get(k, {}).items(), key=lambda kv: key("scalefit-v1", kv[0]))
        taken = 0
        for family, members in families:
            if taken >= cap:
                break
            row = min(members, key=lambda r: key("scalefit-row", r["case_id"]))
            annotation = annotations[row["case_id"]]
            history = [message(m) for m in row["history"]]
            if any(m["id"] in blocked_ids or m["conversation_id"] in blocked_conversations
                   for m in history):
                skipped[k + ":touches_development"] += 1
                continue
            if any(m["role"] not in ("user", "assistant") for m in history):
                # The store accepts only user and assistant originals.
                skipped[k + ":unsupported_role"] += 1
                continue
            if not annotation.selections:
                skipped[k + ":no_selection"] += 1
                continue
            episodes.append({
                "id": row["case_id"], "kind": k, "family": family,
                "question": message(row["question"]), "history": history,
                "options": [sorted(o) for o in annotation.selections],
                "excluded": sorted(annotation.excluded), "complete": bool(annotation.complete),
                "status": row["status"],
                "source": {f: row.get(f) for f in (
                    "source_service", "distinction", "synthetic", "original_request_verified",
                    "supporting_originals", "masked_possible_restatements")},
            })
            used_conversations |= {m["conversation_id"] for m in history}
            taken += 1
    # Distractor pool: fitting-side conversations that no sampled episode uses.
    sampled = {e["id"] for e in episodes}
    pools = defaultdict(dict)
    for row in rows:
        k = kind(row, category)
        source = "sgd_slot" if k == "sgd_slot" else "convomem" if k == "convomem" else None
        if source is None or row["case_id"] in sampled:
            continue
        for m in row["history"]:
            c = m["conversation_id"]
            if c in used_conversations or c in blocked_conversations or m["id"] in blocked_ids:
                continue
            pools[source].setdefault(c, {})[m["id"]] = message(m)
    # Whole slot-filling dialogues of the pinned training split (fitting side only).
    from .counterfactual_data import source_inputs
    dialogues, _, _ = source_inputs("train")
    for identity, item in dialogues.items():
        c = f"sgd:{identity}"
        if c in used_conversations or c in blocked_conversations:
            continue
        pools["sgd_slot"][c] = {
            f"{c}:{i}": message({"id": f"{c}:{i}", "conversation_id": c,
                                 "role": "user" if t["speaker"] == "USER" else "assistant",
                                 "model": None if t["speaker"] == "USER" else "sgd-system",
                                 "text": t["utterance"]})
            for i, t in enumerate(item["turns"])}
    raw, _, _ = topical()
    for c in read(XCONV / "plan.json")["distractors"]:
        if c in used_conversations or c in blocked_conversations:
            continue
        pools["topical"][c] = {m["id"]: message(m) for m in original(raw, c)}
    distractors, seen = [], set()
    for source, target in POOL.items():
        count = 0
        for c in sorted(pools[source], key=lambda c: key("scalefit-pool", c)):
            if count >= target:
                break
            ms = list(pools[source][c].values())
            if any(m["id"] in seen for m in ms):
                continue
            distractors.append({"source": source, "conversation": c, "messages": ms})
            seen |= {m["id"] for m in ms}
            count += len(ms)
    assert not seen & blocked_ids
    # Waves: a conversation keeps one fixed set of originals within a wave, and episode
    # histories never collide with distractor originals.
    waves = []
    for e in episodes:
        parts = defaultdict(list)
        for m in e["history"]:
            parts[m["conversation_id"]].append(m)
        parts = {c: fingerprint(ms) for c, ms in parts.items()}
        if any(m["id"] in seen for m in e["history"]):
            skipped[e["kind"] + ":collides_with_store"] += 1
            e["skip"] = True
            continue
        for wave in waves:
            if len(wave["episodes"]) < WAVE_EPISODES and all(
                    wave["parts"].get(c, v) == v for c, v in parts.items()):
                wave["parts"].update(parts)
                wave["episodes"].append(e["id"])
                break
        else:
            waves.append({"parts": dict(parts), "episodes": [e["id"]]})
    episodes = [e for e in episodes if not e.get("skip")]
    ROOT.mkdir(parents=True, exist_ok=True)
    summary = {"episodes": dict(Counter(e["kind"] for e in episodes)),
               "skipped": dict(skipped), "waves": len(waves),
               "distractor_originals": dict(Counter(
                   d["source"] for d in distractors for _ in d["messages"])),
               "answering_calls": 0}
    write_new(ROOT / "plan.json", {"episodes": episodes, "distractors": distractors,
                                   "waves": [w["episodes"] for w in waves], "summary": summary})
    print(json.dumps(summary, indent=1))


def plan_identifying(per_family=5):
    """Extension plan: more identifying-value slot episodes inside the same scale stores.

    The scale plan takes one row per family, which leaves 36 identifying-value slot episodes
    ("the X request with SLOT V, what ..."), although the roster verifies 1,429 such rows in
    89 families. This adds up to ``per_family`` further rows per such family (hash order,
    rows not already sampled), routed in the existing base store with its distractors.
    Same exclusions as ``plan``: development originals and conversations, unsupported roles,
    rows without a selection; and an episode is skipped when any of its conversations is
    already a distractor conversation of the base store or any original collides with it.
    """
    import re

    from .requirement_binding_joint_training import category, roster

    identifying = re.compile(r"request with ")
    caps = {"template_phrase": 1500, "sgd_slot": 3500, "authored_self_contained": 900}
    rows, _, annotations, _, _ = roster(caps, [NATURAL / n for n in NATURAL_FILES], None,
                                        NATURAL / "certified-exclusions.json")
    base_plan = read(ROOT / "plan.json")
    sampled = {e["id"] for e in base_plan["episodes"]}
    store_ids = {m["id"] for d in base_plan["distractors"] for m in d["messages"]}
    store_conversations = {d["conversation"] for d in base_plan["distractors"]}
    blocked_ids, blocked_conversations = board_ids()
    families = defaultdict(list)
    for row in rows:
        if kind(row, category) == "sgd_slot" and identifying.search(row["question"]["text"]):
            families[row.get("family") or row["case_id"]].append(row)
    episodes, skipped = [], Counter()
    for family, members in sorted(families.items(), key=lambda kv: key("scalefit-idv", kv[0])):
        taken = 0
        for row in sorted(members, key=lambda r: key("scalefit-idv-row", r["case_id"])):
            if taken >= per_family:
                break
            if row["case_id"] in sampled:
                skipped["already_sampled"] += 1
                continue
            annotation = annotations[row["case_id"]]
            history = [message(m) for m in row["history"]]
            conversations = {m["conversation_id"] for m in history}
            if (row["question"]["id"] in blocked_ids
                    or any(m["id"] in blocked_ids for m in history)
                    or conversations & blocked_conversations):
                skipped["touches_development"] += 1
                continue
            if any(m["role"] not in ("user", "assistant") for m in history):
                skipped["unsupported_role"] += 1
                continue
            if not annotation.selections:
                skipped["no_selection"] += 1
                continue
            if conversations & store_conversations or any(m["id"] in store_ids for m in history):
                skipped["collides_with_store"] += 1
                continue
            episodes.append({
                "id": row["case_id"], "kind": "sgd_slot", "family": family,
                "question": message(row["question"]), "history": history,
                "options": [sorted(o) for o in annotation.selections],
                "excluded": sorted(annotation.excluded), "complete": bool(annotation.complete),
                "status": row["status"],
                "source": {f: row.get(f) for f in (
                    "source_service", "distinction", "synthetic", "original_request_verified",
                    "supporting_originals", "masked_possible_restatements")},
            })
            taken += 1
    waves = []
    for e in episodes:
        parts = defaultdict(list)
        for m in e["history"]:
            parts[m["conversation_id"]].append(m)
        parts = {c: fingerprint(ms) for c, ms in parts.items()}
        for wave in waves:
            if len(wave["episodes"]) < WAVE_EPISODES and all(
                    wave["parts"].get(c, v) == v for c, v in parts.items()):
                wave["parts"].update(parts)
                wave["episodes"].append(e["id"])
                break
        else:
            waves.append({"parts": dict(parts), "episodes": [e["id"]]})
    summary = {"episodes": len(episodes), "families": len({e["family"] for e in episodes}),
               "identifying_families": len(families), "skipped": dict(skipped),
               "waves": len(waves), "per_family": per_family,
               "base_plan_sha256": digest(ROOT / "plan.json"), "answering_calls": 0}
    write_new(ROOT / "plan-idv.json", {"episodes": episodes, "distractors": [],
                                       "waves": [w["episodes"] for w in waves],
                                       "summary": summary})
    print(json.dumps(summary, indent=1))


def build_base(distractors):
    sys.path.insert(0, str(Path("scripts").resolve()))
    from llm_memory_lab.store import Message

    from .bounded_runtime import BatchStockRuntime

    store, marker = ROOT / "base.sqlite3", ROOT / "base.json"
    if marker.exists():
        return
    for path in (store, store.with_suffix(".tokens.sqlite3")):
        path.unlink(missing_ok=True)
    messages = [Message(**m) for d in distractors for m in d["messages"]]
    begin = perf_counter()
    with BatchStockRuntime(store) as runtime:
        for i in range(0, len(messages), 512):
            runtime.extend(messages[i:i + 512])
    write_new(marker, {"originals": len(messages), "conversations": len(distractors),
                       "seconds": perf_counter() - begin})


def route_files(routing, plan="plan"):
    """Route records of one routing configuration (unchanged keeps its original names)."""
    if plan != "plan":
        return sorted(ROOT.glob(f"routes-{plan}-{routing}-[0-9]*.jsonl"))
    if routing == "unchanged":
        return sorted(ROOT.glob("routes-[0-9]*.jsonl"))
    return sorted(ROOT.glob(f"routes-{routing}-[0-9]*.jsonl"))


def capture(worker=0, workers=1, routing="unchanged", plan="plan"):
    sys.path.insert(0, str(Path("scripts").resolve()))
    from llm_memory_lab.store import Message

    from .audit_live_inputs import load_settings
    from .bounded_runtime import BatchStockRuntime
    from .requirement_binding_live import BindingCapacityFailure, live_binding
    from .requirement_binding_resources import MAP
    from .route_additions import RouteAdditions
    from .semantic_features import MappedSemanticFeatures

    additions = RouteAdditions.named(routing)
    stem = "routes" if routing == "unchanged" else f"routes-{routing}"
    if plan != "plan":
        stem = f"routes-{plan}-{routing}"
    planned = read(ROOT / f"{plan}.json")
    episodes = {e["id"]: e for e in planned["episodes"]}
    if worker == 0 and plan == "plan":
        build_base(planned["distractors"])
    while not (ROOT / "base.json").exists():
        import time
        time.sleep(10)
    settings = load_settings(read(DESTINATION.parent / "takeover-qaconv-freeze.json"))
    output = ROOT / f"{stem}-{worker}.jsonl"
    done = set()
    if output.exists():
        done = {json.loads(line)["episode"] for line in output.read_text(
            encoding="utf8").splitlines() if line.strip()}
    work = ROOT / f"wave-{plan}-{routing}-{worker}"
    with output.open("a", encoding="utf8") as handle:
        for number, wave in enumerate(planned["waves"]):
            if number % workers != worker:
                continue
            pending = [episodes[i] for i in wave if i not in done]
            if not pending:
                continue
            shutil.rmtree(work, ignore_errors=True)
            work.mkdir(parents=True)
            store = work / "history.sqlite3"
            shutil.copyfile(ROOT / "base.sqlite3", store)
            shutil.copyfile(ROOT / "base.tokens.sqlite3", store.with_suffix(".tokens.sqlite3"))
            added = {}
            for i in wave:
                for m in episodes[i]["history"]:
                    added.setdefault(m["id"], m)
            with BatchStockRuntime(store) as runtime:
                runtime.extend([Message(**m) for m in added.values()])
                semantic = MappedSemanticFeatures(MAP, runtime.encoder.encoder,
                                                  canonical_spans=True)
                for e in pending:
                    recorder = Recorder()
                    recorder.history = None
                    begin = perf_counter()
                    try:
                        live_binding(runtime, Message(**e["question"]), settings, None,
                                     semantic, recorder, matched_tokens=False,
                                     route_additions=additions)
                    except BindingCapacityFailure:
                        pass
                    routed = [vars(m) for m in recorder.history or ()]
                    handle.write(json.dumps({"episode": e["id"], "wave": number,
                                             "routed": routed,
                                             "seconds": perf_counter() - begin}) + "\n")
                    handle.flush()
            print(json.dumps({"wave": number, "of": len(planned["waves"]),
                              "episodes": len(pending)}), flush=True)
    shutil.rmtree(work, ignore_errors=True)


def build(name, routing="unchanged", plan="plan"):
    planned = read(ROOT / f"{plan}.json")
    episodes = {e["id"]: e for e in planned["episodes"]}
    records = {}
    for path in route_files(routing, plan):
        for line in path.read_text(encoding="utf8").splitlines():
            if line.strip():
                r = json.loads(line)
                records[r["episode"]] = r
    rows, counts, reasons = [], Counter(), Counter()
    for episode_id, e in episodes.items():
        r = records.get(episode_id)
        if r is None:
            counts[e["kind"] + ":not_routed"] += 1
            continue
        routed = r["routed"]
        routed_ids = {m["id"] for m in routed}
        own = {m["id"]: m for m in e["history"]}
        options = [set(o) for o in e["options"] if set(o) <= routed_ids]
        if not options:
            counts[e["kind"] + ":route_missed_evidence"] += 1
            continue
        minimal = [o for o in options if not any(p < o for p in options)]
        needed = set().union(*minimal)
        gold_texts = [own[i]["text"] for i in needed if i in own]
        vocabulary = content([e["question"]["text"]] + gold_texts)
        negatives = set(e["excluded"]) & routed_ids - needed
        reasons["own_verified"] += len(negatives)
        for m in routed:
            i = m["id"]
            if i in own:
                continue
            if e["status"] == "no_history_needed":
                negatives.add(i)
                reasons["self_contained"] += 1
            elif e["kind"] == "continuation":
                negatives.add(i)
                reasons["scope_current"] += 1
            elif disjoint(m["text"], vocabulary):
                negatives.add(i)
                reasons["salient_disjoint"] += 1
            else:
                reasons["unlabeled_overlap"] += 1
        source = e["source"]
        supporting = set(source.get("supporting_originals") or ()) & needed
        row = {
            # Rows routed under another configuration are distinct views of the same episode.
            "case_id": hashlib.sha256((f"scalefit-row-v1|{episode_id}" if routing == "unchanged"
                                       else f"scalefit-row-v1|{routing}|{episode_id}")
                                      .encode()).hexdigest() if plan == "plan" else
            hashlib.sha256(f"scalefit-row-v1|{plan}|{routing}|{episode_id}".encode()).hexdigest(),
            "family": e["family"], "source_row": episode_id,
            "source_service": (source.get("source_service") or "fitting row")
            + " (routed in a 25,000-original mixed store)",
            "question": e["question"], "history": routed,
            "required_facts": sorted(set.intersection(*minimal) - supporting) if minimal else [],
            "supporting_originals": sorted(supporting),
            "verified_distractors": [], "verified_unnecessary": sorted(negatives),
            "masked_possible_restatements": sorted(
                set(source.get("masked_possible_restatements") or ()) & routed_ids),
            "accepted_selections": [sorted(o) for o in minimal], "status": e["status"],
            "distinction": f"scale_{e['kind']}",
            "synthetic": bool(source.get("synthetic")),
            "original_request_verified": bool(source.get("original_request_verified")),
        }
        reason = reason_to_exclude(row)
        if reason:
            counts[e["kind"] + ":" + reason] += 1
            continue
        rows.append(row)
        counts[e["kind"] + ":kept"] += 1
    path = NATURAL / f"{name}.json"
    write_new(path, {"cases": rows, "pairs": []})
    write_new(NATURAL / f"{name}-receipt.json", {
        "sha256": digest(path), "rows": len(rows), "counts": dict(sorted(counts.items())),
        "negative_reasons": dict(reasons), "plan_sha256": digest(ROOT / "plan.json"),
        "answering_calls": 0, "routing": routing, "plan": plan,
        "plan_file_sha256": digest(ROOT / f"{plan}.json"),
        "route_sha256": {p.name: digest(p) for p in route_files(routing, plan)},
        "by_kind": dict(Counter(r["distinction"] for r in rows)),
    })
    print(json.dumps(read(NATURAL / f"{name}-receipt.json"), indent=1))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("plan", "plan-idv", "capture", "build"))
    parser.add_argument("--plan", default="plan", help="plan file stem (plan or plan-idv)")
    parser.add_argument("--per-family", type=int, default=5)
    parser.add_argument("--worker", type=int, default=0)
    parser.add_argument("--workers", type=int, default=1)
    parser.add_argument("--name", default="scale-fit")
    parser.add_argument("--routing", default="unchanged",
                        choices=("unchanged", "recent", "expand", "both"))
    args = parser.parse_args()
    if args.command == "plan":
        plan()
    elif args.command == "plan-idv":
        plan_identifying(args.per_family)
    elif args.command == "capture":
        capture(args.worker, args.workers, args.routing, args.plan)
    else:
        build(args.name, args.routing, args.plan)
