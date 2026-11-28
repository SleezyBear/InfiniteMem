"""Evaluator-only analysis of already completed retrieval and assembly."""

import sqlite3

from .memory import RetrievalConfig, expand_dialogue, query_matches


def _selected_relationships(
    db: sqlite3.Connection, source_id: str, selected_ids: list[str], config: RetrievalConfig
) -> list[dict]:
    relationships = []
    for seed in selected_ids:
        related = db.execute(
            """
            SELECT (SELECT COUNT(*) FROM messages AS between_sources
                     WHERE between_sources.conversation_id = seed.conversation_id
                     AND between_sources.sequence BETWEEN min(seed.sequence, target.sequence)
                                                     AND max(seed.sequence, target.sequence)) - 1,
                   target.reply_to = seed.id OR seed.reply_to = target.id
            FROM messages AS target JOIN messages AS seed
              ON target.conversation_id = seed.conversation_id
            WHERE target.id = ? AND seed.id = ?
            """,
            (source_id, seed),
        ).fetchone()
        if related:
            distance, direct_reply = related
            relationships.append(
                {
                    "seed": seed,
                    "same_conversation_distance": distance,
                    "beyond_adjacency_radius": distance > config.adjacency_radius,
                    "direct_reply": bool(direct_reply),
                }
            )
    return relationships


def diagnose(db: sqlite3.Connection, row: dict, config: RetrievalConfig) -> list[dict]:
    paths = row["candidate_paths"]
    selected = set(row["selected_ids"])
    included = set(row["included_ids"])
    omitted = set(row["limits"]["budget_omitted_ids"])
    baseline_seeds = {candidate["id"] for candidate in row["candidates"][: config.top_k]}
    ranked = {}
    for path in paths:
        name = path["name"]
        ranked[name] = query_matches(db, path["fts_expression"], -1, chronological=name != "broad")
    sources = {
        candidate.source.message.id: candidate.source
        for matches in ranked.values()
        for candidate in matches
    }
    expansions = {
        source_id: expand_dialogue(db, source, config) for source_id, source in sources.items()
    }
    reports = []
    for group in row["quality"]["required_groups"]:
        supports = []
        for source_id in group["any_of"]:
            available = db.execute(
                """SELECT EXISTS (
                       SELECT 1 FROM message_search_docsize WHERE id = messages.sequence
                   )
                   FROM messages WHERE id = ?""",
                (source_id,),
            ).fetchone()
            direct = []
            routes = []
            for path in paths:
                name = path["name"]
                for rank, candidate in enumerate(ranked[name], start=1):
                    seed = candidate.source.message.id
                    detail = {
                        "path": name,
                        "rank": rank,
                        "within_cap": rank <= path["cap"],
                        "seed": seed,
                        "selected": seed in selected,
                    }
                    if seed == source_id:
                        direct.append(detail)
                    for expansion in expansions[seed].expansions:
                        if expansion.source.message.id == source_id:
                            routes.append({**detail, "relationship": expansion.reason})
            possible = direct + routes
            relationships = (
                _selected_relationships(db, source_id, row["selected_ids"], config)
                if source_id not in included and selected
                else []
            )
            if source_id in included:
                stage, rule = "included", "final_payload"
            elif source_id in omitted:
                stage, rule = "assembly", "max_context_chars"
            elif not available or not available[0]:
                stage, rule = "availability", "missing_source_or_index"
            elif any(route["within_cap"] for route in possible):
                stage = "seed_selection"
                rule = "top_k" if selected == baseline_seeds else "broad_anchor_slot_allocation"
            elif possible:
                stage, rule = "candidate_limit", "per_path_candidate_cap"
            elif selected:
                stage = "expansion"
                if any(item["direct_reply"] for item in relationships):
                    rule = "reply_limit"
                else:
                    rule = "adjacency_radius" if relationships else "no_structural_link"
            else:
                stage, rule = "lexical_match", "no_matching_seed"
            supports.append(
                {
                    "id": source_id,
                    "available": available is not None,
                    "indexed": bool(available and available[0]),
                    "direct_matches": direct,
                    "structural_paths": routes,
                    "stage": stage,
                    "rule": rule,
                }
            )
            if relationships:
                supports[-1]["selected_seed_relationships"] = relationships
        reports.append({"group": group["id"], "supporting_sources": supports})
    return reports
