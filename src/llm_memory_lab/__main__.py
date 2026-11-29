"""Environment diagnostics and a separate synthetic generation check."""

import argparse
import json
import platform
import re
import shutil
import sqlite3
import sys
import tempfile
from dataclasses import replace
from pathlib import Path
from uuid import uuid4

import psutil

from .config import ConfigurationError, Settings, load_settings
from .lifecycle import CompletionUnknown, answer
from .lm_studio import BackendError, LMStudio
from .memory import POLICIES, SEMANTIC_POLICIES, VERSION, RetrievalConfig
from .replay import run_comparison, run_suite
from .semantic import MODEL_DIR
from .store import Message, MessageStore, verify_fts5


def _instances(model: dict) -> list[str]:
    instances = model.get("loaded_instances")
    if not isinstance(instances, list):
        return []
    return [
        item["id"]
        for item in instances
        if isinstance(item, dict) and isinstance(item.get("id"), str)
    ]


def _gemma_e2b(value: object) -> bool:
    return isinstance(value, str) and bool(re.search(r"gemma[ -]+4[ -]+e2b\b", value, re.I))


def _select_model(
    configured: str | None, visible: list[str], details: list[dict]
) -> tuple[str | None, dict]:
    if configured:
        selected = configured if configured in visible else None
    else:
        matching = [
            model
            for model in details
            if _gemma_e2b(model.get("key")) or _gemma_e2b(model.get("display_name"))
        ]
        loaded = {instance for model in matching for instance in _instances(model)}
        keys = {model.get("key") for model in matching}
        candidates = [model for model in visible if model in loaded]
        if not candidates:
            candidates = [model for model in visible if model in keys or _gemma_e2b(model)]
        selected = candidates[0] if len(candidates) == 1 else None
    for model in details:
        if selected and (selected == model.get("key") or selected in _instances(model)):
            return selected, model
    return selected, {}


def _loaded_state(model_id: str | None, details: dict) -> str:
    if not model_id or not isinstance(details.get("loaded_instances"), list):
        return "unknown"
    instances = _instances(details)
    if model_id in instances:
        return "loaded"
    if details["loaded_instances"]:
        if instances and model_id == details.get("key"):
            return f"loaded under instance ID(s) {', '.join(instances)}"
        return "unknown"
    return "unloaded"


def doctor(settings: Settings) -> int:
    print(f"Python {platform.python_version()} at {sys.executable}")
    print(f"Platform {platform.platform()}")
    print(f"Doctor process RSS {psutil.Process().memory_info().rss / (1024**2):.1f} MiB")
    print(f"SQLite {sqlite3.sqlite_version}")
    try:
        verify_fts5()
    except (sqlite3.Error, RuntimeError) as exc:
        print(f"FTS5 failed ({exc})")
        fts5_ok = False
    else:
        print("FTS5 passed (created and queried a temporary table)")
        fts5_ok = True
    print(f"Endpoint {settings.base_url}")
    with LMStudio(settings) as backend:
        try:
            visible = backend.available_models()
        except BackendError as exc:
            reachability = "reachable" if exc.status is not None else "unknown"
            print(f"Endpoint reachability {reachability}. Model discovery failed. {exc}")
            print("Discovered model unknown")
            print("Loaded state unknown")
            return 1
        print("Endpoint reachable")
        print(f"Visible model IDs {', '.join(visible) or '(none)'}")
        try:
            details = backend.model_details()
        except BackendError as exc:
            print(f"Model details unavailable. {exc}")
            details = []
    selected, entry = _select_model(settings.model, visible, details)
    print(f"Discovered model {selected or 'unknown'}")
    print(f"Model name {entry.get('display_name') or 'unknown'}")
    print(f"Loaded state {_loaded_state(selected, entry)}")
    return 0 if fts5_ok and selected else 1


def smoke(settings: Settings) -> int:
    with LMStudio(settings) as backend:
        visible = backend.available_models()
        try:
            details = backend.model_details()
        except BackendError:
            details = []
    model, entry = _select_model(settings.model, visible, details)
    if not model:
        raise ConfigurationError("Run doctor and set LM_STUDIO_MODEL to a verified visible ID.")
    if _loaded_state(model, entry) == "unloaded":
        raise ConfigurationError("Load the installed model before running smoke.")
    settings = replace(settings, model=model)
    directory = Path(tempfile.mkdtemp(prefix="llm-memory-lab-smoke-"))
    store = MessageStore(directory / "smoke.sqlite3")
    prompt = Message.new(uuid4().hex, "user", "Reply with exactly READY and nothing else.")
    print(f"Synthetic generation against {model} at {settings.base_url}", flush=True)
    with LMStudio(settings) as backend:
        try:
            completion, diagnostics = answer(
                store, backend, prompt, [{"role": prompt.role, "content": prompt.text}]
            )
        except CompletionUnknown as exc:
            if isinstance(exc.__cause__, BackendError):
                print(exc.__cause__, file=sys.stderr)
            print(f"Temporary store retained at {store.path}", file=sys.stderr)
            raise
    rows = store.messages(prompt.conversation_id)
    shutil.rmtree(directory)
    print(f"Response model {diagnostics.model}")
    print(f"Finish status {diagnostics.finish_reason}")
    print(f"Generation request wall time {diagnostics.wall_seconds:.3f}s")
    if diagnostics.usage is not None:
        print(f"Backend usage {json.dumps(diagnostics.usage)}")
    if diagnostics.timings is not None:
        print(f"Backend timings {json.dumps(diagnostics.timings)}")
    if completion.finish_reason == "length":
        print("Smoke incomplete. The output budget was exhausted.")
        return 2
    if (
        completion.finish_reason != "stop"
        or not completion.content
        or completion.content.strip() != "READY"
        or len(rows) != 2
        or rows[0] != prompt
        or rows[1].role != "assistant"
        or rows[1].model != completion.model
        or rows[1].text != completion.content
    ):
        print("Smoke failed. The response or its stored attribution failed verification.")
        return 1
    print("Smoke passed. Synthetic prompt and attributed response verified in the temporary store.")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("doctor", help="check Python, SQLite, and local model discovery")
    smoke_parser = commands.add_parser("smoke", help="run one synthetic generation")
    smoke_parser.add_argument(
        "--max-tokens", type=int, help="override the output budget for this run"
    )
    replay_parser = commands.add_parser("replay", help="evaluate retrieval offline")
    replay_parser.add_argument("--fixtures", type=Path, default=Path("tests/fixtures"))
    replay_parser.add_argument("--output", type=Path, default=Path("outputs/replay"))
    replay_parser.add_argument("--timing", action="store_true", help="run the seeded timing mode")
    replay_parser.add_argument(
        "--diagnostics", action="store_true", help="trace gold evidence loss"
    )
    policy = replay_parser.add_mutually_exclusive_group()
    policy.add_argument("--policy", choices=POLICIES, default=VERSION)
    replay_parser.add_argument("--model-dir", type=Path, default=MODEL_DIR)
    policy.add_argument(
        "--compare", action="store_true", help="compare baseline and anchor policies"
    )
    defaults = RetrievalConfig()
    for option in (
        "candidate_cap",
        "top_k",
        "adjacency_radius",
        "reply_limit",
        "max_context_chars",
    ):
        replay_parser.add_argument(
            "--" + option.replace("_", "-"), type=int, default=getattr(defaults, option)
        )
    semantic_check = commands.add_parser("semantic-check", help="verify MiniLM locally")
    semantic_check.add_argument("--model-dir", type=Path, default=MODEL_DIR)
    iteration = commands.add_parser("iteration3", help="compare all offline fixture suites")
    iteration.add_argument("--model-dir", type=Path, default=MODEL_DIR)
    iteration.add_argument("--output", type=Path, default=Path("outputs/iteration3/comparison"))
    iteration.add_argument(
        "--protected", action="store_true", help="include the Iteration 5 policy"
    )
    bench = commands.add_parser("memory-bench", help="measure one policy and size in this process")
    bench.add_argument("--model-dir", type=Path, default=MODEL_DIR)
    bench.add_argument("--policy", choices=POLICIES, required=True)
    bench.add_argument("--size", type=int, choices=(250, 2500, 25000), required=True)
    bench.add_argument("--output", type=Path, default=Path("outputs/iteration3/resources"))
    from .external import ITERATION5_POLICIES, add_arguments

    add_arguments(
        commands.add_parser("external", help="evaluate a pinned external dataset offline")
    )
    paired = commands.add_parser("external-pair", help="compare matched LongMemEval releases")
    counterpart = paired.add_mutually_exclusive_group(required=True)
    counterpart.add_argument("--oracle", type=Path)
    counterpart.add_argument("--medium", type=Path)
    paired.add_argument("--small", required=True, type=Path)
    paired.add_argument("--output", required=True, type=Path)
    engine = commands.add_parser(
        "external-resource", help="measure one adapted history in isolation"
    )
    engine.add_argument("--run", required=True, type=Path)
    engine.add_argument("--policy", choices=ITERATION5_POLICIES, required=True)
    engine.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    if args.command in ("external", "external-pair", "external-resource"):
        try:
            from .external import measure_engine, run_external, safe_output, write_json
            from .external_report import paired_longmemeval, paired_oracle_small

            if args.command == "external":
                return run_external(args)
            if args.command == "external-pair":
                output = safe_output(args.output)
                comparison = (
                    paired_oracle_small(args.oracle, args.small)
                    if args.oracle
                    else paired_longmemeval(args.small, args.medium, "small", "medium")
                )
                write_json(output / "paired.json", comparison, pretty=True)
            else:
                measure_engine(args.run, args.output, args.policy)
            print(f"External report written to {args.output}")
            return 0
        except (ValueError, ImportError, OSError, sqlite3.Error) as exc:
            print(f"External evaluation failed: {exc}", file=sys.stderr)
            return 1
    if args.command in ("semantic-check", "iteration3", "memory-bench"):
        try:
            if args.command == "semantic-check":
                from .semantic import integration_check

                print(json.dumps(integration_check(args.model_dir), indent=2))
            elif args.command == "iteration3":
                from .iteration3 import compare_iteration

                compare_iteration(args.output, args.model_dir, protected=args.protected)
                print(f"Comparison written to {args.output}")
            else:
                from .resource_bench import write_benchmark

                write_benchmark(args.policy, args.size, args.model_dir, args.output)
                print(f"Benchmark written to {args.output}")
            return 0
        except (ValueError, ImportError, OSError, sqlite3.Error) as exc:
            print(f"Offline experiment failed: {exc}", file=sys.stderr)
            return 1
    if args.command == "replay":
        try:
            config = RetrievalConfig(
                args.candidate_cap,
                args.top_k,
                args.adjacency_radius,
                args.reply_limit,
                args.max_context_chars,
                args.policy,
            )
            if args.compare:
                report = run_comparison(
                    args.fixtures,
                    args.output,
                    config,
                    timing=args.timing,
                    diagnostics=args.diagnostics,
                )
                for label in ("baseline", "experiment"):
                    quality = report[f"{label}_aggregate"]
                    print(
                        f"{label} recovered {quality['groups_recovered']}/"
                        f"{quality['groups_required']} groups."
                    )
                    for miss in quality["misses"]:
                        print(
                            f"MISS {miss['fixture']}/{miss['query']}: "
                            f"{', '.join(miss['missing_groups'])}"
                        )
                print(f"Comparison written to {args.output}")
                return 0
            encoder = None
            if config.policy in SEMANTIC_POLICIES:
                from .semantic import MiniLM

                encoder = MiniLM(args.model_dir)
            report = run_suite(
                args.fixtures,
                args.output,
                config,
                timing=args.timing,
                diagnostics=args.diagnostics,
                encoder=encoder,
            )
        except (ValueError, KeyError, TypeError, ImportError, OSError, sqlite3.Error) as exc:
            print(f"Replay failed: {exc}", file=sys.stderr)
            return 1
        quality = report["aggregate"]
        print(
            f"Recovered {quality['groups_recovered']}/{quality['groups_required']} evidence groups."
        )
        for miss in quality["misses"]:
            print(f"MISS {miss['fixture']}/{miss['query']}: {', '.join(miss['missing_groups'])}")
        print(f"Reports written to {args.output}")
        return 0
    try:
        settings = load_settings()
        if args.command == "doctor":
            return doctor(settings)
        if args.max_tokens is not None:
            settings = replace(settings, max_tokens=args.max_tokens)
        return smoke(settings)
    except (ConfigurationError, BackendError, CompletionUnknown, sqlite3.Error) as exc:
        print(exc, file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
