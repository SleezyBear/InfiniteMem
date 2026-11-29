"""Offline Set A enumeration, development sweep, and frozen threshold replay."""

import argparse
import gzip
import json
from collections import Counter, defaultdict
from pathlib import Path
from time import perf_counter, process_time

import psutil

from .external import safe_output, write_json
from .external_data import opaque, pinned_file
from .iteration8 import digest, instances, load_scenarios, materialize, read
from .iteration8_continue import PREVIOUS, SEED, serial_hash
from .iteration8_continue import ROOT as FROZEN
from .iteration8_convomem import build as build_convo
from .iteration8_existing import dialogue_batches
from .iteration8_population import families, generated_history, variants
from .iteration8_runner import BatchEncoder, CachedModelBatches, config_manifest, open_store
from .iteration8_standalone import generate
from .iteration8_threshold_eval import (
    Labels,
    evaluate_policies,
    path_measurements,
    select_criteria,
    source_cost,
    telemetry,
)
from .iteration8_thresholds import GRID, POLICIES, VERSION, enumerate_candidates

ROOT = Path("outputs/iteration8/checkpoint2")
TRACKS = ("synthetic", "conversational", "convomem")
CROWDING = {
    "avoidable_packing": "Gold fits, group is in the prepack set, and a labelled exchange fits",
    "unnecessary_activation": "Nonempty evidence in a strict no-memory family",
    "irrelevant_growth": "At least 10% paired median rise in explicitly irrelevant characters",
    "association_growth": "Unique nonseed expansion exceeds seed count and adds irrelevant text",
    "saturation": "At least one available source is omitted by the 6000-character assembly",
    "context_difference": "At least 10% paired median growth in total characters",
    "replication": "Matched families and grouped 95% interval excluding zero",
    "no_memory_material_change": "5 percentage points paired activation difference",
}


def fixed(path, data):
    data = json.loads(json.dumps(data))
    if path.exists():
        if read(path) != data:
            raise ValueError(f"Frozen experiment changed: {path}")
    else:
        write_json(path, data, pretty=True)
    return digest(path)


def rank(value):
    return opaque(VERSION, value)


def synthetic_rows():
    for row in load_scenarios():
        if row["p"] == "A":
            yield row, list(instances(row)), materialize, "starter"
    for row in families("A"):
        yield row, list(variants(row)), generated_history, "synthetic"
    for row in generate("A"):
        yield row, ["base"], materialize, "standalone"


def plans(root):
    input_paths = {
        "synthetic": FROZEN / "synthetic-amendment.json",
        "starter": PREVIOUS / "synthetic-plan.json",
        "standalone": FROZEN / "standalone-amendment.json",
        "conversation": PREVIOUS / "conversational/external-plan.json",
        "convomem": FROZEN / "convomem-amendment.json",
        "closure": FROZEN / "final-receipt-audit.json",
    }
    data = {key: read(path) for key, path in input_paths.items()}
    if data["closure"]["missing"] or data["closure"]["sealing"]["verified_ciphertexts"] != 5406:
        raise ValueError("Checkpoint 1 must have complete verified receipts.")
    for key, plan in data.items():
        if key in {"synthetic", "standalone", "convomem"} and plan["policies"] != config_manifest():
            raise ValueError(f"Baseline policies differ in {key}.")
    catalogue = list(synthetic_rows())
    domains = sorted(
        {row["domain"] for row, _, _, kind in catalogue if kind == "synthetic"}, key=rank
    )
    held_out = set(domains[::5])
    units = {}
    calibration = defaultdict(list)
    for row, cases, _, kind in catalogue:
        key = row["id"]
        if kind == "synthetic":
            released = data[kind]["append"][key]
            if (released["set"], released["instances"], released["spec_sha256"]) != (
                "A",
                cases,
                serial_hash(row),
            ):
                raise ValueError("Synthetic definitions differ from the frozen plan.")
        elif kind == "starter":
            assert data[kind]["families"][key]["set"] == "A"
            assert data[kind]["families"][key]["instances"] == cases
        else:
            assert data[kind]["families"]["A"][key] == serial_hash(row)
        cluster = f"domain/{row['domain']}" if kind == "synthetic" else f"{kind}/{key}"
        validation = (
            row.get("domain") in held_out
            if kind == "synthetic"
            else (kind == "standalone" and int(rank(key), 16) % 5 == 0)
        )
        stratum = row.get("archetype", "starter")
        units[key] = {
            "track": "synthetic",
            "cluster": cluster,
            "fold": "validation" if validation else "dev",
            "stratum": stratum,
            "cases": cases,
            "tags": row.get("tags", []),
        }
        if not validation:
            calibration[stratum].append(key)
    pilot = {}
    for stratum, keys in calibration.items():
        for index, key in enumerate(sorted(keys, key=rank)[:16]):
            planned = units[key]["cases"]
            sample = ["base"]
            if index < 8:
                sample += [
                    name
                    for name in planned
                    if name
                    in {"paraphrase-0", "similar-10", "similar-500", "unrelated-500", "growth-2500"}
                ]
            if index == 0 and "growth-25000" in planned:
                sample.append("growth-25000")
            pilot[key] = sample
    for identity, row in data["conversation"]["assignments"].items():
        if row["set"] != "A":
            continue
        units[identity] = {
            "track": "conversational",
            "stratum": row["source"],
            "fold": "validation" if int(rank(row["component"]), 16) % 5 == 0 else "dev",
            "cluster": row["component"],
            "cases": [key for key, status in row["questions"].items() if status == "eligible"],
        }
    for row in data["convomem"]["assignments"]["A"]:
        units[row["key"]] = {
            "track": "convomem",
            "stratum": row["category"],
            "fold": "validation" if int(rank(row["component"]), 16) % 5 == 0 else "dev",
            "cluster": row["component"],
            "cases": [row["key"]],
        }
    counts = Counter()
    for item in units.values():
        counts[item["track"]] += len(item["cases"])
    if counts != {"synthetic": 4699, "conversational": 891, "convomem": 500}:
        raise ValueError(f"Set A counts differ: {counts}.")
    protocol = {
        "version": VERSION,
        "population": "A",
        "source_pins": {key: digest(path) for key, path in input_paths.items()},
        "baseline": config_manifest(),
        "policies": POLICIES,
        "grid": GRID,
        "crowding": CROWDING,
        "units": units,
        "calibration": pilot,
        "synthetic_validation_domains": sorted(held_out),
        "selection": "Minimize lost per-case groups vs grid origin, then volume on dev only.",
        "conditional_analysis": (
            "Paired bootstrap by cluster within corpus; no outcomes from Set B."
        ),
    }
    signature = fixed(root / "protocol.json", protocol)
    return protocol, data, catalogue, signature


def adapt_synthetic(row, variant, build):
    history, question, groups, irrelevant, optional, deps = build(row, variant)
    labels = Labels(
        [g["any_of"] for g in groups],
        frozenset(irrelevant),
        frozenset(optional),
        tuple(deps.items()),
    )
    return history, question, labels


def compact_baselines(item, legacy=False):
    records = {}
    for name, record in item["policies"].items():
        records[name] = {}
        for assembler in ("provenance-v1", "whole-bundle"):
            if legacy:
                state = record["assembly"][assembler]
                missing = [int(g["id"]) for g in state["quality"]["missing_groups"]]
            else:
                state = record["packing"][assembler]
                missing = state["missing_groups"]
            records[name][assembler] = {
                "missing": missing,
                "chars": state["chars"],
                "sources": state["sources"],
            }
    return records


def synthetic_baseline(row, kind, variant):
    if kind == "starter":
        return compact_baselines(
            read(PREVIOUS / "synthetic" / row["id"] / f"{variant}.json"), legacy=True
        )
    key = row["id"] if kind == "standalone" else opaque(SEED, row["id"], variant)
    return compact_baselines(read(FROZEN / "discovery" / kind / f"{key}.json")["records"][key])


def evaluate_question(store, messages, question, labels, criteria):
    start, cpu = perf_counter(), process_time()
    with store.snapshot() as db:
        candidates = enumerate_candidates(store, db, question)
        score_cost = telemetry(start, cpu)
        path_data, grid, found = path_measurements(candidates, messages, labels)
        row = {
            "groups": len(labels.groups),
            "distributions": path_data,
            "grid": grid,
            "history": len(messages),
            "enumerated": {p: len(ids) for p, ids in found.items()},
            "candidate_ms": candidates.milliseconds,
            "candidate_cost": score_cost,
            "censored": list(candidates.censored),
        }
        detail = None
        if criteria is not None:
            outcome, detail, feasible, admission_ms = evaluate_policies(
                db, question, messages, labels, candidates, found, criteria
            )
            row.update(policies=outcome, gold_capacity_chars=feasible, admission_ms=admission_ms)
            # Trace sequences refer to the pinned original source order. Text
            # and evaluation annotations need no copies in this artifact.
            detail = {
                "policies": detail,
                "bm25": candidates.bm25,
                "anchors": candidates.anchors,
                "semantic": candidates.semantic,
            }
            referenced = {seq for seq, _ in candidates.bm25}
            referenced.update(-seq for _, seq, _, _ in candidates.semantic)
            referenced.update(seq for _, rows in candidates.anchors for seq, _, _ in rows)
            detail["metadata"] = [
                (
                    seq,
                    messages[seq - 1].id,
                    messages[seq - 1].conversation_id,
                    messages[seq - 1].reply_to,
                    len(messages[seq - 1].text),
                    source_cost(messages[seq - 1])[0],
                )
                for seq in sorted(referenced)
            ]
    row.update(telemetry(start, cpu))
    return row, detail


class Run:
    def __init__(self, root, signature, criteria=None):
        self.root = root
        self.signature = signature
        self.criteria = criteria
        self.encoder = BatchEncoder(CachedModelBatches(), capacity=128)
        self.completed = 0

    def path(self, track, family, variant):
        stage = "sweep" if self.criteria is None else "principal"
        return self.root / stage / track / f"{opaque(family, variant)}.json"

    def pending(self, track, family, variant):
        path = self.path(track, family, variant)
        if not path.exists():
            return True
        row = read(path)
        if (row["signature"], row["family"], row["variant"]) != (self.signature, family, variant):
            raise ValueError(f"Incompatible receipt {path}.")
        if self.criteria is not None:
            trace = path.with_suffix(".json.gz")
            if not trace.exists() or digest(trace) != row["trace_sha256"]:
                raise ValueError(f"Principal trace missing or changed: {trace}")
        return False

    def save(self, path, row, detail, family, variant, prep):
        row.update(signature=self.signature, family=family, variant=variant, preparation=prep)
        if detail is not None:
            path.parent.mkdir(parents=True, exist_ok=True)
            trace = path.with_suffix(".json.gz")
            temporary = trace.with_suffix(".partial")
            with gzip.open(temporary, "wt", encoding="utf-8", compresslevel=1) as file:
                json.dump(detail, file, ensure_ascii=False, separators=(",", ":"))
            temporary.replace(trace)
            row["trace_sha256"] = digest(trace)
            row["trace_bytes"] = trace.stat().st_size
        write_json(path, row)
        self.completed += 1
        if self.completed in (1, 10) or self.completed % 50 == 0:
            print(f"{self.completed} new cases checkpointed", flush=True)

    def single(self, track, key, variant, messages, question, labels, baseline=None):
        start, cpu = perf_counter(), process_time()
        with open_store(self.root, self.encoder, len(messages)) as store:
            store.ingest(messages)
            prep = telemetry(start, cpu)
            row, detail = evaluate_question(store, messages, question, labels, self.criteria)
        if baseline is not None:
            row["baseline"] = baseline
        self.save(self.path(track, key, variant), row, detail, key, variant, prep)


def run_synthetic(run, protocol, catalogue, limit):
    for row, cases, build, kind in catalogue:
        key = row["id"]
        if run.criteria is None:
            cases = protocol["calibration"].get(key, ())
        for variant in cases:
            if limit and run.completed >= limit:
                return
            if run.pending("synthetic", key, variant):
                history, question, labels = adapt_synthetic(row, variant, build)
                baseline = synthetic_baseline(row, kind, variant) if run.criteria else None
                run.single("synthetic", key, variant, history, question, labels, baseline)


def run_conversations(run, data, limit):
    plan = data["conversation"]
    pending = {
        key
        for key, unit in plan["assignments"].items()
        if unit["set"] == "A"
        and any(
            run.pending("conversational", key, q)
            for q, status in unit["questions"].items()
            if status == "eligible"
        )
    }
    if not pending:
        return
    local = [
        pinned_file("rumba", "rumba-en.jsonl"),
        pinned_file("lufy", "turns.jsonl"),
        pinned_file("lufy", "qa.jsonl"),
    ]
    if [pin for _, pin in local] != plan["pins"]:
        raise ValueError("Conversational input differs from frozen releases.")
    for dialogue in dialogue_batches(*(path for path, _ in local), pending):
        key = dialogue.identity
        baseline = read(FROZEN / "discovery/conversational" / f"{key}.json")["records"]
        lexical = read(PREVIOUS / "conversational/external" / dialogue.dataset / f"{key}.json")
        cases = {case.question.id: case for case in dialogue.queries if case.status == "eligible"}
        expected = {
            q for q, status in plan["assignments"][key]["questions"].items() if status == "eligible"
        }
        if cases.keys() != expected or baseline.keys() != expected:
            raise ValueError("Conversational question inventory differs.")
        cursor = 0
        start, cpu = perf_counter(), process_time()
        with open_store(run.root, run.encoder, len(dialogue.messages)) as store:
            for q, case in sorted(cases.items(), key=lambda item: item[1].scope):
                if limit and run.completed >= limit:
                    return
                messages = dialogue.messages[: case.scope]
                if case.scope > cursor:
                    store.ingest(messages[cursor:])
                    cursor = case.scope
                if not run.pending("conversational", key, q):
                    start, cpu = perf_counter(), process_time()
                    continue
                prep = telemetry(start, cpu)
                labels = Labels(
                    [[s] for s in sorted(case.gold)],
                    sessions=dialogue.sessions if dialogue.dataset == "rumba" else None,
                )
                row, detail = evaluate_question(
                    store, messages, case.question, labels, run.criteria
                )
                row["baseline"] = compact_baselines(baseline[q])
                for name, record in lexical["questions"][q].items():
                    row["baseline"][name] = {
                        mode: {"hit_count": m["hit"], "chars": m["chars"], "sources": m["sources"]}
                        for mode, m in record["assembly"].items()
                    }
                run.save(run.path("conversational", key, q), row, detail, key, q, prep)
                start, cpu = perf_counter(), process_time()


def run_convomem(run, data, limit):
    plan = data["convomem"]
    paths = defaultdict(list)
    for case in plan["assignments"]["A"]:
        if run.pending("convomem", case["key"], case["key"]):
            paths[case["persona"], case["source"]].append(case)
    current = None
    for (persona, source), cases in sorted(paths.items()):
        if current != persona:
            filler_path = Path(plan["filler"][persona])
            if digest(filler_path) != plan["files"][filler_path.as_posix()]:
                raise ValueError("ConvoMem filler pin changed.")
            pool = read(filler_path)["evidence_items"][:8]
            fillers = [cv for row in pool for cv in row["conversations"] if cv["messages"]]
            current = persona
        if digest(Path(source)) != plan["files"][source]:
            raise ValueError("ConvoMem source pin changed.")
        records = read(Path(source))["evidence_items"]
        for case in cases:
            if limit and run.completed >= limit:
                return
            key = case["key"]
            messages, question, groups = build_convo(case, records[case["row"]], fillers)
            baseline = read(FROZEN / "discovery/convomem" / f"{key}.json")["records"][key]
            run.single(
                "convomem",
                key,
                key,
                messages,
                question,
                Labels(groups),
                compact_baselines(baseline),
            )


def freeze(root, protocol, protocol_hash):
    rows = []
    pins = {}
    for key, variants_ in protocol["calibration"].items():
        if protocol["units"][key]["fold"] != "dev":
            raise ValueError("A held-out observation entered calibration.")
        for variant in variants_:
            path = root / "sweep/synthetic" / f"{opaque(key, variant)}.json"
            row = read(path)
            if row["signature"] != protocol_hash or row["censored"]:
                raise ValueError("Calibration evidence is incompatible or censored.")
            rows.append(row)
            pins[path.name] = digest(path)
    criteria, grid_results = select_criteria(rows)
    value = {
        "protocol": protocol_hash,
        "development_cases": len(rows),
        "criteria": criteria,
        "sweep": grid_results,
        "input_pins": pins,
    }
    fixed(root / "criteria.json", value)
    print(json.dumps(value | {"input_pins": len(pins)}, indent=2))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "mode", choices=("plan", "sweep", "freeze", "principal", "reconcile", "report")
    )
    parser.add_argument("--output", type=Path, default=ROOT)
    parser.add_argument("--track", choices=TRACKS, default="synthetic")
    parser.add_argument("--limit", type=int, default=0)
    args = parser.parse_args()
    if args.limit < 0:
        parser.error("Limit must be nonnegative.")
    root = safe_output(args.output)
    if root.is_relative_to(FROZEN.resolve()) or root.is_relative_to(PREVIOUS.resolve()):
        raise ValueError("Use a Checkpoint 2 output directory outside the frozen trees.")
    protocol, data, catalogue, signature = plans(root)
    if args.mode == "plan":
        print(
            json.dumps(
                {
                    "units": len(protocol["units"]),
                    "sha256": signature,
                    "cases": sum(len(u["cases"]) for u in protocol["units"].values()),
                    "development_sweep": sum(map(len, protocol["calibration"].values())),
                }
            )
        )
        return
    if args.mode == "report":
        from .iteration8_threshold_report import report

        report(root, protocol)
        return
    if args.mode == "freeze":
        freeze(root, protocol, signature)
        return
    if args.mode == "reconcile":
        from .iteration8_lexical_diagnostics import reconcile

        reconcile(root, data["conversation"])
        return
    if args.mode == "sweep" and args.track != "synthetic":
        parser.error("The development sweep uses only its preregistered synthetic cases.")
    criteria = None
    if args.mode == "principal":
        path = root / "criteria.json"
        frozen = read(path)
        if frozen["protocol"] != signature:
            raise ValueError("Admission rules do not match the frozen protocol.")
        criteria, signature = frozen["criteria"], digest(path)
    run = Run(root, signature, criteria)
    start, cpu = perf_counter(), process_time()
    if args.track == "synthetic":
        run_synthetic(run, protocol, catalogue, args.limit)
    elif args.track == "conversational":
        run_conversations(run, data, args.limit)
    else:
        run_convomem(run, data, args.limit)
    mem = psutil.Process().memory_info()
    metrics = telemetry(start, cpu) | {
        "new_cases": run.completed,
        "peak_working_set_bytes": getattr(mem, "peak_wset", mem.rss),
        "working_set_bytes": mem.rss,
        "private_bytes": getattr(mem, "private", None),
    }
    write_json(root / f"{args.mode}-{args.track}-resources.json", metrics)
    print(json.dumps(metrics))


if __name__ == "__main__":
    main()
