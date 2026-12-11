"""Fit the existing continuation head on complete, capacity-feasible context changes."""

import argparse
from collections import Counter
from pathlib import Path
from types import SimpleNamespace

import numpy as np

from research.context_repair.tools.count_only_qwen import DEFAULT, CountOnlyCapacity
from research.context_selection.data import digest, write

from .continuation_evidence import adjacent_turns, comparison, fit, frames, input_records, select
from .selector import Model

BOARDS = ("locomo-development", "personamem-development", "halumem-early", "realtalk-exposed")


class ConsiderSingleOffer:
    """Expose a single candidate to the existing packer to generate an offline target."""

    @staticmethod
    def forward(features):
        return (np.ones((len(features), 1), dtype="f"),)


SINGLE_OFFER = SimpleNamespace(network=ConsiderSingleOffer())


def delivered_targets(prepared, retention, counts):
    for (case, row, view, incumbent, offers, obligations, count, limit, _scopes, _activity,
         originals, _semantic) in prepared:
        if not obligations:
            continue
        full_before = any(group <= incumbent for group in obligations)
        known_support = frozenset.union(*obligations)
        distractors = set(case.get("distractors", ()))
        frame = view.frame
        stock = frozenset(frame.ids[i] for i in row["stock"])
        recovered = incumbent - stock
        recovered_ids = {frame.history[i].id for i in recovered}
        retained_ids = {frame.history[i].id for i in incumbent}
        related = (frame.ids[j] for _, j, _ in adjacent_turns(originals, recovered_ids)
                   if j in retained_ids)
        protected = recovered | frame.closure(related)

        for proposal in offers:
            _, evidence, _ = proposal
            result = select(view, incumbent, [proposal], count, limit, SINGLE_OFFER,
                            retention, protected=protected)
            full_after = any(group <= result for group in obligations)
            unchanged = incumbent == result
            identified = evidence in known_support or frame.history[evidence].id in distractors
            if full_before:
                if full_after:
                    continue
                label = False
                counts["complete_context_lost"] += 1
            elif full_after:
                label = True
                counts["complete_context_added"] += 1
            elif unchanged or identified:
                label = False
                counts["no_complete_context_added"] += 1
            else:
                counts["unreviewed_changed_contexts_excluded"] += 1
                continue
            yield row["id"], comparison(view, incumbent, *proposal), label


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", nargs=2, action="append", required=True,
                        metavar=("BOARD", "RECEIPT"))
    parser.add_argument("--removal-model", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    output_weights = args.output.with_suffix(".npz")
    if args.output.exists() or output_weights.exists():
        raise FileExistsError("Choose a fresh fit receipt and weight path")
    if tuple(name for name, _ in args.input) != BOARDS:
        parser.error("Use the same ordered exposed cohorts as the original continuation fit")
    retention = Model.load(args.removal_model)
    capacity = CountOnlyCapacity(DEFAULT.with_name("qwen-count-only-mapped"))
    pins = {str(args.removal_model): digest(args.removal_model),
            str(Path(__file__)): digest(Path(__file__))}
    for module in ("continuation_evidence.py", "episode_evidence.py", "retention.py"):
        path = Path(__file__).with_name(module)
        pins[str(path)] = digest(path)
    boards = {}

    def all_targets():
        for board, filename in args.input:
            source = Path(filename)
            paths, records = input_records(board, source)
            pins.update({str(f): digest(f) for f in (source, *paths) if f is not None})
            counts = Counter()
            yield from delivered_targets(frames(paths, records, capacity), retention, counts)
            boards[board] = dict(counts)

    network, stats = fit(all_targets())
    network.save(output_weights)
    write(args.output, {"fit": stats, "targets": boards, "inputs": pins,
                        "weight_sha256": digest(output_weights), "answering_calls": 0})
    print(stats, boards, flush=True)


if __name__ == "__main__":
    main()
