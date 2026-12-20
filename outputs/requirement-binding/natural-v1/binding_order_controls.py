"""Open-development controls for the binding experiment. Only aggregate scores are emitted.

Run from the project root with the evaluation interpreter and a checkpoint path.
Use the existing retained probe's disjoint same-service rivals and the harder
board's original two dialogues. Hold message text, identity and timestamps
fixed. Exchange whole dialogue blocks as an order perturbation, never for
live scoring. A question swap is only a directional test, it has no exact label.
"""

import argparse
import json
import os
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, ".")
from llm_memory_lab.store import Message
from research.context_development.requirement_binding_fullscale import IDENTIFYING, board_cases
from research.context_development.requirement_binding_joint import EncodedJointBinding
from research.context_development.state_supervision import identity


def retained_pairs():
    # The old diagnostic builds its roster at import and loops over argv[1:].
    # Give it no checkpoints so the original measurements are never replayed.
    argv = sys.argv
    try:
        sys.argv = [argv[0]]
        os.environ["PROBE_SPLIT"] = "dev"
        import binding_probe
    finally:
        sys.argv = argv
    for case, rival, _, value, replacement in binding_probe.probes:
        yield "retained", case, case["history"] + rival["history"], value, replacement


def harder_pairs():
    for _, case in board_cases(["harder"]):
        found = IDENTIFYING.search(case["question"]["text"])
        if found:
            yield "harder", case, case["history"], found[1], None


def mentions(message, value):
    return f" {identity(value)} " in f" {identity(message.text)} "


def controls(model, board, case, messages, value, replacement, table):
    # Locate the unique literal value in this diagnostic fixture without labels.
    fields = ("id", "conversation_id", "timestamp", "role", "text", "model", "reply_to")
    history = [Message(**{k: m.get(k) for k in fields}) for m in messages]
    convs = {m.conversation_id for m in history}
    identified = {m.conversation_id for m in history if mentions(m, value)}
    if len(identified) != 1 or len(convs) != 2:
        raise ValueError("ambiguous diagnostic input")
    main = [m for m in history if m.conversation_id in identified]
    other = [m for m in history if m.conversation_id not in identified]
    question = Message(**case["question"])
    changed = None
    if replacement is not None:
        text = re.sub(re.escape(value), lambda _: replacement, question.text, count=1, flags=re.I)
        assert text != question.text
        changed = Message(**(case["question"] | {"text": text}))

    def select(query, originals):
        return set(model.select(query, originals)[0])

    first, last = main + other, other + main
    predictions = {
        name: select(question, items)
        for name, items in (("single", main), ("first", first), ("last", last))
    }
    swapped = [select(changed, items) for items in (first, last)] if changed else []
    # Only now score the original question. No development annotation is fitted.
    assert len(case["accepted_selections"]) == 1
    gold = set(case["accepted_selections"][0])
    main_ids = {m.id for m in main}
    rival_ids = {m.id for m in other}
    assert gold and gold <= main_ids and main_ids.isdisjoint(rival_ids)
    literal = {m.id for m in main if mentions(m, value)}
    required_literal, required_other = gold & literal, gold - literal
    t = table[board]
    t["requests"] += 1
    t["requires_multiple"] += len(gold) > 1
    t["needs_nonliteral"] += bool(required_other)
    t["literal_needed"] += len(required_literal)
    t["nonliteral_needed"] += len(required_other)
    t["order_changed"] += predictions["first"] != predictions["last"]
    t["both_orders_exact"] += predictions["first"] == predictions["last"] == gold
    for name, picked in predictions.items():
        a = table[board + "/" + name]
        a["exact"] += picked == gold
        a["complete"] += gold <= picked
        a["rival_present"] += bool(picked & rival_ids)
        a["literal_found"] += len(required_literal & picked)
        a["nonliteral_found"] += len(required_other & picked)
        a["all_literal_but_missing_other"] += bool(required_literal) and (
            required_literal <= picked and not required_other <= picked
        )
        a["multi_complete"] += len(gold) > 1 and gold <= picked
    if swapped:

        def only(s, pool):
            return bool(s) and s <= pool

        for name, after in zip(("first", "last"), swapped, strict=True):
            before = predictions[name]
            a = table[board + "/" + name]
            a["swap_target_only"] += only(after, rival_ids)
            a["both_values_correct_dialogue_only"] += only(before, main_ids) and only(
                after, rival_ids
            )
        t["follows_value_both_orders"] += all(
            only(predictions[name], main_ids) and only(after, rival_ids)
            for name, after in zip(("first", "last"), swapped, strict=True)
        )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("checkpoint", type=Path)
    parser.add_argument("--threads", type=int, default=6)
    args = parser.parse_args()
    model = EncodedJointBinding(
        args.checkpoint / "model.onnx", args.checkpoint / "head.npz", threads=args.threads
    )
    table = defaultdict(Counter)
    for roster in (retained_pairs(), harder_pairs()):
        for fixture in roster:
            controls(model, *fixture, table)
    assert table["retained"]["requests"] == 60 and table["harder"]["requests"] == 34
    print(json.dumps(table, sort_keys=True))


if __name__ == "__main__":
    main()
