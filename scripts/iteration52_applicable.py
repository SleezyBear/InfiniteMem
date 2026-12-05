"""Continue the frozen comparison only where exact source speakers exist."""

from pathlib import Path
from time import perf_counter

from iteration29_run import save
from iteration46_run import Review
from iteration52 import OUT as ROOT
from iteration52 import (
    PRIOR,
    AnswerArchive,
    freeze,
    key,
    manifest,
    replay_case,
    source_speakers,
    verify_snapshot,
)

from llm_memory_lab.external_data import pinned_file
from llm_memory_lab.iteration8 import digest, read
from llm_memory_lab.iteration8_checkpoint3 import histories
from llm_memory_lab.iteration10 import load_inputs, require
from llm_memory_lab.iteration13 import pins


def run():
    start = perf_counter()
    registry, data, catalogue, previous, selection = load_inputs()
    plan = freeze(registry)
    raw_path, raw_pin = pinned_file("lufy", "turns.jsonl")
    protocol = ROOT / "protocol.json"
    verify_snapshot(protocol, manifest(plan, raw_pin))
    pin = digest(protocol)
    strata = read(ROOT / "attribution-strata.json")
    require(strata["protocol"] == pin, "Validation roster changed")
    prior = read(ROOT / "pilot-run.json")
    require(prior["protocol"] == pin, "Pilot did not complete under the same manifest")
    lufy = {k: plan[k] for k in strata["strata"]}
    raw, owners = source_speakers(raw_path, {case["family"] for case in lufy.values()})
    ancestry, _ = pins()
    context = (
        previous,
        selection["calibration"]["individual"],
        ancestry,
        Review(),
        raw,
        owners,
        read(PRIOR / "summary.json")["case_receipts"],
        AnswerArchive(),
    )
    output = ROOT / "cases"
    for stratum in ("separate_replay_only", "attribution_design_families"):
        pending = {}
        selected = [r for k, r in lufy.items() if strata["strata"][k] == stratum]
        for case in selected:
            dest = output / f"{case['id']}.json"
            if dest.is_file():
                require(read(dest)["protocol"] == pin, "Validation receipt differs")
            else:
                pending[key(case)] = case
        count = 0
        for family, variant, messages, question, labels in histories(
            "conversational", set(pending), data, catalogue
        ):
            case = pending.pop((family, variant))
            result = replay_case(case, messages, question, labels, context)
            save(output / f"{case['id']}.json", result | {"protocol": pin})
            count += 1
            if count % 50 == 0:
                print(f"{stratum}: saved {count} new receipts", flush=True)
        require(not pending, "Could not match all permitted histories")
        print(f"{stratum}: verified all {len(selected)} cases", flush=True)
    receipts = {}
    for case_id in lufy:
        path = output / f"{case_id}.json"
        require(read(path)["protocol"] == pin, "Incomplete LUFY receipt inventory")
        receipts[case_id] = digest(path)
    save(
        ROOT / "applicable-run.json",
        {
            "protocol": pin,
            "receipts": receipts,
            "cohorts": strata["counts"],
            "runner": digest(Path(__file__)),
            "elapsed_seconds": perf_counter() - start,
        },
    )


if __name__ == "__main__":
    run()
