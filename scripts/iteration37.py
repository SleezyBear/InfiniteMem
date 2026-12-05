"""Offline replay of the Iteration 37 local-exchange offer."""

import argparse
from pathlib import Path
from time import perf_counter_ns

from iteration22_perf import compression
from iteration37_fallback import ADJACENCY, assemble_local_exchanges

from llm_memory_lab.assembly import assemble_provenance
from llm_memory_lab.iteration8 import digest, read
from llm_memory_lab.iteration8_checkpoint3 import histories
from llm_memory_lab.iteration8_runner import open_store
from llm_memory_lab.iteration9 import fixed, read_control
from llm_memory_lab.iteration9_scoring import original_channels
from llm_memory_lab.iteration10 import load_inputs, require
from llm_memory_lab.iteration10_experiment import peak
from llm_memory_lab.iteration12 import char_measure, judge_pack, paired
from llm_memory_lab.iteration13 import archive, pins
from llm_memory_lab.memory import assemble

OUT = Path("outputs/iteration37")
PILOT = OUT.parent / "iteration36" / "assembly-audit.json"
CAP = 6000


def complete_exchanges(bundles, ids):
    exchanges = set()
    for bundle in bundles:
        seed = bundle.seed.message
        group = frozenset(
            {
                seed.id,
                *(
                    edge.source.message.id
                    for edge in bundle.expansions
                    if edge.reason in ADJACENCY
                    and edge.source.message.conversation_id == seed.conversation_id
                ),
            }
        )
        if len(group) > 1 and group <= ids:
            exchanges.add(group)
    return exchanges


def compare(messages, question, labels, bundles, pool, base, pilot):
    expected = base["preparing"]["compress"]
    require(
        len(bundles) == expected["seeds"] and len(pool) == expected["pre"]["sources"],
        "Compression seed or pool count differs",
    )
    require(
        sorted(labels.hits(labels.support(s.message for s in pool.values())))
        == expected["pre"]["hits"],
        "Compression pool evidence differs",
    )
    measure = char_measure(question, pool)
    start = perf_counter_ns()
    first = assemble(question, bundles, CAP, measure=measure)
    first_ns = perf_counter_ns() - start
    start = perf_counter_ns()
    baseline = assemble_provenance(question, bundles, CAP, baseline=first, measure=measure)
    baseline_ns = perf_counter_ns() - start
    start = perf_counter_ns()
    candidate = assemble_local_exchanges(question, bundles, CAP, baseline=first, measure=measure)
    alternative_ns = perf_counter_ns() - start
    before, after = (judge_pack(pack, labels) for pack in (baseline, candidate))
    require(before == base["packed"]["compress"], "Compression receipt differs")
    old, new = ({m.id for m in pack.evidence} for pack in (baseline, candidate))
    position = {m.id: i for i, m in enumerate(messages, 1)}

    def seq(keys):
        return sorted(position[k] for k in keys)

    require(
        seq(new) == [position[m.id] for m in candidate.evidence]
        and len(new) == len(candidate.evidence),
        "Ordering or deduplication differs",
    )
    require(
        candidate.characters <= CAP
        and candidate.characters == measure(new)
        and all(pool[m.id].message == m for m in candidate.evidence),
        "Candidate changed the allowance, source content or attribution",
    )
    parent_losses = [
        (position[m.id], position[m.reply_to])
        for m in candidate.evidence
        if m.reply_to in pool and m.reply_to not in new and (m.id not in old or m.reply_to in old)
    ]
    before_exchanges, after_exchanges = (complete_exchanges(bundles, ids) for ids in (old, new))
    data = {
        "baseline": before,
        "candidate": after,
        "delta": paired(before, after),
        "reply_losses": parent_losses,
        "irrelevant_gains": seq((new - old) & labels.irrelevant),
        "irrelevant_losses": seq((old - new) & labels.irrelevant),
        "exchange_gains": [
            seq(group) for group in sorted(after_exchanges - before_exchanges, key=seq)
        ],
        "exchange_losses": [
            seq(group) for group in sorted(before_exchanges - after_exchanges, key=seq)
        ],
        "complete_exchanges": [len(before_exchanges), len(after_exchanges)],
        "first_ms": first_ns / 1e6,
        "stock_fallback_ms": baseline_ns / 1e6,
        "local_fallback_ms": alternative_ns / 1e6,
        "used_fallback": bool(first.omitted_ids),
        "peak_bytes": peak(),
    }
    if pilot:
        require(seq(old) == pilot["final"], "Iteration 36 exact source identities differ")
        states = {pilot["older"], pilot["newer"]}
        pair = {pilot["newer"], *pilot["reference_support"]}
        support = set(pilot["all_reviewed_support"])
        old_seq, new_seq = set(seq(old)), set(seq(new))
        data |= {
            "states": [len(states & ids) for ids in (old_seq, new_seq)],
            "nearby_pair": [pair <= ids for ids in (old_seq, new_seq)],
            "reviewed_support_gains": sorted((new_seq - old_seq) & support),
            "reviewed_support_losses": sorted((old_seq - new_seq) & support),
            "baseline_seq": sorted(old_seq),
            "candidate_seq": sorted(new_seq),
            "changed_originals": [
                {
                    "sequence": s,
                    "direction": "added" if s in new_seq else "displaced",
                    "role": messages[s - 1].role,
                    "episode": messages[s - 1].conversation_id,
                    "text": messages[s - 1].text,
                }
                for s in sorted(old_seq ^ new_seq)
            ],
        }
    return data


def pilot_run():
    OUT.mkdir(exist_ok=True)
    evidence = read(PILOT)
    original = Path("src/llm_memory_lab/assembly.py")
    require(
        CAP == evidence["allowance_chars"]
        and digest(original) == evidence["inputs"][original.as_posix()],
        "Iteration 36 baseline changed",
    )
    for path, pin in evidence["inputs"].items():
        require(digest(Path(path)) == pin, "Iteration 36 audit ancestry changed")
    plan = {
        "budget": CAP,
        "population": "A",
        "assembly_audit": digest(PILOT),
        "local_fallback": digest(Path(__file__).with_name("iteration37_fallback.py")),
        "runner": digest(Path(__file__)),
        "gate": "Expand only with zero required losses and zero new dependency breaks, "
        "verified useful gains beyond exchange counts, and acceptable overhead.",
    }
    pin = fixed(OUT / "protocol.json", plan)
    _, data, catalogue, i9, selection = load_inputs()
    frozen, _ = pins()
    pilot = {(r["family"], r["variant"]): r for r in evidence["cases"]}
    rows = []
    for family, variant, messages, question, labels in histories(
        "convomem", set(pilot), data, catalogue
    ):
        base = archive("convomem", family, variant, frozen)
        _, trace = read_control("convomem", family, variant, i9["prior_criteria"])
        with open_store(OUT, None, len(messages)) as store:
            store.ingest(messages)
            with store.snapshot() as db:
                bundles, pool, _ = compression(
                    db, question, original_channels(trace), selection["calibration"]["individual"]
                )
        row = compare(messages, question, labels, bundles, pool, base, pilot[family, variant])
        rows.append({"family": family, "variant": variant, "fold": base["fold"], **row})
    require(
        {(r["family"], r["variant"]) for r in rows} == pilot.keys() and len(rows) == 10,
        "Incomplete pilot",
    )
    fixed(OUT / "pilot.json", {"protocol": pin, "rows": rows})
    print("Verified all ten pilot cases", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.parse_args()
    pilot_run()
