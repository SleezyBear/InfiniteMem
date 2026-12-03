"""Replay archived Set A Compression at different assembly allowances."""

import argparse
from collections import Counter, defaultdict
from itertools import chain
from math import ceil
from pathlib import Path
from statistics import median

from iteration22_perf import compression

from llm_memory_lab.assembly import assemble_provenance
from llm_memory_lab.external import write_json
from llm_memory_lab.iteration8 import digest, read
from llm_memory_lab.iteration8_checkpoint3 import histories
from llm_memory_lab.iteration8_runner import open_store
from llm_memory_lab.iteration8_threshold_eval import source_cost
from llm_memory_lab.iteration9 import fixed, read_control
from llm_memory_lab.iteration9_scoring import original_channels
from llm_memory_lab.iteration10 import load_inputs, require
from llm_memory_lab.iteration10_experiment import roster
from llm_memory_lab.iteration12 import char_measure, judge_pack
from llm_memory_lab.iteration13 import archive, pins
from llm_memory_lab.memory import _serialize

OUT = Path("outputs/iteration30")
LIMITS = (3000, 6000, 12000, 24000)
TRACKS = ("synthetic", "conversational", "convomem")
TARGETS = {
    "172182718c51c50e220b41d2ed59537c": "laptop",
    "026f4c5da2398f6b531579d061976871": "yoga",
    "02c0880cd51395e51304495743f325de": "api-module",
    "1730ff11ff2ca16c5a6baffb19fc9e16": "sales-goal",
    "0c317f8b6ceaf4dfd06a09b593e28b59": "python-class",
}


def unrestricted(pre):
    irrelevant, chars = pre["classes"].get("irrelevant", (0, 0))
    return {k: pre[k] for k in ("hits", "sources", "chars", "bytes", "broken_dependencies")} | {
        "omitted": 0,
        "irrelevant": irrelevant,
        "irrelevant_chars": chars,
    }


def closure(key, parents):
    pending = [key]
    done = set()
    while pending:
        current = pending.pop()
        if current not in done:
            done.add(current)
            pending.extend(parents.get(current, ()))
    return done


def feasibility(sources, labels, measure, omitted):
    parents = defaultdict(set)
    for child, parent in labels.dependencies:
        parents[child].add(parent)
    for key, source in sources.items():
        if source.message.reply_to:
            parents[key].add(source.message.reply_to)
    membership = defaultdict(list)
    for key in sources:
        membership[labels.sessions[key] if labels.sessions is not None else key].append(key)
    minima = {}
    for group in omitted:
        sizes = []
        for key in chain.from_iterable(membership[x] for x in labels.groups[group]):
            needed = closure(key, parents)
            if needed <= sources.keys():
                sizes.append(measure(needed))
        minima[group] = min(sizes, default=None)
    return minima


def update_trace(messages, question, labels, channels, bundles, sources, deliveries):
    gold = set().union(*labels.groups)
    if labels.sessions is not None:
        return None
    seeds = {bundle.seed.message.id for bundle in bundles}
    links = {
        (bundle.seed.message.id, link.source.message.id)
        for bundle in bundles
        for link in bundle.expansions
    }
    rows = []
    for i, message in enumerate(messages, 1):
        if message.id not in gold:
            continue
        rows.append(
            {
                "id": message.id,
                "seq": i,
                "episode": message.conversation_id,
                "timestamp": message.timestamp,
                "role": message.role,
                "text": message.text,
                "reply_to": message.reply_to,
                "channels": {name: values[i] for name, values in channels.items() if i in values},
                "seed": message.id in seeds,
                "pool": message.id in sources,
                "packed": [cap for cap, ids in deliveries.items() if message.id in ids],
            }
        )
    return {
        "question": question.text,
        "gold": rows,
        "links_between_gold": sorted([list(edge) for edge in links if set(edge) <= gold]),
        "dependencies": labels.dependencies,
    }


def replay(messages, question, labels, base, channels, calibration, changes):
    with open_store(OUT, None, len(messages)) as store:
        store.ingest(messages)
        with store.snapshot() as db:
            bundles, sources, _ = compression(db, question, channels, calibration)
    pre = base["preparing"]["compress"]
    full = unrestricted(pre["pre"])
    require(len(bundles) == pre["seeds"] and len(sources) == full["sources"], "Expansion differs")
    evidence, payload = _serialize(question, sources)
    require(
        (sorted(labels.hits(labels.support(evidence))), len(payload), len(payload.encode("utf8")))
        == (full["hits"], full["chars"], full["bytes"]),
        "Unrestricted receipt differs",
    )
    measure = char_measure(question, sources)
    costs = {
        key: source_cost(source.message)[0]
        for key, source in sources.items()
        if key in labels.irrelevant
    }
    require(sum(costs.values()) == full["irrelevant_chars"], "Unrestricted irrelevance differs")
    outcomes, deliveries = {}, {}
    for cap in LIMITS:
        label = str(cap)
        if full["chars"] <= cap:
            outcomes[label] = full
            if changes:
                deliveries[label] = sources.keys()
        else:
            packed = assemble_provenance(question, bundles, cap, measure=measure)
            outcomes[label] = judge_pack(packed, labels)
            ids = {m.id for m in packed.evidence}
            outcomes[label]["irrelevant_chars"] = sum(costs[k] for k in ids & costs.keys())
            if changes:
                deliveries[label] = ids
    require(
        {k: v for k, v in outcomes["6000"].items() if k != "irrelevant_chars"}
        == base["packed"]["compress"],
        "6000-character packing parity differs",
    )
    outcomes["unrestricted"] = full
    missing = set(full["hits"]) - set(outcomes["6000"]["hits"])
    return (
        outcomes,
        feasibility(sources, labels, measure, missing),
        update_trace(messages, question, labels, channels, bundles, sources, deliveries)
        if changes
        else None,
    )


def order_info(row, entry, category):
    return {
        k: row[k] for k in ("family", "variant", "fold", "corpus", "strict", "history", "groups")
    } | {
        "category": category,
        "tags": entry.get("tags", []),
    }


def execute(track):
    file = OUT / f"{track}.json"
    require(not file.exists(), f"Existing receipt: {file}")
    previous, data, catalogue, prior, selection = load_inputs()
    frozen, ancestry = pins()
    entries = roster(previous, "dev", track) | roster(previous, "validation", track)
    category = {r["key"]: r["category"] for r in data["convomem"]["assignments"]["A"]}
    output = {}
    wanted = set()
    for key, entry in entries.items():
        row = archive(track, *key, frozen)
        pre = unrestricted(row["preparing"]["compress"]["pre"])
        cat = category.get(key[0], "")
        info = order_info(row, entry, cat)
        changes = cat == "changing_evidence" or key[0] in TARGETS
        if pre["chars"] <= min(LIMITS) and not changes:
            require(
                {k: v for k, v in pre.items() if k != "irrelevant_chars"}
                == row["packed"]["compress"],
                "Whole-pool archive disagrees with baseline",
            )
            output[key] = info | {
                "outcomes": dict.fromkeys([*(str(c) for c in LIMITS), "unrestricted"], pre),
                "minimum_witness": {},
                "archived_only": True,
            }
        else:
            wanted.add(key)
    del entries
    print(track, len(output), "archive-only;", len(wanted), "to replay", flush=True)
    entries = roster(previous, "dev", track) | roster(previous, "validation", track)
    calibration = selection["calibration"]["individual"]
    seen = 0
    for family, variant, messages, question, labels in histories(track, wanted, data, catalogue):
        key = family, variant
        row = archive(track, *key, frozen)
        cat = category.get(family, "")
        changes = cat == "changing_evidence" or family in TARGETS
        _, trace = read_control(track, *key, prior["prior_criteria"])
        outcomes, witness, update = replay(
            messages, question, labels, row, original_channels(trace), calibration, changes
        )
        output[key] = order_info(row, entries[key], cat) | {
            "outcomes": outcomes,
            "minimum_witness": witness,
            "update": update,
            "archived_only": False,
        }
        seen += 1
        if seen % 100 == 0:
            print(track, seen, "/", len(wanted), flush=True)
    require(output.keys() == entries.keys(), f"Incomplete {track} results")
    fixed(file, {"ancestry": ancestry, "limits": LIMITS, "rows": list(output.values())})
    print(track, "complete", len(output), flush=True)


def history_bin(size):
    if size <= 250:
        return "<=250"
    if size <= 2500:
        return "251-2500"
    if size < 25000:
        return "2501-24999"
    return ">=25000"


def aggregate(rows):
    totals = {}
    for cap in rows[0]["outcomes"]:
        table = Counter()
        sizes = []
        for row in rows:
            pre = set(row["outcomes"]["unrestricted"]["hits"])
            base = row["outcomes"]["6000"]
            here = row["outcomes"][cap]
            hit = set(here["hits"])
            groups = row["groups"]
            total_groups = groups if isinstance(groups, int) else len(groups)
            table.update(
                cases=1,
                groups=total_groups,
                found=len(pre),
                delivered=len(hit),
                answerable=bool(total_groups),
                complete=bool(total_groups) and len(hit) == total_groups,
                gains=len(hit - set(base["hits"])),
                losses=len(set(base["hits"]) - hit),
                broken=len(here["broken_dependencies"]),
                irrelevant=here["irrelevant"],
                irrelevant_chars=here["irrelevant_chars"],
                chars=here["chars"],
                strict=row["strict"],
                strict_activated=row["strict"] and here["sources"] > 0,
            )
            sizes.append(here["chars"])
        table["median_chars"] = median(sizes)
        table["p95_chars"] = sorted(sizes)[ceil(0.95 * len(sizes)) - 1]
        table["estimated_total_tokens_chars_div_4"] = round(table["chars"] / 4)
        totals[cap] = dict(table)
    return totals


def summary():
    rows = []
    for track in TRACKS:
        path = OUT / f"{track}.json"
        if path.exists():
            rows.extend(read(path)["rows"])
    require(bool(rows), "No replay receipts")
    groups = defaultdict(list)
    for row in rows:
        by_size = history_bin(row["history"])
        answer_type = (
            "strict-no-memory"
            if row["strict"]
            else "single-group"
            if row["groups"] == 1
            else "multiple-groups"
            if row["groups"]
            else "other-zero-group"
        )
        keys = [
            "all",
            row["corpus"],
            f"{row['corpus']}/{by_size}",
            f"size/{by_size}",
            f"{row['corpus']}/{answer_type}",
            f"fold/{row['fold']}",
        ]
        if row["category"]:
            keys.append(f"convomem/{row['category']}")
        keys.extend(f"synthetic/tag/{tag}" for tag in row["tags"] if row["corpus"] == "synthetic")
        for key in keys:
            groups[key].append(row)
    outcomes = {key: aggregate(group) for key, group in groups.items()}
    write_json(
        OUT / "summary.json",
        {
            "cases": len(rows),
            "archive_only": sum(r["archived_only"] for r in rows),
            "sources": {
                t: digest(OUT / f"{t}.json") for t in TRACKS if (OUT / f"{t}.json").exists()
            },
            "groups": outcomes,
        },
        pretty=True,
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=(*TRACKS, "summary"))
    args = parser.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    if args.stage == "summary":
        summary()
    else:
        execute(args.stage)


if __name__ == "__main__":
    main()
