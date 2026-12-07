"""Use ConvMemory v2 as an offline source comparator and hard-negative teacher."""

import argparse
from statistics import median
from time import perf_counter

import numpy as np
import onnxruntime as ort
from tokenizers import Tokenizer

from research.context_selection.data import digest, read, write
from research.context_selection.profile import resource
from research.context_selector.data import witnesses

from .data import OUT, key
from .export_teacher import SOURCE


class Teacher:
    def __init__(self, precision="int8"):
        manifest = read(SOURCE / "conversion.json")
        model = SOURCE / f"model.{precision}.onnx"
        vocab = SOURCE / "tokenizer.json"
        if (
            digest(model) != manifest[f"{precision}_sha256"]
            or digest(vocab) != manifest["tokenizer_sha256"]
        ):
            raise ValueError("Teacher materials changed")
        self.tokenizer = Tokenizer.from_file(str(vocab))
        self.tokenizer.enable_truncation(512)
        self.tokenizer.enable_padding()
        options = ort.SessionOptions()
        options.intra_op_num_threads = 1
        options.inter_op_num_threads = 1
        options.enable_cpu_mem_arena = False
        self.session = ort.InferenceSession(str(model), options, providers=["CPUExecutionProvider"])

    def score(self, pairs):
        items = self.tokenizer.encode_batch(pairs)
        inputs = {
            k: np.asarray([getattr(m, name) for m in items], dtype="int64")
            for k, name in (("ids", "ids"), ("mask", "attention_mask"), ("types", "type_ids"))
        }
        return self.session.run(["logits"], inputs)[0][:, 0]


def teacher_pairs(case):
    sources = {m["id"]: m for m in case["history"]}
    facts = set().union(*witnesses(case))
    distractors = set(case.get("distractors", ())) - facts
    if not distractors or not facts:
        return [], set(), set()
    q = case["question"]["text"]
    selected = sorted(facts | distractors)
    pairs = []
    for k in selected:
        m = sources[k]
        speaker = "First speaker" if m["role"] == "user" else "Second speaker"
        if not case["cohort"].startswith("Topical") and "topical" not in case["cohort"].lower():
            speaker = m["role"]
        pairs.append((k, (q, f"{speaker}: {m['text']}")))
    return pairs, facts, distractors


def main(split):
    path = OUT / f"{split}.json"
    if digest(path) != read(OUT / "training-inventory.json")[split]["sha256"]:
        raise ValueError("Source population changed")
    cases = sorted(read(path), key=lambda c: key(c["case_id"]))
    start = perf_counter()
    teacher = Teacher()
    init = (perf_counter() - start) * 1000
    target = OUT / f"teacher-{split}-progress.json"
    results = read(target) if target.exists() else []
    done = {r["case"] for r in results}
    for c in cases:
        if c["case_id"] in done:
            continue
        pairs, positives, negative = teacher_pairs(c)
        if not pairs:
            continue
        started = perf_counter()
        observed = []
        for offset in range(0, len(pairs), 16):
            observed.extend(teacher.score([p for _, p in pairs[offset : offset + 16]]))
        scores = {k: float(v) for (k, _), v in zip(pairs, observed, strict=True)}
        comp = [scores[i] > scores[j] for i in sorted(positives) for j in sorted(negative)]
        results.append(
            {
                "case": c["case_id"],
                "cohort": c["cohort"],
                "correct": int(sum(comp)),
                "comparisons": len(comp),
                "scores": scores,
                "ms": (perf_counter() - started) * 1000,
            }
        )
        write(target, results)
        if len(results) % 40 == 0:
            print(split, len(results), flush=True)
    receipt = {
        "weights": read(SOURCE / "conversion.json"),
        "input": digest(path),
        "pairs_correct": sum(r["correct"] for r in results),
        "pairs_total": sum(r["comparisons"] for r in results),
        "cases": len(results),
        "all_pairs_correct_cases": sum(r["correct"] == r["comparisons"] for r in results),
        "load_ms": init,
        "median_case_ms": median(r["ms"] for r in results),
        "resource": resource(),
        "answering_calls": 0,
    }
    write(OUT / f"teacher-{split}.json", receipt | {"sources": results})
    print(receipt, flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("split", choices=("fit", "development"))
    main(parser.parse_args().split)
