import pytest
from test_assembly import bundle, cost, source

from llm_memory_lab.assembly import assemble_provenance
from llm_memory_lab.iteration12_packing import RULES, pack_rescue
from llm_memory_lab.memory import Expansion, assemble


@pytest.mark.parametrize("rule", RULES)
def test_primary_structural_source_precedes_rescued_seed(rule):
    question = source(10, "What did we decide?").message
    seed = source(1, "Topic")
    reason = source(2, "Existing reason " + "x" * 150)
    rescued = source(3, "Other topical match")
    primary = [bundle(seed, Expansion(reason, "adjacency_after"))]
    combined = [*primary, bundle(rescued)]
    budget = cost(question, seed, reason)
    incumbent = assemble_provenance(question, primary, budget)
    assert assemble(question, combined, budget).evidence == [seed.message, reason.message]
    assert assemble_provenance(question, combined, budget).evidence == [
        seed.message,
        rescued.message,
    ]
    assert pack_rescue(question, combined, budget, 1, rule, incumbent=incumbent).evidence == [
        seed.message,
        reason.message,
    ]


def test_rescued_reply_and_parent_are_admitted_together_or_omitted_together():
    question = source(10, "What did we decide?").message
    seed = source(1, "Topic")
    parent = source(2, "Proposal " + "x" * 150)
    child = source(3, "Yes", reply_to="2")
    noise = source(4, "noise " * 150)
    combined = [bundle(seed), bundle(child, Expansion(parent, "explicit_reply")), bundle(noise)]
    budget = cost(question, seed, parent, child)
    packed = pack_rescue(question, combined, budget, 1, "tiered")
    assert packed.evidence == [seed.message, parent.message, child.message]
    packed = pack_rescue(question, combined, budget - 1, 1, "tiered")
    assert packed.evidence == [seed.message]


def test_grounded_incumbent_variant_allows_replacing_graph_only_evidence():
    question = source(10, "What did we decide?").message
    seed = source(1, "Topic")
    graph = source(2, "Graph-only predecessor " + "x" * 150)
    rescue = source(3, "Rescued detail")
    primary = [bundle(seed, Expansion(graph, "possible_continuation", {"provisional": True}))]
    budget = cost(question, seed, graph)
    incumbent = assemble_provenance(question, primary, budget)
    result = pack_rescue(
        question, [*primary, bundle(rescue)], budget, 1, "incumbent", incumbent=incumbent
    )
    assert incumbent.evidence == [seed.message, graph.message]
    assert result.evidence == [seed.message, rescue.message]


def test_no_rescue_uses_original_fallback():
    question = source(10, "What did we decide?").message
    seed = source(1, "Topic")
    noise = source(2, "noise " * 150)
    combined = [bundle(seed), bundle(noise)]
    budget = cost(question, seed)
    stock = assemble_provenance(question, combined, budget)
    assert all(pack_rescue(question, combined, budget, 2, rule) == stock for rule in RULES)
