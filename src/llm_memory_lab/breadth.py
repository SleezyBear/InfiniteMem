"""Declared offline breadth settings and evaluator-side candidate reach diagnostics."""

from .experimental import _graph_choices
from .memory import (
    ADDITIVE_EXPERIMENT,
    BROAD_GRAPH_EXPERIMENT,
    COMBINED_POLICY,
    VERSION,
    RetrievalConfig,
    Source,
    expand_dialogue,
)
from .store import SOURCE_COLUMNS, Message, MessageStore

BREADTH_CONFIGS = {
    **{f"bm25-{n}": RetrievalConfig(top_k=n) for n in (1, 3, 4, 6)},
    VERSION: RetrievalConfig(),
    **{f"graph-{n}": RetrievalConfig(top_k=n, policy=BROAD_GRAPH_EXPERIMENT) for n in (2, 3, 4, 6)},
    **{f"additive-{n}": RetrievalConfig(top_k=n + 2, policy=ADDITIVE_EXPERIMENT) for n in (1, 2)},
    COMBINED_POLICY: RetrievalConfig(policy=COMBINED_POLICY),
}


def candidate_reach(store: MessageStore, trace: dict, gold: set[str]) -> dict:
    """Probe existing one-seed neighborhoods after retrieval without admitting any source."""
    if not gold:
        return {}
    candidates = {c["id"] for path in trace["candidate_paths"] for c in path["candidates"]}
    unselected = candidates - set(trace["selected_ids"])
    if not unselected:
        return {}
    config = RetrievalConfig(policy=COMBINED_POLICY)
    reach = {}
    with store.snapshot() as db:
        marks = ",".join("?" for _ in unselected)
        rows = db.execute(
            f"SELECT sequence, {SOURCE_COLUMNS} FROM messages WHERE id IN ({marks}) "
            "ORDER BY sequence",
            sorted(unselected),
        )
        for seq, *fields in rows:
            seed = Source(seq, Message(*fields))
            structural = {
                item.source.message.id for item in expand_dialogue(db, seed, config).expansions
            }
            graph = {item.source.message.id for item in _graph_choices(db, seed)}
            if (structural | graph) & gold:
                reach[seed.message.id] = {
                    "structural": sorted(structural & gold),
                    "graph_choices": sorted(graph & gold),
                }
    return reach
