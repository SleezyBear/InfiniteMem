"""Experimental candidate paths and matched expansion controls."""

import heapq
import sqlite3
from dataclasses import replace
from time import perf_counter_ns

from .derived import DerivedIndexError, DerivedIndexes, Encoder
from .memory import (
    ADDITIVE_EXPERIMENT,
    ADJACENCY_CONTROL,
    ANCHOR_VERSION,
    BROAD_GRAPH_EXPERIMENT,
    GRAPH_POLICIES,
    PROTECTED_POLICY,
    SEMANTIC_CONTROL,
    SEMANTIC_POLICIES,
    VERSION,
    Bundle,
    Candidate,
    CandidatePath,
    Expansion,
    Retrieval,
    RetrievalConfig,
    Source,
    expand_dialogue,
    retrieve,
)
from .store import SOURCE_COLUMNS, Message

SEMANTIC_CAP = 8
VECTOR_BLOCK = 128
EXTRA_LIMIT = 1


def indexes_for(policy: str, encoder: Encoder | None) -> DerivedIndexes | None:
    if policy in SEMANTIC_POLICIES and encoder is None:
        raise DerivedIndexError("This policy requires the optional MiniLM encoder.")
    if policy in GRAPH_POLICIES or policy in SEMANTIC_POLICIES:
        return DerivedIndexes(
            graph=policy in GRAPH_POLICIES,
            encoder=encoder if policy in SEMANTIC_POLICIES else None,
        )
    return None


def _get_sources(db: sqlite3.Connection, sequences: list[int]) -> dict[int, Source]:
    if not sequences:
        return {}
    binds = ",".join("?" for _ in sequences)
    rows = db.execute(
        f"SELECT sequence, {SOURCE_COLUMNS} FROM messages WHERE sequence IN ({binds})", sequences
    )
    return {row[0]: Source(row[0], Message(*row[1:])) for row in rows}


def semantic_source_scores(db: sqlite3.Connection, question: str, encoder: Encoder):
    """Yield the best exact span score per original source in index order."""
    spans = encoder.encode([question])[0]
    pending = db.execute(
        "SELECT source, start, end, vector FROM memory_vectors ORDER BY source,start"
    )
    previous = None
    source_top = None

    while rows := pending.fetchmany(VECTOR_BLOCK):
        vectors = [row[3] for row in rows]
        scores = encoder.cosine(spans[0].vector, vectors)
        for span in spans[1:]:
            scores = list(map(max, scores, encoder.cosine(span.vector, vectors)))
        for (sequence, start, end, _), score in zip(rows, scores, strict=True):
            item = (score, -sequence, -start, end)
            if sequence != previous:
                if source_top is not None:
                    yield source_top
                previous, source_top = sequence, item
            elif item > source_top:
                source_top = item
    if source_top is not None:
        yield source_top


def _semantic(db: sqlite3.Connection, question: str, encoder: Encoder) -> CandidatePath:
    best = []
    unique = 0
    for item in semantic_source_scores(db, question, encoder):
        unique += 1
        if len(best) < SEMANTIC_CAP:
            heapq.heappush(best, item)
        else:
            heapq.heappushpop(best, item)
    ordered = sorted(best, reverse=True)
    sources = _get_sources(db, [-item[1] for item in ordered])
    return CandidatePath(
        "semantic",
        "",
        SEMANTIC_CAP,
        [Candidate(sources[-seq], score, (-start, end)) for score, seq, start, end in ordered],
        unique > SEMANTIC_CAP,
    )


def _semantic_seeds(
    db: sqlite3.Connection,
    current: Retrieval,
    semantic: CandidatePath,
    config: RetrievalConfig,
    profile: dict | None = None,
) -> tuple[list[Bundle], tuple[str, ...]]:
    start = perf_counter_ns() if profile is not None else 0
    ranked = [bundle.seed for bundle in current.bundles]
    anchored = {
        path.candidates[0].source.message.id for path in current.anchor_paths if path.candidates
    }
    protected = next((seed for seed in ranked if seed.message.id in anchored), None)
    if protected is None and ranked:
        protected = ranked[0]
    if protected is None:
        chosen = [item.source for item in semantic.candidates[: config.top_k]]
        via_semantic = tuple(seed.message.id for seed in chosen)
    else:
        chosen = [protected]
        via_semantic = ()
        if config.top_k > 1 and semantic.candidates:
            first = semantic.candidates[0].source
            if first != protected:
                chosen.append(first)
                via_semantic = (first.message.id,)
        chosen.extend(seed for seed in ranked if seed not in chosen)
    chosen = chosen[: config.top_k]
    original = {bundle.seed.sequence: bundle for bundle in current.bundles}
    if profile is not None:
        expanding = perf_counter_ns()
        profile["seed_selection_ms"] += (expanding - start) / 1e6
    bundles = [original.get(seed.sequence) or expand_dialogue(db, seed, config) for seed in chosen]
    if profile is not None:
        profile["structural_expansion_ms"] += (perf_counter_ns() - expanding) / 1e6
    return bundles, via_semantic


def _protect_broad(
    db: sqlite3.Connection,
    current: Retrieval,
    bundles: list[Bundle],
    semantic_ids: tuple[str, ...],
    config: RetrievalConfig,
    profile: dict | None = None,
) -> tuple[list[Bundle], tuple[str, ...]]:
    start = perf_counter_ns() if profile is not None else 0
    broad = current.candidates[0].source if current.candidates else None
    if broad is None or any(bundle.seed.sequence == broad.sequence for bundle in bundles):
        if profile is not None:
            profile["seed_selection_ms"] += (perf_counter_ns() - start) / 1e6
        return bundles, semantic_ids
    retained = bundles[: config.top_k - 1]
    expanded = next(
        (bundle for bundle in current.bundles if bundle.seed.sequence == broad.sequence), None
    )
    semantic_ids = tuple(
        bundle.seed.message.id for bundle in retained if bundle.seed.message.id in semantic_ids
    )
    if profile is not None:
        expanding = perf_counter_ns()
        profile["seed_selection_ms"] += (expanding - start) / 1e6
    result = [expanded or expand_dialogue(db, broad, config), *retained]
    if profile is not None:
        profile["structural_expansion_ms"] += (perf_counter_ns() - expanding) / 1e6
    return result, semantic_ids


def _additive_seeds(
    db: sqlite3.Connection,
    current: Retrieval,
    combined: list[Bundle],
    config: RetrievalConfig,
    profile: dict | None = None,
) -> list[Bundle]:
    start = perf_counter_ns() if profile is not None else 0
    seeds = {}
    for candidate in current.candidates:
        seeds.setdefault(candidate.source.message.id, candidate.source)
        if len(seeds) == 2:
            break
    lexical = len(seeds)
    if lexical:
        for bundle in combined:
            if len(seeds) - lexical == config.top_k - 2:
                break
            seeds.setdefault(bundle.seed.message.id, bundle.seed)
    else:
        seeds = {bundle.seed.message.id: bundle.seed for bundle in combined[: config.top_k]}
    reusable = {bundle.seed.message.id: bundle for bundle in (*current.bundles, *combined)}
    if profile is not None:
        expanding = perf_counter_ns()
        profile["seed_selection_ms"] += (expanding - start) / 1e6
    bundles = [
        reusable.get(key) or expand_dialogue(db, source, config) for key, source in seeds.items()
    ]
    if profile is not None:
        profile["structural_expansion_ms"] += (perf_counter_ns() - expanding) / 1e6
    return bundles


def _graph_choices(db: sqlite3.Connection, seed: Source) -> list[Expansion]:
    edges = db.execute(
        """
        SELECT newer, older, kind, version, strength, cue_start, cue_end, cue FROM memory_edges
        WHERE newer=?
        UNION ALL
        SELECT newer, older, kind, version, strength, cue_start, cue_end, cue FROM memory_edges
        WHERE older=?
        ORDER BY strength DESC, newer, older LIMIT 8
        """,
        (seed.sequence, seed.sequence),
    ).fetchall()
    sources = _get_sources(db, list({sequence for edge in edges for sequence in edge[:2]}))
    expansions = []
    for newer, older, kind, version, strength, start, end, text in edges:
        other = older if seed.sequence == newer else newer
        expansions.append(
            Expansion(
                sources[other],
                kind,
                {
                    "newer": sources[newer].message.id,
                    "older": sources[older].message.id,
                    "version": version,
                    "recency_signal": strength,
                    "cue": {
                        "source": sources[newer].message.id,
                        "start": start,
                        "end": end,
                        "text": text,
                    },
                    "interpretation": "provisional",
                },
            )
        )
    return expansions


def _adjacency_choices(db: sqlite3.Connection, seed: Source, radius: int) -> list[Expansion]:
    neighbors = []
    for operator, order, direction in (("<", "DESC", "before"), (">", "ASC", "after")):
        row = db.execute(
            f"""SELECT sequence, {SOURCE_COLUMNS} FROM messages
                WHERE conversation_id=? AND sequence {operator} ?
                ORDER BY sequence {order} LIMIT 1 OFFSET ?""",
            (seed.message.conversation_id, seed.sequence, radius),
        ).fetchone()
        if row:
            neighbors.append(Expansion(Source(row[0], Message(*row[1:])), f"control_{direction}"))
    return neighbors


def _extend(
    db: sqlite3.Connection, bundles: list[Bundle], config: RetrievalConfig, *, graph: bool
) -> tuple[list[Bundle], bool]:
    # One hop, one new source globally. The same unique-source allowance applies to the control.
    seen = {bundle.seed.sequence for bundle in bundles}
    seen.update(item.source.sequence for bundle in bundles for item in bundle.expansions)
    output = []
    added = 0
    saturated = False
    for bundle in bundles:
        choices = (
            _graph_choices(db, bundle.seed)
            if graph
            else _adjacency_choices(db, bundle.seed, config.adjacency_radius)
        )
        expansions = list(bundle.expansions)
        for item in choices:
            sequence = item.source.sequence
            if sequence in seen:
                continue
            seen.add(sequence)
            if added < EXTRA_LIMIT:
                expansions.append(item)
                added += 1
            else:
                saturated = True
        output.append(replace(bundle, expansions=tuple(expansions)))
    return output, saturated


def retrieve_for_policy(
    db: sqlite3.Connection,
    question: Message,
    config: RetrievalConfig,
    indexes: DerivedIndexes | None,
    *,
    profile: dict | None = None,
) -> Retrieval:
    legacy = config.policy in (VERSION, ANCHOR_VERSION)
    lexical = (
        config
        if legacy
        else replace(
            config,
            policy=VERSION if config.policy == BROAD_GRAPH_EXPERIMENT else ANCHOR_VERSION,
            top_k=2 if config.policy == ADDITIVE_EXPERIMENT else config.top_k,
        )
    )
    result = retrieve(db, question, lexical, profile=profile)
    if legacy:
        return result
    needs_index = config.policy in (*GRAPH_POLICIES, *SEMANTIC_POLICIES)
    if needs_index:
        if indexes is None:
            raise DerivedIndexError("This retrieval policy requires a configured derived index.")
        indexes.verify(db)
    if config.policy in SEMANTIC_POLICIES:
        if indexes.encoder is None:
            raise DerivedIndexError("This retrieval policy requires source embeddings.")
        start = perf_counter_ns()
        path = _semantic(db, question.text, indexes.encoder)
        elapsed = (perf_counter_ns() - start) / 1_000_000
        bundles, semantic_ids = _semantic_seeds(db, result, path, lexical, profile)
        if config.policy == PROTECTED_POLICY:
            bundles, semantic_ids = _protect_broad(
                db, result, bundles, semantic_ids, config, profile
            )
        if config.policy == ADDITIVE_EXPERIMENT:
            bundles = _additive_seeds(db, result, bundles, config, profile)
        result = replace(
            result,
            bundles=bundles,
            semantic_path=path,
            semantic_seed_ids=semantic_ids,
            semantic_work_ms=elapsed,
            empty_reason=None if bundles else result.empty_reason,
        )
    graph = config.policy in GRAPH_POLICIES
    if graph and not indexes.graph:
        raise DerivedIndexError("This retrieval policy requires persistent associations.")
    if graph or config.policy in (ADJACENCY_CONTROL, SEMANTIC_CONTROL):
        start = perf_counter_ns()
        bundles, saturated = _extend(db, result.bundles, config, graph=graph)
        result = replace(
            result,
            bundles=bundles,
            extra_limit_saturated=saturated,
            graph_work_ms=(perf_counter_ns() - start) / 1_000_000,
        )
    return result
