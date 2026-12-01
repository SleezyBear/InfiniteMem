from test_assembly import bundle, cost, source

from llm_memory_lab.iteration14_audit import fitting_witness, spending
from llm_memory_lab.iteration14_priority import pack_ranked, packing_priority
from llm_memory_lab.memory import Expansion, assemble


def test_semantic_ties_break_raw_score_ties_inside_each_existing_phase():
    seed_a, seed_b, neighbor, rescue = (source(i, str(i)) for i in range(1, 5))
    bundles = [
        bundle(seed_a, Expansion(neighbor, "adjacency_after")),
        bundle(seed_b),
        bundle(rescue),
    ]
    priority = packing_priority(
        bundles,
        2,
        {"semantic": {1: 0.2, 2: 0.3, 4: 0.9}},
        {1: 0.6, 2: 0.6, 4: 0.19},
        {},
        "semantic-ties",
    )
    assert [key for _, key in priority] == ["2", "1", "3", "4"]


def test_shared_seed_uses_qualifying_semantic_vote_and_keeps_graph_last():
    seed, rescued, edge = (source(i, str(i)) for i in range(1, 4))
    bundles = [
        bundle(seed, Expansion(edge, "possible_continuation", {"provisional": True})),
        bundle(rescued),
    ]
    priority = packing_priority(
        bundles,
        1,
        {"semantic": {1: 0.3, 2: 0.4}},
        {1: 0.6, 2: 0.19},
        {"semantic": [0.7] * 20},
        "shared-seed",
    )
    assert priority == [("rescued_seed", "2"), ("primary_seed", "1"), ("graph", "3")]


def test_ranked_fallback_preserves_first_pass_when_all_available_sources_fit():
    question = source(9, "What happened?").message
    first, later = source(1, "first"), source(2, "later")
    bundles = [bundle(first), bundle(later)]
    budget = cost(question, first, later)
    baseline = assemble(question, bundles, budget)
    assert (
        pack_ranked(
            question, bundles, budget, 1, {}, {}, {}, "shared-seed", baseline=baseline, measure=None
        )
        is baseline
    )


def test_joint_witness_distinguishes_individually_fit_from_jointly_fit():
    longer = frozenset({"long", "parent"})
    other = frozenset({"other"})
    short = frozenset({"short"})
    costs = {"long": 3, "parent": 3, "other": 5, "short": 2}

    def measure(keys):
        return 1 + sum(costs[key] for key in keys)

    assert fitting_witness([{longer}, {other}], measure, 11) is None
    assert fitting_witness([{longer, short}, {other}], measure, 11) == short | other


def test_spending_counts_only_sources_accepted_before_the_attempt():
    earlier, target = source(1, "earlier"), source(2, "target")
    timeline = [{"group": ["1"], "reason": "fits"}, {"group": ["2"], "reason": "overflow"}]
    result = spending({"2"}, timeline, {"1": "unannotated"}, {"1": earlier, "2": target})
    assert result[0]["occupied_by_type"] == {"unannotated": 1}
    assert result[0]["occupied_sequences"] == [1]
