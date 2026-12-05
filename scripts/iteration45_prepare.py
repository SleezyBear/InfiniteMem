"""Prepare an answering-only comparison using pinned releases and unchanged retrieval."""

import argparse
from collections import Counter, defaultdict
from dataclasses import asdict
from itertools import chain
from pathlib import Path
from time import perf_counter

from checkpoint4_local.engine import peak, single, store_for
from iteration22_perf import archived_pool
from iteration29_run import encode, read, save, sha
from iteration41_prepare import stable_id
from iteration45_run import ARMS, MAX_PROMPT_BYTES, OUT, ROOT, answering, percentile, prompt

from llm_memory_lab.external_data import (
    longmem_history,
    opaque,
    pinned_file,
    stream_json_array,
)
from llm_memory_lab.iteration8 import digest
from llm_memory_lab.iteration8_checkpoint3 import histories
from llm_memory_lab.iteration8_external import SPLIT_SEED, rows
from llm_memory_lab.iteration8_runner import BatchEncoder, CachedModelBatches
from llm_memory_lab.iteration8_threshold_eval import Labels
from llm_memory_lab.iteration10 import load_inputs, require
from llm_memory_lab.iteration13 import archive, pins
from llm_memory_lab.memory import Source, _serialize
from llm_memory_lab.store import Message

CAP = 6000
ARTIFACTS = ROOT / "outputs"
SCRATCH = OUT / "prepared"
RUBRIC = {
    "correctness": "correct / partly correct / incorrect / uncertain",
    "completeness": "all necessary facts / partial / missing / uncertain",
    "grounding": "supported / unsupported personal claims / uncertain",
    "outdated": "yes / no / uncertain",
    "abstention": "appropriate / missed / unwarranted / not applicable / uncertain",
    "explanation": "useful / absent / erroneous / not applicable / uncertain",
    "background": "helpful / neutral / harmful / uncertain",
    "unnecessary_history": "yes / no / uncertain",
    "failure_cause": "One or more of storage, discovery, selection, missing_support, "
    "relationship, capacity, answering, ambiguity, unresolved. Apply after unblinding.",
    "notes": "Cite concrete content. Mark questionable release references uncertain.",
}


def rank(*values):
    return sha(encode(["iteration45", *values]))


def old(iteration, name):
    return read(ARTIFACTS / f"iteration{iteration}" / name)


def prior_components(units):
    exposed = set()

    def visit(node):
        if isinstance(node, dict):
            for k, v in node.items():
                if k in units:
                    exposed.add(units[k]["cluster"])
                visit(v)
        elif isinstance(node, list):
            for element in node:
                visit(element)
        elif isinstance(node, str) and node in units:
            exposed.add(units[node]["cluster"])

    files = (
        (21, "source-review.json"),
        (22, "cohort.json"),
        (24, "roster.json"),
        (27, "protocol.json"),
        (29, "rubric.json"),
        (31, "links-protocol.json"),
        (32, "replay.json"),
        (35, "protocol.json"),
        (38, "roster.json"),
        (39, "pilot.json"),
        (41, "roster.json"),
        (41, "expanded/roster.json"),
        (44, "cases.json"),
    )
    for iteration, path in files:
        source = ARTIFACTS / f"iteration{iteration}" / path
        if source.is_file():
            visit(read(source))
    return exposed


def set_a_roster(units):
    reserve = set(old(41, "completed/final-reserve.json")["components"]["set_a_components"])
    exposed = prior_components(units)
    reviewed = {(r["id"], r["variant"]) for r in old(38, "rubric.json")["cases"] if "variant" in r}
    selection = []
    for track in ("convomem", "conversational"):
        for row in old(30, f"{track}.json")["rows"]:
            family, variant = row["family"], row["variant"]
            cluster = units[family]["cluster"]
            if cluster in reserve:
                continue
            if (family, variant) in reviewed:
                novelty = "reused_answer_diagnostic"
            elif cluster in exposed:
                novelty = "previously_examined_set_a_family"
            else:
                novelty = "no_prior_targeted_review_located"
            packed, found = (row["outcomes"][k]["hits"] for k in ("6000", "unrestricted"))
            selection.append(
                {
                    "track": track,
                    "family": family,
                    "variant": variant,
                    "cluster": cluster,
                    "dataset": row["corpus"],
                    "kind": row["category"] or "recall",
                    "history": row["history"],
                    "novelty": novelty,
                    "packed_miss": len(packed) < row["groups"],
                    "selection_miss": len(packed) < len(found),
                }
            )
    counts, families, strata = Counter(), Counter(), Counter()
    quotas = {"convomem": 124, "rumba": 36, "lufy": 44}
    chosen = [r for r in selection if r["novelty"] == "reused_answer_diagnostic"]
    selection = [r for r in selection if r not in chosen]
    for row in chosen:
        counts[row["dataset"]] += 1
        families[row["cluster"]] += 1
    for dataset, quota in quotas.items():
        eligible = [r for r in selection if r["dataset"] == dataset]
        while len(eligible) and counts[dataset] < quota:
            row = min(
                eligible,
                key=lambda r: (
                    families[r["cluster"]],
                    r["novelty"] != "no_prior_targeted_review_located",
                    strata[dataset, r["kind"], r["history"] >= 1000],
                    r["packed_miss"] != (counts[dataset] % 4 == 0),
                    rank(r["family"], r["variant"]),
                ),
            )
            eligible.remove(row)
            families[row["cluster"]] += 1
            counts[dataset] += 1
            strata[dataset, row["kind"], row["history"] >= 1000] += 1
            chosen.append(row)
    return chosen


def release_answers(data, chosen):
    answers = {}
    convos = defaultdict(list)
    wanted = {r["family"] for r in chosen}
    for case in data["convomem"]["assignments"]["A"]:
        if case["key"] in wanted:
            convos[case["source"]].append(case)
    for source, cases in convos.items():
        file = Path(source)
        require(digest(file) == data["convomem"]["files"][source], "ConvoMem source pin differs")
        raw = read(file)["evidence_items"]
        for case in cases:
            answers[case["key"]] = (raw[case["row"]]["answer"], case["category"])
    lufy, _ = pinned_file("lufy", "qa.jsonl")
    for index, row in enumerate(rows(lufy)):
        owner = opaque(SPLIT_SEED, "lufy", row["user_name"])
        family = opaque(owner, row["conversation_id"])
        if family in wanted:
            answers[opaque(family, "qa", index)] = (row.get("answer"), "recall")
    rumba, _ = pinned_file("rumba", "rumba-en.jsonl")
    for row in rows(rumba):
        family = opaque(SPLIT_SEED, "rumba", row["conversation_idx"])
        if family in wanted:
            answers[opaque(family, "qa", row["id"])] = (row.get("answer"), row["category"])
    return answers


def evidence(ids, labels):
    relevant = set(ids) if labels.sessions is None else {labels.sessions[k] for k in ids}
    return sorted(labels.hits(relevant))


def evaluate(spec, messages, question, labels, reference, packed, pool, timing, reviewed=None):
    all_sources = {m.id: Source(i, m) for i, m in enumerate(messages, 1)}
    explicit = {m.id: m.reply_to for m in messages if m.reply_to in all_sources}
    for child, parent in labels.dependencies:
        if parent in all_sources:
            require(child not in explicit or explicit[child] == parent, "Separate dependencies")
            explicit[child] = parent

    def order(ids):
        return sorted(set(ids), key=lambda k: all_sources[k].sequence)

    def with_parents(ids):
        output, queue = set(ids), list(ids)
        while queue:
            parent = explicit.get(queue.pop())
            if parent and parent not in output:
                output.add(parent)
                queue.append(parent)
        return order(output)

    def chars(ids):
        return len(_serialize(question, {k: all_sources[k] for k in ids})[1])

    def brief(ids):
        return (
            len(
                prompt(
                    {
                        "question": asdict(question),
                        "messages": {k: asdict(all_sources[k].message) for k in ids},
                    },
                    ids,
                ).encode("utf-8")
            )
            <= MAX_PROMPT_BYTES
        )

    required = set(chain.from_iterable(labels.groups))
    registered = (
        required
        if labels.sessions is None
        else {k for k in all_sources if labels.sessions[k] in required}
    )
    grade = {"expected": reference, "criteria": RUBRIC}
    manual = read(OUT / "source-review.json").get(spec["id"])
    background, support, alternates = [], [], []
    if manual:
        witness = manual["necessary"]
        background = manual["background"]
        grade["source_review"] = manual["note"]
        method = "iteration45_ai_reviewed_originals"
    elif reviewed:
        witness = [messages[i - 1].id for i in reviewed["necessary"]]
        background = [messages[i - 1].id for i in reviewed["background"]]
        alternates = [
            [messages[i - 1].id for i in values] for values in reviewed["alternate_sufficient"]
        ]
        grade |= reviewed["grade"]
        method = "prior_ai_reviewed_originals"
    elif not required:
        witness = []
        method = "registered_abstention_or_self_contained"
    else:
        witness = list(registered)
        method = (
            "complete_release_annotated_sessions_unreviewed"
            if labels.sessions
            else ("release_evidence_unreviewed")
        )
    direct = set(witness)
    witness = with_parents(witness)
    support = order((set(witness) - direct) | set((manual or {}).get("support", [])))
    expanded = with_parents([*witness, *background])
    full_fits = chars(expanded) <= CAP and brief(expanded)
    sufficient_fits = chars(witness) <= CAP and brief(witness)
    if not full_fits:
        expanded = witness
    arms = {"no_memory": [], **packed, "necessary": witness, "background": expanded}
    metrics = {}
    baseline = set(packed["compression"])
    found = set(pool["compression"])
    witnesses = [set(witness), *(set(with_parents(v)) for v in alternates)]
    if not required and not witness:
        diagnosis = "self_contained_or_abstention"
    elif (reviewed or manual) and any(v <= baseline for v in witnesses):
        diagnosis = "reviewed_sufficient_context_delivered"
    elif (reviewed or manual) and (
        sufficient_fits or any(chars(v) <= CAP and brief(order(v)) for v in alternates)
    ):
        diagnosis = (
            "reviewed_witness_found_but_omitted"
            if any(v <= found for v in witnesses)
            else "reviewed_witness_not_in_candidate_pool"
        )
    else:
        diagnosis = "capacity_or_sufficiency_unresolved"
    for arm, ids in arms.items():
        retained = set(ids)
        hit = evidence(ids, labels)
        before = set(evidence(baseline, labels))
        metrics[arm] = {
            "delivered_groups": hit,
            "gain_vs_compression": sorted(set(hit) - before),
            "loss_vs_compression": sorted(before - set(hit)),
            "support_ids": order(retained & set(support)),
            "background_ids": order(retained & set(background)),
            "current_state_delivered": (
                manual["updated"] in retained if manual and "updated" in manual else None
            ),
            "superseded_state_delivered": (
                manual["outdated"] in retained if manual and "outdated" in manual else None
            ),
            "irrelevant_ids": order(retained & set(labels.irrelevant)),
            "broken_dependencies": [
                [c, p] for c, p in explicit.items() if c in retained and p not in retained
            ],
            "chars": chars(ids),
        }
    rubric = spec | {
        "question": question.text,
        "grade": grade,
        "label_total": len(labels.groups),
        "storage_groups": evidence(all_sources, labels),
        "found_groups": {k: evidence(v, labels) for k, v in pool.items()},
        "reference_method": method,
        "reference_qualification": bool(reviewed or manual) or not required,
        "known_support_total": len(support),
        "known_background_total": len(background),
        "background_evaluated": bool((reviewed or manual) and background and full_fits),
        "minimum_capacity_proven": False,
        "diagnosis": diagnosis,
        "annotated_original_chars": chars(registered),
        "reference_chars": chars(witness),
        "timing": timing,
        "metrics": metrics,
    }
    if not sufficient_fits or any(chars(ids) > CAP or not brief(ids) for ids in arms.values()):
        return {"exclusion": "whole_original_context_unavailable_within_limits", "rubric": rubric}
    included = set(chain.from_iterable(arms.values()))
    public = {
        "id": spec["id"],
        "question": asdict(question),
        "messages": {key: asdict(all_sources[key].message) for key in order(included)},
        "arms": arms,
        "serialized_chars": {k: metrics[k]["chars"] for k in ARMS},
    }
    return {"case": public, "rubric": rubric}


def profile(store, question, calibration, policy):
    row = single(store, question, calibration, policy)
    return list(row.packed), list(row.expanded), row.pipeline_ms


def set_a(chosen, data, catalogue, protocol, calibration, refresh):
    if refresh:
        reviews = read(OUT / "source-review.json")
        extra = {
            r["rubric"]["id"]
            for file in SCRATCH.glob("*.json")
            if (r := read(file)) and r["rubric"]["kind"].startswith("Abstention")
        }
        chosen = [
            row
            for row in chosen
            if rank(row["track"], row["family"], row["variant"])[:24] in reviews.keys() | extra
        ]
    pending = defaultdict(dict)
    for row in chosen:
        pending[row["track"]][row["family"], row["variant"]] = row
    answers = release_answers(data, chosen)
    reviews = old(38, "review.json")
    scope, ancestry = pins()
    count = 0
    for track, keys in pending.items():
        for family, variant, messages, question, labels in histories(
            track, set(keys), data, catalogue
        ):
            row = keys[family, variant]
            identity = rank(track, family, variant)[:24]
            if not refresh and (SCRATCH / f"{identity}.json").exists():
                continue
            answer, kind = answers.get(family if track == "convomem" else variant, (None, None))
            spec = row | {"id": identity, "kind": kind or row["kind"]}
            require(answer is not None, "An eligible row has no release answer")
            archived = archive(track, family, variant, scope)
            _, pool, _, _, result = archived_pool(
                track,
                family,
                variant,
                messages,
                question,
                labels,
                archived,
                protocol,
                calibration,
            )
            with store_for(OUT, False, None, len(messages)) as store:
                started = perf_counter()
                store.ingest(messages)
                ingest = (perf_counter() - started) * 1000
                p, o, ms = profile(store, question, calibration, "production")
            timing = {
                "production_ms": ms,
                "production_ingest_ms": ingest,
                "compression_ms": None,
                "compression_source": "verified_archived_score_replay",
                "compression_archive": ancestry,
                "preparation_process_peak_bytes": peak(),
            }
            reviewed = (
                reviews.get(family[:8]) if row["novelty"] == "reused_answer_diagnostic" else None
            )
            # RUMBA's linked session for an abstention question is a distractor lead.
            assessment_labels = Labels([]) if spec["kind"].startswith("Abstention") else labels
            record = evaluate(
                spec,
                messages,
                question,
                assessment_labels,
                answer,
                {"production": p, "compression": [m.id for m in result.evidence]},
                {"production": o, "compression": sorted(pool)},
                timing,
                reviewed,
            )
            save(SCRATCH / f"{identity}.json", record)
            count += 1
            if count % 20 == 0:
                print(f"Set A prepared {count}", flush=True)


def longmem():
    path, _ = pinned_file("longmemeval", "longmemeval_s_cleaned.json")
    oracle, _ = pinned_file("longmemeval", "longmemeval_oracle.json")
    prior = list(stream_json_array(oracle))
    exemplar = [
        next(r for r in prior if r["question_type"] == kind)
        for kind in ("knowledge-update", "single-session-user")
    ]
    used = {row["question_id"].removesuffix("_abs") for row in exemplar}
    sessions = set(chain.from_iterable(row["answer_session_ids"] for row in exemplar))
    sample = sorted(enumerate(prior), key=lambda pair: rank(pair[1]["question_id"]))
    selected, counts = {}, Counter()
    for _, row in sample:
        identity = row["question_id"].removesuffix("_abs")
        category = row["question_type"] + (
            "/abstention" if row["question_id"].endswith("_abs") else ""
        )
        gold = set(row["answer_session_ids"])
        if identity in used or gold & sessions or counts[category] >= 3:
            continue
        selected[row["question_id"]] = identity
        used.add(identity)
        sessions |= gold
        counts[category] += 1
    for index, row in enumerate(stream_json_array(path)):
        if row["question_id"] not in selected:
            continue
        history = longmem_history(row, index, "iteration45")
        case = history.cases[0]
        if case.labels.turn_uncertain or case.labels.session_unresolved or not history.messages:
            continue
        category = row["question_type"] + ("/abstention" if case.labels.abstention else "")
        messages = history.messages
        groups = [] if case.labels.abstention else [[k] for k in sorted(case.labels.turn_ids)]
        if not groups and not case.labels.abstention:
            continue
        yield [
            (
                {
                    "id": rank("longmemeval", row["question_id"])[:24],
                    "dataset": "longmemeval",
                    "cluster": f"longmemeval/{selected[row['question_id']]}",
                    "kind": category,
                    "history": len(messages),
                    "novelty": "external_question_family",
                    "track": "external",
                },
                messages,
                case.question,
                Labels(groups),
                case.labels.answer,
            )
        ]


def locomo():
    path, _ = pinned_file("locomo", "locomo10.json")
    for row in read(path)[2:]:  # Iteration 41 inspected the first two dialogues.
        scope = row["conversation"]
        prefix = sorted(
            (int(k.split("_")[1]), k, values)
            for k, values in scope.items()
            if isinstance(values, list)
        )
        messages = [
            Message(
                v["dia_id"],
                f"{row['sample_id']}/{k}",
                scope[k + "_date_time"],
                f"speaker:{v['speaker']}",
                v["text"],
            )
            for _, k, values in prefix
            for v in values
        ]
        lookup = {v["dia_id"]: v for _, _, values in prefix for v in values}
        candidates = defaultdict(list)
        for index, qa in enumerate(row["qa"]):
            gold = qa.get("evidence") or []
            if (
                not gold
                or "answer" not in qa
                or not set(gold) <= lookup.keys()
                or any(any(k in lookup[mid] for k in ("img_url", "blip_caption")) for mid in gold)
            ):
                continue
            candidates[qa["category"]].append((index, qa))
        block = []
        for kind, options in sorted(candidates.items()):
            index, qa = min(options, key=lambda option: rank(row["sample_id"], option[0]))
            identity = rank("locomo", row["sample_id"], index)[:24]
            spec = {
                "id": identity,
                "dataset": "locomo",
                "cluster": f"locomo/{row['sample_id']}",
                "history": len(messages),
                "kind": f"category-{kind}",
                "track": "external",
                "novelty": "external_question_family",
            }
            question = Message(identity, "held-out", "", "user", qa["question"])
            block.append(
                (spec, messages, question, Labels([[k] for k in qa["evidence"]]), qa["answer"])
            )
        if block:
            yield block


def external(calibration, requested, refresh):
    reviews = read(OUT / "source-review.json")
    encoder = BatchEncoder(CachedModelBatches(), capacity=96)
    require(encoder.encoder.providers == ["CPUExecutionProvider"], "CPU engine expected")
    feeds = {"locomo": locomo, "longmemeval": longmem}
    for dataset in requested:
        for block in feeds[dataset]():
            pending = [
                case
                for case in block
                if (
                    case[0]["id"] in reviews
                    if refresh
                    else not (SCRATCH / f"{case[0]['id']}.json").exists()
                )
            ]
            if not pending:
                continue
            messages = pending[0][1]
            with store_for(OUT, False, encoder, len(messages)) as store:
                started = perf_counter()
                store.ingest(messages)
                ingest = (perf_counter() - started) * 1000
                for spec, source, question, labels, answer in pending:
                    require(source is messages, "Shared history scope differs")
                    p, o, p_ms = profile(store, question, calibration, "production")
                    c, g, c_ms = profile(store, question, calibration, "compress")
                    timing = {
                        "production_ms": p_ms,
                        "compression_ms": c_ms,
                        "shared_history_ingest_ms": ingest,
                        "preparation_process_peak_bytes": peak(),
                        "profile_scope": f"shared store for {len(block)} questions",
                    }
                    result = evaluate(
                        spec,
                        messages,
                        question,
                        labels,
                        answer,
                        {"production": p, "compression": c},
                        {"production": o, "compression": g},
                        timing,
                    )
                    save(SCRATCH / f"{spec['id']}.json", result)
            print(
                f"{dataset} prepared {len(pending)} question(s), {len(messages)} turns", flush=True
            )


def controls():
    prior = {r["id"]: r for r in old(29, "rubric.json")["cases"]}
    for raw in old(29, "inputs.json")["cases"]:
        row = prior[raw["id"]]
        if (
            row["kind"] not in {"no-memory", "insufficient", "uncertain"}
            or row["origin"] != "controlled"
        ):
            continue
        identity = raw["id"]
        ids = list(raw["messages"])
        spec = {
            "id": identity,
            "dataset": "authored_controls",
            "cluster": identity,
            "history": None,
            "kind": row["kind"],
            "track": "authored",
            "novelty": "reused_authored_control",
        }
        review = {"necessary": [], "background": [], "alternate_sufficient": [], "grade": {}}
        if row["kind"] != "no-memory":
            review["necessary"] = [ids.index(k) + 1 for k in raw["arms"]["E"]]
        sources = [Message(**raw["messages"][k]) for k in ids]
        packed = {"production": raw["arms"]["production"], "compression": raw["arms"]["B"]}
        pools = {
            "production": row["retrieval"]["production"]["expanded"],
            "compression": row["retrieval"]["compress"]["expanded"],
        }
        result = evaluate(
            spec,
            sources,
            Message(**raw["question"]),
            Labels([]),
            row["answer"],
            packed,
            pools,
            {"source": "iteration29 frozen case"},
            review,
        )
        save(SCRATCH / f"{identity}.json", result)


def stress():
    cases = {
        "pump-calibration": (
            "growth-25000",
            "historical_reason",
            "Wait for the motor to coast to a complete standstill, otherwise the gauge reads high.",
        ),
        "028aad7d48cdc6bc16e4867a24c4ca44": (
            "growth-2500",
            "correction",
            "Stock was unsettled before reserving the upper shelf "
            "for replacement trays. Malik relieves the west stall after lunch. Fasten side covers "
            "if the pennants point north. Move the second urn away from the cold wall.",
        ),
        "03ce94d3f604886afaadc9ead03be0d8": (
            "growth-2500",
            "similar_experience",
            "Ivo will bring his high-bed truck. Check in with Meera on the blue radio channel.",
        ),
        "0be82acf0acfa1e679d0e0d9babe6db0": (
            "growth-2500",
            "clarification",
            "Put headphones on the overnight technician.",
        ),
        "204274aa7edb1158f4a26af0c4012271": (
            "growth-2500",
            "accepted_proposal",
            "Try the solvent against the bottom corner under "
            "the rail. Leave the copper pins in their holes, move the upper panel on its padded "
            "carrier, and notify the owner through the conservator on duty.",
        ),
    }
    previous, data, catalogue, protocol, selection = load_inputs()
    calibration = selection["calibration"]["individual"]
    config, _ = pins()
    reserve = old(41, "completed/final-reserve.json")["components"]["set_a_components"]
    keys = {(family, value[0]) for family, value in cases.items()}
    for family, variant, messages, question, labels in histories(
        "synthetic", keys, data, catalogue
    ):
        identity = rank("stress", family, variant)[:24]
        if (SCRATCH / f"{identity}.json").exists():
            continue
        cluster = previous["units"][family]["cluster"]
        require(cluster not in reserve, "Reserved family reached the stress cohort")
        _, pool, _, _, result = archived_pool(
            "synthetic",
            family,
            variant,
            messages,
            question,
            labels,
            archive("synthetic", family, variant, config),
            protocol,
            calibration,
        )
        _, kind, expected = cases[family]
        with store_for(OUT, False, None, len(messages)) as store:
            started = perf_counter()
            store.ingest(messages)
            ingest = (perf_counter() - started) * 1000
            p, o, ms = profile(store, question, calibration, "production")
        required = set(chain.from_iterable(labels.groups))
        review = {
            "necessary": [i for i, m in enumerate(messages, 1) if m.id in required],
            "background": [i for i, m in enumerate(messages, 1) if m.id in labels.optional],
            "alternate_sufficient": [],
            "grade": {},
        }
        spec = {
            "id": identity,
            "dataset": "authored_stress",
            "cluster": cluster,
            "kind": kind,
            "track": "synthetic",
            "history": len(messages),
            "novelty": "reused_authored_stress",
        }
        output = evaluate(
            spec,
            messages,
            question,
            labels,
            expected,
            {"production": p, "compression": [m.id for m in result.evidence]},
            {"production": o, "compression": pool},
            {
                "production_ms": ms,
                "production_ingest_ms": ingest,
                "preparation_process_peak_bytes": peak(),
                "compression_source": "verified_archived_score_replay",
            },
            review,
        )
        save(SCRATCH / f"{identity}.json", output)
        print(f"Prepared authored {kind}: {len(messages)} turns", flush=True)


def review_saved_longmem(records):
    """Apply source judgments where the complete release witness was already saved."""
    reviews = read(OUT / "source-review.json")
    for record in records:
        rubric = record["rubric"]
        review = reviews.get(rubric["id"])
        if not review or rubric["dataset"] != "longmemeval":
            continue
        case = record["case"]
        necessary = set(case["arms"]["necessary"])
        require(necessary == set(review["necessary"]), "Reviewed LongMemEval witness changed")
        require(len(necessary) == rubric["label_total"], "Expected singleton evidence groups")
        rubric["reference_method"] = "iteration45_ai_reviewed_originals"
        rubric["reference_qualification"] = True
        rubric["grade"]["source_review"] = review["note"]
        if necessary <= set(case["arms"]["compression"]):
            rubric["diagnosis"] = "reviewed_sufficient_context_delivered"
        elif len(rubric["found_groups"]["compression"]) == len(necessary):
            rubric["diagnosis"] = "reviewed_witness_found_but_omitted"
        else:
            rubric["diagnosis"] = "reviewed_witness_not_in_candidate_pool"
        background = set(review["background"])
        if not background:
            continue
        witness = necessary | background
        ordered = next((ids for ids in case["arms"].values() if witness <= set(ids)), None)
        require(ordered is not None, "No archived arm verifies the original order")
        selected = [key for key in ordered if key in witness]
        question = Message(**case["question"])
        sources = {
            key: Source(i, Message(**case["messages"][key])) for i, key in enumerate(selected, 1)
        }
        chars = len(_serialize(question, sources)[1])
        require(
            chars <= CAP and len(prompt(case, selected).encode()) <= MAX_PROMPT_BYTES,
            "Reviewed LongMemEval background does not fit",
        )
        case["arms"]["background"] = selected
        case["serialized_chars"]["background"] = chars
        rubric["metrics"]["background"] = rubric["metrics"]["necessary"] | {"chars": chars}
        rubric["background_evaluated"] = True
        rubric["known_background_total"] = len(background)
        for arm, ids in case["arms"].items():
            rubric["metrics"][arm]["background_ids"] = [key for key in ids if key in background]


def review_saved_updates(records):
    updates = old(41, "expanded/update-semantic-review.json")
    for record in records:
        if "case" not in record:
            continue
        rubric = record["rubric"]
        if rubric["dataset"] != "convomem":
            continue
        reviewed = updates.get(stable_id("set-a", "convomem", rubric["family"], rubric["variant"]))
        if reviewed is None or reviewed["roles"][1] != "E":
            continue
        old_id, current = reviewed["original_ids"]
        old_role = reviewed["roles"][0]
        rubric["temporal_review"] = reviewed
        for arm, ids in record["case"]["arms"].items():
            states = rubric["metrics"][arm]
            if states.get("current_state_delivered") is None:
                states["current_state_delivered"] = current in ids
            if old_role == "M" and states.get("superseded_state_delivered") is None:
                states["superseded_state_delivered"] = old_id in ids
            if old_role == "S":
                if old_id in ids and old_id not in states["support_ids"]:
                    states["support_ids"].append(old_id)
                if current in ids and old_id not in ids:
                    edge = [current, old_id]
                    if edge not in states["broken_dependencies"]:
                        states["broken_dependencies"].append(edge)


def freeze():
    records = [read(path) for path in sorted(SCRATCH.glob("*.json"))]
    inventory = Counter(r["rubric"]["dataset"] for r in records)
    require(
        inventory
        == {
            "convomem": 124,
            "lufy": 44,
            "rumba": 36,
            "locomo": 32,
            "longmemeval": 28,
            "authored_controls": 8,
            "authored_stress": 5,
        },
        "The preregistered preparation inventory is incomplete",
    )
    review_saved_longmem(records)
    review_saved_updates(records)
    for record in records:
        record["rubric"]["grade"]["criteria"] = RUBRIC
    included = [r for r in records if "case" in r]
    excluded = [r for r in records if "exclusion" in r]
    require(0 < len(included) <= 400, "Panel size out of scope")
    # Queue in round-robin strata. The first block represents different corpora and kinds.
    buckets = defaultdict(list)
    for row in sorted(included, key=lambda r: rank(r["case"]["id"])):
        rub = row["rubric"]
        buckets[rub["dataset"]].append(row)
    ordered = []
    while buckets:
        for dataset in sorted(buckets, key=lambda k: rank(k)):
            bucket = buckets[dataset]
            previous = next(
                (r["rubric"] for r in reversed(ordered) if r["rubric"]["dataset"] == dataset), {}
            )
            index = next(
                (
                    i
                    for i, v in enumerate(bucket)
                    if v["rubric"]["kind"] != previous.get("kind")
                    and v["rubric"]["cluster"] != previous.get("cluster")
                ),
                0,
            )
            ordered.append(bucket.pop(index))
        buckets = {k: v for k, v in buckets.items() if v}
    save(OUT / "inputs.json", [r["case"] for r in ordered])
    save(OUT / "rubric.json", [r["rubric"] for r in ordered])
    save(OUT / "excluded.json", excluded)
    usage = []
    complete = old(38, "answers/complete.json")
    for key, expected in complete["receipts"].items():
        source = ARTIFACTS / "iteration38" / "answers" / f"{key}.json"
        require(digest(source) == expected, "Prior answer receipt differs")
        row = read(source)
        if "reuse" not in row:
            usage.append(row["remote_ms"])
    pinned = (
        "outputs/iteration45/inputs.json",
        "outputs/iteration45/rubric.json",
        "outputs/iteration45/excluded.json",
        "outputs/iteration45/source-review.json",
        "scripts/iteration45_prepare.py",
        "scripts/iteration45_run.py",
        "scripts/iteration45_report.py",
        "scripts/iteration29_run.py",
        "scripts/iteration38_run.py",
        "outputs/iteration29/qwen35/run.json",
        "outputs/iteration31/trigger-panel.json",
        "outputs/iteration12/freeze.json",
        "outputs/iteration12/fresh.json",
        "outputs/iteration12/protocol.json",
        "outputs/iteration8/checkpoint2/protocol.json",
        "outputs/iteration9/selection.json",
        "outputs/iteration41/expanded/update-semantic-review.json",
        "docs/datasets.manifest.json",
        "scripts/checkpoint4_local/engine.py",
        "scripts/iteration41_prepare.py",
        "src/llm_memory_lab/memory.py",
        "src/llm_memory_lab/assembly.py",
        "src/llm_memory_lab/iteration11_rules.py",
        "requirements.lock",
        "requirements-semantic.lock",
    )
    save(
        OUT / "protocol.json",
        {
            "sha256": {name: digest(ROOT / name) for name in pinned},
            "answering": answering(),
            "historical_api_ms": {
                "n": len(usage),
                "median": percentile(usage, 0.5),
                "p95": percentile(usage, 0.95),
                "max": max(usage),
            },
            "scoring": RUBRIC,
            "fixed_context_chars": CAP,
            "reused_diagnostics_report_separately": True,
            "population_counts": dict(Counter(r["rubric"]["dataset"] for r in ordered)),
            "prepared_counts_including_exclusions": dict(inventory),
        },
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=("set-a", "external", "controls", "stress", "freeze"))
    parser.add_argument("--dataset", choices=("locomo", "longmemeval"), action="append")
    parser.add_argument("--refresh-reviewed", action="store_true")
    args = parser.parse_args()
    OUT.mkdir(exist_ok=True)
    SCRATCH.mkdir(exist_ok=True)
    require(not (OUT / "protocol.json").exists(), "Iteration 45 is already frozen")
    if args.stage == "set-a":
        previous, data, catalogue, protocol, selection = load_inputs()
        set_a(
            set_a_roster(previous["units"]),
            data,
            catalogue,
            protocol,
            selection["calibration"]["individual"],
            args.refresh_reviewed,
        )
    elif args.stage == "external":
        external(
            old(9, "selection.json")["calibration"]["individual"],
            args.dataset or ["locomo", "longmemeval"],
            args.refresh_reviewed,
        )
    elif args.stage == "controls":
        controls()
    elif args.stage == "stress":
        stress()
    else:
        freeze()


if __name__ == "__main__":
    main()
