"""Exercise the native selector with opaque IDs and forbidden evaluation helpers."""

import argparse
from dataclasses import replace
from hashlib import sha256, shake_256
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from llm_memory_lab.store import Message
from research.context_repair.tools.count_only_qwen import DEFAULT, CountOnlyCapacity
from research.context_selection.data import digest, read, write

from . import compact, continuation_evidence
from .bounded_runtime import FastStockRuntime
from .data import OUT
from .evaluate import CALIBRATION, load_constructor
from .evaluate_evidence_state import input_paths
from .live_continuation import request_with_continuation
from .selector import Model
from .semantic_features import LiveSemanticFeatures
from .unified import Heads
from .validate_realtalk import verify


def opaque(identity, namespace):
    old = identity.encode("ascii")
    if any(byte < 32 or byte in (34, 92) for byte in old):
        raise ValueError("The equal-character audit requires unescaped original IDs")
    return shake_256(namespace + b"\0" + old).hexdigest((len(old) + 1) // 2)[:len(old)]


def substitute(message):
    return replace(
        message,
        id=opaque(message.id, b"message"),
        conversation_id=opaque(message.conversation_id, b"conversation"),
        reply_to=None if message.reply_to is None else opaque(message.reply_to, b"message"),
    )


def forbid(*args, **kwargs):
    raise RuntimeError("A live selection called a benchmark-only helper")


def load_settings(lock):
    constructor = load_constructor()
    calibration = read(CALIBRATION)["calibration"]["individual"]
    heads = Heads.load()
    weights = [Model.load(Path(lock[name])) for name in ("attributed", "keep", "candidate")]
    return constructor, calibration, heads, weights


def request(history, question, capacity, settings):
    constructor, calibration, heads, weights = settings
    with TemporaryDirectory(dir=OUT) as temp:
        path = Path(temp) / "memory.sqlite3"
        with FastStockRuntime(path) as runtime:
            runtime.extend(history)
            semantic = LiveSemanticFeatures(Path(temp) / "semantic.npz", runtime.encoder.encoder)
            with (patch.object(compact, "domain_of", forbid),
                  patch.object(continuation_evidence, "archive_cases", forbid),
                  patch.object(continuation_evidence, "witnesses", forbid),
                  patch.object(continuation_evidence, "read", forbid)):
                result, _ = request_with_continuation(
                    runtime, question, constructor, calibration, capacity, semantic, heads,
                    *weights, matched_tokens=False,
                )
    return {k: result[k] for k in ("selected", "stock", "selected_chars", "stock_chars")}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--freeze", type=Path, required=True)
    parser.add_argument("--board", nargs="+", required=True)
    parser.add_argument("--limit", type=int, default=3)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        raise FileExistsError(args.output)
    lock = read(args.freeze)
    verify(lock)
    capacity = CountOnlyCapacity(DEFAULT.with_name("qwen-count-only-mapped"))
    settings = load_settings(lock)
    pins = {str(p): digest(p) for p in (args.freeze, Path(__file__))}
    checks = []
    for board in args.board:
        source = input_paths(OUT, board)[0]
        pins[str(source)] = digest(source)
        ordered = sorted(read(source), key=lambda c: sha256(c["case_id"].encode()).digest())
        for case in ordered[:args.limit]:
            question = Message(**case["question"])
            history = [Message(**row) for row in case["history"]]
            renamed = [substitute(m) for m in history]
            reverse = {new.id: old.id for old, new in zip(history, renamed, strict=True)}
            if len(reverse) != len(history):
                raise ValueError("Opaque identities collided")
            original = request(history, question, capacity, settings)
            opaque_result = request(renamed, substitute(question), capacity, settings)
            for k in ("selected", "stock"):
                opaque_result[k] = [reverse[i] for i in opaque_result[k]]
            identical = original == opaque_result
            checks.append({"id": case["case_id"], "board": board, "same": identical,
                           "original": original, "renamed": opaque_result})
            print(board, case["case_id"], identical, flush=True)
    write(args.output, {"pins": pins, "arm": "characters", "records": checks,
                       "benchmark_helper_calls": 0, "answering_calls": 0})


if __name__ == "__main__":
    main()
