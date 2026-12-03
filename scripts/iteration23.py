"""Replay selective relevance assessment on saved Set A logits, without a model."""

import argparse
import re
from collections import defaultdict
from pathlib import Path
from time import perf_counter

from llm_memory_lab.assembly import assemble_provenance, available_sources
from llm_memory_lab.external import write_json
from llm_memory_lab.iteration8 import digest, read
from llm_memory_lab.iteration8_checkpoint3 import histories
from llm_memory_lab.iteration8_runner import open_store
from llm_memory_lab.iteration8_thresholds import expand
from llm_memory_lab.iteration9 import fixed, read_control
from llm_memory_lab.iteration9_scoring import original_channels
from llm_memory_lab.iteration10 import I9, load_inputs, require
from llm_memory_lab.iteration11_rules import compression_boundaries, original_admission
from llm_memory_lab.iteration12 import char_measure, judge_pack, paired
from llm_memory_lab.iteration13 import archive, pins
from llm_memory_lab.memory import assemble, search_terms

OUT = Path("outputs/iteration23")
PRIOR = Path("outputs/iteration22")
BUDGET = 6000
BATCH = 8
CORRECTION = re.compile(
    r"\b(?:actually|correction|instead|rather than|no longer|used to|changed|cancelled|canceled)\b",
    re.I,
)
POLICIES = (
    "compression",
    "full_pool",
    "overflow_full",
    "difficulty_full",
    "band_local",
    "frontier_local",
)


def priority(bundles):
    rows = [("seed_exchange", bundle.seed.message.id) for bundle in bundles]
    for phase, graph in (("structural", False), ("graph", True)):
        rows.extend(
            (phase, link.source.message.id)
            for bundle in bundles
            for link in bundle.expansions
            if bool(link.evidence) == graph
        )
    return rows


def winners(items, values):
    best = max((values[key] for key in items if key in values), default=None)
    return {key for key in items if key in values and values[key] == best}


def crossing(left, right, accepted, rejected):
    return bool((left & accepted and right & rejected) or (left & rejected and right & accepted))


def frontier(decisions, sources, groups, fused, lexical, semantic, measure, question):
    accepted = {i for i, row in enumerate(decisions) if row["reason"] == "fits"}
    rejected = {
        i
        for i, row in enumerate(decisions)
        if row["reason"] != "fits" and measure(row["group"]) <= BUDGET
    }
    by_source = {k: i for i, row in enumerate(decisions) for k in row["group"]}
    scope = accepted | rejected
    terms = set(search_terms(question.text))
    phase_order = {"seed_exchange": 0, "structural": 1, "graph": 2}
    # Same phase and numerical fused priority, without an epsilon or a candidate cap.
    bands = defaultdict(set)
    for i in scope:
        row = decisions[i]
        band = max((fused[key] for key in row["group"] if key in fused), default=None)
        if band is not None:
            bands[phase_order[row["priority"]], band].add(i)
    tied = [members for members in bands.values() if members & accepted and members & rejected]

    split = set()
    neighbors = defaultdict(set)
    for row in groups:
        owner = {by_source[key] for key in row["members"] if key in by_source}
        if owner & accepted and owner & rejected:
            split.update(owner & scope)
            for index in owner & rejected:
                neighbors[index].update(owner & accepted)

    def component_values(raw):
        return {
            i: max(raw[key] for key in decisions[i]["group"] if key in raw)
            for i in scope
            if any(key in raw for key in decisions[i]["group"])
        }

    word_best = winners(scope, component_values(lexical))
    sem_best = winners(scope, component_values(semantic))
    disagreement = (
        word_best | sem_best
        if (word_best.isdisjoint(sem_best) and crossing(word_best, sem_best, accepted, rejected))
        else set()
    )
    correction = set()
    # Cue-bearing relevant-looking alternatives are an indicator, not verified contradictions.
    for i in rejected:
        if not any(
            CORRECTION.search(sources[key].message.text)
            and terms.intersection(search_terms(sources[key].message.text))
            for key in decisions[i]["group"]
        ):
            continue
        attached = neighbors[i]
        if attached:
            correction.update(attached | {i})
    ties = set().union(*tied)
    return {
        "viable_rejected": rejected,
        "tied_bands": tied,
        "ties": ties,
        "split": split,
        "disagreement": disagreement,
        "correction": correction,
        "all": ties | split | disagreement | correction,
    }


def group_ids(decisions, indices):
    return {key for index in indices for key in decisions[index]["group"]}


def logits_for(groups):
    scores = {}
    for group in groups:
        for key in group["members"]:
            scores[key] = max(scores.get(key, float("-inf")), group["score"])
    return scores


def local_order(decisions, strata, grades):
    order = [(r["priority"], r["trigger"]) for r in decisions]
    for group in strata:
        slots = sorted(group)
        ranked = sorted(
            slots, key=lambda i: (-max(grades[key] for key in decisions[i]["group"]), i)
        )
        for slot, entry in zip(slots, ranked, strict=True):
            order[slot] = decisions[entry]["priority"], decisions[entry]["trigger"]
    return order


def work(groups, power, query_tokens):
    return sum(
        len(batch) * min(512, query_tokens + max(x["kept"] for x in batch)) ** power
        for i in range(0, len(groups), BATCH)
        if (batch := groups[i : i + BATCH])
    )


def largest_shape(groups, query_tokens):
    return max(
        (
            len(batch) * min(512, query_tokens + max(x["kept"] for x in batch)) ** 2
            for i in range(0, len(groups), BATCH)
            if (batch := groups[i : i + BATCH])
        ),
        default=0,
    )


def cost(groups, all_groups, observed, query_length):
    opts = {"count": len(groups) / len(all_groups)} if all_groups else {"count": 0}
    opts.update(
        {
            f"padded_power_{power}": work(groups, power, query_length)
            / work(all_groups, power, query_length)
            if all_groups
            else 0
            for power in (1, 2)
        }
    )
    shape = largest_shape(groups, query_length)
    original = largest_shape(all_groups, query_length)
    return {
        "consulted": bool(groups),
        "exchanges": len(groups),
        "original_memories": len({key for g in groups for key in g["members"]}),
        "full_exchanges": len(all_groups),
        "shape_proxy_ratio": shape / original if original else 0,
        "saved_full_pass_ms": observed,
        "added_ms_estimates": {name: observed * ratio for name, ratio in opts.items()},
    }


def packed_result(original, new, labels, row):
    baseline, proposed = judge_pack(original, labels), judge_pack(new, labels)
    old = {m.id for m in original.evidence}
    fresh = {m.id for m in new.evidence}
    necessary = set(row["necessary"])
    support = set(row["support"])
    irrelevant = set(row["irrelevant"])
    return {
        "hits": proposed["hits"],
        "paired": paired(baseline, proposed),
        "necessary_gained": len((fresh - old) & necessary),
        "necessary_lost": len((old - fresh) & necessary),
        "support_gained": len((fresh - old) & support),
        "support_lost": len((old - fresh) & support),
        "known_irrelevant": len(fresh & irrelevant),
        "known_irrelevant_chars": sum(len(m.text) for m in new.evidence if m.id in irrelevant),
        "chars": proposed["chars"],
        "nonempty": bool(fresh),
        "changed": fresh != old,
    }


def diagnostic_rows(question, sources, labels, stored, baseline_steps, exchange_steps, own_steps):
    changes = stored["assemblies"]["exchange"]["paired"]
    result = []
    # The audit is evaluated after all gates, so the registry cannot affect a route.
    for kind in ("gained", "lost"):
        for group in changes[kind]:
            candidates = [
                key for key, memberships in stored["registry"].items() if group in memberships
            ]
            maps = []
            for steps in (baseline_steps, exchange_steps, own_steps):
                maps.append(
                    {
                        key: (index, step)
                        for index, step in enumerate(steps)
                        for key in step["group"]
                    }
                )
            good, bad = (1, 0) if kind == "gained" else (0, 1)
            delivered = [
                key
                for key in candidates
                if key in maps[good] and maps[good][key][1]["reason"] == "fits"
            ]

            def witness_rank(key):
                return maps[good][key][0]

            key = min(delivered, key=witness_rank)
            witness = sources[key].message
            row = {
                "delta": kind,
                "group": group,
                "witness": key,
                "seq": sources[key].sequence,
                "registry_witness_count": len(candidates),
                "evidence_unit": "session" if labels.sessions is not None else "turn",
                "question": question.text,
                "witness_excerpt": witness.text[:320],
                "fused": stored["scores"]["fused"].get(key),
                "raw_cosine": stored["scores"]["raw_cosine"].get(key),
                "individual_score": stored["scores"]["individual"][key],
                "exchange_score": stored["scores"]["exchange"][key],
                "group_also_changed_individually": group
                in stored["assemblies"]["individual"]["paired"][kind],
            }
            for name, mapping in zip(("baseline", "exchange", "individual"), maps, strict=True):
                if key in mapping:
                    step, values = mapping[key]
                    row[name] = values | {"position": step + 1}
            first_miss, miss = maps[bad][key]
            steps = (baseline_steps, exchange_steps)[bad]
            other_accepted = {
                id_ for id_, (_, step) in maps[good].items() if step["reason"] == "fits"
            }
            unique = [
                item
                for item in steps[:first_miss]
                if item["reason"] == "fits" and set(item["group"]).isdisjoint(other_accepted)
            ]
            row["prior_accepted_only_in_losing_pack"] = sum(x["additional_chars"] for x in unique)
            row["earliest_prior_differences"] = [
                {
                    "chars": x["additional_chars"],
                    "sources": x["group"],
                    "excerpt": sources[x["trigger"]].message.text[:170],
                }
                for x in unique[:2]
            ]
            result.append(row)
    return result


def replay(track, spec, history, saved, frozen, protocol, calibration):
    messages, question, labels = history
    family, variant = spec["family"], spec["variant"]
    original = archive(track, family, variant, frozen)
    _, trace = read_control(track, family, variant, protocol["prior_criteria"])
    channels = original_channels(trace)
    fused, admitted = original_admission(channels, calibration)
    end = compression_boundaries(channels, fused, admitted)["compression"]
    with open_store(OUT, None, len(messages)) as store:
        store.ingest(messages)
        with store.snapshot() as db:
            bundles, _ = expand(db, admitted[:end], True, {})
    sources = available_sources(bundles)
    require(len(bundles) == spec["seeds"] and len(sources) == spec["pool"], "Original pool differs")
    require(sources.keys() == saved["registry"].keys(), "Original source identities differ")
    measure = char_measure(question, sources)
    first = assemble(question, bundles, BUDGET, measure=measure)
    decisions = []
    baseline = assemble_provenance(
        question, bundles, BUDGET, baseline=first, measure=measure, decisions=decisions
    )
    require(judge_pack(baseline, labels) == original["packed"]["compress"], "Pack parity differs")
    groups = saved["resources"]["exchanges"]
    scores = saved["scores"]
    require(logits_for(groups) == scores["exchange"], "Saved exchange coverage differs")
    raw_words = {
        key: channels["bm25"][s.sequence]
        for key, s in sources.items()
        if s.sequence in channels["bm25"]
    }
    gate_start = perf_counter()
    state = frontier(
        decisions,
        sources,
        groups,
        scores["fused"],
        raw_words,
        scores["raw_cosine"],
        measure,
        question,
    )
    gate_ms = (perf_counter() - gate_start) * 1000
    phase = perf_counter()
    signals = {
        "overflow": bool(first.omitted_ids),
        "viable_capacity_rejection": bool(state["viable_rejected"]),
        "fused_boundary_tie": bool(state["ties"]),
        "linked_boundary_split": bool(state["split"]),
        "lexical_semantic_conflict": bool(state["disagreement"]),
        "correction_cue_crosses_boundary": bool(state["correction"]),
    }

    def pack(order, steps=None):
        return assemble_provenance(
            question,
            bundles,
            BUDGET,
            baseline=first,
            measure=measure,
            decisions=steps,
            fallback_priority=order,
        )

    rows = priority(bundles)
    full_steps = []
    full = pack(
        sorted(rows, key=lambda r: (-scores["exchange"][r[1]], sources[r[1]].sequence)), full_steps
    )
    require(
        judge_pack(full, labels) == saved["assemblies"]["exchange"]["metrics"],
        "Saved full exchange outcome differs",
    )
    methods = {
        "compression": (baseline, []),
        "full_pool": (full, groups),
        "overflow_full": (full, groups) if signals["overflow"] else (baseline, []),
        "difficulty_full": (full, groups) if state["all"] else (baseline, []),
    }
    for name, strata in (("band_local", state["tied_bands"]), ("frontier_local", [state["all"]])):
        roots = group_ids(decisions, set().union(*strata))
        assessed = [g for g in groups if not roots.isdisjoint(g["members"])]
        grades = logits_for(assessed)
        output = pack(local_order(decisions, strata, grades)) if assessed else baseline
        methods[name] = output, assessed
    query_proxy = len(question.text.split()) + 3
    derived = {
        name: cost(assessed, groups, saved["resources"]["exchange"]["ms"], query_proxy)
        for name, (_, assessed) in methods.items()
    }
    sim_ms = (perf_counter() - phase) * 1000
    results = {
        name: packed_result(baseline, output, labels, saved) | {"cost": derived[name]}
        for name, (output, _) in methods.items()
    }
    full_delta = results["full_pool"]["paired"]
    audit = []
    if spec["fold"] == "validation" and (full_delta["lost"] or full_delta["gained"]):
        individual_steps = []
        individual = pack(
            sorted(rows, key=lambda r: (-scores["individual"][r[1]], sources[r[1]].sequence)),
            individual_steps,
        )
        require(
            judge_pack(individual, labels) == saved["assemblies"]["individual"]["metrics"],
            "Saved individual outcome differs",
        )
        audit = diagnostic_rows(
            question, sources, labels, saved, decisions, full_steps, individual_steps
        )
    ties = winners(sources, scores["fused"])
    known_bad = set(saved["irrelevant"])
    known_separate = set(saved["separate"])
    misses = set(saved["registry_pool"]) - set(saved["compression_packed"]["hits"])
    ctx = {
        "unique_top_explicitly_irrelevant": len(ties) == 1 and bool(ties & known_bad),
        "unique_top_wrong_experience": len(ties) == 1 and bool(ties & known_separate),
        "unique_top_has_no_annotated_evidence": len(ties) == 1
        and not any(saved["registry"][key] for key in ties),
        "top_exact_fused_tie": len(ties) > 1,
        "pool_groups_omitted": sorted(misses),
        "same_pack_group_delta": full_delta,
    }
    return spec | {
        "signals": signals,
        "diagnostic": ctx,
        "results": results,
        "audit": audit,
        "strict": saved["strict"],
        "sim_ms": sim_ms,
        "frontier_feature_ms": gate_ms,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("fold", choices=("dev", "validation"))
    fold = parser.parse_args().fold
    OUT.mkdir(parents=True, exist_ok=True)
    frozen, ancestry = pins()
    i22_pin = digest(PRIOR / "protocol.json")
    protocol_hash = fixed(
        OUT / "protocol.json",
        {
            "inputs": {
                str(p): digest(p)
                for p in (
                    PRIOR / "cohort.json",
                    PRIOR / "protocol.json",
                    I9 / "selection.json",
                    Path(__file__).resolve(),
                )
            },
            "archive": ancestry,
            "policies": POLICIES,
            "scope": "Full saved Iteration 22 Set A roster; no model inference",
        },
    )
    if fold == "validation":
        require(
            read(OUT / "dev.json")["protocol"] == protocol_hash, "Development must finish first"
        )
    path = OUT / f"{fold}.json"
    if path.exists():
        require(read(path)["protocol"] == protocol_hash, "Saved fold protocol differs")
        return
    start = perf_counter()
    previous, data, catalogue, protocol, selection = load_inputs()
    calibration = selection["calibration"]["individual"]
    targets = defaultdict(dict)
    for spec in read(PRIOR / "cohort.json"):
        if spec["fold"] == fold:
            targets[spec["track"]][spec["family"], spec["variant"]] = spec
    rows = []
    for track, people in targets.items():
        for f, v, *history in histories(track, set(people), data, catalogue):
            spec = people.pop((f, v))
            saved = read(PRIOR / fold / f"{f}-{v}.json")
            require(saved["protocol"] == i22_pin, "Saved logits protocol differs")
            rows.append(replay(track, spec, history, saved, frozen, protocol, calibration))
        require(not people, "Missing pinned Set A histories")
        print(fold, track, len(rows), flush=True)
    require(len(rows) == 100, "Fold count differs")
    write_json(
        path,
        {"protocol": protocol_hash, "rows": rows, "wall_seconds": perf_counter() - start},
        pretty=True,
    )


if __name__ == "__main__":
    main()
