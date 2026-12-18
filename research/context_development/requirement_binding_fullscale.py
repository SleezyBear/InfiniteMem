"""Full-scale accuracy: open development requests inside realistic 25,000-original stores.

Store. The distractor population is the pinned natural-scale stream (``scale.public_stream``,
Topical-Chat, the registered profile's own exclusions): the registered 25,000 originals
without any conversation that an open development case uses, refilled from the same stream
in its own order, skipping conversations used by development cases or by the reviewed
fitting files, until 25,000 distractor originals remain. The two registered profile
fixtures are kept, as in every earlier profile.

Requests. A request may only see what existed when it was made. Cases are placed in waves:
within a wave every conversation appears with one fixed set of originals, so no case sees
a later turn of its own conversation. A wave's store is a copy of the base store extended
with its cases' histories through the unchanged runtime. Every request then runs through
the unchanged live route (``live_binding``) for both allowances. No label, gold
conversation or necessary-message count reaches routing or selection; labels are read
only by ``score``. Zero answering-model calls.
"""

import argparse
import json
import re
import shutil
import sys
from collections import Counter, defaultdict
from pathlib import Path
from time import perf_counter

from llm_memory_lab.store import Message
from research.context_selection.data import digest, read

from .counterfactual_data import DESTINATION, key, write_new
from .counterfactual_live import CAPACITIES
from .requirement_binding_evaluation import configuration
from .requirement_binding_joint import EncodedJointBinding
from .requirement_binding_joint_evaluation import JOINT_BOARDS, NATURAL
from .requirement_binding_live import BindingCapacityFailure, live_binding
from .requirement_binding_resources import MAP, SCALE, peak_set

ROOT = NATURAL / "fullscale"
DISTRACTORS = 25_000
FIT_FILES = (NATURAL / "continuation-fit2.json", NATURAL / "natural-requests-fit.json")
# Requests per board: whole boards where small, a fixed hash sample of the large ones.
SAMPLE = {"natural": None, "new-natural": None, "harder": None, "retained": 60,
          "convomem-dev": 60, "continuation-dev": 60, "continuation-dev2": 60}


EXTRA_BOARDS = {"xconv-dev": NATURAL / "xconv-dev.json"}


def board_source(board):
    return EXTRA_BOARDS[board] if board in EXTRA_BOARDS else JOINT_BOARDS[board][0]


def board_cases(boards):
    selected = []
    for board in boards:
        cases = read(board_source(board))["cases"]
        cases = sorted(cases, key=lambda c: key("fullscale-v1", c["case_id"]))
        if SAMPLE.get(board):
            cases = cases[:SAMPLE[board]]
        selected += [(board, case) for case in cases]
    return selected


def reserved_conversations():
    used = set()
    for source, _ in JOINT_BOARDS.values():
        for case in read(source)["cases"]:
            used.add(case["question"]["conversation_id"])
            used.update(m["conversation_id"] for m in case["history"])
    fitting = set()
    for path in FIT_FILES:
        for case in read(path)["cases"]:
            fitting.add(case["question"]["conversation_id"])
            fitting.update(m["conversation_id"] for m in case["history"])
    return used, fitting


def distractor_population():
    from .scale import ORIGINALS, public_stream

    used, fitting = reserved_conversations()
    registered = [Message(**m) for m in read(SCALE / "natural-originals.json")]
    fixtures = {m.id for m in ORIGINALS}
    # Conversations the model was fitted on are not distractors either.
    kept = [m for m in registered
            if m.id in fixtures or (m.conversation_id not in used and m.conversation_id not in fitting)]
    seen_ids, seen_texts = {m.id for m in kept}, {m.text for m in kept}
    refill = []
    need = DISTRACTORS + len(fixtures) - len(kept)
    current, buffer = None, []
    # Refill whole conversations so no distractor conversation is truncated mid-stream.
    for message in public_stream():
        if message.id in seen_ids or message.text in seen_texts:
            continue
        if message.conversation_id in used or message.conversation_id in fitting:
            continue
        if message.conversation_id != current:
            if len(refill) >= need:
                break
            current = message.conversation_id
        refill.append(message)
        seen_texts.add(message.text)
    return kept + refill, {"registered_kept": len(kept), "refill": len(refill),
                           "removed_development_or_fitting_originals": len(registered) - len(kept)}


def build_base():
    sys.path.insert(0, str(Path("scripts").resolve()))
    from .bounded_runtime import BatchStockRuntime

    ROOT.mkdir(parents=True, exist_ok=True)
    manifest_path = ROOT / "base.json"
    store = ROOT / "base.sqlite3"
    if manifest_path.exists():
        return read(manifest_path)
    for path in (store, store.with_suffix(".tokens.sqlite3")):
        path.unlink(missing_ok=True)
    originals, accounting = distractor_population()
    begin = perf_counter()
    with BatchStockRuntime(store, token_capacity=configuration("matched-tokens")) as runtime:
        for i in range(0, len(originals), 512):
            runtime.extend(originals[i:i + 512])
            print("base indexed", min(i + 512, len(originals)), flush=True)
        runtime.index_token_parts()
    manifest = accounting | {
        "originals": len(originals), "conversations": len({m.conversation_id for m in originals}),
        "ids_sha256": digest_text("\n".join(m.id for m in originals)),
        "conversation_of": {m.id: m.conversation_id for m in originals},
        "build_seconds": perf_counter() - begin,
    }
    write_new(manifest_path, manifest)
    return manifest


def digest_text(text):
    from hashlib import sha256

    return sha256(text.encode()).hexdigest()


IDENTIFYING = re.compile(
    r"(?:For|In) the [a-z ]+? request with (?:departure date|destination city|origin city|"
    r"return date|restaurant name|location|date|time) (.+?), what")


def rival_conflicts(cases):
    """Evaluator-side store validity (board v2): pairs of cases that must not share a store.

    A slot-dialogue request identifies one dialogue by a quoted value ("the flight request
    with departure date X"). Its labels were verified for uniqueness inside its own history
    only. If another case's slot dialogue in the same store states that value anywhere (any
    turn, literal match as in the case builder), the request is ambiguous there and its
    labels are not valid. Such cases are kept in different waves. This reads request texts
    and case histories only to compose evaluation stores; nothing reaches routing or
    selection.
    """
    from .state_supervision import identity

    def literal(text, value):
        return f" {identity(value)} " in f" {identity(text)} "

    values = {}
    for _, case in cases:
        found = IDENTIFYING.search(case["question"]["text"])
        if found:
            values[case["case_id"]] = found.group(1)
    slot_turns = {case["case_id"]: [m for m in case["history"]
                                    if m["conversation_id"].startswith("sgd:")]
                  for _, case in cases}
    conflict = defaultdict(set)
    for _, case in cases:
        a = case["case_id"]
        if a not in values:
            continue
        gold = {i.rsplit(":", 1)[0] for option in case["accepted_selections"] for i in option}
        for _, other in cases:
            b = other["case_id"]
            if b != a and any(m["conversation_id"] not in gold and literal(m["text"], values[a])
                              for m in slot_turns[b]):
                conflict[a].add(b)
                conflict[b].add(a)
    return conflict


def waves(cases, policy="v1"):
    """Assign cases so that each wave holds one fixed set of originals per conversation.

    Policy ``rival`` (board v2) additionally keeps cases in ``rival_conflicts`` apart.
    """
    separate = rival_conflicts(cases) if policy == "rival" else {}
    result = []
    for board, case in cases:
        parts = defaultdict(set)
        for m in case["history"]:
            parts[m["conversation_id"]].add(m["id"])
        own = case["question"]["conversation_id"]
        parts.setdefault(own, set())
        frozen = {c: frozenset(ids) for c, ids in parts.items()}
        avoid = separate.get(case["case_id"], set())
        for wave in result:
            if all(wave["parts"].get(c, v) == v for c, v in frozen.items()) and not (
                    avoid & wave["ids"]):
                wave["parts"].update(frozen)
                wave["cases"].append((board, case))
                wave["ids"].add(case["case_id"])
                break
        else:
            result.append({"parts": dict(frozen), "cases": [(board, case)],
                           "ids": {case["case_id"]}})
    if policy == "rival" and any(b in w["ids"] for w in result for a in w["ids"]
                                 for b in separate.get(a, ())):
        raise AssertionError("A wave holds two rival cases")
    return result


def wave_store(work, wave):
    """A fresh copy of the base store extended with the wave's case histories."""
    from .bounded_runtime import BatchStockRuntime

    if work.exists():
        shutil.rmtree(work)
    work.mkdir(parents=True)
    store = work / "history.sqlite3"
    shutil.copyfile(ROOT / "base.sqlite3", store)
    shutil.copyfile(ROOT / "base.tokens.sqlite3", store.with_suffix(".tokens.sqlite3"))
    added = {}
    for _, case in wave["cases"]:
        for m in case["history"]:
            added.setdefault(m["id"], m)
    with BatchStockRuntime(store, token_capacity=configuration("matched-tokens")) as rt:
        rt.extend([Message(**m) for m in added.values()])
        rt.index_token_parts()
    return store


def routes(boards, routing, label, policy="v1"):
    """Record the live route (both allowances) under one routing configuration, model-free.

    The route is computed before selection and does not depend on the binder, so a recorder
    that selects nothing observes exactly the history any checkpoint receives.
    """
    sys.path.insert(0, str(Path("scripts").resolve()))
    from .audit_live_inputs import load_settings
    from .bounded_runtime import BatchStockRuntime
    from .requirement_cross_conversation import Recorder
    from .route_additions import RouteAdditions
    from .semantic_features import MappedSemanticFeatures

    build_base()
    additions = RouteAdditions.named(routing)
    output = ROOT / f"routes-{routing}-{label}.jsonl"
    done = set()
    if output.exists():
        done = {(r["case_id"], r["arm"]) for r in map(json.loads, output.read_text(
            encoding="utf8").splitlines()) if r}
    settings = load_settings(read(DESTINATION.parent / "takeover-qaconv-freeze.json"))
    plan = waves(board_cases(boards), policy)
    work = ROOT / f"routes-wave-{routing}-{label}"
    with output.open("a", encoding="utf8") as handle:
        for number, wave in enumerate(plan):
            pending = [(b, c) for b, c in wave["cases"]
                       if any((c["case_id"], arm) not in done for arm in CAPACITIES)]
            if not pending:
                continue
            store = wave_store(work, wave)
            for arm in CAPACITIES:
                capacity = configuration(arm)
                with BatchStockRuntime(store, token_capacity=capacity) as runtime:
                    semantic = MappedSemanticFeatures(MAP, runtime.encoder.encoder,
                                                      canonical_spans=True)
                    for board, case in pending:
                        if (case["case_id"], arm) in done:
                            continue
                        recorder = Recorder()
                        recorder.history = None
                        begin = perf_counter()
                        additions_count = None
                        try:
                            out = live_binding(runtime, Message(**case["question"]), settings,
                                               capacity, semantic, recorder,
                                               matched_tokens=arm == "matched-tokens",
                                               route_additions=additions)
                            additions_count = out.get("route_additions")
                        except BindingCapacityFailure:
                            pass
                        handle.write(json.dumps({
                            "case_id": case["case_id"], "board": board, "arm": arm,
                            "wave": number, "routing": routing,
                            "routed": [m.id for m in recorder.history or ()],
                            "route_additions": additions_count,
                            "seconds": perf_counter() - begin, "peak_bytes": peak_set(),
                        }) + "\n")
                        handle.flush()
            print(json.dumps({"wave": number, "of": len(plan), "cases": len(pending)}), flush=True)
    shutil.rmtree(work, ignore_errors=True)


def run(checkpoint, boards, threads, tag, routing="unchanged", policy="v1"):
    sys.path.insert(0, str(Path("scripts").resolve()))
    from .audit_live_inputs import load_settings
    from .bounded_runtime import BatchStockRuntime
    from .evaluate import CALIBRATION
    from .semantic_features import MappedSemanticFeatures

    calibration = read(CALIBRATION)["calibration"]["individual"]
    build_base()
    output = checkpoint / f"fullscale-{tag}.jsonl"
    done = set()
    if output.exists():
        done = {(r["case_id"], r["arm"]) for r in map(json.loads, output.read_text(
            encoding="utf8").splitlines()) if r}
    from .route_additions import RouteAdditions

    additions = RouteAdditions.named(routing)
    settings = load_settings(read(DESTINATION.parent / "takeover-qaconv-freeze.json"))
    model = EncodedJointBinding(checkpoint / "model.onnx", checkpoint / "head.npz",
                                threads=threads)
    cases = board_cases(boards)
    plan = waves(cases, policy)
    print(json.dumps({"requests": len(cases), "waves": len(plan)}), flush=True)
    # One working store per checkpoint and tag, so concurrent evaluations never collide.
    work = checkpoint / f"fullscale-wave-{tag}"
    with output.open("a", encoding="utf8") as handle:
        for number, wave in enumerate(plan):
            pending = [(b, c) for b, c in wave["cases"]
                       if any((c["case_id"], arm) not in done for arm in CAPACITIES)]
            if not pending:
                continue
            store = wave_store(work, wave)
            for arm in CAPACITIES:
                capacity = configuration(arm)
                with BatchStockRuntime(store, token_capacity=capacity) as runtime:
                    semantic = MappedSemanticFeatures(MAP, runtime.encoder.encoder,
                                                      canonical_spans=True)
                    for board, case in pending:
                        if (case["case_id"], arm) in done:
                            continue
                        question = Message(**case["question"])
                        # Genuine standalone Compression on the same store and allowance.
                        start = perf_counter()
                        _, stock = runtime.stock_request(
                            question, calibration, capacity,
                            matched="token" if arm == "matched-tokens" else False)
                        compression_ms = (perf_counter() - start) * 1000
                        begin = perf_counter()
                        try:
                            out = live_binding(runtime, question, settings, capacity, semantic,
                                               model, matched_tokens=arm == "matched-tokens",
                                               route_additions=additions)
                            record = {"routed": list(out["routed"]),
                                      "raw": list(out["raw_union"]),
                                      "delivered": list(out["delivered"]),
                                      "route_compression": list(out["compression"]),
                                      "capacity_failure": False,
                                      "binding_ms": out.get("binding_wall_ms"),
                                      "route_additions": out.get("route_additions")}
                        except BindingCapacityFailure as error:
                            record = {"routed": list(error.routed), "raw": list(error.originals),
                                      "delivered": [], "route_compression": None,
                                      "capacity_failure": True}
                        record |= {"compression": list(stock), "compression_ms": compression_ms,
                                   "case_id": case["case_id"], "board": board, "arm": arm,
                                   "wave": number, "routing": routing, "wall_ms": (perf_counter() - begin) * 1000,
                                   "peak_bytes": peak_set()}
                        handle.write(json.dumps(record) + "\n")
                        handle.flush()
            print(json.dumps({"wave": number, "of": len(plan), "cases": len(pending)}), flush=True)
    shutil.rmtree(work, ignore_errors=True)


def score(checkpoint, tag, boards):
    base = read(ROOT / "base.json")["conversation_of"]
    cases = {c["case_id"]: (b, c) for b, c in board_cases(boards)}
    records = [json.loads(line) for line in (checkpoint / f"fullscale-{tag}.jsonl").read_text(
        encoding="utf8").splitlines() if line.strip()]
    totals = defaultdict(Counter)
    for r in records:
        board, case = cases[r["case_id"]]
        conversation = dict(base) | {m["id"]: m["conversation_id"] for m in case["history"]}
        own = {m["id"] for m in case["history"]}
        accepted = [set(a) for a in case["accepted_selections"]]
        support = set(case.get("supporting_originals") or ())
        routed, raw, delivered = set(r["routed"]), set(r["raw"]), set(r["delivered"])
        failure = r["capacity_failure"]
        t = totals[board, r["arm"]]
        t["requests"] += 1
        routable = [a for a in accepted if a <= routed]
        t["routing_missing_requests"] += not routable
        best = min(accepted, key=lambda a: (len(a - routed), len(a - raw), len(raw - a)))
        t["routing_missing_originals"] += len(best - routed)
        t["rejected_available_originals"] += len((best & routed) - raw)
        t["requests_with_rejected"] += bool((best & routed) - raw)
        gold_conversations = {conversation[i] for i in best}
        surplus = raw - best
        other = {i for i in surplus if conversation.get(i) not in gold_conversations}
        t["selected_other_conversation_originals"] += len(other)
        current = case["question"]["conversation_id"]
        scope = case.get("scope") or ("continuation" if board.startswith("continuation")
                                      else "unscoped")
        verified_out = {i for i in other if scope in ("current", "continuation")
                        or (scope == "earlier" and conversation.get(i) == current)}
        t["other_conversation_verified_out_of_scope"] += len(verified_out)
        t["other_conversation_unverified"] += len(other - verified_out)
        lenient = delivered - (other - verified_out)
        t["exact_if_unverified_other_ignored"] += (not failure) and lenient in accepted
        t["selected_other_conversation_store"] += len(other - own)
        t["selected_other_conversation_case"] += len(other & own)
        t["requests_with_other_conversation"] += bool(other)
        t["same_conversation_surplus"] += len(surplus - other)
        t["missing_support"] += len((best & support) - delivered)
        t["lost_in_packing"] += len((raw & best) - delivered) if not failure else 0
        t["capacity_failures"] += failure
        exact = not failure and delivered in accepted
        complete = not failure and any(a <= delivered for a in accepted)
        t["exact_delivered"] += exact
        t["complete_delivered"] += complete
        t["raw_exact"] += raw in accepted
        # Selection quality where the unchanged route delivered some accepted option.
        t["routable"] += bool(routable)
        t["exact_routable"] += bool(routable) and exact
        t["complete_routable"] += bool(routable) and complete
        stock = set(r["compression"])
        stock_complete = any(a <= stock for a in accepted)
        t["compression_complete"] += stock_complete
        t["compression_exact"] += stock in accepted
        t["gains"] += complete and not stock_complete
        t["losses"] += stock_complete and not complete
        t["wall_ms_sum"] += r["wall_ms"]
    return {f"{b}|{arm}": dict(v) for (b, arm), v in sorted(totals.items())}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("base", "run", "score", "routes"))
    parser.add_argument("--routing", default="unchanged",
                        choices=("unchanged", "recent", "expand", "both"))
    parser.add_argument("--label", default="v1")
    parser.add_argument("--checkpoint", type=Path)
    parser.add_argument("--boards", nargs="+", default=list(SAMPLE))
    parser.add_argument("--threads", type=int, default=1)
    parser.add_argument("--tag", default="v1")
    parser.add_argument("--waves", default="v1", choices=("v1", "rival"),
                        help="wave policy; rival = board v2 (no co-located rival requests)")
    args = parser.parse_args()
    if args.command == "base":
        manifest = build_base()
        print(json.dumps({k: v for k, v in manifest.items() if k != "conversation_of"}))
    elif args.command == "run":
        run(args.checkpoint, args.boards, args.threads, args.tag, args.routing, args.waves)
    elif args.command == "routes":
        routes(args.boards, args.routing, args.label, args.waves)
    else:
        print(json.dumps(score(args.checkpoint, args.tag, args.boards), indent=1))


if __name__ == "__main__":
    main()
