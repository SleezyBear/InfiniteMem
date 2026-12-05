"""Replay lossless serialization using scoped Set A archives and authored fixtures."""

import json
from hashlib import sha256
from pathlib import Path
from time import perf_counter

import psutil
from iteration22_perf import check_ram, compression, parity
from iteration29_run import save
from iteration46_run import Review, delivery
from iteration47 import read_exact
from iteration53_wire import (
    CAP,
    Wire,
    compact,
    extension,
    payload_cost,
    prioritize_units,
    rehydrate,
)

from llm_memory_lab.iteration8 import digest, read
from llm_memory_lab.iteration8_checkpoint3 import histories
from llm_memory_lab.iteration8_runner import open_store
from llm_memory_lab.iteration8_threshold_eval import Labels
from llm_memory_lab.iteration9 import read_control
from llm_memory_lab.iteration9_scoring import original_channels
from llm_memory_lab.iteration10 import load_inputs, require
from llm_memory_lab.iteration13 import archive, pins
from llm_memory_lab.memory import Assembly, Bundle, Expansion, Source, _serialize
from llm_memory_lab.store import Message

OUT = Path("outputs/iteration53")
ROOT = OUT.parent
O41 = ROOT / "iteration41"
O45 = ROOT / "iteration45"
O47 = ROOT / "iteration47"
O52 = ROOT / "iteration52"
TOKENIZER = Path(".model-cache/minilm/tokenizer.json")


def key(case):
    return case["family"], case["variant"]


def q45_records():
    return (
        {k["id"]: k for k in read(O45 / "inputs.json")},
        {k["id"]: k for k in read(O45 / "case-results.json")["cases"]},
    )


def tokenizer():
    from tokenizers import Tokenizer

    expected = read(Path("src/llm_memory_lab/minilm.json"))["artifacts"]["tokenizer.json"]
    require(digest(TOKENIZER) == expected, "Tokenizer pin differs")
    model = Tokenizer.from_file(str(TOKENIZER))
    model.no_padding()
    model.no_truncation()
    return model


def labels_from(value):
    return Labels(
        value["groups"],
        frozenset(value["irrelevant"]),
        frozenset(value["optional"]),
        tuple(map(tuple, value["dependencies"])),
        value["sessions"],
    )


def historical_cases(roster):
    paths = [
        O41 / "expanded/convomem.json",
        O41 / "expanded/conversational.json",
        O41 / "review-cards.json",
        O41 / "retrieval-features.json",
    ]
    # The earlier dataset preparation explicitly left the final reserve unmaterialized.
    reserve = read(O41 / "completed/final-reserve.json")
    require(reserve["materialized_questions"] == 0, "Reserved questions exist in this release")
    registered = {key(r): r for r in roster}
    output = {}
    for path in paths[:2]:
        for row in read(path):
            k = key(row)
            require(k in registered, "Non-permitted natural history in archived replay source")
            output[k] = row
    features = read(paths[3])["cases"]
    targets = {
        r["case_id"]: r
        for r in map(
            json.loads,
            (O41 / "completed/case-targets.jsonl").read_bytes().splitlines(),
        )
    }
    evidence_sources = {}
    for row in read(ROOT / "iteration38/review-source.json")["cases"]:
        k = key(row)
        require(k in registered, "Unapproved Iteration 38 source row")
        session_map = (
            {m["id"]: m["conversation_id"] for m in row["turns"].values()}
            if row["session_labels"]
            else None
        )
        evidence_sources[k] = {
            "groups": row["groups"],
            "sessions": session_map,
            "optional": [],
            "dependencies": [],
            "irrelevant": [],
        }
    old_results = read(O45 / "analysis-source-evidence.json")
    for row in roster:
        i = row["iteration45_id"]
        if i is None or i not in old_results or not old_results[i]["groups"]:
            continue
        sources = old_results[i]
        if sources["unit"] == "message":
            evidence_sources.setdefault(
                key(row),
                {
                    "groups": [g["registered_units"] for g in sources["groups"]],
                    "sessions": None,
                    "optional": [],
                    "dependencies": [],
                    "irrelevant": [],
                },
            )
    for row in read(paths[2])["cases"]:
        k = row.get("family"), row.get("variant")
        if k not in evidence_sources or k in output:
            continue
        f = features[row["id"]]
        output[k] = {
            "question": row["question"],
            "turns": [row["turns"][str(i)] for i in range(1, len(row["turns"]) + 1)],
            "pool": f["pool"],
            "baseline": f["baseline_ids"],
            "bundles": [[b["seed"], b["expansions"]] for b in f["bundles"]],
            "evaluation_only": evidence_sources[k],
        }
    return output, targets


def archived_speakers(case, outputs, archived_pins, pool):
    case_id = case["id"]
    if case_id not in archived_pins:
        return {}, {}
    row = read_exact(O52 / "cases", case_id, archived_pins)
    speakers = {}
    archived_ids = set(row["arms"]["A"]["original_ids"])
    names = row["details"]["B"]["names"]
    owners = {c: v["user"] for c, v in names.items() if "user" in v}
    for key in archived_ids & pool.keys():
        msg = pool[key].message
        name = names.get(msg.conversation_id, {}).get(msg.role)
        if name:
            speakers[key] = name
    # Identifiers and names are taken only from source-verified records in Iteration 52.
    return speakers, owners


def result(wire, selected, attributed, labels, review, proxy, elapsed):
    start = perf_counter()
    doc, sidecar = wire.render(selected, attributed)
    payload = compact(doc)
    require(
        wire.measure(selected, attributed) == (len(payload), len(payload.encode())),
        "Compact measure differs from delivered payload",
    )
    delivered = rehydrate(doc, sidecar)
    require(
        delivered == [wire.pool[key].message for key in sorted(selected, key=wire.aliases.get)],
        "Lossless verification failed",
    )
    output = delivery(
        Assembly(delivered, payload, len(payload), len(payload.encode()), [], False, []),
        labels,
        review,
    )
    output["original_text_chars"] = sum(len(m.text) for m in delivered)
    output["serialization_chars"] = output["chars"] - output["original_text_chars"]
    output["attribution"] = doc.get("verified_speakers_by_turn", {})
    output["attributed_turns"] = sum(map(len, output["attribution"].values()))
    aliases = {alias: name for name, turns in output["attribution"].items() for alias in turns}
    require(
        all(
            wire.verified[key] == aliases[wire.aliases[key]]
            for key in selected
            if wire.aliases[key] in aliases
        ),
        "Unverified attribution entered the prompt",
    )
    output["reply_breaks"] = sorted(
        [m.id, m.reply_to] for m in delivered if m.reply_to and m.reply_to not in selected
    )
    output["utf8_bytes"] = len(payload.encode())
    output["trace_map_bytes"] = len(compact(sidecar).encode())
    output["payload_sha256"] = sha256(payload.encode()).hexdigest()
    output["serialize_verify_ms"] = (perf_counter() - start) * 1000
    output["selection_ms"] = elapsed
    output["minilm_wire_tokens"] = len(proxy.encode(payload, add_special_tokens=False).ids)
    return output


def evaluate(
    case,
    messages,
    question,
    labels,
    bundles,
    pool,
    baseline,
    review,
    archived,
    provenance,
    model,
    retrieval_ms,
):
    require(
        [m.id for m in baseline.evidence] == archived["original_ids"]
        and baseline.characters == archived["chars"],
        "Archive Compression parity differs",
    )
    fixed = set(archived["original_ids"])
    speakers, owners = provenance
    start = perf_counter()
    wire = Wire(question, pool, speakers)
    init_ms = (perf_counter() - start) * 1000
    rows = {}
    old = delivery(baseline, labels, review)
    old["breaks_stock"] = old["broken"]
    old["reply_breaks"] = sorted(
        [m.id, m.reply_to] for m in baseline.evidence if m.reply_to and m.reply_to not in fixed
    )
    partition = payload_cost(question, {k: pool[k] for k in fixed})
    old["original_text_chars"] = partition["original_text"]
    old["serialization_chars"] = baseline.characters - old["original_text_chars"]
    old["minilm_wire_tokens"] = len(
        model.encode(baseline.context_json, add_special_tokens=False).ids
    )
    old["utf8_bytes"] = len(baseline.context_json.encode())
    old["attributed_turns"] = 0
    rows["A"] = old
    for name in ("B", "C", "D", "E"):
        start = perf_counter()
        attributed = name in ("D", "E") and wire.fits(fixed, True)
        selected, units = fixed, []
        if name == "E":
            selected, units = prioritize_units(wire, fixed, speakers, owners, attributed)
        if name != "B":
            selected = extension(wire, bundles, selected, attributed)
        elapsed = (perf_counter() - start) * 1000
        if not wire.fits(selected, attributed):
            rows[name] = old | {
                "compact_exceeds_allowance": True,
                "selection_ms": elapsed,
                "attribution": {},
            }
            continue
        chosen = result(wire, selected, attributed, labels, review, model, elapsed)
        require(fixed <= selected <= pool.keys(), "Compact extension lost or introduced sources")
        chosen["unit_additions"] = units
        rows[name] = chosen
    check_ram()
    used = set().union(*(set(v["original_ids"]) for v in rows.values()))
    missed = set(review["direct"]) & pool.keys() - fixed
    return case | {
        "question": question.text,
        "labels": len(labels.groups),
        "history_messages": len(messages),
        "candidate_count": len(pool),
        "retrieval_replay_ms": retrieval_ms,
        "wire_init_ms": init_ms,
        "partition": partition,
        "arms": rows,
        "missing_original_fit": {k: wire.fits(fixed | {k}) for k in sorted(missed)},
        "examples": {m.id: m.text for m in messages if m.id in (missed | (used - fixed))},
    }


def run(phase):
    OUT.mkdir(exist_ok=True)
    registry, data, catalogue, previous, selection = load_inputs()
    plan = read(O52 / "protocol.json")["case_roster"]
    reserve = set(read(O41 / "completed/final-reserve.json")["components"]["set_a_components"])
    for row in plan:
        reg = registry["units"][row["family"]]
        require(
            reg["cluster"] == row["cluster"]
            and row["cluster"] not in reserve
            and row["variant"] in reg["cases"],
            "Non-permitted roster case",
        )
    natural, review_targets = historical_cases(plan)
    p47 = read(O47 / "summary.json")["case_receipts"]
    p52 = read(O52 / "summary.json")["receipt_sha256"]
    sources = [
        O52 / "protocol.json",
        O47 / "summary.json",
        O52 / "summary.json",
        O41 / "expanded/convomem.json",
        O41 / "expanded/conversational.json",
        O41 / "review-cards.json",
        O41 / "retrieval-features.json",
        O41 / "completed/case-targets.jsonl",
        O41 / "completed/final-reserve.json",
        O45 / "inputs.json",
        O45 / "analysis-source-evidence.json",
        ROOT / "iteration38/review-source.json",
        O45 / "case-results.json",
        TOKENIZER,
        Path("scripts/iteration53.py"),
        Path("scripts/iteration53_wire.py"),
    ]
    panel = {
        "cap": CAP,
        "sources": {p.as_posix(): digest(p) for p in sources},
        "available_natural": [list(k) for k in sorted(natural)],
        "registered": len(plan),
        "restricted_release_files_opened": 0,
        "expansion_rule": "Preserve every A original, zero new measured dependency breaks, "
        "recover evidence; retain all observed costs and irrelevance changes.",
    }
    file = OUT / ("protocol.json" if phase == "natural" else "synthetic-protocol.json")
    if phase == "synthetic":
        prior_protocol = OUT / "protocol.json"
        require(
            read(OUT / "natural-complete.json")["protocol"] == digest(prior_protocol),
            "Natural pilot did not complete",
        )
        panel["natural_pilot_protocol"] = digest(prior_protocol)
        prior = read(prior_protocol)["sources"]["scripts/iteration53.py"]
        require(
            digest(OUT / "runner-natural-frozen.py") == prior,
            "Natural pilot's runner differs from frozen copy",
        )
        natural.clear()
    if file.is_file():
        frozen = read(file)
        runner = Path("scripts/iteration53.py").as_posix()
        old_hash = frozen["sources"][runner]
        new_hash = panel["sources"][runner]
        if old_hash != new_hash:
            frozen_runner = OUT / f"runner-{phase}-frozen.py"
            require(digest(frozen_runner) == old_hash, "Frozen replay runner differs")
            panel["sources"][runner] = old_hash
        require(frozen == panel, "Iteration 53 protocol changed")
    else:
        save(file, panel)
    pin = digest(file)
    model = tokenizer()
    actual = Review()
    ancestry, _ = pins()
    calibration = selection["calibration"]["individual"]
    dest = OUT / "cases"
    dest.mkdir(exist_ok=True)
    count = 0

    targets_by_key = {key(t): t for t in review_targets.values()}

    def one(case, messages, question, labels, bundles, pool, artifact, timing):
        nonlocal count
        prior = read_exact(O47 / "cases", case["id"], p47)
        expected = prior["outcomes"]["compression"]
        require(len(pool) == prior["pool_count"], "Archived pool count differs")
        baseline = artifact
        notes = actual.get(case, messages, labels)
        target = targets_by_key.get(key(case))
        if target:
            for mid, item in target["source_labels"].items():
                bucket = {
                    "essential_support": "support",
                    "useful_background": "background",
                    "irrelevant": "irrelevant",
                    "essential": "direct",
                }.get(item["label"])
                if bucket:
                    notes[bucket].add(mid)
            notes["dependencies"].update(map(tuple, target["reviewed_dependencies"]))
        provenance = archived_speakers(case, baseline, p52, pool)
        receipt = evaluate(
            case,
            messages,
            question,
            labels,
            bundles,
            pool,
            baseline,
            notes,
            expected,
            provenance,
            model,
            timing,
        )
        receipt["process_peak_bytes"] = psutil.Process().memory_info().peak_wset
        save(dest / f"{case['id']}.json", receipt | {"protocol": pin})
        count += 1
        if count % 100 == 0:
            print(f"Iteration 53 {phase}: saved {count} cases", flush=True)

    selected = [
        c
        for c in plan
        if (
            key(c) in natural and c["track"] != "synthetic"
            if phase == "natural"
            else c["track"] == "synthetic"
        )
    ]
    pending = {}
    for c in selected:
        path = dest / f"{c['id']}.json"
        if path.exists():
            require(read(path)["protocol"] == pin, "Resume receipt differs")
        else:
            pending[key(c)] = c
    if phase == "natural":
        for k, c in pending.items():
            start = perf_counter()
            source = natural[k]
            messages = [Message(**m) for m in source["turns"]]
            question = Message(**source["question"])
            pool = {m.id: Source(i, m) for i, m in enumerate(messages, 1) if m.id in source["pool"]}
            require(
                all(pool[k].sequence == v["sequence"] for k, v in source["pool"].items()),
                "Archived source sequence differs",
            )
            bundles = [
                Bundle(pool[seed], tuple(Expansion(pool[k], why) for k, why in edges), ())
                for seed, edges in source["bundles"]
            ]
            evidence, payload = _serialize(question, {k: pool[k] for k in source["baseline"]})
            baseline = Assembly(
                evidence, payload, len(payload), len(payload.encode()), [], False, []
            )
            labels = labels_from(source["evaluation_only"])
            one(
                c,
                messages,
                question,
                labels,
                bundles,
                pool,
                baseline,
                (perf_counter() - start) * 1000,
            )
    elif pending:
        for fam, var, messages, question, labels in histories(
            "synthetic", set(pending), data, catalogue
        ):
            case = pending.pop((fam, var))
            start = perf_counter()
            _, trace = read_control("synthetic", fam, var, previous["prior_criteria"])
            with open_store(OUT, None, len(messages)) as store:
                store.ingest(messages)
                with store.snapshot() as db:
                    bundles, pool, _ = compression(
                        db, question, original_channels(trace), calibration
                    )
            reference = archive("synthetic", fam, var, ancestry)
            baseline = parity(bundles, pool, reference, question, labels)
            one(
                case,
                messages,
                question,
                labels,
                bundles,
                pool,
                baseline,
                (perf_counter() - start) * 1000,
            )
        require(not pending, "Incomplete authored fixture scope")
    save(OUT / f"{phase}-complete.json", {"protocol": pin, "cases": len(selected)})
    print(f"Iteration 53 {phase}: verified {len(selected)} cases", flush=True)


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument("phase", choices=["natural", "synthetic"])
    run(parser.parse_args().phase)
