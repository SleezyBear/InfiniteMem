"""Freeze an annotation roster and export original Set A context and feature cards."""

import hashlib
import json
from collections import Counter, defaultdict
from dataclasses import asdict
from pathlib import Path

from iteration22_perf import archived_pool

from llm_memory_lab.iteration8 import digest, read
from llm_memory_lab.iteration8_checkpoint3 import histories
from llm_memory_lab.iteration9 import fixed
from llm_memory_lab.iteration10 import load_inputs, require
from llm_memory_lab.iteration13 import archive, pins

ROOT = Path("outputs")
OUT = ROOT / "iteration41"


def stable_id(*parts):
    return hashlib.sha256(json.dumps(parts, ensure_ascii=False).encode()).hexdigest()[:24]


def choose(registry):
    units = registry["units"]
    prior = read(ROOT / "iteration38" / "review-source.json")["cases"]
    seen = {x["id"] for x in prior}
    audit = read(ROOT / "iteration40" / "data-audit.json")
    paths = (
        ("iteration21/source-review.json", None),
        ("iteration27/minilm-dev.json", "cases"),
        ("iteration27/minilm-validation.json", "cases"),
        ("iteration29/rubric.json", "cases"),
        ("iteration32/replay.json", "rows"),
        ("iteration38/review-source.json", "cases"),
        ("iteration39/pilot.json", "rows"),
    )
    exposed = set()
    for file, collection in paths:
        values = read(ROOT / file)
        for row in values if collection is None else values[collection]:
            key = row.get("family", row.get("id"))
            if key in units and units[key]["track"] != "synthetic":
                exposed.add(units[key]["cluster"])
    for fold in ("dev", "validation"):
        for path in (ROOT / "iteration22" / fold).glob("*.json"):
            require(digest(path) == audit["source_sha256"][path.as_posix()], "Fold changed")
            exposed.add(units[read(path)["family"]]["cluster"])
    all_natural = {u["cluster"] for u in units.values() if u["track"] != "synthetic"}
    reserved = all_natural - exposed
    require(len(reserved) == 2, "Unexpected available reserved components")
    plan = [{k: r[k] for k in ("family", "variant", "track", "corpus")} for r in prior]
    frequency = Counter(units[r["family"]]["cluster"] for r in plan)
    for corpus, kind, quota in (
        ("convomem", "changing_evidence", 8),
        ("convomem", "implicit_connection_evidence", 4),
        ("convomem", "preference_evidence", 2),
        ("convomem", "user_evidence", 2),
        ("lufy", "", 5),
        ("rumba", "", 3),
    ):
        track = "convomem" if corpus == "convomem" else "conversational"
        rows = read(ROOT / "iteration30" / f"{track}.json")["rows"]
        eligible = [
            r
            for r in rows
            if r["corpus"] == corpus
            and r["category"] == kind
            and 0 < r["history"] <= 500
            and r["groups"]
            and units[r["family"]]["cluster"] not in reserved
        ]
        for slot in range(quota):
            choices = [r for r in eligible if r["family"] not in seen]
            prefer_miss = slot % 4 != 3

            def key(row):
                outcomes = row["outcomes"]
                omitted = set(outcomes["unrestricted"]["hits"]) - set(outcomes["6000"]["hits"])
                cluster = units[row["family"]]["cluster"]
                return (
                    bool(omitted) != prefer_miss,
                    frequency[cluster],
                    stable_id(row["family"], row["variant"]),
                )

            chosen = min(choices, key=key)
            seen.add(chosen["family"])
            frequency[units[chosen["family"]]["cluster"]] += 1
            plan.append({k: chosen[k] for k in ("family", "variant", "corpus")} | {"track": track})
    return plan, sorted(reserved)


def supplementary():
    roster, rows = [], []
    data = Path("datasets")

    def reserve_file(path, value):
        return {"path": path.as_posix(), "sha256": digest(path), "key": value}

    def add(dataset, cluster, question, originals, leads, pin, origin):
        key = stable_id(dataset, pin["key"])
        roster.append({"id": key, "corpus": dataset, "cluster": cluster, "source": pin})
        rows.append(
            {
                "id": key,
                "corpus": dataset,
                "cluster": cluster,
                "origin": origin,
                "question": {"text": question},
                "turns": originals,
                "leads": leads,
                "baseline": None,
            }
        )

    loc = data / "locomo" / "locomo10.json"
    for i, dataset_row in enumerate(read(loc)[:2]):
        scope = dataset_row["conversation"]
        turns = {
            turn["dia_id"]: {
                "id": turn["dia_id"],
                "role": turn["speaker"],
                "text": turn["text"],
                "conversation_id": session,
                "timestamp": scope.get(session + "_date_time"),
            }
            for session, values in scope.items()
            if isinstance(values, list)
            for turn in values
        }
        qa_index, qa = next(
            (index, q)
            for index, q in enumerate(dataset_row["qa"])
            if q["category"] == 1 and q["evidence"] and set(q["evidence"]) <= turns.keys()
        )
        sample = dataset_row["sample_id"]
        add(
            "locomo",
            f"locomo/{sample}",
            qa["question"],
            turns,
            qa["evidence"],
            reserve_file(loc, [i, qa_index]),
            "generated_conversation",
        )

    lme = data / "longmemeval" / "longmemeval_oracle.json"
    dataset_rows = read(lme)
    for kind in ("knowledge-update", "single-session-user"):
        row = next(r for r in dataset_rows if r["question_type"] == kind)
        turns = {}
        leads = []
        for sid, date, messages in zip(
            row["haystack_session_ids"],
            row["haystack_dates"],
            row["haystack_sessions"],
            strict=True,
        ):
            for i, m in enumerate(messages):
                mid = f"{sid}/{i}"
                turns[mid] = {
                    "id": mid,
                    "role": m["role"],
                    "text": m["content"],
                    "conversation_id": sid,
                    "timestamp": date,
                }
                if m.get("has_answer"):
                    leads.append(mid)
        add(
            "longmemeval",
            f"longmemeval/{row['question_id']}",
            row["question"],
            turns,
            leads,
            reserve_file(lme, row["question_id"]),
            "generated_conversation",
        )

    mem = data / "memuse" / "data" / "instances.test.jsonl"
    instances = [json.loads(line) for line in mem.read_text(encoding="utf-8").splitlines()]
    participants = sorted({r["user_id"] for r in instances}, key=stable_id)
    # Participant-level reservation. The latter participants' text is not exported.
    for participant in participants[:3]:
        row = next(r for r in instances if r["user_id"] == participant)
        item = row["input"]
        turns = {}
        for session in [*item["sessions"], item["current_session"]]:
            sid = str(session["session_idx"])
            for i, message in enumerate(session["turns"]):
                mid = f"{sid}/{i}"
                turns[mid] = {
                    "id": mid,
                    "role": message["role"],
                    "text": message["content"],
                    "conversation_id": sid,
                    "timestamp": session["date"],
                }
        # The last user turn is the trigger, not an eligible original memory.
        trigger = next(k for k in reversed(turns) if turns[k]["role"] == "user")
        del turns[trigger]
        add(
            "memuse",
            f"memuse/{participant}",
            item["trigger_quote"],
            turns,
            [],
            reserve_file(mem, row["instance_id"]),
            "human_user_assistant",
        )

    control_src = ROOT / "iteration29" / "inputs.json"
    control_inputs = {row["id"]: row for row in read(control_src)["cases"]}
    rubric = read(ROOT / "iteration29" / "rubric.json")["cases"]
    for category in ("no-memory", "insufficient", "wrong-experience"):
        row = next(r for r in rubric if r["origin"] == "controlled" and r["kind"] == category)
        card = control_inputs[row["id"]]
        originals = card["messages"]
        require(isinstance(originals, dict), "Controlled message format differs")
        add(
            "controlled",
            f"controlled/{row['id']}",
            card["question"]["text"],
            originals,
            row.get("ideal", []),
            reserve_file(control_src, row["id"]),
            "authored_synthetic",
        )
    return roster, rows, [f"memuse/{participant}" for participant in participants[3:]]


def archived_cards(plan, registry, data, catalogue, protocol, selection):
    frozen, ancestry = pins()
    results, features = {}, {}
    by_track = defaultdict(set)
    for row in plan:
        by_track[row["track"]].add((row["family"], row["variant"]))
    for track, keys in by_track.items():
        for family, variant, messages, question, labels in histories(track, keys, data, catalogue):
            base = archive(track, family, variant, frozen)
            bundles, pool, scores, channels, baseline = archived_pool(
                track,
                family,
                variant,
                messages,
                question,
                labels,
                base,
                protocol,
                selection["calibration"]["individual"],
            )
            packed = [m.id for m in baseline.evidence]
            leads = sorted(
                n
                for n, m in enumerate(messages, 1)
                if labels.hits(labels.support([m])) and m.id in pool
            )
            n_by_id = {m.id: n for n, m in enumerate(messages, 1)}
            key = stable_id("set-a", track, family, variant)
            results[key] = {
                "id": key,
                "family": family,
                "variant": variant,
                "track": track,
                "corpus": base["corpus"],
                "cluster": registry["units"][family]["cluster"],
                "origin": "generated_conversation"
                if track == "convomem"
                else "released_conversational_benchmark",
                "question": asdict(question),
                "turns": {str(n): asdict(m) for n, m in enumerate(messages, 1)},
                "leads": leads,
                "registered_groups": len(labels.groups),
                "session_labels": labels.sessions is not None,
                "baseline": {"turns": [n_by_id[m] for m in packed], "chars": baseline.characters},
            }
            features[key] = {
                "policy": "Compression",
                "archive": ancestry,
                "baseline_ids": packed,
                "pool": {
                    mid: {
                        "sequence": source.sequence,
                        "fused": scores.get(source.sequence),
                        **{name: values.get(source.sequence) for name, values in channels.items()},
                        "reply_to": source.message.reply_to,
                    }
                    for mid, source in pool.items()
                },
                "bundles": [
                    {
                        "seed": b.seed.message.id,
                        "expansions": [[e.source.message.id, e.reason] for e in b.expansions],
                    }
                    for b in bundles
                ],
            }
    require(len(results) == len(plan) == 40, "Missing Set A cards")
    return results, features


def main():
    OUT.mkdir(exist_ok=True)
    registry, data, catalogue, i9, selection = load_inputs()
    plan, reserved = choose(registry)
    extra, extra_cards, reserved_people = supplementary()
    require(len(plan) + len(extra) == 50, "Roster must have 50 questions")
    pin = fixed(
        OUT / "roster.json",
        {
            "population": "Set A and previously downloaded supplementary releases",
            "budget": 6000,
            "annotator": "coding agent offline, AI-reviewed",
            "set_a": plan,
            "supplementary": extra,
            "reserved_before_review": {
                "set_a_components": reserved,
                "memuse_participants": reserved_people,
            },
            "preparer_sha256": digest(Path(__file__)),
        },
    )
    results, features = archived_cards(plan, registry, data, catalogue, i9, selection)
    ordered = [results[stable_id("set-a", r["track"], r["family"], r["variant"])] for r in plan]
    fixed(OUT / "review-cards.json", {"roster": pin, "cases": ordered + extra_cards})
    fixed(OUT / "retrieval-features.json", {"roster": pin, "cases": features})
    print("Frozen 50 cases. Verified 40 original Compression replays.", flush=True)


if __name__ == "__main__":
    main()
