"""Frozen, offline Set A comparison of causal representations in unchanged Compression."""

import argparse
import msvcrt
import sqlite3
import subprocess
import sys
from collections import Counter, defaultdict
from contextlib import closing, contextmanager
from dataclasses import asdict
from hashlib import sha256
from itertools import chain
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter

from iteration22_perf import ResourceCeiling, check_ram, compression, parity
from iteration29_run import encode, save
from iteration41_prepare import stable_id
from iteration46_embeddings import REPRESENTATIONS, ContextIndex, TokenWindows

from llm_memory_lab.assembly import assemble_provenance
from llm_memory_lab.iteration8 import digest, read
from llm_memory_lab.iteration8_checkpoint3 import histories
from llm_memory_lab.iteration8_runner import open_store
from llm_memory_lab.iteration8_threshold_eval import distribution
from llm_memory_lab.iteration9 import read_control
from llm_memory_lab.iteration9_scoring import original_channels
from llm_memory_lab.iteration10 import load_inputs, require
from llm_memory_lab.iteration10_experiment import peak
from llm_memory_lab.iteration12 import char_measure
from llm_memory_lab.iteration13 import archive, pins
from llm_memory_lab.memory import assemble
from llm_memory_lab.semantic import MiniLM
from llm_memory_lab.store import Message

ROOT = Path(__file__).resolve().parents[1]
OUTPUTS = ROOT / "outputs"
OUT = OUTPUTS / "iteration46"
CASE_DIR = OUT / "cases"
CAP = 6000
POLICIES = ("ties", "phase")
ARMS = ("compression", *(f"{v}/{p}" for v in REPRESENTATIONS for p in POLICIES))
LEGACY45 = OUTPUTS / "iteration45/protocol.json"
STRESS = (
    ("pump-calibration", "growth-25000"),
    ("028aad7d48cdc6bc16e4867a24c4ca44", "growth-2500"),
    ("03ce94d3f604886afaadc9ead03be0d8", "growth-2500"),
    ("0be82acf0acfa1e679d0e0d9babe6db0", "growth-2500"),
)
SOURCES = (
    "outputs/iteration30/convomem.json",
    "outputs/iteration30/conversational.json",
    "outputs/iteration30/synthetic.json",
    "outputs/iteration32/replay.json",
    "outputs/iteration38/roster.json",
    "outputs/iteration38/review.json",
    "outputs/iteration38/review-source.json",
    "outputs/iteration12/freeze.json",
    "outputs/iteration12/fresh.json",
    "outputs/iteration9/protocol.json",
    "outputs/iteration9/selection.json",
    "outputs/iteration41/completed/final-reserve.json",
    "outputs/iteration41/expanded/update-semantic-review.json",
    "tests/fixtures/iteration21_annotations.json",
    "src/llm_memory_lab/assembly.py",
    "src/llm_memory_lab/semantic.py",
    "src/llm_memory_lab/iteration9_context.py",
    "src/llm_memory_lab/minilm.json",
    "scripts/iteration46_run.py",
    "scripts/iteration46_embeddings.py",
    "scripts/iteration22_perf.py",
    "requirements.lock",
    "requirements-semantic.lock",
)


@contextmanager
def exclusively():
    # The existing answering runner takes an exclusive lock on this same byte.
    # Open the already-created file without writing, truncating or replacing it.
    lock = LEGACY45.parent / "answers/runner.lock"
    with lock.open("r+b") as stream:
        try:
            msvcrt.locking(stream.fileno(), msvcrt.LK_NBLCK, 1)
        except OSError:
            raise SystemExit(
                "Iteration 45 holds its runner lock. Iteration 46 did not start."
            ) from None
        try:
            yield
        finally:
            stream.seek(0)
            msvcrt.locking(stream.fileno(), msvcrt.LK_UNLCK, 1)


def verify45():
    recorded = read(LEGACY45)
    for source, expected in recorded["sha256"].items():
        require(digest(ROOT / source) == expected, f"Iteration 45 freeze changed: {source}")
    return digest(LEGACY45)


def order_key(*fields):
    return sha256(encode(["iteration46", *fields])).hexdigest()


def roster(registry):
    units = registry["units"]
    excluded = set(
        read(OUTPUTS / "iteration41/completed/final-reserve.json")["components"]["set_a_components"]
    )
    previous = read(OUTPUTS / "iteration38/roster.json")["cases"]
    old = {(row["family"], row["variant"]): row for row in previous}
    diagnostic_components = {units[row["family"]]["cluster"] for row in previous}
    annotated = {
        (row["family"], row["variant"])
        for row in read(ROOT / "tests/fixtures/iteration21_annotations.json")
    }
    selected = []
    available = defaultdict(list)
    for track in ("convomem", "conversational", "synthetic"):
        for row in read(OUTPUTS / f"iteration30/{track}.json")["rows"]:
            key = row["family"], row["variant"]
            unit = units[row["family"]]
            if unit["cluster"] in excluded:
                continue
            packed = row["outcomes"]["6000"]["hits"]
            candidate = {
                "id": order_key(track, *key)[:24],
                "track": track,
                "family": key[0],
                "variant": key[1],
                "cluster": unit["cluster"],
                "fold": unit["fold"],
                "corpus": row["corpus"],
                "category": row["category"],
                "history": row["history"],
                "has_review": key in annotated,
                "strict": row["strict"],
                "crowded": row["outcomes"]["unrestricted"]["chars"] > CAP,
                "packed_complete": len(packed) == row["groups"],
            }
            if key in old:
                selected.append(candidate | {"role": "diagnostic"})
            elif key in STRESS:
                selected.append(candidate | {"role": "authored_stress"})
            elif track == "synthetic" and row["strict"] and key[1] == "base":
                available["controls"].append(candidate)
            elif (
                track != "synthetic"
                and unit["cluster"] not in diagnostic_components
                and row["groups"]
            ):
                available[unit["fold"]].append(candidate)
    for fold, quota in (("dev", 12), ("validation", 5), ("controls", 4)):
        rows = available[fold]
        seen, counts = set(), Counter()
        for slot in range(quota):
            eligible = (row for row in rows if row["cluster"] not in seen)
            choice = min(
                eligible,
                key=lambda row: (
                    counts[row["corpus"], row["category"]],
                    row["packed_complete"] != (slot % 3 != 0),
                    row["crowded"] != (slot % 2 == 0),
                    not row["has_review"],
                    row["id"],
                ),
                default=None,
            )
            if choice is None:
                break
            selected.append(
                choice | {"role": "authored_control" if fold == "controls" else "family_separated"}
            )
            seen.add(choice["cluster"])
            counts[choice["corpus"], choice["category"]] += 1
    return sorted(selected, key=lambda row: (row["role"], row["fold"], row["id"]))


def freeze(registry):
    cases = roster(registry)
    protocol = {
        "iteration": 46,
        "arms": ARMS,
        "budget": CAP,
        "families_excluded": "Set B and reserved ranker evaluation components",
        "inputs_sha256": {path: digest(ROOT / path) for path in SOURCES},
        "iteration45_protocol_sha256": verify45(),
        "cases": cases,
        "gate": {
            "min_distinct_fresh_natural_families_with_useful_gain": 2,
            "required_loss": 0,
            "reviewed_support_loss": 0,
            "reviewed_background_loss": 0,
            "new_dependencies": 0,
            "ram_hard_bytes": 500_000_000,
        },
        "expansion": (
            "All applicable registered Set A cases, one gated arm. "
            "Select by development family gains, then frozen arm order."
        ),
    }
    path = OUT / "protocol.json"
    if path.exists():
        require(encode(read(path)) == encode(protocol), "Iteration 46 frozen protocol changed")
    else:
        save(path, protocol)
    return cases, digest(path)


def replace_scored(order, by_seq, scores, eligible):
    """Stable rearrangement across existing scored positions only."""
    ranked = iter(
        sorted((key for key in order if eligible(key)), key=lambda key: -scores[by_seq[key]])
    )
    return [next(ranked) if eligible(key) else key for key in order]


def fallback_order(bundles, by_seq, fused, scores, policy):
    phases = {"seed_exchange": [bundle.seed.message.id for bundle in bundles]}
    for phase, graph in (("structural", False), ("graph", True)):
        phases[phase] = list(
            dict.fromkeys(
                edge.source.message.id
                for bundle in bundles
                for edge in bundle.expansions
                if bool(edge.evidence) == graph
            )
        )
    result = []
    for phase, order in phases.items():

        def present(key):
            return by_seq[key] in scores

        if policy == "phase":
            ranking = replace_scored(order, by_seq, scores, present)
        else:
            tied = defaultdict(list)
            for key in order:
                if present(key) and by_seq[key] in fused:
                    tied[fused[by_seq[key]]].append(key)
            reordered = {
                key: replacement
                for block in tied.values()
                for key, replacement in zip(
                    block, sorted(block, key=lambda mid: -scores[by_seq[mid]]), strict=True
                )
            }
            ranking = [reordered.get(key, key) for key in order]
        result.extend((phase, key) for key in ranking)
    return result


class Review:
    def __init__(self):
        self.reference38 = read(OUTPUTS / "iteration38/review.json")
        self.source38 = {
            row["id"]: row for row in read(OUTPUTS / "iteration38/review-source.json")["cases"]
        }
        self.reference32 = {
            (row["family"], row["variant"]): row
            for row in read(OUTPUTS / "iteration32/replay.json")["rows"]
        }
        self.reference21 = {
            (row["family"], row["variant"]): row
            for row in read(ROOT / "tests/fixtures/iteration21_annotations.json")
        }
        self.temporal = read(OUTPUTS / "iteration41/expanded/update-semantic-review.json")

    def get(self, case, messages, labels):
        family, variant = case["family"], case["variant"]
        by_id = {message.id for message in messages}
        direct = set(chain.from_iterable(labels.groups)) if labels.sessions is None else set()
        supporting, background, irrelevant = set(), set(labels.optional), set(labels.irrelevant)
        separate, dependencies, state = set(), set(map(tuple, labels.dependencies)), ()
        record = self.source38.get(family)
        if record and record["variant"] == variant:
            reviewed = self.reference38[family[:8]]
            selected = {
                kind: {messages[i - 1].id for i in reviewed[kind]}
                for kind in ("necessary", "background")
            }
            for i in [*reviewed["necessary"], *reviewed["background"]]:
                require(asdict(messages[i - 1]) == record["turns"][str(i)], "Review source changed")
            direct |= selected["necessary"]
            background |= selected["background"]
        review32 = self.reference32.get((family, variant), {})
        state = tuple(review32.get("states", ()))
        for i, j, _ in review32.get("source_support_review", []):
            child, parent = messages[i - 1].id, messages[j - 1].id
            supporting.add(parent)
            dependencies.add((child, parent))
        review21 = self.reference21.get((family, variant))
        if review21:
            for name, target in (
                ("direct", direct),
                ("anchors", background),
                ("other", irrelevant),
                ("separate", separate),
            ):
                for i in review21[name]:
                    require(
                        messages[i - 1].id == review21["identity"][str(i)], "Review source changed"
                    )
                    target.add(messages[i - 1].id)
        temporal = self.temporal.get(stable_id("set-a", case["track"], family, variant))
        if temporal and temporal["roles"][1] == "E":
            state = tuple(temporal["original_ids"])
            if temporal["roles"][0] == "S":
                supporting.add(state[0])
                dependencies.add((state[1], state[0]))
        require(set(state) <= by_id, "Reviewed state missing from original scope")
        return dict(
            direct=direct,
            support=supporting,
            background=background,
            irrelevant=irrelevant,
            separate=separate,
            dependencies=dependencies,
            state=state,
        )


def delivery(assembly, labels, review):
    delivered = {m.id for m in assembly.evidence}
    states = review["state"]
    return {
        "original_ids": [m.id for m in assembly.evidence],
        "groups": sorted(labels.hits(labels.support(assembly.evidence))),
        "chars": assembly.characters,
        **{
            key: sorted(delivered & review[key])
            for key in ("direct", "support", "background", "irrelevant", "separate")
        },
        "broken": sorted(
            [child, parent]
            for child, parent in review["dependencies"]
            if child in delivered and parent not in delivered
        ),
        "reviewed_state": [key in delivered for key in states],
        "both_states": bool(states) and set(states) <= delivered,
    }


def discrimination(scores, by_seq, review, pool):
    observed = {mid: scores[by_seq[mid]] for mid in pool if by_seq[mid] in scores}

    def compare(left, right):
        pairs = [
            (observed[a], observed[b])
            for a in sorted(left & observed.keys())
            for b in sorted((right - left) & observed.keys())
        ]
        return dict(
            wins=sum(a > b for a, b in pairs),
            losses=sum(a < b for a, b in pairs),
            ties=sum(a == b for a, b in pairs),
            pairs=len(pairs),
        )

    return {
        "required_vs_irrelevant": compare(review["direct"], review["irrelevant"]),
        "required_vs_separate": compare(review["direct"], review["separate"]),
        "support_vs_irrelevant": compare(review["support"], review["irrelevant"]),
        "current_vs_earlier": compare(set(review["state"][1:]), set(review["state"][:1])),
    }


def run_case(
    case, messages, question, labels, model, previous, calibration, ancestry, review, arms=ARMS
):
    # Record the update boundary separately. The indexer receives only original history.
    with TemporaryDirectory(dir=OUT) as scratch:
        with closing(ContextIndex(Path(scratch) / "context.sqlite3", model)) as index:
            update = index.update(messages, guard=check_ram)
            _, trace = read_control(
                case["track"], case["family"], case["variant"], previous["prior_criteria"]
            )
            channels = original_channels(trace)
            reference = archive(case["track"], case["family"], case["variant"], ancestry)
            start = perf_counter()
            with open_store(OUT, None, len(messages)) as store:
                store.ingest(messages)
                lexical_update_ms = (perf_counter() - start) * 1000
                start = perf_counter()
                with store.snapshot() as db:
                    bundles, pool, fused = compression(db, question, channels, calibration)
            baseline = parity(bundles, pool, reference, question, labels)
            replay_ms = (perf_counter() - start) * 1000
            relationships = review.get(case, messages, labels)
            by_seq = {mid: source.sequence for mid, source in pool.items()}
            measure = char_measure(question, pool)
            search = perf_counter()
            query_vectors = [span.vector for span in model.encode([question.text])[0]]
            variants = index.scores(sorted(by_seq.values()), query_vectors)
            retrieval_ms = (perf_counter() - search) * 1000
    variants["standalone"] = channels["semantic"]
    matched = set.intersection(*(set(scores) for scores in variants.values()))
    first = assemble(question, bundles, CAP, measure=measure)
    outcomes = {"compression": delivery(baseline, labels, relationships)}
    rankings, latency = {}, {}
    for mode, scores in variants.items():
        rankings[mode] = {
            "available": discrimination(scores, by_seq, relationships, pool.keys()),
            "common_candidates": discrimination(
                {seq: scores[seq] for seq in matched}, by_seq, relationships, pool.keys()
            ),
        }
        for policy in POLICIES:
            arm = f"{mode}/{policy}"
            if arm not in arms:
                continue
            start = perf_counter()
            priority = (
                fallback_order(bundles, by_seq, fused, scores, policy)
                if first.omitted_ids
                else None
            )
            packed = assemble_provenance(
                question, bundles, CAP, baseline=first, measure=measure, fallback_priority=priority
            )
            latency[arm] = (perf_counter() - start) * 1000
            require(packed.characters <= CAP, "Context exceeded the original allowance")
            require(
                all(m.id in pool and m == pool[m.id].message for m in packed.evidence),
                "Candidate changed",
            )
            outcomes[arm] = delivery(packed, labels, relationships)
    check_ram()
    return case | {
        "labels": len(labels.groups),
        "pool_count": len(pool),
        "fallback": bool(first.omitted_ids),
        "update": update,
        "retrieval_combined_ms": retrieval_ms,
        "assembly_ms": latency,
        "lexical_update_ms": lexical_update_ms,
        "archive_replay_and_packing_ms": replay_ms,
        "peak_bytes": peak(),
        "scores": rankings,
        "outcomes": outcomes,
        "scored_candidates": {
            mode: len(set(by_seq.values()) & scores.keys()) for mode, scores in variants.items()
        },
    }


def controls(model):
    question = "What time is my yoga class now?"
    relevant = "I changed my registration to 6 PM."
    unrelated = "I submitted my reimbursement form."
    related_background = "I registered for a yoga class at 7 AM."
    different_background = "I registered for a piano class at 7 AM."
    contrasts = {
        "relevant_with_relevant": (related_background, relevant),
        "irrelevant_with_relevant": (related_background, unrelated),
        "relevant_with_unrelated": ("I washed the car yesterday.", relevant),
        "same_detail_other_experience": (different_background, relevant),
    }
    rows = {}
    query = model.encode([question])[0][0].vector
    for key, (prior, target) in contrasts.items():
        history = [
            Message("1", "fixture", "", "user", prior),
            Message("2", "fixture", "", "assistant", target, reply_to="1"),
        ]
        with closing(ContextIndex(":memory:", model)) as index:
            index.update(history, guard=check_ram)
            scores = index.scores([2], [query])
        windows = TokenWindows(model)
        ids, start, offsets = next(windows.prepare([], target))
        target_only = windows.vector(windows.hidden([ids])[0][start : start + len(offsets)])
        base = model.encode([target])[0][0].vector
        rows[key] = {
            "standalone": model.cosine(query, [base])[0],
            "target_only_without_background": model.cosine(query, [target_only])[0],
            **{mode: score[2] for mode, score in scores.items()},
        }
    return {"question": question, "cases": rows, "target_and_background": contrasts}


def aggregate(rows, arms=ARMS, *, full=False):
    results = {}
    groups = {
        "all": rows,
        "diagnostic": [r for r in rows if r["role"] == "diagnostic"],
        "dev": [r for r in rows if r["role"] == "family_separated" and r["fold"] == "dev"],
        "validation": [
            r for r in rows if r["role"] == "family_separated" and r["fold"] == "validation"
        ],
        "authored": [r for r in rows if r["track"] == "synthetic"],
        "conversation": [r for r in rows if r["track"] != "synthetic"],
    }
    if full:
        groups = {key: groups[key] for key in ("all", "conversation", "authored")}
    for role, data in groups.items():
        outcome = {}
        for arm in arms:
            counts, useful = Counter(), set()
            for row in data:
                base, alternate = (row["outcomes"][key] for key in ("compression", arm))
                for name in (
                    "groups",
                    "direct",
                    "support",
                    "background",
                    "separate",
                    "irrelevant",
                    "broken",
                ):
                    old_ids, new_ids = (
                        {encode(x) for x in base[name]},
                        {encode(x) for x in alternate[name]},
                    )
                    counts[f"{name}_gains"] += len(new_ids - old_ids)
                    counts[f"{name}_losses"] += len(old_ids - new_ids)
                    if name in ("groups", "support", "background") and new_ids - old_ids:
                        useful.add(row["cluster"])
                counts["complete_questions"] += (
                    row["labels"] > 0 and len(alternate["groups"]) == row["labels"]
                )
                counts["both_reviewed_states"] += alternate["both_states"]
                counts["strict_activation"] += bool(row["strict"] and alternate["original_ids"])
            outcome[arm] = dict(counts) | {
                "useful_gain_families": sorted(useful),
                "chars": distribution([row["outcomes"][arm]["chars"] for row in data]),
                "assembly_ms": distribution(
                    [row["assembly_ms"][arm] for row in data if arm != "compression"]
                ),
            }
        discrimination_counts = {}
        for mode in REPRESENTATIONS:
            for comparison in ("available", "common_candidates"):
                totals = defaultdict(Counter)
                for row in data:
                    for contrast, stats in row["scores"][mode][comparison].items():
                        totals[contrast].update(stats)
                discrimination_counts[f"{mode}/{comparison}"] = dict(totals)
        results[role] = {
            "cases": len(data),
            "arms": outcome,
            "discrimination": discrimination_counts,
            "retrieval_combined_ms": distribution([r["retrieval_combined_ms"] for r in data]),
            "update_ms": distribution([r["update"]["combined_update_ms"] for r in data]),
            "peak_bytes": max((r["peak_bytes"] for r in data), default=0),
        }
    return results


def replay(
    cases,
    pin,
    destination,
    data,
    catalogue,
    model,
    previous,
    calibration,
    ancestry,
    review,
    arms=ARMS,
):
    destination.mkdir(exist_ok=True)
    results = []
    for track in ("convomem", "conversational", "synthetic"):
        pending = {(c["family"], c["variant"]): c for c in cases if c["track"] == track}
        remaining = {}
        for key, case in pending.items():
            path = destination / f"{case['id']}.json"
            if path.exists():
                receipt = read(path)
                require(
                    receipt["protocol"] == pin and receipt["id"] == case["id"],
                    "Case receipt changed",
                )
                results.append(receipt)
            elif destination != CASE_DIR and (pilot := CASE_DIR / path.name).exists():
                example = read(pilot)
                require(example["id"] == case["id"], "Pilot receipt identity changed")
                receipt = example | {
                    "protocol": pin,
                    "role": case["role"],
                    "pilot_sha256": digest(pilot),
                }
                save(path, receipt)
                results.append(receipt)
            else:
                remaining[key] = case
        if not remaining:
            continue
        for family, variant, messages, question, labels in histories(
            track, set(remaining), data, catalogue
        ):
            case = remaining[family, variant]
            outcome = run_case(
                case,
                messages,
                question,
                labels,
                model,
                previous,
                calibration,
                ancestry,
                review,
                arms,
            )
            receipt = outcome | {"protocol": pin}
            save(destination / f"{case['id']}.json", receipt)
            results.append(receipt)
            print(f"Iteration 46: {len(results)}/{len(cases)} complete", flush=True)
    require(
        {row["id"] for row in results} == {row["id"] for row in cases},
        "Prepared case scope is incomplete",
    )
    return results


def expansion_cases(registry):
    units = registry["units"]
    excluded = set(
        read(OUTPUTS / "iteration41/completed/final-reserve.json")["components"]["set_a_components"]
    )
    cases = []
    registered = 0
    for track in ("convomem", "conversational", "synthetic"):
        for row in read(OUTPUTS / f"iteration30/{track}.json")["rows"]:
            registered += 1
            family, variant = row["family"], row["variant"]
            unit = units[family]
            if unit["cluster"] in excluded:
                continue
            cases.append(
                {
                    "id": order_key(track, family, variant)[:24],
                    "track": track,
                    "family": family,
                    "variant": variant,
                    "cluster": unit["cluster"],
                    "fold": unit["fold"],
                    "history": row["history"],
                    "corpus": row["corpus"],
                    "category": row["category"],
                    "strict": row["strict"],
                    "role": "expanded",
                }
            )
    require(registered == 6090, "Set A archive coverage differs")
    return cases, registered


def run():
    registry, data, catalogue, previous, selection = load_inputs()
    cases, pin = freeze(registry)
    ancestry, _ = pins()
    require(cases and len({c["id"] for c in cases}) == len(cases), "Invalid experimental roster")
    model = MiniLM()
    review = Review()
    for name, compute in (
        ("feasibility", lambda: TokenWindows(model).verify()),
        ("contamination", lambda: controls(model)),
    ):
        path = OUT / f"{name}.json"
        if not path.exists():
            save(path, {"protocol": pin, "result": compute()})
        else:
            require(read(path)["protocol"] == pin, "Experimental diagnostic receipt differs")
    calibration = selection["calibration"]["individual"]
    results = replay(
        cases, pin, CASE_DIR, data, catalogue, model, previous, calibration, ancestry, review
    )
    summary = aggregate(results)

    def qualifies(name):
        def preserves(row):
            return all(
                row[k] == 0
                for k in (
                    "groups_losses",
                    "support_losses",
                    "direct_losses",
                    "background_losses",
                    "broken_gains",
                )
            )

        dev, val = (summary[split]["arms"][name] for split in ("dev", "validation"))
        return (
            preserves(dev)
            and preserves(val)
            and len(dev["useful_gain_families"]) >= 2
            and len(val["useful_gain_families"]) >= 2
        )

    leads = [
        name for name in ARMS if name.startswith(("message/", "sentence/")) and qualifies(name)
    ]
    save(
        OUT / "summary.json",
        {
            "protocol": pin,
            "results": summary,
            "eligible_for_expansion": leads,
            "iteration45_protocol_sha256": verify45(),
            "case_receipts": {row["id"]: digest(CASE_DIR / f"{row['id']}.json") for row in results},
        },
    )
    print(f"Iteration 46 comparison complete: {len(cases)} cases, expansion candidates: {leads}")
    if leads:
        chosen = max(
            leads, key=lambda arm: len(summary["dev"]["arms"][arm]["useful_gain_families"])
        )
        wider, registered = expansion_cases(registry)
        contract = {
            "pilot": pin,
            "arm": chosen,
            "registered": registered,
            "reserved_exclusions": registered - len(wider),
            "cases": wider,
        }
        path = OUT / "expansion.json"
        if path.exists():
            require(read(path) == contract, "Expansion protocol changed")
        else:
            save(path, contract)
        phase = digest(path)
        destination = OUT / "expanded-cases"
        arms = "compression", chosen
        expanded = replay(
            wider,
            phase,
            destination,
            data,
            catalogue,
            model,
            previous,
            calibration,
            ancestry,
            review,
            arms,
        )
        save(
            OUT / "expanded-summary.json",
            {
                "protocol": phase,
                "registered": registered,
                "evaluated": len(expanded),
                "results": aggregate(expanded, arms, full=True),
                "case_receipts": {
                    row["id"]: digest(destination / f"{row['id']}.json") for row in expanded
                },
            },
        )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--check",
        action="store_true",
        help="Verify the Iteration 45 freeze without running inference",
    )
    parser.add_argument(
        "--prepare", action="store_true", help="Freeze the pilot roster from local metadata only"
    )
    args = parser.parse_args()
    original = verify45()
    if args.check:
        print(f"Iteration 45 frozen artifacts verified: {original}")
        return
    if args.prepare:
        OUT.mkdir(exist_ok=True)
        registry, *_ = load_inputs()
        cases, pin = freeze(registry)
        print(f"Prepared {len(cases)} Iteration 46 cases. Protocol {pin}.")
        return
    with exclusively():
        OUT.mkdir(exist_ok=True)
        try:
            run()
        except (ValueError, sqlite3.Error, ResourceCeiling) as error:
            save(OUT / "interrupted.json", {"error": str(error), "peak_bytes": peak()})
            raise
        finally:
            require(verify45() == original, "Iteration 45 protocol identity changed")
            subprocess.run(
                [sys.executable, "-sB", str(ROOT / "scripts/iteration45_run.py"), "--check"],
                cwd=ROOT,
                check=True,
            )


if __name__ == "__main__":
    try:
        main()
    except (ValueError, sqlite3.Error, ResourceCeiling) as error:
        sys.exit(str(error))
