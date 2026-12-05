"""Parser feature and relationship sidecars used only by the Set A experiment."""

import json
import re
import sqlite3
from collections import defaultdict
from contextlib import closing
from hashlib import sha256
from pathlib import Path
from time import perf_counter

from iteration22_perf import check_ram

from llm_memory_lab.semantic import MODEL_ARTIFACT, PREPROCESS

ROOT = Path("outputs/iteration51")
PIPELINE = ROOT / "parser"
VERSION = "iter51/dependency-frames-v1"
ID = re.compile(r"(?:#[a-z]*\d+[a-z0-9-]*\b|\b[a-z]{1,12}-[a-z0-9]*\d[a-z0-9-]*\b)", re.I)
CORRECTIONS = re.compile(r"\b(actually|correction|i meant|rather than)\b", re.I)
CHANGES = re.compile(
    r"\b(instead|no longer|switch(?:ed|ing)?|replac(?:e|ed|ing)|"
    r"reschedul(?:e|ed|ing)|cancell?ed|supersed(?:e|ed|ing)|mov(?:e|ed) (?:it|the))\b",
    re.I,
)
REFERENCES = re.compile(r"\b(remember|earlier|last time|previous(?:ly)?|as we discussed)\b", re.I)
REASONS = {"because", "since", "reason", "due"}
GENERIC = {"say", "have", "be", "do", "get", "make", "go", "think", "want", "tell", "ask"}
NOMINAL = {"NOUN", "PROPN", "NUM"}
DEPENDENTS = {"dobj", "obj", "iobj", "attr", "oprd", "dative", "acomp", "pobj"}
QUESTION_ROLE = re.compile(r"^\s*(why|who|when|where|which|what|how)\b", re.I)


def load_parser():
    import sys

    sys.path.insert(0, str(PIPELINE.resolve()))
    import en_core_web_sm
    import spacy

    started = perf_counter()
    parser = en_core_web_sm.load()
    if (
        en_core_web_sm.__version__ != "3.8.0"
        or spacy.__version__ != "3.8.14"
        or not {"parser", "lemmatizer", "ner"} <= set(parser.pipe_names)
    ):
        raise ValueError("Unexpected spaCy experiment pipeline")
    return parser, (perf_counter() - started) * 1000


def form(token):
    return (token.lemma_ or token.text).casefold().strip()


def meaningful(token):
    return not token.is_stop and not token.is_punct and not token.is_space and len(form(token)) > 1


def features(doc):
    content = {form(t) for t in doc if meaningful(t)}
    sources = {form(t) for t in doc if "subj" in t.dep_ and meaningful(t)}
    actions = {form(t) for t in doc if t.pos_ == "VERB" and form(t) not in GENERIC}
    objects = {form(t) for t in doc if t.dep_ in DEPENDENTS and meaningful(t)}
    attributes = {form(t) for t in doc if t.dep_ in {"attr", "acomp", "amod"} and meaningful(t)}
    entities = [
        (" ".join(e.text.casefold().split()), e.label_)
        for e in doc.ents
        if any(c.isalnum() for c in e.text)
    ]
    anchors = {
        f"entity:{e}"
        for e, kind in entities
        if kind in {"ORG", "GPE", "LOC", "FAC", "PRODUCT", "EVENT", "WORK_OF_ART"}
    }
    for chunk in doc.noun_chunks:
        terms = [form(t) for t in chunk if meaningful(t) and t.pos_ in NOMINAL]
        if len(terms) > 1:
            anchors.add("phrase:" + " ".join(terms))
    anchors.update(f"id:{m.group().casefold()}" for m in ID.finditer(doc.text))
    cues = {
        "change": bool(CHANGES.search(doc.text)),
        "correction": bool(CORRECTIONS.search(doc.text)),
        "reason": any(
            form(t) in REASONS and t.dep_ in {"mark", "prep", "attr", "pobj"} for t in doc
        ),
        "reference": bool(REFERENCES.search(doc.text)),
        "negative": any(t.dep_ == "neg" for t in doc),
    }
    role = QUESTION_ROLE.search(doc.text)
    return {
        "content": sorted(content),
        "subjects": sorted(sources),
        "actions": sorted(actions),
        "objects": sorted(objects),
        "attributes": sorted(attributes),
        "entities": entities,
        "anchors": sorted(anchors),
        "cues": cues,
        "question_role": role.group().casefold().strip() if role else None,
    }


def frozen(row):
    sets = {
        k: frozenset(row[k])
        for k in ("content", "subjects", "actions", "objects", "attributes", "anchors")
    }
    return row | sets


def fingerprint(text):
    return sha256(VERSION.encode() + b"\0" + text.encode()).digest()


class ParserIndex:
    def __init__(self, path, parser):
        self.db = sqlite3.connect(path)
        self.db.executescript("""
            CREATE TABLE IF NOT EXISTS features(
                key BLOB PRIMARY KEY, payload TEXT NOT NULL
            ) WITHOUT ROWID;
            CREATE TABLE IF NOT EXISTS links(
                case_id TEXT NOT NULL, newer INTEGER NOT NULL, older INTEGER NOT NULL,
                kind TEXT NOT NULL, witness TEXT NOT NULL,
                PRIMARY KEY(case_id,newer,older)
            ) WITHOUT ROWID;
            CREATE TABLE IF NOT EXISTS updates(
                case_id TEXT PRIMARY KEY, measurements TEXT NOT NULL
            ) WITHOUT ROWID;
        """)
        self.parser = parser

    def __enter__(self):
        return self

    def __exit__(self, _, __, ___):
        self.db.close()

    def prepare(self, case_id, messages):
        keys = [fingerprint(m.text) for m in messages]
        start = perf_counter()
        previous = self.db.execute(
            "SELECT measurements FROM updates WHERE case_id=?", (case_id,)
        ).fetchone()
        if not previous:
            added = term_bytes = 0
            pending = {}
            for key, message in zip(keys, messages, strict=True):
                if (
                    key not in pending
                    and not self.db.execute("SELECT 1 FROM features WHERE key=?", (key,)).fetchone()
                ):
                    pending[key] = message.text
            new = list(pending.items())
            for offset in range(0, len(new), 24):
                batch = new[offset : offset + 24]
                for (key, _), doc in zip(
                    batch, self.parser.pipe((text for _, text in batch), batch_size=16), strict=True
                ):
                    payload = json.dumps(features(doc), ensure_ascii=False, separators=(",", ":"))
                    self.db.execute("INSERT INTO features VALUES (?,?)", (key, payload))
                    term_bytes += len(payload.encode())
                    added += 1
                self.db.commit()
                check_ram()
            parse_ms = (perf_counter() - start) * 1000
            start_links = perf_counter()
            indexed = self.read_features(keys)
            vectors = cached_semantics(messages)
            links, work = construct(messages, indexed, vectors)
            self.db.executemany(
                "INSERT INTO links VALUES (?,?,?,?,?)",
                ((case_id, a, b, kind, " ".join(witness)) for a, b, kind, witness in links),
            )
            measurements = {
                "parse_and_store_ms": parse_ms,
                "link_ms": (perf_counter() - start_links) * 1000,
                "new_texts": added,
                "new_payload_bytes": term_bytes,
                "turns": len(messages),
                "distinct_texts": len(set(keys)),
                "links": len(links),
                "cached_semantic_turns": len(vectors),
                **work,
            }
            self.db.execute("INSERT INTO updates VALUES (?,?)", (case_id, json.dumps(measurements)))
            self.db.commit()
        else:
            measurements = json.loads(previous[0])
        return (
            self.read_features(keys),
            list(
                self.db.execute(
                    "SELECT newer,older,kind,witness FROM links WHERE case_id=? "
                    "ORDER BY newer,older",
                    (case_id,),
                )
            ),
            measurements,
        )

    def read_features(self, keys):
        payloads = {
            key: frozen(
                json.loads(
                    self.db.execute("SELECT payload FROM features WHERE key=?", (key,)).fetchone()[
                        0
                    ]
                )
            )
            for key in set(keys)
        }
        return {i: payloads[key] for i, key in enumerate(keys, 1)}


def shared_role(new, old):
    return (
        (new["subjects"] & old["subjects"])
        | (new["objects"] & old["objects"])
        | (new["attributes"] & old["attributes"])
    )


def cached_semantics(messages):
    """Reopen exact archived MiniLM vectors without loading an encoder."""
    import numpy as np
    import onnxruntime as ort

    path = ROOT.parent / "iteration49/continuity.sqlite3"
    if not path.exists():
        return {}
    manifest = json.loads(Path("src/llm_memory_lab/minilm.json").read_bytes())
    salt = (
        f"{manifest['repository']}@{manifest['revision']}/{MODEL_ARTIFACT}:"
        f"{manifest['artifacts'][MODEL_ARTIFACT]}:{PREPROCESS}:ort-{ort.__version__}/16"
    ).encode()
    results = {}
    with closing(sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True)) as db:
        for i, m in enumerate(messages, 1):
            key = sha256(salt + b"\0" + m.text.encode()).digest()
            row = db.execute("SELECT payload FROM vectors WHERE key=?", (key,)).fetchone()
            if row:
                results[i] = np.frombuffer(row[0], dtype="<f4").reshape(-1, 384)
    return results


def relation(new, old, anchors, same_thread):
    """Require structural identity evidence independently of the link's semantic type."""
    shared_actions = new["actions"] & old["actions"]
    shared_roles = shared_role(new, old)
    stable = any(x.startswith("id:") for x in anchors)
    identity = stable or (anchors and (shared_roles or shared_actions))
    if not identity and not (same_thread and shared_actions and shared_roles):
        return None
    cue = new["cues"]
    if cue["correction"]:
        return "corrects"
    if cue["change"]:
        return "supersedes"
    if shared_actions and shared_roles and cue["negative"] != old["cues"]["negative"]:
        return "contradicts"
    if cue["reason"]:
        return "explains"
    if cue["reference"]:
        return "refers_to"
    if same_thread:
        return "elaborates" if stable else "continues"
    return None


def construct(messages, rows, vectors=None):
    by_anchor = defaultdict(dict)
    by_frame = defaultdict(dict)
    links = []
    compared = ambiguous = semantic_ties = 0
    for seq, message in enumerate(messages, 1):
        current = rows[seq]
        thread = message.conversation_id
        # Each anchor/thread posting retains its latest original per role.
        candidates = set()
        for anchor in current["anchors"]:
            candidates.update(by_anchor[anchor].values())
        for predicate in current["actions"]:
            prior = by_frame[thread].get((message.role, predicate))
            if prior is not None:
                candidates.add(prior)
        proposals = defaultdict(list)
        for older in sorted(candidates):
            if messages[older - 1].role != message.role:
                continue
            prior_thread = messages[older - 1].conversation_id
            known = rows[older]
            shared = current["anchors"] & known["anchors"]
            typ = relation(current, known, shared, thread == prior_thread)
            compared += 1
            if typ:
                rank = (
                    sum(x.startswith("id:") for x in shared),
                    len(shared),
                    len(shared_role(current, known)),
                    len(current["actions"] & known["actions"]),
                )
                proposals[prior_thread].append((rank, older, typ, sorted(shared)))
        for same_thread in (True, False):
            options = [v for k, v in proposals.items() if (k == thread) == same_thread]
            if len(options) > 1:
                ambiguous += 1
            elif options:
                ranked = options[0]
                best = max(x[0] for x in ranked)
                tied = [x for x in ranked if x[0] == best]
                if (
                    vectors
                    and len(tied) > 1
                    and seq in vectors
                    and all(x[1] in vectors for x in tied)
                ):
                    # Semantic agreement ranks same-episode originals only after structural proof.
                    semantic_ties += 1
                    _, older, typ, witness = max(
                        tied, key=lambda x: ((vectors[seq] @ vectors[x[1]].T).max(), x[1])
                    )
                else:
                    _, older, typ, witness = max(tied, key=lambda x: x[1])
                links.append((seq, older, typ, witness))
        for anchor in current["anchors"]:
            by_anchor[anchor][(thread, message.role)] = seq
        for action in current["actions"]:
            by_frame[thread][message.role, action] = seq
    return links, {"comparisons": compared, "ambiguous": ambiguous, "semantic_ties": semantic_ties}
