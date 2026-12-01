"""Audit feasible omissions and trace the spending ahead of rescued evidence."""

from collections import Counter
from pathlib import Path

from .assembly import available_sources
from .external import write_json
from .iteration8 import digest, read
from .iteration8_checkpoint3 import histories
from .iteration8_runner import open_store
from .iteration8_thresholds import expand
from .iteration9_scoring import PATHS, bucket
from .iteration10 import TRACKS, load_inputs, require
from .iteration10_experiment import peak, roster
from .iteration11 import score_archive
from .iteration11_rules import original_admission
from .iteration12 import char_measure, judge_pack
from .iteration12_packing import pack_rescue
from .iteration12_profile import selected_orders
from .iteration13 import archive, pins
from .iteration13_losses import BUDGET, dependency_links
from .iteration13_losses import OUT as PRIOR_DIAGNOSTIC
from .memory import assemble

OUT = Path("outputs/iteration14")


def component_options(sources, labels):
    links = dependency_links(sources, labels.dependencies)
    for child, parents in [(key, tuple(values)) for key, values in links.items()]:
        for parent in parents:
            if parent in links:
                links[parent].add(child)
    visited = set()
    options = [set() for _ in labels.groups]
    for key in sources:
        if key in visited:
            continue
        group, pending = set(), [key]
        while pending:
            item = pending.pop()
            if item in links and item not in group:
                group.add(item)
                pending.extend(links[item] - group)
        visited.update(group)
        if any(links[item] - group for item in group):
            continue
        covered = labels.hits(labels.support(sources[item].message for item in group))
        for label in covered:
            options[label].add(frozenset(group))
    return options


def fitting_witness(options, measure, budget):
    """Find a joint complete pack or exhaust the feasible component search."""
    order = sorted(options, key=len)
    failed = set()

    def search(index, chosen):
        if index == len(order):
            return chosen
        state = index, chosen
        if state in failed:
            return None
        for group in sorted(order[index], key=lambda g: (measure(chosen | g), sorted(g))):
            union = chosen | group
            if measure(union) <= budget:
                result = search(index + 1, union)
                if result is not None:
                    return result
        failed.add(state)
        return None

    return search(0, frozenset()) if measure(frozenset()) <= budget else None


def classify(labels, sources):
    return {
        key: "necessary"
        if labels.hits(labels.support([source.message]))
        else "explicitly_irrelevant"
        if key in labels.irrelevant
        else "unannotated"
        for key, source in sources.items()
    }


def spending(group, decisions, source_types, sources):
    occupied = set()
    results = []
    for item in decisions:
        if group.intersection(item["group"]):
            counts = Counter(source_types[key] for key in occupied)
            results.append(
                item
                | {
                    "occupied_by_type": dict(counts),
                    "occupied_sequences": sorted(sources[key].sequence for key in occupied),
                }
            )
        if item["reason"] == "fits":
            occupied.update(item["group"])
    return results


def inspect(track, key, variant, hist, protocol, calibration, decision, detailed):
    previous = archive(track, key, variant, decision)
    messages, question, labels = hist
    channels = score_archive(track, key, variant, protocol)
    orders, _ = selected_orders(channels, calibration)
    with open_store(OUT, None, len(messages)) as store:
        store.ingest(messages)
        with store.snapshot() as db:
            bundles, _ = expand(db, orders["corrected"], True, {})
            sources = available_sources(bundles)
            measure = char_measure(question, sources)
            first = assemble(question, bundles, BUDGET, measure=measure)
            decisions = [] if detailed else None
            packed = pack_rescue(
                question,
                bundles,
                BUDGET,
                len(orders["compress"]),
                "tiered",
                baseline=first,
                measure=measure,
                decisions=decisions,
            )
    actual = judge_pack(packed, labels)
    require(actual == previous["packed"][decision["selected"]], "Frozen assembly differs")
    fitting = fitting_witness(component_options(sources, labels), measure, BUDGET)
    result = {
        "family": key,
        "variant": variant,
        "corpus": previous["corpus"],
        "fold": previous["fold"],
        "available": previous["preparing"]["rescue"]["pre"]["hits"],
        "packed": actual["hits"],
        "groups": len(labels.groups),
        "fitting_chars": measure(fitting) if fitting is not None else None,
    }
    if detailed:
        rows = []
        scores, _ = original_admission(channels, calibration)
        ranks = {seq: i for i, seq in enumerate(orders["corrected"], 1)}
        missing = set(range(len(labels.groups))) - set(actual["hits"])
        types = classify(labels, sources)
        for g in sorted(missing):
            support = {
                key
                for key, source in sources.items()
                if g in labels.hits(labels.support([source.message]))
            }
            rows.append(
                {
                    "group": g,
                    "support": [
                        {
                            "sequence": seq,
                            "seed_rank": ranks.get(seq),
                            "fused": scores.get(seq),
                            "raw": {name: channels[name].get(seq) for name in PATHS},
                            "votes": {
                                name: calibration[name][bucket(name, channels[name][seq])]
                                for name in PATHS
                                if seq in channels[name]
                            },
                            "reply_parent": source.message.reply_to,
                        }
                        for k in sorted(support)
                        for source in [sources[k]]
                        for seq in [source.sequence]
                    ],
                    "attempts": spending(support, decisions, types, sources),
                }
            )
        result.update(
            missing=rows,
            labelled_dependencies=labels.dependencies,
            fitting_sequences=sorted(sources[k].sequence for k in fitting or ()),
        )
    return result


def main():
    previous, data, catalogue, protocol, selection = load_inputs()
    decision, _ = pins()
    detail = {(x["family"], x["variant"]) for x in read(PRIOR_DIAGNOSTIC / "losses.json")["cases"]}
    wanted = {track: set() for track in TRACKS}
    partial = Counter()
    for fold in ("dev", "validation"):
        for (key, variant), unit in roster(previous, fold).items():
            row = archive(unit["track"], key, variant, decision)
            pre = row["preparing"]["rescue"]["pre"]["hits"]
            packed = row["packed"][decision["selected"]]["hits"]
            if len(packed) < row["groups"]:
                partial[(fold, row["corpus"])] += 1
            if (key, variant) in detail or (
                fold == "dev" and len(pre) == row["groups"] > len(packed)
            ):
                wanted[unit["track"]].add((key, variant))
    rows = []
    OUT.mkdir(parents=True, exist_ok=True)
    for track, pending in wanted.items():
        if pending:
            for key, variant, *hist in histories(track, pending, data, catalogue):
                rows.append(
                    inspect(
                        track,
                        key,
                        variant,
                        hist,
                        protocol,
                        selection["calibration"]["individual"],
                        decision,
                        (key, variant) in detail,
                    )
                )
    require(len(rows) == sum(map(len, wanted.values())), "Incomplete omission trace inventory")
    summary = {
        "reference": digest(Path("outputs/iteration12/freeze.json")),
        "rows": rows,
        "incomplete_by_fold_source": {"/".join(k): c for k, c in partial.items()},
        "peak_working_set_bytes": peak(),
    }
    write_json(OUT / "audit.json", summary, pretty=True)
    print(
        "Audited", len(rows), "cases; feasible", sum(r["fitting_chars"] is not None for r in rows)
    )


if __name__ == "__main__":
    main()
