"""Latency and peak memory of the deployed CPU selection step (ONNX encoder + numpy head).

Runs in a fresh process, on the frozen live routes of open development boards
(characters arm), and reports the per-request wall time of EncodedJointBinding.select and
the process peak working set. No labels are read; zero answering-model calls.
"""
import json
import sys
from pathlib import Path
from statistics import median
from time import perf_counter

import psutil

sys.path.insert(0, ".")
from research.context_development.requirement_binding_evaluation import Message
from research.context_development.requirement_binding_joint import EncodedJointBinding
from research.context_development.requirement_binding_joint_evaluation import JOINT_BOARDS

checkpoint, threads, boards = Path(sys.argv[1]), int(sys.argv[2]), sys.argv[3:]
process = psutil.Process()
baseline = process.memory_info().rss
model = EncodedJointBinding(checkpoint / "model.onnx", checkpoint / "head.npz", threads=threads)
loaded = process.memory_info().rss
times, sizes, chars = [], [], []
for board in boards:
    source, routes_path = JOINT_BOARDS[board]
    routes = {(r["case_id"], r["arm"]): r for r in
              json.load(open(routes_path, encoding="utf8"))["records"]}
    for row in json.load(open(source, encoding="utf8"))["cases"]:
        question = Message(**row["question"])
        originals = {m["id"]: Message(**m) for m in row["history"]}
        history = [originals[i] for i in routes[row["case_id"], "characters"]["routed"]]
        begin = perf_counter()
        model.select(question, history)
        times.append(perf_counter() - begin)
        sizes.append(len(history))
        chars.append(sum(len(m.text) for m in history))
info = process.memory_info()
peak = getattr(info, "peak_wset", None) or info.rss
times.sort()
print(json.dumps({
    "checkpoint": str(checkpoint), "threads": threads, "boards": boards, "requests": len(times),
    "routed_originals_median": median(sizes), "routed_originals_max": max(sizes),
    "routed_characters_median": median(chars),
    "latency_median_s": round(median(times), 4),
    "latency_p95_s": round(times[int(0.95 * (len(times) - 1))], 4),
    "latency_max_s": round(times[-1], 4),
    "rss_before_model_mb": round(baseline / 2**20, 1), "rss_after_load_mb": round(loaded / 2**20, 1),
    "peak_working_set_mb": round(peak / 2**20, 1),
    "cpu_contended": "--contended" in sys.argv, "answering_calls": 0}, indent=1))
