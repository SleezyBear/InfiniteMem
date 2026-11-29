"""Evaluator-only measurements for independent initial admission."""

import json
from collections import Counter, defaultdict
from dataclasses import asdict, dataclass
from statistics import median, quantiles
from time import perf_counter, process_time

from .assembly import assemble_provenance, available_sources
from .iteration8 import gold_cost
from .iteration8_thresholds import GRID, PATHS, POLICIES, expand, merge, path_admissions
from .memory import _serialize

BUDGET = 6000


@dataclass(frozen=True)
class Labels:
    groups: list
    irrelevant: frozenset = frozenset()
    optional: frozenset = frozenset()
    dependencies: tuple = ()
    sessions: dict | None = None

    def support(self, messages):
        if self.sessions is not None:
            return {self.sessions[msg.id] for msg in messages}
        return {msg.id for msg in messages}

    def hits(self, support):
        return {i for i, group in enumerate(self.groups) if not support.isdisjoint(group)}


def distribution(values):
    if not values:
        return {"n": 0}
    tails = quantiles(values, n=100, method="inclusive") if len(values) > 1 else values * 99
    return {
        "n": len(values),
        "min": min(values),
        "median": median(values),
        "p05": tails[4],
        "p95": tails[94],
        "p99": tails[98],
        "max": max(values),
    }


def candidate_rows(candidates):
    yield "bm25", [(seq, -raw) for seq, raw in candidates.bm25]
    anchors = {}
    for _, matches in candidates.anchors:
        for rank, (seq, _, _) in enumerate(matches, 1):
            anchors[seq] = min(rank, anchors.get(seq, rank))
    yield "anchors", list(anchors.items())
    yield "semantic", [(-seq, score) for score, seq, _, _ in candidates.semantic]


def path_measurements(candidates, messages, labels):
    need = set().union(*labels.groups)
    distributions = {}
    grid = {}
    found = {}
    for path, rows in candidate_rows(candidates):
        found[path] = {seq for seq, _ in rows}
        scores = defaultdict(list)
        hist = Counter()
        for seq, score in rows:
            mid = messages[seq - 1].id
            support = labels.sessions[mid] if labels.sessions is not None else mid
            category = (
                "necessary"
                if support in need
                else "irrelevant"
                if mid in labels.irrelevant
                else "optional"
                if mid in labels.optional
                else "unlabelled"
            )
            scores[category].append(score)
            if path == "semantic":
                bucket = round(score / 0.025) * 0.025
            elif path == "bm25":
                bucket = round(score / rows[0][1], 2) if rows[0][1] else 1.0
            else:
                bucket = score
            hist[f"{category}/{round(bucket, 4)}"] += 1
        necessary, irrelevant = scores["necessary"], scores["irrelevant"]
        distributions[path] = {
            "stats": {category: distribution(values) for category, values in scores.items()},
            "hist": dict(hist),
            "irrelevant_outranks_necessary": bool(
                necessary
                and irrelevant
                and (
                    min(irrelevant) < max(necessary)
                    if path == "anchors"
                    else max(irrelevant) >= min(necessary)
                )
            ),
        }
        grid[path] = []
        for criterion in GRID[path]:
            admitted = path_admissions(path, criterion, candidates)
            records = [messages[seq - 1] for seq in admitted]
            grid[path].append(
                {
                    "hits": sorted(labels.hits(labels.support(records))),
                    "seeds": len(admitted),
                    "irrelevant": sum(msg.id in labels.irrelevant for msg in records),
                }
            )
    return distributions, grid, found


def select_criteria(dev_rows):
    choices = {}
    evidence = {}
    for path in PATHS:
        paired = [Counter() for _ in GRID[path]]
        for row in dev_rows:
            sweep = row["grid"][path]
            reference = set(sweep[0]["hits"])
            for total, candidate in zip(paired, sweep, strict=True):
                total.update(
                    cases=1,
                    hits=len(candidate["hits"]),
                    seeds=candidate["seeds"],
                    irrelevant=candidate["irrelevant"],
                    lost=len(reference - set(candidate["hits"])),
                )
        winning = min(
            range(len(paired)),
            key=lambda i: (
                paired[i]["lost"],
                paired[i]["seeds"],
                -i,
            ),
        )
        choices[path] = GRID[path][winning]
        evidence[path] = [
            dict(criterion=c, **total) for c, total in zip(GRID[path], paired, strict=True)
        ]
    return choices, evidence


def source_cost(message):
    encoded = json.dumps(asdict(message), ensure_ascii=False, separators=(",", ":"))
    return len(encoded), len(encoded.encode("utf-8"))


def serialized_cost(question, sources):
    shell = _serialize(question, {})[1]
    chars, octets = len(shell), len(shell.encode("utf-8"))
    for source in sources.values():
        a, b = source_cost(source.message)
        chars += a
        octets += b
    commas = max(0, len(sources) - 1)
    return chars + commas, octets + commas


def packing_witness(question, sources, final, labels, index):
    # Evaluator-only existence check for a feasible exchange. It never returns
    # an operational context or changes the frozen assembly.
    removed = final & labels.irrelevant
    if not removed:
        return False
    parents = dict(labels.dependencies)
    retained = final - removed
    for candidate in sources.keys() & set(labels.groups[index]):
        trial = retained | {candidate}
        for key in list(trial):
            while key in parents:
                key = parents[key]
                trial.add(key)
        if (
            trial <= sources.keys()
            and serialized_cost(question, {key: sources[key] for key in trial})[0] <= BUDGET
        ):
            return True
    return False


def evaluate_policies(db, question, messages, labels, candidates, found, criteria):
    start = perf_counter()
    admission = {path: path_admissions(path, criteria[path], candidates) for path in PATHS}
    admission_ms = (perf_counter() - start) * 1000
    available = labels.hits(labels.support(messages))
    feasible = (
        None
        if labels.sessions is not None
        else gold_cost(
            messages,
            question,
            [{"any_of": group} for group in labels.groups],
            dict(labels.dependencies),
        )
    )
    expansion_cache = {}
    outcomes = {}
    details = {}
    for name, (paths, graph) in POLICIES.items():
        elapsed = {}
        start = perf_counter()
        provenance = merge({path: admission[path] for path in paths})
        elapsed["merge_ms"] = (perf_counter() - start) * 1000
        start = perf_counter()
        bundles, graph_capped = expand(db, provenance, graph, expansion_cache)
        sources = available_sources(bundles)
        elapsed["expansion_ms"] = (perf_counter() - start) * 1000
        start = perf_counter()
        costs = {key: source_cost(source.message) for key, source in sources.items()}
        shell = _serialize(question, {})[1]
        shell_chars = len(shell)

        def measure(context):
            return shell_chars + sum(costs[key][0] for key in context) + max(0, len(context) - 1)

        chars = measure(sources)
        octets = (
            len(shell.encode("utf-8"))
            + sum(cost[1] for cost in costs.values())
            + max(0, len(sources) - 1)
        )
        elapsed["unrestricted_size_ms"] = (perf_counter() - start) * 1000
        start = perf_counter()
        packed = assemble_provenance(question, bundles, BUDGET, measure=measure)
        elapsed["assembly_ms"] = (perf_counter() - start) * 1000
        packed_ids = {msg.id for msg in packed.evidence}
        final = labels.hits(labels.support(packed.evidence))
        expanded = labels.hits(labels.support(s.message for s in sources.values()))
        scanned = set().union(*(found[p] for p in paths))
        discovered = labels.hits(labels.support(messages[i - 1] for i in scanned))
        seeded = labels.hits(labels.support(messages[i - 1] for i in provenance))
        causes = {}
        for i in range(len(labels.groups)):
            if i in final:
                continue
            if i not in available:
                cause = "unavailable"
            elif i in expanded:
                if feasible is not None and feasible > BUDGET:
                    cause = "packing_with_gold_overflow"
                elif labels.sessions is None and packing_witness(
                    question, sources, packed_ids, labels, i
                ):
                    cause = "packing_with_irrelevance_witness"
                else:
                    cause = "packing"
            elif candidates.censored:
                cause = "censored"
            elif i in discovered:
                cause = "rejected"
            else:
                cause = "undiscovered_and_unreached"
            causes[i] = cause
        irrel = sources.keys() & labels.irrelevant
        packed_irrel = packed_ids & labels.irrelevant
        unique = {
            path: labels.hits(
                labels.support(
                    messages[seq - 1] for seq in admission[path] if len(provenance[seq]) == 1
                )
            )
            for path in paths
        }
        outcomes[name] = {
            "admitted_by_path": {p: len(admission[p]) for p in paths},
            "unique_seed_groups_by_path": {p: sorted(ids) for p, ids in unique.items()},
            "seeds": len(provenance),
            "expansion_links": sum(len(b.expansions) for b in bundles),
            "graph_allowance_exhausted": graph_capped,
            "packing_sizing": "exact-record-cost-v1",
            "limited_bundles": sum(bool(b.limited) for b in bundles),
            "unrestricted": {
                "hits": sorted(expanded),
                "sources": len(sources),
                "chars": chars,
                "bytes": octets,
                "irrelevant": len(irrel),
                "irrelevant_chars": sum(source_cost(sources[i].message)[0] for i in irrel),
            },
            "packed": {
                "hits": sorted(final),
                "sources": len(packed_ids),
                "chars": packed.characters,
                "bytes": packed.utf8_bytes,
                "irrelevant": len(packed_irrel),
                "omitted": len(packed.omitted_ids),
                "irrelevant_chars": sum(source_cost(sources[i].message)[0] for i in packed_irrel),
            },
            "candidate_hits": sorted(discovered),
            "seed_hits": sorted(seeded),
            "seed_irrelevant": sum(messages[i - 1].id in labels.irrelevant for i in provenance),
            "expanded_irrelevant": len(irrel - {messages[i - 1].id for i in provenance}),
            "losses": causes,
            "phase_ms": elapsed,
        }
        details[name] = {
            "admission": provenance,
            "links": [
                (b.seed.sequence, e.source.sequence, e.reason, e.evidence)
                for b in bundles
                for e in b.expansions
            ],
            "packed": [s.sequence for s in sources.values() if s.message.id in packed_ids],
        }
    return outcomes, details, feasible, admission_ms


def telemetry(start, cpu):
    return {
        "wall_ms": (perf_counter() - start) * 1000,
        "cpu_ms": (process_time() - cpu) * 1000,
    }
