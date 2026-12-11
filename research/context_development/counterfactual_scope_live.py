"""Exercise current conversation and reply metadata through the live research runtime."""

import argparse
from collections import Counter, defaultdict
from pathlib import Path

from research.context_selection.data import digest, read

from .counterfactual_data import key, write_new
from .counterfactual_live import CAPACITIES, load_direct_models, saved_stack, ticket
from .counterfactual_request_first import FIT
from .counterfactual_request_scope_data import OUT
from .counterfactual_request_scope_training import ARM, scope_results


def collision_cases():
    cases = []
    for field, name, reference in (
        ("conversation", "active-conversation-input-collision",
         "necessary_same_conversation_references"),
        ("reply", "current-reply-input-collision", "exact_references"),
    ):
        data = read(FIT / f"{name}.json")
        history = [m if m["role"] == "user" or m["model"] else m | {"model": "recorded-assistant"}
                   for m in data["history"]]
        for question, refs in zip(data["questions"], data[reference], strict=True):
            cases.append({
                "case_id": key(name, question["id"]), "distinction": f"collision_{field}",
                "history": history, "question": question, "accepted_selections": [refs],
            })
    return cases


def evaluate(stage, epoch):
    encoder, models, pins = load_direct_models(stage, epoch, 1, False, arms=(ARM,))
    native = read(OUT / "native-scope-development.json")
    indexed = {c["case_id"]: c for c in native["cases"]}
    by_kind = defaultdict(list)
    for pair in native["pairs"]:
        by_kind[pair["type"]].append(pair)
    sampled = [pair for pairs in by_kind.values()
               for pair in sorted(pairs, key=lambda p: key("live-scope", p["left"]))[:4]]
    cases = collision_cases() + [indexed[p[side]] for p in sampled for side in ("left", "right")]
    base = saved_stack()
    from research.context_repair.tools.count_only_qwen import DEFAULT, CountOnlyCapacity

    capacity = CountOnlyCapacity(DEFAULT.with_name("qwen-count-only-mapped"))
    totals = {arm: defaultdict(Counter) for arm in CAPACITIES}
    rows = []
    for case in cases:
        refs = [set(ref) for ref in case["accepted_selections"]]
        for allowance in CAPACITIES:
            outcome = ticket(case, allowance, capacity, base, encoder, models, deliver_arm=ARM)
            choice = set(outcome["delivered_originals"])
            routed = set(outcome["routed"])
            counts = totals[allowance][case["distinction"]]
            counts["cases"] += 1
            counts["exact"] += choice in refs
            counts["complete"] += any(option <= choice for option in refs)
            counts["reference_visible"] += any(option <= routed for option in refs)
            target = case["question"].get("reply_to")
            counts["explicit_reply_targets"] += target is not None
            counts["explicit_reply_target_visible"] += target in routed
            rows.append(outcome | {"expected": [sorted(ref) for ref in refs]})
    output = stage / f"scope-live-{epoch:02}.json"
    write_new(output, {"results": totals, "records": rows, "weights_sha256": pins,
                       "request_metadata": encoder.request_metadata, "answering_calls": 0})
    print({arm: dict(groups) for arm, groups in totals.items()}, flush=True)
    for stem in ("cross-scope", "local-scope"):
        source = OUT / f"{stem}-development.json"
        if not source.exists():
            continue
        receipt = read(source.with_name(source.stem + "-receipt.json"))
        if digest(source) != receipt["sha256"]:
            raise ValueError("A request-scope evaluation input changed")
        cohort = read(source)
        result = scope_results(encoder, models[ARM], cohort["cases"], cohort["pairs"])
        write_new(stage / f"{stem}-{epoch:02}.json", result | {"roster_sha256": digest(source)})
        print(result["cases"], dict(result["pairs"]), flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stage", type=Path, default=OUT / "curve")
    parser.add_argument("--epoch", type=int, default=1)
    args = parser.parse_args()
    evaluate(args.stage, args.epoch)
