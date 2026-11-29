"""Independent candidate admission for the offline Checkpoint 2 evaluator."""

from dataclasses import dataclass
from itertools import zip_longest
from time import perf_counter

from .experimental import _extend, _get_sources, semantic_source_scores
from .external_data import ExternalStore
from .memory import (
    RetrievalConfig,
    broad_expression,
    expand_dialogue,
    literal_fts,
    search_terms,
    surface_anchors,
)

VERSION = "iteration8-independent-admission-v1"
PATHS = ("bm25", "anchors", "semantic")
GRID = {
    "bm25": (0.0, 0.1, 0.25, 0.5, 0.75, 1.0),
    "anchors": ("all", "episode", "unique"),
    "semantic": (0.0, 0.2, 0.25, 0.3, 0.35, 0.4, 0.5, 0.6),
}
POLICIES = {
    f"{VERSION}-bm25": (("bm25",), False),
    f"{VERSION}-anchors": (("anchors",), False),
    f"{VERSION}-semantic": (("semantic",), False),
    f"{VERSION}-combined": (PATHS, False),
    f"{VERSION}-combined-graph": (PATHS, True),
}


@dataclass(frozen=True)
class Candidates:
    bm25: list
    anchors: list
    semantic: list
    milliseconds: dict
    censored: tuple[str, ...] = ()


def fts_rows(db, expression, *, ranked):
    if expression:
        score = "bm25(message_search)" if ranked else "NULL"
        order = "3, message_search.rowid" if ranked else "message_search.rowid"
        yield from db.execute(
            f"""SELECT message_search.rowid, m.conversation_id, {score}
                FROM message_search JOIN messages m ON m.sequence=message_search.rowid
                WHERE message_search MATCH ? ORDER BY {order}""",
            (expression,),
        )


def enumerate_candidates(store, db, question, *, diagnostic_limit=None):
    if not isinstance(store, ExternalStore):
        raise ValueError("Checkpoint 2 retrieval is restricted to offline stores.")
    if diagnostic_limit is not None and diagnostic_limit < 1:
        raise ValueError("An explicit diagnostic limit must be positive.")
    if db.execute("SELECT 1 FROM messages WHERE id=?", (question.id,)).fetchone():
        raise ValueError("The current question must remain outside the retrieval index.")
    store.derived.verify(db)
    censored = []
    times = {}

    def scan(iterator, path):
        found = []
        for entry in iterator:
            if diagnostic_limit is not None and len(found) == diagnostic_limit:
                censored.append(path)
                break
            found.append(entry)
        return found

    start = perf_counter()
    broad = scan(
        (
            (seq, score)
            for seq, _, score in fts_rows(
                db, broad_expression(search_terms(question.text)), ranked=True
            )
        ),
        "bm25",
    )
    times["bm25"] = (perf_counter() - start) * 1000
    start = perf_counter()
    anchors = [
        (phrase, scan(fts_rows(db, literal_fts(phrase), ranked=False), f"anchor:{i}"))
        for i, phrase in enumerate(surface_anchors(question.text))
    ]
    times["anchors"] = (perf_counter() - start) * 1000
    start = perf_counter()
    semantic = scan(semantic_source_scores(db, question.text, store.derived.encoder), "semantic")
    semantic.sort(reverse=True)
    times["semantic"] = (perf_counter() - start) * 1000
    return Candidates(broad, anchors, semantic, times, tuple(censored))


def path_admissions(path, criterion, candidates):
    if criterion not in GRID[path]:
        raise ValueError(f"Invalid admission criterion for {path}.")
    if path == "bm25":
        best = -candidates.bm25[0][1] if candidates.bm25 else 0
        qualifying = {
            seq: [score, rank, (-score / best if best else 1.0)]
            for rank, (seq, score) in enumerate(candidates.bm25, 1)
            if -score >= best * criterion
        }
    elif path == "semantic":
        qualifying = {
            -seq: [score, rank, -start, end]
            for rank, (score, seq, start, end) in enumerate(candidates.semantic, 1)
            if score >= criterion
        }
    else:
        qualifying = {}
        for phrase, matches in candidates.anchors:
            if criterion == "unique" and len(matches) != 1:
                continue
            if (
                criterion == "episode"
                and len({conversation for _, conversation, _ in matches}) != 1
            ):
                continue
            for rank, (seq, _, _) in enumerate(matches, 1):
                qualifying.setdefault(seq, []).append([phrase, rank])
    return qualifying


def merge(admissions):
    """Interleave path ranks for packing and retain every qualifying path."""
    provenance = {}
    for row in zip_longest(*admissions.values()):
        for path, seq in zip(admissions, row, strict=True):
            if seq is not None:
                provenance.setdefault(seq, {})[path] = admissions[path][seq]
    return provenance


def expand(db, ordered, graph, cache):
    missing = [seq for seq in ordered if seq not in cache]
    config = RetrievalConfig()
    for offset in range(0, len(missing), 256):
        batch = missing[offset : offset + 256]
        for seq, source in _get_sources(db, batch).items():
            cache[seq] = expand_dialogue(db, source, config)
    bundles = [cache[seq] for seq in ordered]
    return _extend(db, bundles, config, graph=True) if graph else (bundles, False)
