"""Diagnose capacity and priority for the remaining historical evidence misses."""

from itertools import product
from pathlib import Path

from .assembly import available_sources
from .external import write_json
from .iteration8 import digest, read
from .iteration8_checkpoint3 import case_path, histories
from .iteration8_runner import open_store
from .iteration8_thresholds import expand
from .iteration10 import load_inputs, require
from .iteration11 import score_archive
from .iteration12 import char_measure, judge_pack
from .iteration12_packing import pack_rescue
from .iteration12_profile import selected_orders
from .iteration12_trace import OUT as PRIOR
from .memory import assemble

OUT = Path("outputs/iteration13")
BUDGET = 6000


def dependency_links(sources, labelled):
    links = {key: set() for key in sources}
    for child, s in sources.items():
        if s.message.reply_to in sources:
            links[child].add(s.message.reply_to)
    for child, parent in labelled:
        if child in sources:
            links[child].add(parent)
    return links


def witness(choices, links, measure):
    best = None
    for selected in product(*choices):
        pending = list(selected)
        covered = set()
        while pending:
            key = pending.pop()
            if key not in links:
                break
            if key not in covered:
                covered.add(key)
                pending.extend(links[key] - covered)
        else:
            candidate = (measure(covered), sorted(covered))
            if best is None or candidate < best:
                best = candidate
    return best


def capacity(question, sources, labels):
    choices = [
        [key for key in sources if (labels.sessions[key] if labels.sessions else key) in group]
        for group in labels.groups
    ]
    links = dependency_links(sources, labels.dependencies)
    atomic = {key: set(parents) for key, parents in links.items()}
    for child, parents in links.items():
        for parent in parents:
            if parent in atomic:
                atomic[parent].add(child)
    measure = char_measure(question, sources)
    return choices, {
        "with_parents": witness(choices, links, measure),
        "with_reply_components": witness(choices, atomic, measure),
    }


def inspect(track, key, variant, hist, protocol, calibration, dec):
    messages, question, labels = hist
    archived = read(case_path(PRIOR / "cases", track, key, variant))
    require(archived["protocol"] == dec["protocol"], "Unexpected Iteration 12 receipt")
    channels = score_archive(track, key, variant, protocol)
    orders, _ = selected_orders(channels, calibration)
    with open_store(OUT, None, len(messages)) as store:
        store.ingest(messages)
        with store.snapshot() as db:
            bundles, _ = expand(db, orders["corrected"], True, {})
            available = available_sources(bundles)
            measure = char_measure(question, available)
            first = assemble(question, bundles, BUDGET, measure=measure)
            decisions = []
            final = pack_rescue(
                question,
                bundles,
                BUDGET,
                len(orders["compress"]),
                dec["selected"],
                baseline=first,
                measure=measure,
                decisions=decisions,
            )
            actual = judge_pack(final, labels)
            require(
                actual == archived["packed"][dec["selected"]], "Targeted packing parity differs"
            )
            choices, minima = capacity(question, available, labels)
    by_id = {m.id: i for i, m in enumerate(messages, 1)}
    support = set().union(*(set(group) for group in choices))
    return {
        "family": key,
        "variant": variant,
        "seeds": orders["corrected"],
        "compression_seeds": len(orders["compress"]),
        "expanded": len(available),
        "support_sequences": [[by_id[i] for i in group] for group in choices],
        "capacity": minima,
        "first": judge_pack(first, labels),
        "packed": actual,
        "fallback": bool(decisions),
        "support_decisions": [d for d in decisions if support.intersection(d["group"])],
        "budget": BUDGET,
    }


def main():
    _, data, catalogue, protocol, selection = load_inputs()
    dec = read(PRIOR / "freeze.json")
    summary = read(PRIOR / "summary.json")
    pin = digest(PRIOR / "freeze.json")
    require(summary["freeze"] == pin and summary["acceptance"]["passes"], "Wrong frozen reference")
    targets = {}
    for item in summary["historical"]:
        if item["recovered"]["corrected"]["packed"]:
            continue
        track = "convomem" if item["corpus"] == "convomem" else "conversational"
        targets.setdefault(track, set()).add((item["family"], item["variant"]))
    OUT.mkdir(parents=True, exist_ok=True)
    found = []
    for track, wanted in targets.items():
        for key, variant, *hist in histories(track, wanted, data, catalogue):
            found.append(
                inspect(
                    track, key, variant, hist, protocol, selection["calibration"]["individual"], dec
                )
            )
    require(len(found) == 5, "Historical miss inventory differs")
    write_json(OUT / "losses.json", {"iteration12": pin, "cases": found}, pretty=True)
    for row in found:
        print(
            row["variant"], row["first"]["hits"], row["packed"]["hits"], row["capacity"], flush=True
        )


if __name__ == "__main__":
    main()
