"""Fit context completion on source-verified proposals from the existing routed pool."""

import argparse
from collections import Counter
from pathlib import Path

from research.context_repair.tools.count_only_qwen import DEFAULT, CountOnlyCapacity
from research.context_selection.data import digest, write

from .continuation_evidence import adjacent_turns, fit, frames, input_records, preserve
from .episode_evidence import fit_episode
from .fit_delivered_continuation import BOARDS
from .selector import Model


def completion_features(view, incumbent, original):
    proposal = incumbent | view.frame.closure((original,))
    return view.row(original, proposal, incumbent)


def preserved_occupants(view, incumbent, stock, originals):
    recovered = incumbent - stock
    frame = view.frame
    new_ids = {frame.history[i].id for i in recovered}
    present = {frame.history[i].id for i in incumbent}
    nearby = (frame.ids[j] for _, j, _ in adjacent_turns(originals, new_ids) if j in present)
    return recovered | frame.closure(nearby)


def pack_original(view, incumbent, original, protected, count, limit, retention):
    required = protected | view.frame.closure((original,))
    proposed = fit_episode(view, incumbent, required, count, limit)
    return preserve(view, incumbent, proposed, retention)


def completion_targets(prepared, retention, counts):
    for (case, row, view, incumbent, adjacent, obligations, count, limit, _scopes, _activity,
         originals, _semantic) in prepared:
        if not obligations:
            continue
        frame = view.frame
        before_complete = any(group <= incumbent for group in obligations)
        available = {frame.ids[i] for i in row["pool"] if i in frame.ids} - incumbent
        if before_complete:
            # A verified sufficient context already achieves the delivery objective.
            # Score these candidates during fitting so a strong match alone cannot
            # teach the head to edit a sufficient context.
            for original in sorted(available):
                counts["already_complete_no_edit"] += 1
                yield row["id"], completion_features(view, incumbent, original), False
            continue
        stock = frozenset(frame.ids[i] for i in row["stock"])
        protected = preserved_occupants(view, incumbent, stock, originals)
        relevant = frozenset.union(*obligations)
        distractors = {frame.ids[i] for i in case.get("distractors", ()) if i in frame.ids}
        previously_offered = {i for _, i, _ in adjacent}
        candidates = sorted(available & (relevant | distractors | previously_offered))
        for original in candidates:
            result = pack_original(view, incumbent, original, protected, count, limit, retention)
            complete = any(group <= result for group in obligations)
            if complete:
                counts["complete_context_added"] += 1
                if original not in previously_offered:
                    counts["positive_outside_adjacent_candidates"] += 1
                label = True
            elif (result == incumbent or original in relevant or original in distractors):
                counts["no_complete_context_added"] += 1
                label = False
            else:
                counts["unreviewed_changed_contexts_excluded"] += 1
                continue
            yield row["id"], completion_features(view, incumbent, original), label


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", nargs=2, action="append", required=True,
                        metavar=("BOARD", "RECEIPT"))
    parser.add_argument("--removal-model", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    weights = args.output.with_suffix(".npz")
    if args.output.exists() or weights.exists():
        raise FileExistsError("Choose new fit receipt and weight paths")
    if tuple(name for name, _ in args.input) != BOARDS:
        parser.error("Use the registered exposed fitting cohorts in order")
    removal = Model.load(args.removal_model)
    capacity = CountOnlyCapacity(DEFAULT.with_name("qwen-count-only-mapped"))
    sources = (args.removal_model, Path(__file__),
               Path(__file__).with_name("continuation_evidence.py"),
               Path(__file__).with_name("episode_evidence.py"),
               Path(__file__).with_name("retention.py"),
               Path("research/context_selection_phase2/model.py"))
    pins = {str(f): digest(f) for f in sources}
    boards = {}

    def targets():
        for name, filename in args.input:
            source = Path(filename)
            paths, reference = input_records(name, source)
            pins.update({str(f): digest(f) for f in (source, *paths) if f is not None})
            counts = Counter()
            yield from completion_targets(frames(paths, reference, capacity), removal, counts)
            boards[name] = dict(counts)
            print(name, boards[name], flush=True)

    model, stats = fit(targets())
    model.save(weights)
    write(args.output, {"fit": stats, "targets": boards, "inputs": pins,
                        "weight_sha256": digest(weights), "answering_calls": 0})
    print(stats, flush=True)


if __name__ == "__main__":
    main()
