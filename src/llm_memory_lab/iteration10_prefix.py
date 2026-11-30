"""Exact evaluator-only score prefixes for Iteration 9's frozen expansion."""

from collections import Counter, defaultdict
from dataclasses import dataclass
from itertools import groupby

from .experimental import EXTRA_LIMIT


@dataclass(frozen=True)
class Prefix:
    size: int
    score: float | None
    structural: int
    graph: tuple[int, int] | None
    hits: int
    broken: int

    @property
    def sources(self):
        return self.structural + int(self.graph is not None)


def prefixes(ordered, scores, structural, graph_choices, membership, dependencies):
    """Evaluate every whole tie block, including empty admission.

    Structural reach only grows. The graph's single extra is the first edge
    from a selected seed to a source outside that reach. Once a seed has no
    eligible target, it cannot acquire one at a later prefix.
    """
    if EXTRA_LIMIT != 1:
        raise ValueError("Prefix accounting requires one global graph addition.")
    adjacency = defaultdict(set)
    for child, parent in dependencies:
        adjacency[child].add((child, parent))
        adjacency[parent].add((child, parent))
    covered = set()
    hits = Counter()
    broken = set()
    cursor = size = 0
    choices = ()
    yield Prefix(0, None, 0, None, 0, 0)
    for score, tied in groupby(ordered, key=scores.__getitem__):
        for seed in tied:
            size += 1
            for seq in structural(seed):
                if seq in covered:
                    continue
                covered.add(seq)
                hits.update(membership.get(seq, ()))
                for link in adjacency.get(seq, ()):
                    child, parent = link
                    if child in covered and parent not in covered:
                        broken.add(link)
                    else:
                        broken.discard(link)
        edge = None
        while cursor < size:
            seed = ordered[cursor]
            if not choices:
                choices = tuple(graph_choices(seed))
            target = next((seq for seq in choices if seq not in covered), None)
            if target is not None:
                edge = (seed, target)
                break
            cursor += 1
            choices = ()
        extra_hits = extra_broken = 0
        if edge:
            target = edge[1]
            extra_hits = sum(group not in hits for group in membership.get(target, ()))
            for child, parent in adjacency.get(target, ()):
                before = (child, parent) in broken
                after = (child in covered or child == target) and not (
                    parent in covered or parent == target
                )
                extra_broken += int(after) - int(before)
        yield Prefix(
            size, score, len(covered), edge, len(hits) + extra_hits, len(broken) + extra_broken
        )
