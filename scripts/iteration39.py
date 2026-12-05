"""Freeze and replay the Iteration 39 Set A pilot without model inference."""

from collections import Counter
from pathlib import Path
from time import perf_counter_ns
from tracemalloc import get_traced_memory, start, stop

from iteration22_perf import compression
from iteration39_redundancy import assemble_redundancy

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

OUT = Path("outputs/iteration39")
PREVIOUS = OUT.parent / "iteration38"
REVIEW = PREVIOUS / "rubric.json"
SOURCE = PREVIOUS / "review-source.json"
CAP = 6_000


def pilot_roster(previous, audit):
    registry = previous["units"]
    used = {registry[row["id"]]["cluster"] for row in read(SOURCE)["cases"]}
    roster = audit[:]
    for corpus, category, quota in (
        ("convomem", "changing_evidence", 2),
        ("convomem", "implicit_connection_evidence", 2),
        ("convomem", "preference_evidence", 2),
        ("lufy", "", 2),
        ("rumba", "", 3),
    ):
        track = "convomem" if corpus == "convomem" else "conversational"
        rows = read(OUT.parent / "iteration30" / f"{track}.json")["rows"]
        # Stable opaque family order fixed before grading or running the experiment.
        ordered = sorted(rows, key=lambda x: (x["family"], x["variant"]))
        picked = 0
        for row in ordered:
            key = row["family"]
            cluster = registry[key]["cluster"]
            if (
                (track == "conversational" and row["fold"] != "validation")
                or row["corpus"] != corpus
                or row["category"] != category
                or not row["groups"]
                or row["outcomes"]["unrestricted"]["chars"] <= CAP
                or row["history"] > 1_000
                or cluster in used
            ):
                continue
            used.add(cluster)
            roster.append(
                {
                    "track": track,
                    "family": key,
                    "variant": row["variant"],
                    "stratum": "fresh",
                    "category": category,
                    "original_fold": row["fold"],
                }
            )
            picked += 1
            if picked == quota:
                break
        require(picked == quota, "Insufficient family-separated validation cases")
    return roster


def compare(messages, question, labels, bundles, pool, archived, diagnosis):
    reference = archived["preparing"]["compress"]
    require(
        len(bundles) == reference["seeds"]
        and len(pool) == reference["pre"]["sources"]
        and sorted(labels.hits(labels.support(s.message for s in pool.values())))
        == reference["pre"]["hits"],
        "Archived Compression candidate pool differs",
    )
    measure = char_measure(question, pool)
    started = perf_counter_ns()
    first = assemble(question, bundles, CAP, measure=measure)
    baseline = assemble_provenance(question, bundles, CAP, baseline=first, measure=measure)
    assembly_ms = (perf_counter_ns() - started) / 1e6
    started = perf_counter_ns()
    candidate, deferrals = assemble_redundancy(
        question, bundles, CAP, baseline=baseline, first=first, measure=measure
    )
    overhead_ms = (perf_counter_ns() - started) / 1e6
    start()
    try:
        assemble_redundancy(question, bundles, CAP, baseline=baseline, first=first, measure=measure)
        _, extra_peak = get_traced_memory()
    finally:
        stop()

    before, after = (judge_pack(result, labels) for result in (baseline, candidate))
    require(before == archived["packed"]["compress"], "Archived baseline differs")
    old, new = ({m.id for m in result.evidence} for result in (baseline, candidate))
    positions = {m.id: n for n, m in enumerate(messages, 1)}

    def seq(keys):
        return sorted(positions[key] for key in keys)

    require(
        len(new) == len(candidate.evidence)
        and seq(new) == [positions[m.id] for m in candidate.evidence]
        and all(pool[m.id].message == m for m in candidate.evidence)
        and candidate.characters == measure(new) <= CAP,
        "Original messages, ordering or budget changed",
    )
    if diagnosis:
        require(
            seq(old) == diagnosis["compression"] and seq(pool) == diagnosis["pool"],
            "Iteration 38 exact baseline or pool IDs differ",
        )

    def broken_replies(ids):
        return {
            (positions[m.id], positions[m.reply_to])
            for m in messages
            if m.id in ids and m.reply_to in positions and m.reply_to not in ids
        }

    return {
        "baseline": before,
        "candidate": after,
        "delta": paired(before, after),
        "new_broken_replies": sorted(broken_replies(new) - broken_replies(old)),
        "baseline_turns": seq(old),
        "candidate_turns": seq(new),
        "added": seq(new - old),
        "displaced": seq(old - new),
        "deferred": [
            {
                "turn": positions[key],
                "reason": reason,
                "witness": positions[witness] if witness else None,
                "delivered": key in new,
            }
            for key, (reason, witness) in deferrals.items()
        ],
        "assembly_ms": assembly_ms,
        "added_assembly_ms": overhead_ms,
        "extra_python_peak_bytes": extra_peak,
        "process_peak_bytes": peak(),
        "review": [
            {
                "turn": n,
                "role": m.role,
                "episode": m.conversation_id,
                "text": m.text,
            }
            for n, m in enumerate(messages, 1)
            if m.id in old | new
        ],
        "question": question.text,
    }


def pilot():
    OUT.mkdir(exist_ok=True)
    previous, data, catalogue, i9, selection = load_inputs()
    audits = {
        row["id"]
        for row in read(REVIEW)["cases"]
        if row["arm_evidence"]["compression"]["selection"]
        == "verified_witness_available_but_excluded"
    }
    cases = {row["id"]: row for row in read(SOURCE)["cases"] if row["id"] in audits}
    require(len(cases) == 5, "Missing Iteration 38 selection failures")
    roster = pilot_roster(
        previous,
        [
            {k: row[k] for k in ("track", "family", "variant")} | {"stratum": "diagnostic"}
            for row in cases.values()
        ],
    )
    inputs = (
        SOURCE,
        REVIEW,
        Path(__file__),
        Path(__file__).with_name("iteration39_redundancy.py"),
        Path("tests/test_iteration39.py"),
        Path("src/llm_memory_lab/assembly.py"),
    )
    protocol = fixed(
        OUT / "protocol.json",
        {
            "budget": CAP,
            "population": "Set A",
            "roster": roster,
            "hashes": {p.name: digest(p) for p in inputs},
            "gate": "Expand only with zero required losses and new dependency breaks, credible "
            "useful gains, reliable redundancy decisions and acceptable overhead.",
        },
    )
    frozen, _ = pins()
    rows = []
    for stratum in ("diagnostic", "fresh"):
        for track in ("convomem", "conversational"):
            keys = {
                (r["family"], r["variant"])
                for r in roster
                if r["track"] == track and r["stratum"] == stratum
            }
            if not keys:
                continue
            for family, variant, messages, question, labels in histories(
                track, keys, data, catalogue
            ):
                base = archive(track, family, variant, frozen)
                _, trace = read_control(track, family, variant, i9["prior_criteria"])
                with open_store(OUT, None, len(messages)) as store:
                    store.ingest(messages)
                    with store.snapshot() as db:
                        bundles, pool, _ = compression(
                            db,
                            question,
                            original_channels(trace),
                            selection["calibration"]["individual"],
                        )
                row = compare(messages, question, labels, bundles, pool, base, cases.get(family))
                rows.append(
                    {
                        "family": family,
                        "variant": variant,
                        "corpus": base["corpus"],
                        "stratum": stratum,
                        **row,
                    }
                )
    require(
        Counter(row["stratum"] for row in rows) == {"diagnostic": 5, "fresh": 11}
        and {(row["family"], row["variant"]) for row in rows}
        == {(r["family"], r["variant"]) for r in roster},
        "Pilot coverage differs from freeze",
    )
    fixed(OUT / "pilot.json", {"protocol": protocol, "rows": rows})
    print("Verified all 16 natural pilot cases.", flush=True)


if __name__ == "__main__":
    pilot()
