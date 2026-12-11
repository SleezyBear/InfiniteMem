"""Measure learned sparse expansion of original text at a fixed discovery allowance."""

import argparse
import sqlite3
from collections import Counter
from contextlib import closing
from hashlib import sha256
from pathlib import Path
from time import perf_counter

import numpy as np
import onnxruntime as ort
from tokenizers import Tokenizer

from llm_memory_lab.store import Message
from research.context_selection.data import digest, read, write
from research.context_selection.profile import resource
from research.context_selector.data import witnesses

from .evaluate_evidence_state import input_paths
from .fixtures import load_fixture
from .semantic_features import SemanticFeatures, checksum

DIRECTORY = Path(".model-cache/granite-30m-sparse-onnx")
REVISION = "a8889dde61e48bc5a9c5faadf2dc6345deb30e7b"
MODEL_HASH = "39893e5159cd2aa8aec9eb1ad24bcd5c60ae4687757e0febf04a88b0be277c7e"
VOCABULARY = 50265


class SparseEncoder:
    def __init__(self, directory):
        manifest = read(directory / "manifest.json")
        artifact_hash = manifest["artifacts"]["model.onnx"]["sha256"]
        if manifest["revision"] != REVISION or artifact_hash != MODEL_HASH:
            raise ValueError("Sparse encoder differs from the registered revision")
        for name in ("model.onnx", "tokenizer.json"):
            if checksum(directory / name) != manifest["artifacts"][name]["sha256"]:
                raise ValueError(f"Sparse encoder asset changed at {name}")
        self.tokenizer = Tokenizer.from_file(str(directory / "tokenizer.json"))
        self.tokenizer.enable_truncation(max_length=512)
        self.pad = self.tokenizer.token_to_id("<pad>")
        self.tokenizer.enable_padding(pad_id=self.pad, pad_token="<pad>")
        self.prefix = [self.tokenizer.token_to_id(t) for t in ("<s>", "</s>", "<pad>", "<mask>")]
        settings = ort.SessionOptions()
        settings.intra_op_num_threads = 1
        settings.inter_op_num_threads = 1
        settings.enable_cpu_mem_arena = False
        self.model = ort.InferenceSession(
            str(directory / "model.onnx"), sess_options=settings,
            providers=["CPUExecutionProvider"],
        )

    def encode(self, texts, top):
        encodings = self.tokenizer.encode_batch(texts)
        ids = np.asarray([row.ids for row in encodings], dtype="int64")
        mask = np.asarray([row.attention_mask for row in encodings], dtype="int64")
        logits, = self.model.run(["logits"], {"input_ids": ids, "attention_mask": mask})
        if logits.shape != (*ids.shape, VOCABULARY):
            raise ValueError("Unexpected sparse encoder interface")
        result = []
        for document, valid in zip(logits, mask, strict=True):
            pooled = np.maximum(0, document[:int(valid.sum())].max(axis=0))
            pooled[self.prefix] = 0
            np.log1p(pooled, out=pooled)
            keep = np.argpartition(pooled, -top)[-top:]
            keep = keep[pooled[keep] > 0]
            result.append((keep.astype("<u2"), pooled[keep].astype("<f4")))
        return result


class SparseCache:
    def __init__(self, database, encoder):
        self.database = database
        self.encoder = encoder
        database.execute("CREATE TABLE IF NOT EXISTS manifest (pin TEXT PRIMARY KEY)")
        current = database.execute("SELECT pin FROM manifest").fetchone()
        marker = MODEL_HASH + ":pool-max-log1p-v1"
        if current is not None and current[0] != marker:
            raise ValueError("Sparse cache uses a different representation")
        database.execute("INSERT OR IGNORE INTO manifest VALUES (?)", (marker,))
        database.execute(
            "CREATE TABLE IF NOT EXISTS vectors (id BLOB PRIMARY KEY, terms BLOB, values_ BLOB)"
        )
        database.commit()

    def vectors(self, texts, top):
        keys = {s: sha256(s.encode()).digest() + top.to_bytes(2, "little") for s in texts}
        rows = {s: self.database.execute("SELECT terms,values_ FROM vectors WHERE id=?", (k,))
                .fetchone() for s, k in keys.items()}
        missing = sorted((s for s in keys if rows[s] is None), key=len)
        for index in range(0, len(missing), 4):
            batch = missing[index:index + 4]
            vectors = self.encoder.encode(batch, top)
            for s, (terms, values) in zip(batch, vectors, strict=True):
                rows[s] = terms.tobytes(), values.tobytes()
            self.database.executemany("INSERT OR IGNORE INTO vectors VALUES (?,?,?)", (
                (keys[s], *rows[s]) for s in batch
            ))
            if index % 128 == 0:
                self.database.commit()
                if len(missing) > 128:
                    print("sparse indexed", min(index + 4, len(missing)), "of", len(missing),
                          flush=True)
        self.database.commit()
        return [(np.frombuffer(rows[s][0], "<u2"), np.frombuffer(rows[s][1], "<f4")) for s in texts]


def rank_pool(sem, sparse, originals, query, routed, limit):
    question = np.zeros(VOCABULARY, dtype="f")
    question[query[0]] = query[1]
    scores = np.asarray([value @ question[terms] for terms, value in sparse], dtype="f")
    topics = np.argsort(-sem, kind="stable")
    ranks = np.argsort(-scores, kind="stable")
    direct = [originals[i].id for i in topics if originals[i].id not in routed]
    retrieved = [originals[i].id for i in ranks if originals[i].id not in routed and scores[i] > 0]
    join = list(dict.fromkeys([*direct[:limit // 2], *retrieved, *direct]))[:limit]
    return {"semantic": direct[:limit], "sparse": retrieved[:limit], "hybrid": join}


def run(cases, fixtures, semantic, cache, limit):
    histories = {}
    for i, case in enumerate(cases, 1):
        originals = tuple(Message(**row) for row in case["history"])
        utterances = [m.text for m in originals]
        question = case["question"]["text"]
        if originals not in histories:
            histories[originals] = (semantic.matrix(utterances), cache.vectors(utterances, 192))
            if len(histories) > 10:
                histories.pop(next(iter(histories)))
        matrix, sparse = histories[originals]
        began = perf_counter()
        identity = case["case_id"]
        routed = set(fixtures[identity]["pool"])
        pools = rank_pool(matrix @ semantic.vector(question), sparse, originals,
                          cache.vectors([question], 50)[0], routed, limit)
        groups = witnesses(case)
        coverage = {k: any(g <= routed | set(ids) for g in groups) for k, ids in pools.items()}
        yield {
            "id": identity, "discovery_ms": (perf_counter() - began) * 1000,
            "routed_complete": any(g <= routed for g in groups),
            "coverage": coverage,
            "additions": pools,
        }
        if i % 10 == 0:
            print("sparse discovery", i, "of", len(cases), flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--board", required=True)
    parser.add_argument("--cache", type=Path, required=True)
    parser.add_argument("--realtalk-receipt", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error("Choose a new result path")
    if args.board == "realtalk-exposed":
        receipt = args.realtalk_receipt
        if receipt is None or read(receipt).get("passed") is not False:
            parser.error("Use a completed failed receipt to establish REALTALK exposure")
        case_path, fixture_path, vector_path = (receipt.with_suffix(s) for s in (
            ".cases.json", ".fixtures.jsonl", ".semantic.npz",
        ))
    else:
        case_path, fixture_path, vector_path, *_ = input_paths(args.output.parent, args.board)
    cases = read(case_path)
    fixtures = load_fixture(fixture_path)
    encoder = SparseEncoder(DIRECTORY)
    semantic = SemanticFeatures(vector_path)
    with closing(sqlite3.connect(args.cache)) as db:
        cache = SparseCache(db, encoder)
        records = list(run(cases, fixtures, semantic, cache, 64))
    coverage = Counter()
    for row in records:
        coverage.update(row["coverage"] | {"routed": row["routed_complete"]})
    write(args.output, {
        "board": args.board, "model_sha256": MODEL_HASH, "coverage": coverage,
        "records": records, "additional_original_limit": 64, "answering_calls": 0,
        "process_resource": resource(), "cases_sha256": digest(case_path),
    })
    print(coverage, flush=True)


if __name__ == "__main__":
    main()
