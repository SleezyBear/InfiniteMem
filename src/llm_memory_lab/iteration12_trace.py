"""Trace the three known rescue regressions with the original engine and assembly."""

from itertools import product
from pathlib import Path

from .assembly import assemble_provenance, available_sources
from .external import write_json
from .iteration8 import read
from .iteration8_checkpoint3 import case_path, histories
from .iteration8_runner import open_store
from .iteration8_thresholds import expand
from .iteration10 import load_inputs, require
from .iteration10_experiment import frozen_protocol
from .iteration11 import OUT as ITERATION11
from .iteration11 import frozen, score_archive
from .iteration11_rules import policy_orders
from .memory import _serialize, assemble

OUT = Path("outputs/iteration12")
BUDGET = 6000
REGRESSIONS = {
    "synthetic": {
        ("666148cdb00a4a1982efc5a524166394", "similar-50"),
        ("666148cdb00a4a1982efc5a524166394", "similar-500"),
    },
    "conversational": {
        ("6af32f05b9b6987b8cb2a05a1b4d3b3d", "f337694e6eb3535a181a33466b5f7ba5"),
    },
}


def describe(assembly, labels):
    return {
        "chars": assembly.characters,
        "groups": sorted(labels.hits(labels.support(assembly.evidence))),
        "sources": [message.id for message in assembly.evidence],
        "omitted": assembly.omitted_ids,
    }


def required_fit(question, sources, labels):
    """Find a smallest required witness with observed reply-parent closure, for diagnosis."""
    require(labels.sessions is None, "Expected turn-label regressions")
    choices = [sorted(set(group) & sources.keys()) for group in labels.groups]
    best = None
    for atoms in product(*choices):
        retained = set(atoms)
        pending = list(atoms)
        while pending:
            identity = pending.pop()
            parents = [sources[identity].message.reply_to]
            parents.extend(parent for child, parent in labels.dependencies if child == identity)
            for parent in parents:
                if parent in sources and parent not in retained:
                    retained.add(parent)
                    pending.append(parent)
        sample = {key: sources[key] for key in retained}
        size = len(_serialize(question, sample)[1])
        candidate = (size, sorted(retained))
        if best is None or candidate < best:
            best = candidate
    return best


def archived_case(track, key, variant, pin):
    row = read(case_path(ITERATION11 / "cases", track, key, variant))
    require(
        (row["freeze"], row["family"], row["variant"]) == (pin, key, variant),
        "Iteration 11 case ancestry differs",
    )
    return row


def trace_case(track, key, variant, hist, protocol, selection, previous, pin):
    messages, question, labels = hist
    channels = score_archive(track, key, variant, protocol)
    orders = policy_orders(
        channels, selection["calibration"]["individual"], previous, "compression"
    )
    archived = archived_case(track, key, variant, pin)
    trials = {}
    with open_store(OUT, None, len(messages)) as store:
        store.ingest(messages)
        with store.snapshot() as db:
            cache = {}
            for name in ("compress", "combined-original"):
                bundles, _ = expand(db, orders[name], True, cache)
                initial = assemble(question, bundles, BUDGET)
                decisions = []
                final = assemble_provenance(
                    question, bundles, BUDGET, baseline=initial, decisions=decisions
                )
                first_result, packed_result = describe(initial, labels), describe(final, labels)
                require(
                    packed_result["groups"] == archived["results"][name]["packed"]["hits"],
                    "Regression trace parity differs",
                )
                sources = available_sources(bundles)
                trials[name] = {
                    "seeds": orders[name],
                    "first": first_result,
                    "packed": packed_result,
                    "dropped": sorted(set(first_result["sources"]) - set(packed_result["sources"])),
                    "fallback": bool(decisions),
                    "decisions": decisions,
                    "reply_parents": {
                        k: s.message.reply_to for k, s in sources.items() if s.message.reply_to
                    },
                    "links": [
                        [b.seed.sequence, e.source.sequence, e.reason]
                        for b in bundles
                        for e in b.expansions
                    ],
                    "source_sequences": {k: s.sequence for k, s in sources.items()},
                    "required_fit": required_fit(question, sources, labels),
                }
    return {
        "track": track,
        "family": key,
        "variant": variant,
        "groups": labels.groups,
        "dependencies": labels.dependencies,
        "rescued_seeds": orders["combined-original"][len(orders["compress"]) :],
        "trials": trials,
    }


def diagnose():
    _, data, catalogue, protocol, selection = load_inputs()
    _, pin = frozen()
    previous, _ = frozen_protocol()
    OUT.mkdir(parents=True, exist_ok=True)
    traces = []
    for track, cases in REGRESSIONS.items():
        for key, variant, *hist in histories(track, cases, data, catalogue):
            traces.append(trace_case(track, key, variant, hist, protocol, selection, previous, pin))
    require(len(traces) == 3, "Incomplete regression investigation")
    write_json(OUT / "regressions.json", {"iteration11": pin, "cases": traces}, pretty=True)
    for item in traces:
        print(
            item["variant"],
            [
                (
                    n,
                    t["first"]["groups"],
                    t["packed"]["groups"],
                    t["required_fit"][0],
                    t["fallback"],
                )
                for n, t in item["trials"].items()
            ],
            flush=True,
        )


if __name__ == "__main__":
    diagnose()
