"""Qualify the pinned INT8 ColBERT with ONNX Runtime x64 precision mode."""

import argparse
from pathlib import Path
from time import perf_counter

import numpy as np
import onnxruntime as ort
from iteration22_perf import check_ram
from iteration29_run import save
from iteration49 import OUT, P47, freeze, lock, run
from iteration49_vectors import CACHE, ColBERT, maxsim

from llm_memory_lab.iteration8 import digest, read
from llm_memory_lab.iteration10 import load_inputs, require
from llm_memory_lab.iteration13 import pins
from llm_memory_lab.semantic import CPU_THREADS

PRECISION_OPTION = "session.x64quantprecision"


class RecoveredColBERT(ColBERT):
    def __init__(self):
        super().__init__()
        del self.model
        self.manifest = self.manifest | {"cpu_session_options": {PRECISION_OPTION: "1"}}
        self.signature += "/x64-precision"
        options = ort.SessionOptions()
        options.intra_op_num_threads = CPU_THREADS
        options.inter_op_num_threads = 1
        options.enable_cpu_mem_arena = False
        options.enable_mem_pattern = False
        options.add_session_config_entry("session.intra_op.allow_spinning", "0")
        options.add_session_config_entry(PRECISION_OPTION, "1")
        start = perf_counter()
        self.model = ort.InferenceSession(
            str(CACHE / "model_int8.onnx"), options, providers=["CPUExecutionProvider"]
        )
        self.load_ms = (perf_counter() - start) * 1000
        check_ram()


def qualify(model):
    fixtures = (
        (
            "Where does Alice live?",
            "Alice lives in Paris.",
            "The chemical has a melting point of 40 degrees.",
        ),
        ("What is the Red Planet?", "Mars is the Red Planet.", "Venus is Earth's twin."),
        (
            "What is Canada's capital?",
            "The capital of Canada is Ottawa.",
            "Paris is famous for its cuisine.",
        ),
    )
    comparisons = []
    for question, answer, distractor in fixtures:
        (q,) = model.encode([question], "query")
        a, b = model.encode([answer, distractor])
        pair = [maxsim(q, v) for v in (a, b)]
        separate = [maxsim(q, model.encode([text])[0]) for text in (answer, distractor)]
        delta = max(abs(x - y) for x, y in zip(pair, separate, strict=True))
        comparisons.append(
            {
                "question": question,
                "scores": pair,
                "separate": separate,
                "batch_delta": delta,
                "passes": pair[0] - pair[1] > delta
                and separate[0] > separate[1]
                and all(np.allclose(np.linalg.norm(v, axis=1), 1.0, atol=2e-5) for v in (q, a, b)),
            }
        )
    return {
        "manifest": model.manifest,
        "load_ms": model.load_ms,
        "scores": comparisons[0]["scores"],
        "comparisons": comparisons,
        "qualified": all(x["passes"] for x in comparisons),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--qualify-only", action="store_true")
    args = parser.parse_args()
    with lock():
        plan = OUT / "protocol.json"
        graph = OUT / "graph-complete.json"
        require(read(graph)["protocol"] == digest(plan), "Complete the original graph phase first")
        model = RecoveredColBERT()
        qualification = qualify(model)
        print(qualification, flush=True)
        path = OUT / "precision-qualification.json"
        if not path.exists():
            save(path, qualification)
        require(
            qualification["qualified"] and read(path)["qualified"],
            "Publisher INT8 precision qualification failed",
        )
        if args.qualify_only:
            return
        amendment = {
            "protocol": digest(plan),
            "graph": digest(graph),
            "adapter": digest(Path(__file__)),
            "model": model.manifest,
            "original_failed": {
                "fixture": "Where does Alice live?",
                "scores": [7.999761581420898, 7.999766826629639],
                "reason": "Near-constant cosine similarities and reversed matched pair ranking",
            },
            "osgrep_failed": digest(OUT / "alternative-qualification.json"),
            "pylate_failed": digest(OUT / "pylate-qualification.json"),
        }
        path = OUT / "colbert-amendment.json"
        if path.exists():
            require(read(path) == amendment, "ColBERT qualification amendment differs")
        else:
            save(path, amendment)
            save(OUT / "colbert-qualification.json", read(OUT / "precision-qualification.json"))
        registry, data, catalogue, earlier, setup = load_inputs()
        from iteration47 import freeze as previous_freeze

        cases, *_ = previous_freeze(registry)
        panel, pin = freeze(cases)
        inputs = earlier, setup["calibration"]["individual"], pins()[0]
        choice = read(OUT / "graph-development-choice.json")
        run(
            "colbert",
            panel,
            data,
            catalogue,
            inputs,
            read(P47 / "summary.json"),
            model,
            pin,
            choice["streak"],
        )


if __name__ == "__main__":
    main()
