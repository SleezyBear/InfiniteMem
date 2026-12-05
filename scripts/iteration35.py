"""Replay one explicit-reference experiment on registered Set A histories."""

import argparse
from collections import defaultdict
from hashlib import sha256
from pathlib import Path
from time import perf_counter

from iteration22_perf import compression, parity
from iteration31_links import CAP, enhanced
from iteration35_reference import match_reference

from llm_memory_lab.assembly import assemble_provenance, available_sources
from llm_memory_lab.iteration8 import digest, read
from llm_memory_lab.iteration8_checkpoint3 import histories
from llm_memory_lab.iteration8_runner import open_store
from llm_memory_lab.iteration9 import fixed, read_control
from llm_memory_lab.iteration9_scoring import original_channels
from llm_memory_lab.iteration10 import load_inputs, require
from llm_memory_lab.iteration10_experiment import peak
from llm_memory_lab.iteration12 import char_measure, judge_pack, paired
from llm_memory_lab.iteration13 import archive, pins
from llm_memory_lab.store import Message

OUT = Path("outputs/iteration35")
PRIOR = OUT.parent / "iteration34"
ARCHIVE = OUT.parent / "iteration32" / "replay.json"
OLDER_PANEL = OUT.parent / "iteration33" / "protocol.json"
REVIEW = ("source-roster.json", "positive-concordance.json", "negative-review.json")
GROWTH = ("growth-250", "growth-2500", "growth-25000")


def rank(*keys):
    return sha256("/".join(("iteration35", *keys)).encode()).hexdigest()


def protocol(previous):
    audit = read(PRIOR / REVIEW[0])
    units = previous["units"]
    diagnostics = {(row["family"], row["variant"]) for row in audit}
    exposed = {
        key
        for fold in read(OLDER_PANEL)["cases"].values()
        for scope in fold.values()
        for rows in scope.values()
        for key, _ in rows
    }
    clusters = {units[key]["cluster"] for key, _ in diagnostics}
    cases = {"diagnostic": defaultdict(list), "fresh": defaultdict(list)}
    for key, variant in sorted(diagnostics):
        cases["diagnostic"][units[key]["track"]].append((key, variant))
    for stratum, quota in (("rumba", 1), ("lufy", 5)):
        families = sorted(
            (
                key
                for key, unit in units.items()
                if unit["stratum"] == stratum
                and unit["fold"] == "validation"
                and key not in exposed
                and unit["cases"]
                and unit["cluster"] not in clusters
            ),
            key=rank,
        )
        selected = []
        for key in families:
            cluster = units[key]["cluster"]
            if cluster in clusters:
                continue
            clusters.add(cluster)
            selected.append((key, min(units[key]["cases"], key=lambda v: rank(key, v))))
            if len(selected) == quota:
                break
        require(len(selected) == quota, f"Independent {stratum} roster changed")
        cases["fresh"]["conversational"].extend(selected)
    for stratum in ("A:correction", "A:similar-name", "A:standalone-forward"):
        family = min(
            (
                key
                for key, unit in units.items()
                if unit["stratum"] == stratum
                and unit["fold"] == "validation"
                and unit["cluster"] not in clusters
                and "base" in unit["cases"]
            ),
            key=rank,
        )
        clusters.add(units[family]["cluster"])
        cases["fresh"]["synthetic"].append((family, "base"))
    files = (
        Path(__file__),
        Path(__file__).with_name("iteration35_reference.py"),
        Path(__file__).with_name("iteration31_links.py"),
        ARCHIVE,
        OLDER_PANEL,
        ARCHIVE.with_name("residual-support.json"),
        *(PRIOR / name for name in REVIEW),
    )
    plan = {
        "cases": cases,
        "pins": {p.as_posix(): digest(p) for p in files},
        "budget": CAP,
        "growth": GROWTH,
        "gates": [
            "Paired group gains on the diagnostic panel and at least one paired gain on fresh "
            "families, zero required groups lost or newly broken registered dependencies.",
            "Review every emitted link on the frozen roster. No confirmed wrong event links.",
            "Separate correct event identity, exact reference endpoints, and support preservation. "
            "Record cost against the existing memory-system RAM limits.",
        ],
    }
    return plan, fixed(OUT / "protocol.json", plan)


def replay_updates(store, messages):
    edges, ticks = [], []
    for seq, message in enumerate(messages, 1):
        started = perf_counter()
        with store._write() as db:
            store._append(db, message)
            link_start = perf_counter()
            link, reason, searched, hits = match_reference(db, seq, message)
            link_ms = (perf_counter() - link_start) * 1000
        ticks.append(
            {
                "reason": reason,
                "searched": searched,
                "hits": hits,
                "link_ms": link_ms,
                "update_ms": (perf_counter() - started) * 1000,
            }
        )
        if link:
            edges.append(link)
    return edges, ticks


def delivery(db, question, labels, base, channels, calibration, messages, edges):
    start = perf_counter()
    bundles, pool, _ = compression(db, question, channels, calibration)
    baseline = parity(bundles, pool, base, question, labels)
    base_ms = (perf_counter() - start) * 1000
    start = perf_counter()
    eligible = [
        (edge["older"], edge["newer"], "explicit_reference", edge["literals"])
        for edge in edges
        if messages[edge["older"] - 1].id in pool and messages[edge["newer"] - 1].id in pool
    ]
    updated, order, applied = (
        enhanced(bundles, pool, messages, eligible) if eligible else (bundles, [], [])
    )
    require(available_sources(updated) == pool, "Reference arm changed the original pool")
    candidate = (
        assemble_provenance(
            question, updated, CAP, measure=char_measure(question, pool), fallback_priority=order
        )
        if applied
        else baseline
    )
    return baseline, candidate, applied, base_ms, (perf_counter() - start) * 1000


def score(messages, labels, baseline, candidate, edges, reference, reviews, negatives, residual):
    before, after = (judge_pack(pack, labels) for pack in (baseline, candidate))
    baseline_ids, candidate_ids = ({m.id for m in pack.evidence} for pack in (baseline, candidate))
    if reference:
        require(before == reference["before"], "Verified-link baseline differs")
    states = set((reference or {}).get("states", []))
    review_pairs = {(r["older"], r["newer"]) for r in reviews}

    def episode(a, b):
        return messages[a - 1].conversation_id, messages[b - 1].conversation_id

    expected_episodes = {episode(a, b) for a, b in review_pairs}
    emitted = {(r["older"], r["newer"]) for r in edges}
    support = {parent for _, parent in labels.dependencies}
    support |= {
        messages[s - 1].id for _, s, _ in (reference or {}).get("source_support_review", [])
    }
    support |= {messages[s - 1].id for s in residual}
    local = []
    for r in reviews:
        if r["category"] != "L":
            continue
        newer, older = (messages[r[k] - 1].id for k in ("newer", "older"))
        ground = {messages[s - 1].id for s in r["reference_turns"] if s != r["newer"]}
        local.append(
            {
                "newer": r["newer"],
                "baseline_local_pair": {newer, *ground} <= baseline_ids,
                "explicit_local_pair": {newer, *ground} <= candidate_ids,
                "baseline_contains_older": older in baseline_ids,
            }
        )
    return {
        "baseline": before,
        "automatic": after,
        "verified": (reference or {}).get("after"),
        "delta": paired(before, after),
        "verified_delta": (reference or {}).get("delta"),
        "reference_total": len(review_pairs),
        "exact": sorted(review_pairs & emitted),
        "missed": sorted(review_pairs - emitted),
        "episode_total": len(expected_episodes),
        "episode_matches": len(expected_episodes & {episode(a, b) for a, b in emitted}),
        "historical_wrong_hits": sorted(emitted & negatives),
        "historical_wrong_total": len(negatives),
        "states": len(states),
        "states_baseline": len(states & baseline_ids),
        "states_automatic": len(states & candidate_ids),
        "states_verified": len((reference or {}).get("states_after", [])),
        "support_tracked": len(support),
        "support_gains": sorted((candidate_ids - baseline_ids) & support),
        "support_losses": sorted((baseline_ids - candidate_ids) & support),
        "irrelevant_gains": sorted((candidate_ids - baseline_ids) & labels.irrelevant),
        "added": sorted(candidate_ids - baseline_ids),
        "removed": sorted(baseline_ids - candidate_ids),
        "local": local,
    }


def witnesses(messages, edges, applied):
    used = {(a, b) for a, b, *_ in applied}
    for edge in edges:
        endpoints = (edge["older"], edge["newer"])
        positions = {*endpoints}
        if edge["carrier"]:
            positions.add(edge["carrier"])
        # A review has the same storage cutoff as the actual decision.
        limits = {
            i
            for position in positions
            for i in range(max(1, position - 2), min(edge["newer"], position + 1) + 1)
            if messages[i - 1].conversation_id == messages[position - 1].conversation_id
        }
        yield {
            **edge,
            "applied": endpoints in used,
            "id": rank(*[messages[i - 1].id for i in endpoints]),
            "original_turns": [
                {
                    "seq": i,
                    "episode": messages[i - 1].conversation_id,
                    "id": messages[i - 1].id,
                    "role": messages[i - 1].role,
                    "text": messages[i - 1].text,
                }
                for i in sorted(limits)
            ],
        }


def panels(stage, plan, signature, data, catalogue, prior, selection):
    ref = {(x["family"], x["variant"]): x for x in read(ARCHIVE)["rows"]}
    review, negative, residual = defaultdict(list), defaultdict(set), defaultdict(list)
    for x in read(PRIOR / REVIEW[1])["rows"]:
        review[x["family"], x["variant"]].append(x)
    for x in read(PRIOR / REVIEW[2])["rows"]:
        negative[x["family"], x["variant"]].add((x["older"], x["newer"]))
    for x in read(ARCHIVE.with_name("residual-support.json"))["rows"]:
        residual[x["family"]].append(x["support_seq"])
    frozen, _ = pins()
    directory = OUT / stage
    directory.mkdir(exist_ok=True)
    for track, wanted in plan["cases"][stage].items():
        keys = {tuple(pair) for pair in wanted}
        got = set()
        for family, variant, messages, question, labels in histories(track, keys, data, catalogue):
            key = family, variant
            path = directory / f"{family}.{variant}.json"
            got.add(key)
            if path.exists():
                require(read(path)["protocol"] == signature, "Receipt pin differs")
                continue
            _, trace = read_control(track, family, variant, prior["prior_criteria"])
            base = archive(track, family, variant, frozen)
            with open_store(OUT, None, len(messages)) as store:
                edges, ticks = replay_updates(store, messages)
                with store.snapshot() as db:
                    baseline, candidate, applied, base_ms, added_ms = delivery(
                        db,
                        question,
                        labels,
                        base,
                        original_channels(trace),
                        selection["calibration"]["individual"],
                        messages,
                        edges,
                    )
            row = score(
                messages,
                labels,
                baseline,
                candidate,
                edges,
                ref.get(key),
                review[key],
                negative[key],
                residual[family],
            )
            row |= {
                "family": family,
                "variant": variant,
                "corpus": base["corpus"],
                "fold": base["fold"],
                "scope": stage,
                "protocol": signature,
                "history": len(messages),
                "archive_retrieval_ms": base_ms,
                "link_retrieval_ms": added_ms,
                "updates": ticks,
                "edges": list(witnesses(messages, edges, applied)),
                "peak_bytes": peak(),
            }
            require(peak() <= 500_000_000, "Observed peak exceeded the memory ceiling")
            fixed(path, row)
            if len(got) % 15 == 0:
                print(f"{stage}/{track} {len(got)}/{len(keys)}", flush=True)
        require(keys == got, "Panel coverage differs")
    print(stage, "complete", flush=True)


def growth(plan, signature, data, catalogue):
    result = {}
    old = Message(
        "i35-old",
        "i35-a",
        "",
        "user",
        "Book the Northgate Robotics Expo appointment for Saturday at 11 AM.",
    )
    update = Message(
        "i35-new", "i35-b", "", "user", "Cancel the Northgate Robotics Expo appointment at 11 AM."
    )
    keys = {("pump-calibration", variant) for variant in plan["growth"]}
    for _, variant, messages, *_ in histories("synthetic", keys, data, catalogue):
        with open_store(OUT, None, len(messages) + 2) as store:
            store.ingest([old, *messages])
            start = perf_counter()
            with store._write() as db:
                store._append(db, update)
                begin = perf_counter()
                edge, reason, searched, hits = match_reference(db, len(messages) + 2, update)
                link_ms = (perf_counter() - begin) * 1000
            total_ms = (perf_counter() - start) * 1000
        require(edge and edge["older"] == 1 and searched, "Growth probe did not exercise a link")
        result[variant] = {
            "indexed_history": len(messages),
            "link_ms": link_ms,
            "full_update_ms": total_ms,
            "search_rows": hits,
            "status": reason,
            "peak_bytes": peak(),
        }
    require(set(result) == set(plan["growth"]), "Growth coverage differs")
    fixed(OUT / "growth.json", {"protocol": signature, "rows": result})
    print("growth complete", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=("prepare", "diagnostic", "fresh", "growth"))
    stage = parser.parse_args().stage
    OUT.mkdir(exist_ok=True)
    previous, data, catalogue, prior, selection = load_inputs()
    plan, signature = protocol(previous)
    if stage == "prepare":
        print(signature)
    elif stage == "growth":
        growth(plan, signature, data, catalogue)
    else:
        panels(stage, plan, signature, data, catalogue, prior, selection)


if __name__ == "__main__":
    main()
