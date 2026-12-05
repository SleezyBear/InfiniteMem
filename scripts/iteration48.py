"""Run the frozen extractive selection comparison on permitted Set A cases."""

import argparse
import msvcrt
from collections import Counter, defaultdict
from contextlib import contextmanager
from dataclasses import asdict
from hashlib import sha256
from importlib.metadata import version
from pathlib import Path
from time import perf_counter

from iteration22_perf import check_ram, compression, exchanges, parity, peak, rss, timed
from iteration29_run import encode, save, sha
from iteration46_run import Review, delivery
from iteration47 import CAP, read_exact
from iteration47 import freeze as previous_freeze
from iteration47_selection import reply_units
from iteration48_model import Extractor, verified_model
from iteration48_select import complementary, independent, mapped_offers, passage

from llm_memory_lab.iteration8 import digest, read
from llm_memory_lab.iteration8_checkpoint3 import histories
from llm_memory_lab.iteration8_runner import open_store
from llm_memory_lab.iteration9 import read_control
from llm_memory_lab.iteration9_scoring import original_channels
from llm_memory_lab.iteration10 import load_inputs, require
from llm_memory_lab.iteration13 import archive, pins

OUT = Path("outputs/iteration48")
PREVIOUS = OUT.parent / "iteration47"
PAST = OUT.parent / "iteration46"
ARMS = (
    "compression",
    "independent-message",
    "independent-exchange",
    "complementary-message",
    "complementary-exchange",
)
INPUTS = (
    "scripts/iteration48.py",
    "scripts/iteration48_model.py",
    "scripts/iteration48_select.py",
    "outputs/iteration47/protocol.json",
    "outputs/iteration47/summary.json",
    "outputs/iteration46/protocol.json",
    "outputs/iteration38/roster.json",
    "outputs/iteration38/rubric.json",
    "requirements.lock",
    "requirements-semantic.lock",
)


@contextmanager
def exclusively():
    with (OUT / "runner.lock").open("a+b") as stream:
        stream.seek(0)
        try:
            msvcrt.locking(stream.fileno(), msvcrt.LK_NBLCK, 1)
        except OSError as error:
            raise ValueError("An Iteration 48 worker already holds the runner lock") from error
        try:
            yield
        finally:
            stream.seek(0)
            msvcrt.locking(stream.fileno(), msvcrt.LK_UNLCK, 1)


def ordering(key):
    return sha256(encode(["iteration48", key])).hexdigest()


def roster(cases, old):
    reviewed = {
        (row["family"], row["variant"])
        for row in read(OUT.parent / "iteration38/roster.json")["cases"]
    }
    controls = {
        row["id"]
        for row in read(PAST / "protocol.json")["cases"]
        if row["role"] in ("authored_control", "authored_stress")
    }
    picked = {
        r["id"]: "previously_reviewed" if (r["family"], r["variant"]) in reviewed else "control"
        for r in cases
        if (r["family"], r["variant"]) in reviewed or r["id"] in controls
    }
    touched = {r["cluster"] for r in cases if r["id"] in picked}
    cohorts = defaultdict(list)
    for case in cases:
        if case["cluster"] in touched:
            continue
        corpus = case["corpus"]
        if corpus == "synthetic":
            if case["strict"]:
                cohorts[(case["fold"], corpus, "strict")].append(case)
        else:
            cohorts[(case["fold"], corpus, case["category"])].append(case)
    for (fold, corpus, category), group in sorted(cohorts.items()):
        # Sampling quotas govern the pilot only. The selector sees the complete pool.
        limit = 3 if corpus == "synthetic" else 5 if category else 16
        local = Counter()
        for case in sorted(group, key=lambda row: ordering(row["id"])):
            cluster = case["cluster"]
            if local[cluster] >= 2:
                continue
            picked[case["id"]] = f"family_separated_{fold}"
            local[cluster] += 1
            if sum(local.values()) == limit:
                break
    all_pilot = [case | {"stratum": picked[case["id"]]} for case in cases if case["id"] in picked]
    dev = {row["cluster"] for row in all_pilot if row["fold"] == "dev"}
    valid = {row["cluster"] for row in all_pilot if row["fold"] == "validation"}
    require(not dev & valid, "Pilot development and validation components overlap")
    require(picked.keys() <= old["case_receipts"].keys(), "Pilot lacks archived receipts")
    return all_pilot


def freeze(cases, pilot):
    parent = read(PREVIOUS / "summary.json")
    require(parent["protocol"] == digest(PREVIOUS / "protocol.json"), "Archive pin differs")
    plan = {
        "model": verified_model(),
        "dependencies": {
            dep: version(dep) for dep in ("onnxruntime", "tokenizers", "numpy", "psutil")
        },
        "inputs": {file: digest(Path(file)) for file in INPUTS},
        "allowed": len(cases),
        "pilot": [r["id"] for r in pilot],
        "arms": list(ARMS),
        "budget": CAP,
        "gate": "Family-separated validation: zero required, direct or support losses; "
        "zero background loss or new broken dependency; at least two required-group gains "
        "across two components; observed RAM peak at most 500 MB.",
    }
    path = OUT / "protocol.json"
    if path.exists():
        require(read(path) == plan, "Frozen Iteration 48 inputs or configuration changed")
    else:
        save(path, plan)
    return digest(path)


def qualify(model):
    """Verify offsets and null handling on controlled examples before opening Set A."""
    rows = (
        (
            "direct",
            "Where did Mira leave the spare badge?",
            "Mira left the spare badge in the blue drawer after the meeting.",
            "the blue drawer",
        ),
        (
            "unicode",
            "Which city is Theo visiting?",
            "Theo is visiting Montréal next week.",
            "Montréal",
        ),
        (
            "correction",
            "What is the current cabinet code?",
            "The previous cabinet code was 0962. The current cabinet code is 4815.",
            "4815",
        ),
        (
            "unrelated",
            "What is the capital of Spain?",
            "Mira forgot to bring the spare badge to the meeting.",
            None,
        ),
        (
            "insufficient_topical",
            "Where did Mira leave the spare badge?",
            "Mira forgot to bring the spare badge to the meeting.",
            None,
        ),
        (
            "late_window",
            "Which city is Theo visiting?",
            ("The carpet is clean. " * 100) + "Theo is visiting Montréal next week.",
            "Montréal",
        ),
    )
    results = []
    for label, question, text, expected in rows:
        (span,), timing = model.predict(question, [text], check_ram)
        actual = text[span.start : span.end] if span and span.margin > 0 else None
        results.append(
            {
                "kind": label,
                "question": question,
                "expected": expected,
                "prediction": actual,
                "margin": span.margin if span else None,
                "correct": actual == expected,
                **timing,
            }
        )
    qualified = all(r["correct"] for r in results if r["kind"] != "insufficient_topical")
    result = {
        "qualified": qualified,
        "model": model.manifest,
        "cases": results,
        "load_ms": model.load_ms,
        "peak_bytes": peak(),
        "working_set_bytes": rss(),
    }
    path = OUT / "qualification.json"
    if not path.exists():
        save(path, result)
    require(
        qualified and read(path)["qualified"],
        "MobileBERT interface or decoder qualification failed",
    )
    return result


def audit_spans(offers, kept, reviewed, labels, pool, strict, expected):
    available = [offer for offer in offers if set(offer.span_ids) <= kept and offer.span_ids]
    counts = Counter()
    for offer in offers:
        ids = set(offer.span_ids)
        if not ids:
            label = "outside_message_body"
        elif strict:
            label = "strict_no_memory"
        elif ids <= reviewed["irrelevant"]:
            label = "explicitly_irrelevant"
        elif labels.hits(labels.support(pool[k].message for k in ids)) or ids & reviewed["direct"]:
            label = "on_required_source"
        elif ids & (reviewed["support"] | reviewed["background"]):
            label = "on_reviewed_support_or_background"
        else:
            label = "unreviewed"
        counts[label] += 1
    best = available[0] if available else None
    cleaned = expected.strip(". ").casefold() if expected else None
    return {
        "positives": len(offers),
        "classes": dict(counts),
        "top": asdict(offers[0]) if offers else None,
        "top_delivered": asdict(best) if best else None,
        "reviewed_answer_exact": (
            best.text.strip(". ").casefold() == cleaned if best and cleaned else None
        ),
    }


def measure_case(
    case, messages, question, labels, prior, model, review, ancestry, earlier, cal, arms
):
    track, family, variant = (case[k] for k in ("track", "family", "variant"))
    _, trace = read_control(track, family, variant, earlier["prior_criteria"])
    channels = original_channels(trace)
    ref = archive(track, family, variant, ancestry)
    with open_store(OUT, None, len(messages)) as store:
        started = perf_counter()
        store.ingest(messages)
        ingest_ms = (perf_counter() - started) * 1000
        with store.snapshot() as database:
            (bundles, pool, _), retrieval = timed(
                lambda: compression(database, question, channels, cal)
            )
    baseline, base_time = timed(lambda: parity(bundles, pool, ref, question, labels))
    # Review metadata is used only for attribution and archived parity.
    annotation = review.get(case, messages, labels)
    base = delivery(baseline, labels, annotation)
    require(
        base == prior["outcomes"]["compression"] and len(pool) == prior["pool_count"],
        "Iteration 47 Compression parity differs",
    )
    expected = None
    if family in review.source38 and review.source38[family]["variant"] == variant:
        expected = review.reference38[family[:8]]["grade"]["expected"]
    links = reply_units(pool)
    outcomes = {"compression": base}
    details, timings, audits, examples = {}, {}, {}, {}
    for granularity in ("message", "exchange"):
        if not any(name.endswith(granularity) for name in arms):
            continue
        started = perf_counter()
        groups = [(key,) for key in pool] if granularity == "message" else exchanges(bundles, pool)
        passages = [passage(ids, pool) for ids in groups]
        spans, timing = model.predict(question.text, [p.text for p in passages], check_ram)
        offers = mapped_offers(passages, spans)
        common_ms = (perf_counter() - started) * 1000
        b, b_time = timed(lambda: independent(question, bundles, pool, links, offers, CAP))
        (c, reason), c_time = timed(
            lambda: complementary(question, bundles, pool, links, baseline, offers, CAP)
        )
        check_ram()
        details[granularity] = reason
        for designation, selection, assembly_time in (
            ("independent", b, b_time),
            ("complementary", c, c_time),
        ):
            name = f"{designation}-{granularity}"
            if name not in arms:
                continue
            require(
                selection.characters <= CAP
                and all(m.id in pool and pool[m.id].message == m for m in selection.evidence),
                "Original-message or context scope violation",
            )
            outcome = delivery(selection, labels, annotation)
            outcomes[name] = outcome
            timings[name] = {
                **timing,
                "scoring_wall_ms": common_ms,
                "assembly_ms": assembly_time["ms"],
                "total_indexed_ms": retrieval["ms"]
                + common_ms
                + assembly_time["ms"]
                + (base_time["ms"] if designation == "complementary" else 0.0),
                "peak_bytes": peak(),
                "working_set_bytes": rss(),
            }
            ids = set(outcome["original_ids"])
            audits[name] = audit_spans(
                offers, ids, annotation, labels, pool, case["strict"], expected
            )
            for side, source, other in (("gain", outcome, base), ("loss", base, outcome)):
                hits = set(source["groups"]) - set(other["groups"])
                if not hits:
                    continue
                originals = [
                    asdict(pool[key].message)
                    for key in source["original_ids"]
                    if key not in other["original_ids"]
                    and labels.hits(labels.support([pool[key].message])) & hits
                ]
                examples[f"{name}/{side}"] = {"groups": sorted(hits), "originals": originals[:2]}
    return case | {
        "question": question.text,
        "label_groups": len(labels.groups),
        "expected": expected,
        "pool_count": len(pool),
        "pool_hit_groups": len(
            labels.hits(labels.support(source.message for source in pool.values()))
        ),
        "outcomes": outcomes,
        "decisions": details,
        "audit": audits,
        "timings": timings,
        "baseline_indexed_ms": retrieval["ms"] + base_time["ms"],
        "ingest_ms": ingest_ms,
        "baseline_peak_bytes": base_time["process_peak_bytes"],
        "examples": examples,
    }


def replay(panel, model, prior, data, catalogue, earlier, setup, pin, phase="pilot", arms=ARMS):
    receipts = OUT / ("cases" if phase == "pilot" else "expanded-cases")
    receipts.mkdir(exist_ok=True)
    ancestry, _ = pins()
    review = Review()
    calibration = setup["calibration"]["individual"]
    finished = 0
    for track in ("convomem", "conversational", "synthetic"):
        pending = {}
        for row in panel:
            if row["track"] != track:
                continue
            path = receipts / f"{row['id']}.json"
            if path.exists():
                previous = read(path)
                require(
                    previous["protocol"] == pin
                    and previous["id"] == row["id"]
                    and set(previous["outcomes"]) == set(arms),
                    "Invalid resume receipt",
                )
                finished += 1
            else:
                pending[row["family"], row["variant"]] = row
        if not pending:
            continue
        for family, variant, messages, question, labels in histories(
            track, set(pending), data, catalogue
        ):
            row = pending.pop((family, variant))
            key = row["id"]
            original = read_exact(PREVIOUS / "cases", key, prior["case_receipts"])
            value = measure_case(
                row,
                messages,
                question,
                labels,
                original,
                model,
                review,
                ancestry,
                earlier,
                calibration,
                arms,
            )
            save(receipts / f"{key}.json", value | {"protocol": pin})
            finished += 1
            if finished % 8 == 0 or finished == len(panel):
                print(f"Iteration 48 {phase} verified {finished}/{len(panel)} cases", flush=True)
        require(not pending, "Some registered case inputs are missing")
    require(finished == len(panel), "Incomplete Iteration 48 replay")
    complete = {
        "protocol": pin,
        "case_receipts": {
            row["id"]: sha((receipts / f"{row['id']}.json").read_bytes()) for row in panel
        },
    }
    marker = OUT / f"{phase}-complete.json"
    if marker.exists():
        require(read(marker) == complete, "Completed Iteration 48 receipts changed")
    else:
        save(marker, complete)
    return complete


def expansion_gate(pilot):
    validation = [
        row
        for key in pilot["case_receipts"]
        if (row := read_exact(OUT / "cases", key, pilot["case_receipts"]))["stratum"]
        == "family_separated_validation"
    ]
    gates = {}
    for arm in ARMS[1:]:
        changes = Counter()
        components = set()
        for row in validation:
            before, after = (row["outcomes"][name] for name in ("compression", arm))
            gains = set(after["groups"]) - set(before["groups"])
            changes["required_gains"] += len(gains)
            if gains:
                components.add(row["cluster"])
            for field in ("groups", "direct", "support", "background"):
                changes[f"{field}_losses"] += len(set(before[field]) - set(after[field]))
            changes["new_broken"] += len(
                set(map(tuple, after["broken"])) - set(map(tuple, before["broken"]))
            )
        changes["gain_components"] = len(components)
        gates[arm] = dict(changes) | {
            "passed": (
                changes["required_gains"] >= 2
                and len(components) >= 2
                and not any(v for k, v in changes.items() if k.endswith("_losses"))
                and changes["new_broken"] == 0
            )
        }
    return {"validation_cases": len(validation), "arms": gates}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--qualify-only", action="store_true")
    args = parser.parse_args()
    OUT.mkdir(exist_ok=True)
    with exclusively():
        model = Extractor()
        if not (OUT / "qualification.json").exists() or args.qualify_only:
            result = qualify(model)
            print(
                f"MobileBERT qualification passed. Model load {result['load_ms']:.1f} ms.",
                flush=True,
            )
        if args.qualify_only:
            return
        qualify_result = read(OUT / "qualification.json")
        require(
            qualify_result["qualified"] and qualify_result["model"] == model.manifest,
            "Qualification does not match loaded MobileBERT",
        )
        registry, data, catalogue, earlier, setup = load_inputs()
        cases, *_ = previous_freeze(registry)
        prior = read(PREVIOUS / "summary.json")
        panel = roster(cases, prior)
        pin = freeze(cases, panel)
        print(f"Frozen {len(panel)} pilot cases from {len(cases)} permitted cases.", flush=True)
        complete = replay(panel, model, prior, data, catalogue, earlier, setup, pin)
        print(f"Iteration 48 pilot complete: {len(panel)} paired cases.", flush=True)
        gate = expansion_gate(complete)
        path = OUT / "expansion-decision.json"
        if path.exists():
            require(read(path) == gate, "Frozen expansion decision differs")
        else:
            save(path, gate)
        qualified = [arm for arm in ARMS[1:] if gate["arms"][arm]["passed"]]
        if not qualified:
            print("No extractive arm passed the expansion gate.", flush=True)
            return
        done = complete["case_receipts"].keys()
        pending = [row | {"stratum": "expanded"} for row in cases if row["id"] not in done]
        replay(
            pending,
            model,
            prior,
            data,
            catalogue,
            earlier,
            setup,
            pin,
            "expanded",
            ("compression", *qualified),
        )


if __name__ == "__main__":
    main()
