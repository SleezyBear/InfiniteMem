from random import Random

from llm_memory_lab import experimental
from llm_memory_lab.iteration10 import prefix_bundles
from llm_memory_lab.iteration10_prefix import prefixes
from llm_memory_lab.memory import Bundle, Expansion, RetrievalConfig, Source
from llm_memory_lab.store import Message


def test_prefixes_keep_whole_ties_and_restore_a_supporting_message():
    states = list(
        prefixes(
            [1, 2, 3],
            {1: 1.0, 2: 0.5, 3: 0.5},
            {1: (1,), 2: (2, 5), 3: (3,)}.__getitem__,
            {1: (4, 5), 2: (4,), 3: ()}.__getitem__,
            {4: (0,), 5: (1,)},
            [(4, 5)],
        )
    )
    assert [(p.size, p.graph, p.hits, p.broken) for p in states] == [
        (0, None, 0, 0),
        (1, (1, 4), 1, 1),
        (3, (1, 4), 2, 0),
    ]


def test_incremental_prefixes_match_exhaustive_expansion():
    random = Random(10)
    for _ in range(30):
        scores = {seq: random.randrange(3) for seq in range(1, 8)}
        ordered = sorted(scores, key=lambda seq: (-scores[seq], seq))
        structural = {seq: (seq, *random.sample(range(1, 11), 2)) for seq in ordered}
        graph = {seq: random.sample(range(1, 11), 3) for seq in ordered}
        membership = {seq: tuple(random.sample(range(3), 2)) for seq in (3, 7, 9)}
        dependencies = [(3, 4), (7, 8), (9, 1)]
        points = prefixes(
            ordered, scores, structural.__getitem__, graph.__getitem__, membership, dependencies
        )
        for point in points:
            selected = ordered[: point.size]
            covered = {seq for seed in selected for seq in structural[seed]}
            extra = next(
                ((seed, seq) for seed in selected for seq in graph[seed] if seq not in covered),
                None,
            )
            assert point.graph == extra
            if extra:
                covered.add(extra[1])
            assert point.sources == len(covered)
            assert point.hits == len({g for seq in covered for g in membership.get(seq, ())})
            assert point.broken == sum(a in covered and b not in covered for a, b in dependencies)


def test_graph_target_changes_when_covered_structurally():
    states = list(
        prefixes(
            [1, 2],
            {1: 1, 2: 0},
            {1: (1,), 2: (2, 3)}.__getitem__,
            {1: (3,), 2: (4,)}.__getitem__,
            {3: (0,)},
            [(4, 5)],
        )
    )
    assert states[1].graph == (1, 3)
    assert states[2].graph == (2, 4)
    assert states[2].hits == states[1].hits == 1
    assert states[2].broken == 1


def test_counterfactual_bundles_match_frozen_graph_extension(monkeypatch):
    sources = {
        seq: Source(seq, Message(str(seq), "c", "2032-01-01T00:00:00Z", "user", str(seq)))
        for seq in range(1, 7)
    }
    cache = {
        1: Bundle(sources[1], (Expansion(sources[2], "adjacency_after"),), ()),
        3: Bundle(sources[3], (Expansion(sources[4], "explicit_reply"),), ()),
        5: Bundle(sources[5], (), ()),
    }
    edges = {
        1: [Expansion(sources[4], "graph")],
        3: [Expansion(sources[6], "graph")],
        5: [],
    }
    monkeypatch.setattr(experimental, "_graph_choices", lambda db, seed: edges[seed.sequence])
    ordered = list(cache)
    scores = {1: 0.9, 3: 0.4, 5: 0.4}
    points = prefixes(
        ordered,
        scores,
        lambda seq: (seq, *(edge.source.sequence for edge in cache[seq].expansions)),
        lambda seq: (edge.source.sequence for edge in edges[seq]),
        {},
        (),
    )
    for state in points:
        expected, _ = experimental._extend(
            None, [cache[seq] for seq in ordered[: state.size]], RetrievalConfig(), graph=True
        )
        assert prefix_bundles(ordered, state, cache, edges.__getitem__) == expected
