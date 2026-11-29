"""Resumable offline evidence-filter experiment on the frozen Set A traces."""

import argparse
import gzip
import json
from collections import Counter, defaultdict
from pathlib import Path
from time import perf_counter, process_time

import psutil

from .assembly import assemble_provenance
from .external import safe_output, write_json
from .external_data import opaque, pinned_file
from .iteration8 import digest, read
from .iteration8_checkpoint2 import ROOT as CHECKPOINT2
from .iteration8_checkpoint2 import TRACKS, adapt_synthetic, fixed, plans
from .iteration8_continue import arithmetic_representatives
from .iteration8_convomem import build as build_convo
from .iteration8_evidence_filter import VERSION, Rule, observe, retain
from .iteration8_existing import dialogue_batches
from .iteration8_population import families
from .iteration8_threshold_eval import BUDGET, Labels, packing_witness, source_cost, telemetry
from .iteration8_thresholds import VERSION as INITIAL
from .memory import Bundle, Expansion, Source, _serialize

ROOT = Path("outputs/iteration8/checkpoint3")
COMBINED = f"{INITIAL}-combined-graph"
RULES = tuple(
    Rule(feature, cutoff, replies)
    for feature, cutoffs in {
        "bm25": (0.1, 0.25, 0.5),
        "cosine": (0.1, 0.2, 0.3, 0.4),
        "near_best_cosine": (-0.4, -0.25, -0.15),
        "agreement": (2,),
        "coverage": (0.15, 0.30, 0.60),
        "either": (0.1, 0.2, 0.3),
    }.items()
    for cutoff in cutoffs
    for replies in (False, True)
)
SIGNALS = (
    "bm25",
    "cosine",
    "near_best_cosine",
    "agreement",
    "anchor",
    "direct",
    "coverage",
    "incoming",
    "reply",
)


def protocol_for(output, prior, signature):
    pilot = {key: list(cases) for key, cases in prior["calibration"].items()}
    by_component = defaultdict(list)
    for key, unit in prior["units"].items():
        if unit["fold"] == "dev" and unit["track"] != "synthetic":
            by_component[unit["track"], unit["cluster"]].extend((key, v) for v in unit["cases"])
    for rows in by_component.values():
        for key, variant in sorted(rows, key=lambda pair: opaque(VERSION, *pair))[:3]:
            pilot.setdefault(key, []).append(variant)
    protocol = {
        "version": VERSION,
        "population": "A",
        "checkpoint2_protocol": signature,
        "checkpoint2_criteria": digest(CHECKPOINT2 / "criteria.json"),
        "checkpoint2_report": digest(CHECKPOINT2 / "report.json"),
        "initial": COMBINED,
        "budget": BUDGET,
        "assembler": "provenance-v1",
        "pilot": pilot,
        "rules": [[r.feature, r.cutoff, r.replies] for r in RULES],
        "crowding": prior["crowding"],
        "selection": [
            "Score only designated grouped development cases. Do not change any frozen A fold.",
            "Prefer zero synthetic pre-packing group losses and zero broken "
            "annotated dependencies.",
            "Then minimize external pre-packing losses and newly lost packed groups on the pilot.",
            "Use witnessed packing recovery and explicit irrelevant reduction as tie breakers.",
            "Evaluate a nontrivial candidate even if all are disqualified. "
            "No freeze for adoption with severe loss.",
        ],
        "acceptance": [
            "Preserve all synthetic pre-packing groups and tested supporting exchanges.",
            "Compare exact newly omitted external annotation units and paired packed recall.",
            "Meaningful explicit irrelevant character reduction uses the matched 10% median "
            "criterion and grouped interval excluding zero.",
            "Five percentage points on strict no-memory is meaningful when paired recall "
            "is preserved.",
            "Apply the 250 MB target and 500 MB ceiling to the measured process footprint.",
        ],
    }
    return protocol, fixed(output / "protocol.json", protocol)


def histories(track, pending, data, catalogue):
    if track == "synthetic":
        for row, variants, build, _ in catalogue:
            key = row["id"]
            for variant in variants:
                if (key, variant) in pending:
                    yield key, variant, *adapt_synthetic(row, variant, build)
    elif track == "conversational":
        pins = [
            pinned_file("rumba", "rumba-en.jsonl"),
            pinned_file("lufy", "turns.jsonl"),
            pinned_file("lufy", "qa.jsonl"),
        ]
        if [pin for _, pin in pins] != data["conversation"]["pins"]:
            raise ValueError("Conversational source pins changed.")
        for dialogue in dialogue_batches(*(path for path, _ in pins), {key for key, _ in pending}):
            for case in dialogue.queries:
                if (dialogue.identity, case.question.id) in pending and case.status == "eligible":
                    sessions = dialogue.sessions if dialogue.dataset == "rumba" else None
                    yield (
                        dialogue.identity,
                        case.question.id,
                        dialogue.messages[: case.scope],
                        case.question,
                        Labels([[m] for m in sorted(case.gold)], sessions=sessions),
                    )
    else:
        plan = data["convomem"]
        assigned = defaultdict(list)
        for case in plan["assignments"]["A"]:
            if (case["key"], case["key"]) in pending:
                assigned[case["persona"], case["source"]].append(case)
        persona = None
        for (participant, source), cases in sorted(assigned.items()):
            if participant != persona:
                filler = Path(plan["filler"][participant])
                if digest(filler) != plan["files"][filler.as_posix()]:
                    raise ValueError("ConvoMem filler pin changed.")
                pool = read(filler)["evidence_items"][:8]
                fillers = [cv for row in pool for cv in row["conversations"] if cv["messages"]]
                persona = participant
            if digest(Path(source)) != plan["files"][source]:
                raise ValueError("ConvoMem source pin changed.")
            rows = read(Path(source))["evidence_items"]
            for case in cases:
                messages, question, groups = build_convo(case, rows[case["row"]], fillers)
                yield case["key"], case["key"], messages, question, Labels(groups)


def trace_pipeline(messages, trace):
    policy = trace["policies"][COMBINED]
    admitted = {int(seq): paths for seq, paths in policy["admission"].items()}
    sequences = set(admitted)
    sequences.update(link[1] for link in policy["links"])
    sources = {seq: Source(seq, messages[seq - 1]) for seq in sorted(sequences)}
    for seq, mid, conversation, reply, length, _ in trace["metadata"]:
        msg = messages[seq - 1]
        if (msg.id, msg.conversation_id, msg.reply_to, len(msg.text)) != (
            mid,
            conversation,
            reply,
            length,
        ):
            raise ValueError("Candidate metadata differs from original history.")
    links = defaultdict(list)
    incoming = Counter()
    for seed, target, reason, evidence in policy["links"]:
        links[seed].append(Expansion(sources[target], reason, evidence))
        incoming[target] += 1
    bundles = [Bundle(sources[seed], tuple(links[seed]), ()) for seed in admitted]
    return bundles, sources, admitted, incoming


def case_path(root, track, key, variant):
    return root / track / f"{opaque(key, variant)}.json"


def metrics(question, bundles, sources, labels):
    indexed = {source.message.id: source for source in sources.values()}
    shell = _serialize(question, {})[1]
    sizes = {key: source_cost(source.message) for key, source in indexed.items()}
    shell_octets = len(shell.encode("utf-8"))
    needed = set().union(*labels.groups)

    def measure(context):
        return len(shell) + sum(sizes[key][0] for key in context) + max(0, len(context) - 1)

    def summarize(ids):
        support = labels.support(indexed[key].message for key in ids)
        categories = defaultdict(lambda: [0, 0])
        for key in ids:
            identity = labels.sessions[key] if labels.sessions is not None else key
            category = "annotated_session_member" if labels.sessions is not None else "necessary"
            if identity not in needed:
                category = (
                    "irrelevant"
                    if key in labels.irrelevant
                    else "optional"
                    if key in labels.optional
                    else "unlabelled"
                )
            categories[category][0] += 1
            categories[category][1] += sizes[key][0]
        return {
            "hits": sorted(labels.hits(support)),
            "sources": len(ids),
            "chars": measure(ids),
            "bytes": shell_octets + sum(sizes[key][1] for key in ids) + max(0, len(ids) - 1),
            "classes": dict(categories),
            "broken_dependencies": [
                [child, parent]
                for child, parent in labels.dependencies
                if child in ids and parent not in ids
            ],
        }

    def evaluate(kept=None, *, decisions=None, witnesses=False, packing_time=None):
        retained = None if kept is None else {sources[seq].message.id for seq in kept}
        start, cpu = perf_counter(), process_time()
        assembly = assemble_provenance(
            question, bundles, BUDGET, measure=measure, retained=retained, decisions=decisions
        )
        if packing_time is not None:
            packing_time.update(telemetry(start, cpu))
        available = indexed.keys() if retained is None else retained
        packed_ids = {message.id for message in assembly.evidence}
        unbounded, packed = summarize(available), summarize(packed_ids)
        packed["omitted"] = len(assembly.omitted_ids)
        witness = []
        if witnesses and labels.irrelevant & packed_ids:
            limited = {key: indexed[key] for key in available}
            witness = [
                i
                for i in set(unbounded["hits"]) - set(packed["hits"])
                if packing_witness(question, limited, packed_ids, labels, i)
            ]
        return {"unrestricted": unbounded, "packed": packed, "witness": witness}, packed_ids

    return evaluate, sizes


def verify_unfiltered(result, packed_ids, frozen, trace, messages):
    for condition in ("unrestricted", "packed"):
        old = frozen[condition]
        new = result[condition]
        keys = ("hits", "chars", "bytes", "sources") + (
            ("omitted",) if condition == "packed" else ()
        )
        if any(old[key] != new[key] for key in keys):
            raise ValueError(f"Exact trace replay differs from Checkpoint 2 in {condition}.")
    if packed_ids != {messages[seq - 1].id for seq in trace["packed"]}:
        raise ValueError("Packed original-source identity differs from Checkpoint 2.")


def read_case(track, key, variant):
    path = case_path(CHECKPOINT2 / "principal", track, key, variant)
    old = read(path)
    blob = path.with_suffix(".json.gz")
    if digest(blob) != old["trace_sha256"] or old["censored"]:
        raise ValueError(f"Invalid Checkpoint 2 trace: {blob}")
    with gzip.open(blob, "rt", encoding="utf-8") as file:
        trace = json.load(file)
    trace["policies"] = {COMBINED: trace["policies"][COMBINED]}
    return old, trace


def diagnostics(variant, labels, sources, admitted, incoming, packed_ids, old, sizes, decisions):
    if variant != "similar-500":
        return None
    frozen = old["policies"][COMBINED]
    by_id = {source.message.id: seq for seq, source in sources.items()}
    priority = {mid: d for d in decisions for mid in d["group"]}
    gold = set().union(*labels.groups)
    return {
        "available_gold": sorted(gold & by_id.keys()),
        "excluded": {
            i: [
                {"id": mid, "decision": priority.get(mid)}
                for mid in labels.groups[int(i)]
                if mid in by_id
            ]
            for i in frozen["losses"]
        },
        "occupants": [
            {
                "id": mid,
                "sequence": by_id[mid],
                "paths": admitted.get(by_id[mid], {}),
                "incoming": incoming[by_id[mid]],
                "chars": sizes[mid][0],
                "decision": priority.get(mid),
            }
            for mid in sorted(labels.irrelevant & packed_ids, key=by_id.__getitem__)
        ],
    }


def case_work(mode, track, key, variant, messages, question, labels, rule):
    old, trace = read_case(track, key, variant)
    if len(messages) != old["history"]:
        raise ValueError("Reconstructed history length differs from Checkpoint 2.")
    bundles, sources, admitted, incoming = trace_pipeline(messages, trace)
    evaluate, sizes = metrics(question, bundles, sources, labels)
    start, cpu = perf_counter(), process_time()
    decisions = [] if mode == "opportunity" and variant == "similar-500" else None
    unfiltered, packed_ids = evaluate(decisions=decisions)
    verify_unfiltered(
        unfiltered, packed_ids, old["policies"][COMBINED], trace["policies"][COMBINED], messages
    )
    record = {
        "unfiltered": unfiltered,
        "history": len(messages),
        "gold_capacity_chars": old["gold_capacity_chars"],
        "groups": old["groups"],
        "comparison": old["baseline"],
        "initial_losses": old["policies"][COMBINED]["losses"],
        "paths": old["policies"][COMBINED]["admitted_by_path"],
        "assembly": telemetry(start, cpu),
    }
    if mode == "opportunity":
        chosen = {
            seq for seq, source in sources.items() if source.message.id not in labels.irrelevant
        }
        result = evaluate(chosen)[0] if len(chosen) < len(sources) else unfiltered
        record["oracle"] = result
        record["crowding"] = diagnostics(
            variant, labels, sources, admitted, incoming, packed_ids, old, sizes, decisions or []
        )
        return record

    start, cpu = perf_counter(), process_time()
    features = observe(
        question, sources, admitted, trace["bm25"], trace["semantic"], incoming, rule=rule
    )
    record["feature_cost"] = telemetry(start, cpu)
    if mode == "principal":
        start, cpu = perf_counter(), process_time()
        selected = retain(features, rule)
        record["filter_cost"] = telemetry(start, cpu)
        record["filtered"], _ = evaluate(selected, witnesses=True)
        affected = set()
        for condition in ("unrestricted", "packed"):
            affected.update(
                set(unfiltered[condition]["hits"]) ^ set(record["filtered"][condition]["hits"])
            )
        record["affected_annotation"] = {i: sorted(labels.groups[i]) for i in affected}
        record["filtered_nonseed"] = len(selected - admitted.keys())
        record["initial_nonseed"] = len(sources) - len(admitted)
        return record

    hist = {feature: Counter() for feature in SIGNALS}
    gold = set().union(*labels.groups)
    for seq, row in features.rows.items():
        mid = sources[seq].message.id
        sid = labels.sessions[mid] if labels.sessions is not None else mid
        category = (
            "annotated"
            if sid in gold
            else "irrelevant"
            if mid in labels.irrelevant
            else "optional"
            if mid in labels.optional
            else "unlabelled"
        )
        for feature in SIGNALS:
            hist[feature][f"{category}/{round(row[feature], 2)}"] += 1
    record["observations"] = hist
    record["rules"] = {test.name: evaluate(retain(features, test))[0] for test in RULES}
    return record


def run(output, mode, track, protocol, signature, prior, data, catalogue, limit, rule):
    work = output / mode
    representatives = arithmetic_representatives(families("A"))
    expected = {}
    for key, unit in prior["units"].items():
        if unit["track"] != track:
            continue
        variants = protocol["pilot"].get(key, ()) if mode == "probe" else unit["cases"]
        for variant in variants:
            path = case_path(work, track, key, variant)
            if path.exists():
                existing = read(path)
                if (existing["plan"], existing["family"], existing["variant"]) != (
                    signature,
                    key,
                    variant,
                ):
                    raise ValueError(f"Receipt does not match frozen plan: {path}")
                continue
            expected[key, variant] = path
    wall, cpu = perf_counter(), process_time()
    count = 0
    for key, variant, messages, question, labels in histories(track, expected, data, catalogue):
        start, case_cpu = perf_counter(), process_time()
        row = case_work(mode, track, key, variant, messages, question, labels, rule)
        unit = prior["units"][key]
        strict = (
            track == "synthetic"
            and not labels.groups
            and (key in representatives or not unit["stratum"].startswith("A:standalone-"))
        )
        row.update(
            plan=signature,
            family=key,
            variant=variant,
            strict=strict,
            elapsed=telemetry(start, case_cpu),
        )
        write_json(expected[key, variant], row)
        count += 1
        if count in (1, 10) or count % 100 == 0:
            print(f"{mode} {track}: {count} new receipts", flush=True)
        if limit and limit == count:
            break
    if count != min(limit or len(expected), len(expected)):
        raise ValueError("Reconstructed histories did not cover the expected work inventory.")
    mem = psutil.Process().memory_info()
    stats = telemetry(wall, cpu) | {
        "new": count,
        "peak_working_set": getattr(mem, "peak_wset", mem.rss),
        "end_working_set": mem.rss,
        "private_bytes": getattr(mem, "private", None),
    }
    if count:
        write_json(output / f"{mode}-{track}-resources.json", stats)
    print(json.dumps(stats))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "mode",
        choices=(
            "plan",
            "opportunity",
            "probe",
            "select",
            "principal",
            "report",
            "parity",
            "profile",
        ),
    )
    parser.add_argument("--track", choices=TRACKS, default="synthetic")
    parser.add_argument("--limit", type=int, default=0)
    args = parser.parse_args()
    if args.limit < 0:
        parser.error("Use a nonnegative limit.")
    output = safe_output(ROOT)
    prior, data, catalogue, signature = plans(CHECKPOINT2)
    protocol, plan = protocol_for(output, prior, signature)
    if args.mode == "plan":
        print(
            json.dumps(
                {
                    "plan": plan,
                    "cases": sum(len(unit["cases"]) for unit in prior["units"].values()),
                    "pilot": sum(map(len, protocol["pilot"].values())),
                }
            )
        )
        return
    if args.mode in ("select", "report", "parity", "profile"):
        from .iteration8_evidence_report import dispatch

        dispatch(output, args.mode, protocol, plan, prior, data, catalogue)
        return
    rule = None
    if args.mode == "principal":
        chosen = read(output / "selection.json")
        if chosen["plan"] != plan:
            raise ValueError("Selected diagnostic rule does not match the frozen experiment.")
        rule = Rule(*chosen["parameters"])
        plan = digest(output / "selection.json")
    run(output, args.mode, args.track, protocol, plan, prior, data, catalogue, args.limit, rule)


if __name__ == "__main__":
    main()
