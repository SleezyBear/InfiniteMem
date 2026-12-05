"""Prepare the answer panel from archived Compression and reviewed original turns."""

import argparse
from collections import defaultdict
from dataclasses import asdict
from hashlib import sha256
from itertools import chain
from pathlib import Path

from iteration22_perf import compression, parity
from iteration29_run import ANSWER, ANSWER_LIMIT, SERVER, SETTINGS, prompt
from iteration31_links import enhanced
from iteration38_run import CAPACITY

from llm_memory_lab.assembly import assemble_provenance, available_sources
from llm_memory_lab.iteration8 import digest, read
from llm_memory_lab.iteration8_checkpoint3 import histories
from llm_memory_lab.iteration8_runner import open_store
from llm_memory_lab.iteration9 import fixed, read_control
from llm_memory_lab.iteration9_scoring import original_channels
from llm_memory_lab.iteration10 import load_inputs, require
from llm_memory_lab.iteration12 import char_measure
from llm_memory_lab.iteration13 import archive, pins
from llm_memory_lab.memory import Source, _serialize
from llm_memory_lab.store import Message

OUT = Path("outputs/iteration38")
LEGACY = OUT.parent / "iteration29"
LINKS = OUT.parent / "iteration32" / "replay.json"
CAP = 6000
REUSED = (
    "055c13eb",
    "1d1e34ff",
    "04c640f8",
    "0fee6a09",
    "172d1291",
    "026f4c5d",
    "075f0e85",
    "078775c4",
)
CONTROLS = ("controlled-validation-8", "controlled-validation-9")
ARMS = ("compression", "verified_connections", "necessary", "with_background")


def rank(*keys):
    return sha256("/".join(("iteration38", *keys)).encode()).hexdigest()


def make_plan(previous, legacy):
    units = previous["units"]
    reused = [next(key for key in units if key.startswith(prefix)) for prefix in REUSED]
    components = {units[k]["cluster"] for k in reused}
    require(len(components) == len(reused), "Overlapping diagnostic family components")
    seen = {x["id"] for x in legacy["cases"]}
    seen.update(
        k
        for values in read(OUT.parent / "iteration31" / "links-protocol.json")["roster"].values()
        for k, _ in values
    )
    candidates = {
        track: read(OUT.parent / "iteration30" / f"{track}.json")["rows"]
        for track in ("convomem", "conversational")
    }
    roster = [
        {"track": "convomem", "family": k, "variant": k, "stratum": "diagnostic"} for k in reused
    ]
    for corpus, category, quota in (
        ("convomem", "implicit_connection_evidence", 1),
        ("convomem", "preference_evidence", 1),
        ("lufy", "", 3),
        ("rumba", "", 3),
    ):
        track = "convomem" if corpus == "convomem" else "conversational"
        ordered = sorted(
            (
                r
                for r in candidates[track]
                if r["corpus"] == corpus
                and r["category"] == category
                and r["groups"]
                and r["outcomes"]["unrestricted"]["chars"] > CAP
                and r["history"] <= 1000
                and r["family"] not in seen
                and (track == "convomem" or r["fold"] == "validation")
            ),
            key=lambda r: rank(r["family"], r["variant"]),
        )
        picked = 0
        for row in ordered:
            k = row["family"]
            cluster = units[k]["cluster"]
            if cluster in components:
                continue
            components.add(cluster)
            roster.append(
                {"track": track, "family": k, "variant": row["variant"], "stratum": "fresh"}
            )
            picked += 1
            if picked == quota:
                break
        require(picked == quota, f"Insufficient independent panel coverage for {corpus}/{category}")
    return roster


def replay_once(messages, question, labels, baseline_record, channels, calibration, links):
    with open_store(OUT, None, len(messages)) as store:
        store.ingest(messages)
        with store.snapshot() as db:
            bundles, pool, _ = compression(db, question, channels, calibration)
    baseline = parity(bundles, pool, baseline_record, question, labels)
    modified, priority, applied = enhanced(
        bundles,
        pool,
        messages,
        [
            (a, b, kind, reason)
            for a, b, kind, reason in links
            if messages[a - 1].id in pool and messages[b - 1].id in pool
        ],
    )
    require(available_sources(modified) == pool, "Verified links changed the fixed pool")
    candidate = (
        assemble_provenance(
            question,
            modified,
            CAP,
            measure=char_measure(question, pool),
            fallback_priority=priority,
        )
        if applied
        else baseline
    )
    return baseline, candidate, pool, applied


def extract():
    OUT.mkdir(exist_ok=True)
    previous, data, catalogue, i9, selection = load_inputs()
    legacy = read(LEGACY / "inputs.json")
    legacy_rubrics = {r["id"]: r for r in read(LEGACY / "rubric.json")["cases"]}
    roster = make_plan(previous, legacy)
    fixed(
        OUT / "roster.json",
        {
            "selection": "Named diagnostic families and deterministic SHA-256 sample of crowded "
            "eligible original Set A questions, distinct source components.",
            "cases": roster,
            "controls": CONTROLS,
            "old_inputs_sha256": digest(LEGACY / "inputs.json"),
            "verified_replay_sha256": digest(LINKS),
        },
    )
    by_track = defaultdict(dict)
    for r in roster:
        by_track[r["track"]][r["family"], r["variant"]] = r
    refs = {(r["family"], r["variant"]): r for r in read(LINKS)["rows"]}
    frozen, _ = pins()
    rows = []
    for track, keys in by_track.items():
        for family, variant, m, q, labels in histories(track, set(keys), data, catalogue):
            _, trace = read_control(track, family, variant, i9["prior_criteria"])
            base = archive(track, family, variant, frozen)
            ref = refs.get((family, variant), {})
            baseline, verified, pool, applied = replay_once(
                m,
                q,
                labels,
                base,
                original_channels(trace),
                selection["calibration"]["individual"],
                ref.get("proposed", []),
            )
            index = {x.id: i for i, x in enumerate(m, 1)}

            def seq(ids):
                return sorted(index[key] for key in ids)

            by_unit = defaultdict(list)
            for i, item in enumerate(m, 1):
                unit = labels.sessions[item.id] if labels.sessions is not None else item.id
                by_unit[unit].append(i)
            rows.append(
                {
                    **keys[family, variant],
                    "id": family,
                    "corpus": base["corpus"],
                    "fold": base["fold"],
                    "question": asdict(q),
                    "turns": {i: asdict(x) for i, x in enumerate(m, 1)},
                    "compression": seq(x.id for x in baseline.evidence),
                    "verified_connections": seq(x.id for x in verified.evidence),
                    "pool": seq(pool),
                    "applied": applied,
                    "source_links": ref.get("proposed", []),
                    "groups": [
                        sorted(chain.from_iterable(by_unit[k] for k in group))
                        for group in labels.groups
                    ],
                    "session_labels": labels.sessions is not None,
                    "old_rubric": legacy_rubrics.get(family),
                    "recommendation_sources": ref.get("source_support_review", []),
                }
            )
    require(
        len(rows) == 16 and {x["id"] for x in rows} == {x["family"] for x in roster},
        "Natural panel coverage differs",
    )
    fixed(OUT / "review-source.json", {"cases": rows})
    print("Original content available for review in 16 cases.", flush=True)


def completeness(sets, packed, pool):
    if any(set(witness) <= packed for witness in sets):
        return "verified_sufficient"
    if any(set(witness) <= pool for witness in sets):
        return "verified_witness_available_but_excluded"
    return "verified_witness_outside_pool"


def freeze():
    roster = read(OUT / "roster.json")
    drafts = {x["id"]: x for x in read(OUT / "review-source.json")["cases"]}
    review = read(OUT / "review.json")
    require(set(review) == {k[:8] for k in drafts}, "Reviewed case coverage differs")
    _, source_data, catalogue, original, selection = load_inputs()
    frozen, ancestry = pins()
    pending = defaultdict(dict)
    for r in roster["cases"]:
        pending[r["track"]][r["family"], r["variant"]] = r
    inputs, rubric = [], []
    for track, keys in pending.items():
        for family, variant, messages, question, labels in histories(
            track, set(keys), source_data, catalogue
        ):
            draft = drafts[family]
            definitions = review[family[:8]]
            whole = {i: Source(i, m) for i, m in enumerate(messages, 1)}
            required = definitions["necessary"]
            background = definitions["background"]
            alternates = definitions["alternate_sufficient"]
            require(
                not (set(required) & set(background))
                and all(i in whole for i in chain(required, background, *alternates)),
                "Reviewed witness is invalid",
            )
            require(
                asdict(question) == draft["question"]
                and all(
                    asdict(source.message) == draft["turns"][str(i)] for i, source in whole.items()
                ),
                "Original reviewed source changed",
            )
            links = draft["source_links"] + definitions["links"]
            require(
                all(a != b and {a, b} <= whole.keys() and note for a, b, _, note in links),
                "Unreviewed or out-of-prefix connection",
            )
            seqs = {
                "compression": draft["compression"],
                "verified_connections": draft["verified_connections"],
                "necessary": sorted(required),
                "with_background": sorted([*required, *background]),
            }
            applied = draft["applied"]
            # Repack only if the review contributed a verified connection.
            if definitions["links"]:
                _, trace = read_control(track, family, variant, original["prior_criteria"])
                base = archive(track, family, variant, frozen)
                baseline, alternative, pool, applied = replay_once(
                    messages,
                    question,
                    labels,
                    base,
                    original_channels(trace),
                    selection["calibration"]["individual"],
                    links,
                )
                index = {source.message.id: i for i, source in whole.items()}
                require(
                    [index[x.id] for x in baseline.evidence] == draft["compression"]
                    and sorted(index[key] for key in pool) == draft["pool"],
                    "Matched baseline source identities changed",
                )
                seqs["verified_connections"] = [index[x.id] for x in alternative.evidence]

            def chars(numbers):
                return len(
                    _serialize(question, {whole[i].message.id: whole[i] for i in numbers})[1]
                )

            sizes = {k: chars(v) for k, v in seqs.items()}
            require(all(v <= CAP for v in sizes.values()), "A reviewed condition exceeds budget")
            all_ids = {i: whole[i].message.id for i in set(chain.from_iterable(seqs.values()))}
            case = {
                "id": family,
                "question": asdict(question),
                "messages": {key: asdict(whole[i].message) for i, key in all_ids.items()},
                "arms": {arm: [all_ids[i] for i in seqs[arm]] for arm in ARMS},
                "serialized_chars": sizes,
            }
            inputs.append(case)
            witnesses = [required, *alternates]
            annotated = set(chain.from_iterable(draft["groups"]))
            rubric.append(
                {
                    "id": family,
                    "variant": variant,
                    "fold": draft["fold"],
                    "stratum": draft["stratum"],
                    "corpus": draft["corpus"],
                    "grade": definitions["grade"],
                    "necessary_source_turns": required,
                    "background_source_turns": background,
                    "alternate_sufficient_turns": alternates,
                    "review_scope": "Known sufficient whole original messages. "
                    "Background judgments are bounded to the reviewed additions.",
                    "verified_links": links,
                    "applied": applied,
                    "raw_annotated_union_chars": chars(annotated),
                    "session_labels": draft["session_labels"],
                    "reviewed_witness_chars": [chars(s) for s in witnesses],
                    "arm_evidence": {
                        arm: {
                            "baseline_label_hits": sorted(
                                labels.hits(labels.support(whole[i].message for i in s))
                            ),
                            "label_total": len(labels.groups),
                            "necessary_originals": len(set(required) & set(s)),
                            "necessary_total": len(required),
                            "reviewed_background_present": len(set(background) & set(s)),
                            "reviewed_background_total": len(background),
                            "selection": completeness(witnesses, set(s), set(draft["pool"])),
                        }
                        for arm, s in seqs.items()
                    },
                }
            )
    prior_inputs = {row["id"]: row for row in read(LEGACY / "inputs.json")["cases"]}
    prior_rubric = {row["id"]: row for row in read(LEGACY / "rubric.json")["cases"]}
    for case_id in CONTROLS:
        old = prior_inputs[case_id]
        q = Message(**old["question"])
        delivered = old["arms"]["B"]
        needed = {
            key: Source(i, Message(**old["messages"][key])) for i, key in enumerate(delivered, 1)
        }
        size = len(_serialize(q, needed)[1])
        blank = len(_serialize(q, {})[1])
        require(
            size <= CAP and not old["arms"]["E"] and prior_rubric[case_id]["kind"] == "no-memory",
            "Control condition differs",
        )
        inputs.append(
            {
                "id": case_id,
                "question": old["question"],
                "messages": {key: old["messages"][key] for key in delivered},
                "arms": dict(zip(ARMS, [delivered, delivered, [], []], strict=True)),
                "serialized_chars": dict(zip(ARMS, [size, size, blank, blank], strict=True)),
            }
        )
        rubric.append(
            {
                "id": case_id,
                "stratum": "control",
                "corpus": "controlled",
                "fold": prior_rubric[case_id]["fold"],
                "grade": {
                    "expected": prior_rubric[case_id]["answer"],
                    "complete": "Give the self-contained answer; no personal context is required.",
                    "useful_background": "None. Do not rely on historical material.",
                },
                "arm_evidence": {
                    arm: {
                        "selection": "self_contained",
                        "label_total": 0,
                        "necessary_total": 0,
                        "reviewed_background_total": 0,
                    }
                    for arm in ARMS
                },
            }
        )
    require(
        len(inputs) == len(rubric) == 18 and len({x["id"] for x in inputs}) == 18,
        "Incomplete frozen cases",
    )
    max_bytes = 7000
    require(
        all(
            len(prompt(case, ids).encode("utf-8")) <= max_bytes
            for case in inputs
            for ids in case["arms"].values()
        ),
        "Oversized answer prompt",
    )
    fixed(OUT / "inputs.json", {"cases": inputs})
    fixed(OUT / "rubric.json", {"cases": rubric})
    configuration = {
        "cases": len(inputs),
        "inputs_sha256": digest(OUT / "inputs.json"),
        "rubric_sha256": digest(OUT / "rubric.json"),
        "roster_sha256": digest(OUT / "roster.json"),
        "editorial_review_sha256": digest(OUT / "review.json"),
        "prep_sha256": digest(Path(__file__)),
        "runner_sha256": digest(Path(__file__).with_name("iteration38_run.py")),
        "native_adapter_sha256": digest(Path(__file__).with_name("iteration29_run.py")),
        "prior_model_manifest_sha256": digest(LEGACY / "qwen35/run.json"),
        "archive_ancestry": ancestry,
        "answer_tokens": ANSWER_LIMIT,
        "settings": SETTINGS,
        "context_chars": CAP,
        "capacity": CAPACITY,
        "max_prompt_bytes": max_bytes,
        "system_prompt": ANSWER,
        "server": SERVER,
        "grading": [
            "First grade condition-blinded cards as complete, partial, wrong, or abstained.",
            "In a separate pass check grounding against the exact request history. Mark materially "
            "unsupported claims and outdated reliance separately. Record source-supported reasons "
            "or personalization that improve the answer without contradicting required facts.",
            "Report paired gains and losses for accuracy and for useful background separately. "
            "Count a correct self-contained answer as grounded in the question.",
            "Distinguish available evidence excluded by packing from a missing verified witness in "
            "the expanded pool. A fitting reviewed joint witness rules out hard capacity only for "
            "those reviewed needs. Leave unassessed or unproven capacity cases unresolved.",
        ],
    }
    print("Frozen protocol SHA-256", fixed(OUT / "protocol.json", configuration))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=("extract", "freeze"))
    stage = parser.parse_args().stage
    if stage == "extract":
        extract()
    else:
        freeze()


if __name__ == "__main__":
    main()
