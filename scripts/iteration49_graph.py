"""Offline traversal over established reply and provisional discourse edges."""

from collections import Counter, defaultdict, deque
from dataclasses import dataclass
from statistics import median

from iteration47_selection import reply_units
from iteration48_select import pack, stock_options

from llm_memory_lab.iteration10_admission import CUTOFF
from llm_memory_lab.memory import Source

METRICS = (
    "fused",
    "fused-seed-median",
    "lexical",
    "semantic",
    "anchor",
    "relation",
    "neighbor",
    "seed",
    "trend",
    "fused+neighbor",
    "fused+seed",
    "fused+anchor",
)


def graph_index(db, messages):
    sources = {i: Source(i, m) for i, m in enumerate(messages, 1)}
    edges = defaultdict(dict)

    def put(a, b, kind, strength):
        edges[a][b] = edges[b][a] = (kind, strength)

    for newer, older, kind, strength in db.execute(
        "SELECT newer,older,kind,strength FROM memory_edges ORDER BY newer,older"
    ):
        put(newer, older, kind, strength)
    ids = {m.id: i for i, m in enumerate(messages, 1)}
    for i, message in enumerate(messages, 1):
        if message.reply_to in ids:
            put(i, ids[message.reply_to], "explicit_reply", 1.0)
    return sources, dict(edges)


def adjacency_control(edges, sources):
    """The same local neighbor relation already used by Compression."""
    result = {key: dict(row) for key, row in edges.items()}
    previous = {}
    for seq, source in sources.items():
        thread = source.message.conversation_id
        if thread in previous:
            other = previous[thread]
            result.setdefault(seq, {}).setdefault(other, ("adjacency", None))
            result.setdefault(other, {}).setdefault(seq, ("adjacency", None))
        previous[thread] = seq
    return result


def distances(edges, roots):
    depth = dict.fromkeys(roots, 0)
    queue = deque(roots)
    while queue:
        parent = queue.popleft()
        for key in edges.get(parent, ()):
            if key not in depth:
                depth[key] = depth[parent] + 1
                queue.append(key)
    return depth


def is_high(score, threshold):
    return score >= threshold if score is not None and threshold is not None else None


def seeded_median(scores, roots):
    items = [scores[key] for key in roots if key in scores]
    return median(items) if items else None


def some_high(*signals):
    if True in signals:
        return True
    if False in signals:
        return False
    return None


@dataclass(frozen=True)
class Step:
    node: int
    root: int
    lows: int = 0
    parent: "Step | None" = None


def occurs(step, node):
    while step is not None:
        if step.node == node:
            return True
        step = step.parent
    return False


def traverse(edges, roots, classify, limit, keep, *, origin=False):
    """Track each branch's streak and reopen a node reached with a better streak."""
    waiting = deque(Step(root, root) for root in roots)
    selected = set(roots)
    visited = set(roots)
    advanced = {}
    counts = Counter()
    observed = {}
    for root in roots:
        advanced[(root if origin else 0, root)] = 0
    while waiting:
        path = waiting.popleft()
        counts["expanded_states"] += 1
        for node in edges.get(path.node, ()):
            root_key = path.root if origin else 0
            if advanced.get((root_key, node)) == 0 or occurs(path, node):
                continue
            visited.add(node)
            state = classify(path, node)
            observed.setdefault((path.node, node), state)
            if keep(node):
                selected.add(node)
            if state is None:
                counts["missing_events"] += 1
            elif state is False:
                counts["low_events"] += 1
            lows = 0 if state is True else path.lows + int(state is False)
            if limit is not None and lows >= limit:
                counts["terminations"] += 1
                continue
            if lows < advanced.get((root_key, node), float("inf")):
                if (root_key, node) in advanced:
                    counts["reopens"] += 1
                advanced[root_key, node] = lows
                waiting.append(Step(node, path.root, lows, path))
    return visited, selected, dict(counts), observed


def classifiers(edges, roots, fused, channels, continuity, token_scores=None):
    lexical = channels["bm25"]
    semantic = channels["semantic"]
    anchors = channels["anchors"]
    lex_threshold = seeded_median(lexical, roots)
    sem_threshold = seeded_median(semantic, roots)
    fused_threshold = seeded_median(fused, roots)
    token_threshold = seeded_median(token_scores or {}, roots)
    strength = [
        s
        for a, row in edges.items()
        for b, (kind, s) in row.items()
        if a < b and kind != "explicit_reply"
    ]
    edge_threshold = median(strength) if strength else None
    sim_threshold = median(continuity.edge_scores) if continuity.edge_scores else None

    def anchor(node):
        return node in anchors if anchors else None

    def fused_rule(_, node):
        return is_high(fused.get(node), CUTOFF)

    def trend(path, node):
        scores = [fused.get(node), fused.get(path.node)]
        if path.parent is not None:
            scores.append(fused.get(path.parent.node))
        if None in scores:
            return None
        return scores[0] >= CUTOFF or any(a > b for a, b in zip(scores, scores[1:]))

    def relation(path, node):
        kind, weight = edges[path.node][node]
        return True if kind == "explicit_reply" else is_high(weight, edge_threshold)

    def neighbor(path, node):
        return is_high(continuity.score(path.node, node), sim_threshold)

    def seed(path, node):
        return is_high(continuity.score(path.root, node), sim_threshold)

    rules = {
        "fused": fused_rule,
        "fused-seed-median": lambda _, n: is_high(fused.get(n), fused_threshold),
        "lexical": lambda _, n: is_high(lexical.get(n), lex_threshold),
        "semantic": lambda _, n: is_high(semantic.get(n), sem_threshold),
        "anchor": lambda _, n: anchor(n),
        "relation": relation,
        "neighbor": neighbor,
        "seed": seed,
        "trend": trend,
        "fused+neighbor": lambda p, n: some_high(fused_rule(p, n), neighbor(p, n)),
        "fused+seed": lambda p, n: some_high(fused_rule(p, n), seed(p, n)),
        "fused+anchor": lambda p, n: some_high(fused_rule(p, n), anchor(n)),
    }
    if token_scores is not None:
        rules["colbert"] = lambda _, n: is_high(token_scores.get(n), token_threshold)
        rules["fused+colbert"] = lambda p, n: some_high(fused_rule(p, n), rules["colbert"](p, n))
    thresholds = {
        "lexical": lex_threshold,
        "semantic": sem_threshold,
        "continuity": sim_threshold,
        "relation": edge_threshold,
        "fused-seed-median": fused_threshold,
        "colbert": token_threshold,
    }
    return rules, thresholds


def contexts(question, bundles, sources, pool, baseline, selected, rank, cap):
    """Pack complete originals with reply closure, and compare with unchanged fallback."""
    graph_ids = {sources[key].message.id for key in selected}
    by_id = {source.message.id: source for source in sources.values()}
    universe = pool | {key: by_id[key] for key in graph_ids}
    # Close all existing explicit components for candidates we might deliver.
    units, owner = reply_units(by_id)
    for key in tuple(universe):
        universe.update((m, by_id[m]) for m in units[owner[key]])
    groups = reply_units(universe)
    ordered = [sources[key].message.id for key in sorted(selected, key=rank)]
    independent = pack(question, bundles, universe, groups, [(key,) for key in ordered], cap)
    baseline_ids = {m.id for m in baseline.evidence}
    promoted = [(key,) for key in ordered if key not in baseline_ids]
    complementary = (
        pack(question, bundles, universe, groups, [*promoted, *stock_options(bundles)], cap)
        if promoted
        else baseline
    )
    return independent, complementary
