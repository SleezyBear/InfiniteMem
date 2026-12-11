"""Compare verified reply dependencies through actual live retrieval and packing."""

import argparse
from collections import Counter, defaultdict
from pathlib import Path

from research.context_selection.data import digest, read

from .counterfactual_data import write_new
from .counterfactual_live import CAPACITIES, measure, saved_stack, ticket
from .counterfactual_recency_training import fitting_source
from .counterfactual_request_scope_data import OUT
from .counterfactual_request_scope_training import ARM
from .counterfactual_student import DirectNecessity, LinguisticBackbone
from .counterfactual_training import load_training_weights


def run(checkpoints, output):
    if output.exists():
        raise FileExistsError(output)
    source = OUT / "historical-reply-development.json"
    cohort = fitting_source(source, source.with_name(source.stem + "-receipt.json"))
    modes = {read(path)["request_metadata"] for _, path in checkpoints}
    if len(modes) != 1:
        raise ValueError("The live comparison needs the same input representation")
    encoder = LinguisticBackbone(threads=1, request_metadata=next(iter(modes)))
    models, pins = {}, {}
    for label, path in checkpoints:
        if label in models or label in {"compression", "source_span"}:
            raise ValueError("Each checkpoint needs its own comparison name")
        models[label] = DirectNecessity(encoder.gain)
        load_training_weights(path, ARM, models[label])
        pins[label] = read(path)["weights_sha256"][ARM]
    baseline = saved_stack()
    from research.context_repair.tools.count_only_qwen import DEFAULT, CountOnlyCapacity

    capacity = CountOnlyCapacity(DEFAULT.with_name("qwen-count-only-mapped"))
    summaries = {arm: {mode: defaultdict(Counter) for mode in ("natural_order", "reply_link")}
                 for arm in CAPACITIES}
    records = []
    for case in cohort["cases"]:
        mode = "reply_link" if any(m["reply_to"] for m in case["history"]) else "natural_order"
        refs = [set(ids) for ids in case["accepted_selections"]]
        for arm in CAPACITIES:
            row = ticket(case, arm, capacity, baseline, encoder, models,
                         deliver_arm=checkpoints[-1][0])
            # References are consumed only here after delivery.
            measure(row, refs, set(case["supporting_originals"]), set(), summaries[arm][mode])
            records.append(row | {"reply_mode": mode, "evidence_routed": any(
                ref <= set(row["routed"]) for ref in refs
            )})
    write_new(output, {"roster_sha256": digest(source), "weights_sha256": pins,
                       "results": summaries, "records": records, "answering_calls": 0})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--checkpoint", action="append", nargs=2, required=True,
                        metavar=("LABEL", "EPOCH_RECEIPT"))
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    run([(label, Path(path)) for label, path in args.checkpoint], args.output)
