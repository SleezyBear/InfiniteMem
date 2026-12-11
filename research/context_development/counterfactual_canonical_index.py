"""Precompute the unchanged per-span semantic values for every registered original."""

from hashlib import sha256
from time import perf_counter, process_time

import numpy as np
import psutil

from llm_memory_lab.semantic import MiniLM
from research.context_selection.data import digest, read

from .counterfactual_data import OUT, write_new
from .counterfactual_scoped_supervision import OUTPUT
from .semantic_features import LiveSemanticFeatures


def run():
    fixture = OUT / "scale"
    registration = fixture / "natural-25000.json"
    full = fixture / "natural-originals.json"
    rows = read(full)
    if [row["id"] for row in rows] != read(registration)["source_ids"]:
        raise ValueError("The semantic index inputs differ from the registered scale history")
    texts = list(dict.fromkeys(row["text"] for row in rows))
    destination = OUTPUT / "canonical-retained-index"
    destination.mkdir()
    token_encoder = MiniLM()
    live = LiveSemanticFeatures(destination / "transient", token_encoder, canonical_spans=True)
    vectors = destination / "vectors.npy"
    keys = destination / "text-hashes.bin"
    group_size = 64
    count = len(texts)
    mapped = np.lib.format.open_memmap(
        vectors, mode="w+", dtype="f", shape=(count, live.dimensions),
    )
    start, cpu = perf_counter(), process_time()
    with keys.open("xb") as stream:
        for lo in range(0, count, group_size):
            group = texts[lo:lo + group_size]
            mapped[lo:lo + len(group)] = live.encode_rows(group)
            stream.write(b"".join(sha256(text.encode("utf-8")).digest() for text in group))
            if lo % 2048 == 0:
                print(f"Canonical source index {min(lo + group_size, count)}/{count}", flush=True)
    mapped.flush()
    del mapped
    memory = psutil.Process().memory_info()
    result = {
        "rows": count, "source_sha256": digest(full), "registration_sha256": digest(registration),
        "canonical_spans": True, "encoder_signature": token_encoder.signature,
        "vectors_sha256": digest(vectors), "keys_sha256": digest(keys),
        "index_wall_seconds": perf_counter() - start, "index_cpu_seconds": process_time() - cpu,
        "index_peak_bytes": getattr(memory, "peak_wset", memory.rss), "answering_calls": 0,
    }
    write_new(destination / "manifest.json", result)
    print(result, flush=True)


if __name__ == "__main__":
    run()
