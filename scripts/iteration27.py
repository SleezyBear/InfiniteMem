"""Offline Set A comparison of answer scoring and context around a candidate."""

import argparse
from collections import defaultdict
from hashlib import sha256
from pathlib import Path
from time import perf_counter

from iteration22 import alternative, labelled, read_manual, separation
from iteration22_cross import MANIFEST as MINILM_PINS
from iteration22_cross import CrossEncoder
from iteration22_perf import BUDGET, check_ram, compression, exchanges, parity, timed
from iteration24 import original_inputs
from iteration24_cohort import spec
from iteration27_model import MANIFEST as QNLI_PINS
from iteration27_model import AnswerEncoder

from llm_memory_lab.external import write_json
from llm_memory_lab.iteration8 import digest, read
from llm_memory_lab.iteration8_runner import BatchEncoder, CachedModelBatches, open_store
from llm_memory_lab.iteration9 import fixed, read_control
from llm_memory_lab.iteration9_scoring import original_channels
from llm_memory_lab.iteration10 import load_inputs, require
from llm_memory_lab.iteration10_experiment import peak, roster
from llm_memory_lab.iteration12 import char_measure, judge_pack, paired
from llm_memory_lab.iteration13 import archive, pins
from llm_memory_lab.memory import assemble

OUT = Path("outputs/iteration27")
FOLDS = ("dev", "validation")
ARMS = ("A", "B", "C", "D-current", "D-prior", "E-current", "E-prior")


def rank(parts):
    return sha256("/".join(("iteration27", *parts)).encode()).hexdigest()


def cohort(previous, frozen):
    old = {r["family"] for r in read(Path("outputs/iteration22/cohort.json"))}
    direct = read(Path("outputs/iteration24/roster.json"))
    old.update(r["family"] for r in direct["pilot"] + sum(direct["relevance"].values(), []))
    scope = read(Path("outputs/iteration21/natural-scope.json"))
    planned = {}
    for fold in FOLDS:
        natural = [r for r in scope if r[2] == fold]
        index = {
            (r["family"], r["variant"]): r
            for r in read(Path(f"outputs/iteration21/{fold}.json"))["rows"]
        }
        single = [
            index[family, variant]
            for family, variant, _, _, track in natural
            if track == "convomem"
            and family not in old
            and (family, variant) in index
            and index[family, variant]["collisions"]["seeds"]
        ]
        small = sorted(single, key=lambda r: (r["collisions"]["seeds"], rank((r["family"],))))
        crowded = sorted(
            (r for r in single if 75 <= r["collisions"]["seeds"] <= 140),
            key=lambda r: rank((r["family"],)),
        )
        selected = [
            spec("convomem", (r["family"], r["variant"]), frozen) | {"stratum": stratum}
            for stratum, rows in (("small", small), ("crowded", crowded))
            for r in rows[:3]
        ]
        used = {r["family"] for r in selected}
        other = sorted(single, key=lambda r: rank((r["family"],)))
        selected += [
            spec("convomem", (r["family"], r["variant"]), frozen) | {"stratum": "natural"}
            for r in [r for r in other if r["family"] not in used][:2]
        ]
        reviewed = read_manual()
        natural_keys = {(r[0], r[1]): r[4] for r in natural}
        annotated = sorted(
            (
                key
                for key, row in reviewed.items()
                if key in natural_keys
                and key[0] not in {r["family"] for r in selected}
                and natural_keys[key] == "convomem"
                and row["direct"]
                and (row["separate"] or row["other"])
            ),
            key=lambda key: (key[0] in old, rank(key)),
        )
        selected += [
            spec("convomem", key, frozen) | {"stratum": "reviewed"} for key in annotated[:2]
        ]
        conversational = defaultdict(lambda: defaultdict(list))
        for family, variant, _, _, track in natural:
            key = family, variant
            if track == "conversational" and key in index and index[key]["collisions"]["seeds"]:
                row = index[key]
                conversational[family][row["history"]].append(row)
        paired_count = 0
        for family in sorted(conversational, key=lambda f: (f in old, rank((f,)))):
            prefixes = conversational[family]
            if len(prefixes) < 2:
                continue
            for scope_size in (min(prefixes), max(prefixes)):
                choice = min(
                    prefixes[scope_size],
                    key=lambda r: (r["collisions"]["seeds"], rank((r["variant"],))),
                )
                row = spec("conversational", (family, choice["variant"]), frozen)
                selected.append(row | {"stratum": "chronological"})
            paired_count += 1
            if paired_count == 2:
                break
        register = roster(previous, fold, "synthetic")
        for tag in ("strict", "strict", "reply", "correction", "association", "capacity"):
            chosen = {r["family"] for r in selected}
            keys = sorted(
                (
                    key
                    for key, row in register.items()
                    if key[1] == "base"
                    and key[0] not in chosen
                    and tag in row["tags"]
                    and (tag == "strict" or "strict" not in row["tags"])
                ),
                key=rank,
            )
            for key in sorted(keys, key=lambda key: key[0] in old):
                row = spec("synthetic", key, frozen)
                if row["pool"]:
                    selected.append(row | {"stratum": tag})
                    break
        require(len(selected) == 20, f"Unexpected {fold} panel size: {len(selected)}")
        planned[fold] = [r | {"fresh_family": r["family"] not in old} for r in selected]
    require(
        not {r["family"] for r in planned["dev"]} & {r["family"] for r in planned["validation"]},
        "Development and validation overlap",
    )
    return planned


def prepare():
    path = OUT / "protocol.json"
    require(not path.exists(), "Iteration 27 protocol already frozen")
    previous, _, _, _, _ = load_inputs()
    frozen, inputs = pins()
    planned = cohort(previous, frozen)
    scripts = (
        Path(__file__),
        Path(__file__).with_name("iteration27_model.py"),
        MINILM_PINS,
        QNLI_PINS,
    )
    protocol = {
        "roster": planned,
        "scripts": {p.as_posix(): digest(p) for p in scripts},
        "input_pins": inputs,
        "batch": 1,
        "budget": BUDGET,
        "max_ram_bytes": 500_000_000,
        "target_ram_bytes": 250_000_000,
        "pilot": [
            "first small and first crowded case, per model",
            "stop on >500 MB",
            "stop before full panel if any pilot arm exceeds 60 s per question",
        ],
        "follow_up": [
            "Require better question-weighted necessary-vs-explicit-distractor separation by "
            "at least 5 points in both folds versus its own A for context, or matching MiniLM "
            "condition for QNLI; require comparable labels on at least 5 validation questions",
            "Require no additional registered losses or supporting-turn losses relative to "
            "that comparator, and no increase in clearly wrong scores with answer-only background",
            "Require warm P95 added time at most 1 s and peak at most 500 MB; flag over 250 MB",
            "No automatic expansion or policy changes",
        ],
        "diagnostics": "Labelled challenge pairs are evaluator-only.",
        "chronology": "Earlier questions require strictly shorter original prefixes within family.",
    }
    fixed(path, protocol)
    print("Frozen", {f: [(r["stratum"], r["pool"]) for r in rr] for f, rr in planned.items()})


def ordered_ids(sources, ids):
    return tuple(sorted(ids, key=lambda k: sources[k].sequence))


def context_inventory(bundles, sources, channels, weights):
    links = defaultdict(set)
    for bundle in bundles:
        seed = bundle.seed.message.id
        for link in bundle.expansions:
            target = link.source.message.id
            links[seed].add(target)
            links[target].add(seed)
    for key, source in sources.items():
        if (parent := source.message.reply_to) in sources:
            links[key].add(parent)
            links[parent].add(key)
    groups = exchanges(bundles, sources)
    best = {}
    for group in groups:
        for key in group:
            if key not in best or len(group) > len(best[key]):
                best[key] = group
    lexical = channels["bm25"]
    semantic = channels["semantic"]
    ranking = sorted(
        sources,
        key=lambda key: (
            -weights.get(sources[key].sequence, 0),
            -lexical.get(sources[key].sequence, 0),
            -semantic.get(sources[key].sequence, -1),
            sources[key].sequence,
        ),
    )
    position = {key: order for order, key in enumerate(ranking)}
    return groups, best, links, position


def retrieved_background(key, best, links, position):
    excluded = set(best[key])
    external = position.keys() - excluded
    if not external:
        return ()
    target = min(links[key] & external or external, key=position.__getitem__)
    return tuple(item for item in best[target] if item not in excluded)


def prior_background(key, records, best, links, position):
    available = [item for item in records if item in position and item != key]
    if not available:
        return ()
    # Reuse the current question's archived lexical/semantic evidence and recorded links.
    target = min(available, key=lambda item: (item not in links[key], position[item]))
    return best[target]


def distinct(*parts):
    return tuple(dict.fromkeys(item for part in parts for item in part))


def leaders(scores):
    high = max(scores.values(), default=None)
    return [key for key, value in scores.items() if value == high]


class RequestScorer:
    def __init__(self, model, question, sources):
        self.model = model
        self.sources = sources
        self.question = model.tokenizer.encode(question.text, add_special_tokens=False).ids
        separators = 4 if isinstance(model, AnswerEncoder) else 3
        require(len(self.question) < model.limit - separators, "Question exceeds model input")
        self.window = model.limit - separators - len(self.question)

    def score(self, group):
        started = perf_counter()
        lines = [
            f"{self.sources[key].message.role}: {self.sources[key].message.text}" for key in group
        ]
        encoded = self.model.tokenizer.encode("\n".join(lines), add_special_tokens=False)
        truncated = encoded.offsets[self.window - 1][1] if len(encoded.ids) > self.window else None
        clipped = []
        if truncated is not None:
            cursor = 0
            for key, line in zip(group, lines, strict=True):
                cursor += len(line)
                if cursor > truncated:
                    clipped.append(key)
                cursor += 1
        inference = perf_counter()
        logit = self.model.logits(self.question, [encoded.ids[: self.window]])[0]
        end = perf_counter()
        check_ram()
        return {
            "input": group,
            "score": logit,
            "clipped": clipped,
            "tokens": len(encoded.ids),
            "kept": min(len(encoded.ids), self.window),
            "inference_ms": (end - inference) * 1000,
            "assessment_ms": (end - started) * 1000,
        }


def evaluate_diagnostics(
    scorer, necessary, support, irrelevant, separate, background, position, labels
):
    # This panel deliberately uses labels to construct known contrasts after all arm inputs
    # have been fixed. No resulting score is used in an arm or the prior-judgment ledger.
    order = position.__getitem__
    ranked = sorted(necessary, key=order)
    rows = []
    for kind, candidates in {
        "direct": necessary,
        "support": support - necessary,
        "irrelevant": irrelevant,
        "wrong-experience": separate,
    }.items():
        if not candidates:
            continue
        key = min(candidates, key=order)
        retrieved = background[key]
        helpful = tuple(p for child, p in labels.dependencies if child == key and p in position)
        direct = next((item for item in ranked if item != key), None)
        answer = (direct,) if direct else ()
        contrast = next((item for item in sorted(separate - {key}, key=order)), None)
        rival = (contrast,) if contrast else ()
        matched = ()
        reference = helpful or answer or retrieved
        if reference and irrelevant - separate - {key}:
            target = sum(len(scorer.sources[i].message.text) for i in reference)
            similar = min(
                irrelevant - separate - {key},
                key=lambda item: (
                    abs(len(scorer.sources[item].message.text) - target),
                    order(item),
                ),
            )
            matched = (similar,)
        tests = {"candidate": (key,)}
        for name, group in {
            "retrieved": retrieved,
            "dependency": helpful,
            "direct": answer,
            "matched-negative": matched,
            "separate": rival,
        }.items():
            if group:
                tests[name + "-only"] = group
                tests[name + "-with-candidate"] = distinct((key,), group)
        rows.append(
            {
                "kind": kind,
                "candidate": key,
                "tests": {name: scorer.score(group) for name, group in tests.items()},
            }
        )
    return rows


def request(
    model,
    spec_row,
    question,
    sources,
    bundles,
    weights,
    channels,
    baseline,
    labels,
    earlier,
    manual,
):
    start = perf_counter()
    groups, best, links, position = context_inventory(bundles, sources, channels, weights)
    ids = ordered_ids(sources, sources)
    scorer = RequestScorer(model, question, sources)
    setup_ms = (perf_counter() - start) * 1000

    results = {}
    for arm in ARMS:
        started = perf_counter()
        retrieval_ms = 0.0
        seen = {}
        assessed = {}
        observations = {}
        if arm == "B":
            for group in groups:
                row = scorer.score(group)
                observations[",".join(group)] = row
                for key in group:
                    if key not in assessed or row["score"] > assessed[key]["score"]:
                        assessed[key] = row
        else:
            for key in ids:
                begin = perf_counter()
                background = ()
                if arm == "C":
                    background = retrieved_background(key, best, links, position)
                elif arm.endswith("current"):
                    background = prior_background(key, leaders(seen), best, links, position)
                elif arm.endswith("prior"):
                    background = prior_background(key, earlier, best, links, position)
                local = best[key] if arm.startswith("E") else ()
                group = distinct((key,), local, background)
                if arm.endswith("current"):
                    seen[key] = results["A"]["scores"][key]
                retrieval_ms += (perf_counter() - begin) * 1000
                row = scorer.score(group)
                row["background"] = background
                assessed[key] = row
                observations[key] = row
        results[arm] = {
            "scores": {key: row["score"] for key, row in assessed.items()},
            "inputs": observations,
            "retrieval_ms": retrieval_ms,
            "request_ms": (perf_counter() - started) * 1000 + setup_ms,
            "inference_ms": sum(row["inference_ms"] for row in observations.values()),
            "peak_bytes": peak(),
        }
        if arm.endswith("current"):
            results[arm]["request_ms"] += results["A"]["request_ms"] - setup_ms
            results[arm]["inference_ms"] += results["A"]["inference_ms"]

    necessary, support, irrelevant, separate = labelled(sources, labels, [], None)
    if manual:
        necessary.update(k for k in sources if k in manual["direct"])
        support.update(k for k in sources if k in manual["anchors"])
        irrelevant.update(k for k in sources if k in manual["other"])
        separate.update(k for k in sources if k in manual["separate"])
        irrelevant |= separate
        irrelevant -= necessary | support
        separate &= irrelevant
    if spec_row["strict"]:
        irrelevant = set(sources)
    measure = char_measure(question, sources)
    first = assemble(question, bundles, BUDGET, measure=measure)
    original = {msg.id for msg in baseline.evidence}
    for result in results.values():
        values = result["scores"]
        packed = alternative(question, bundles, sources, first, baseline, measure, values)
        delivered = {msg.id for msg in packed.evidence}
        pair = paired(judge_pack(baseline, labels), judge_pack(packed, labels))
        result["evaluation"] = {
            "direct": separation(values, necessary, irrelevant),
            "support": separation(values, support - necessary, irrelevant),
            "separate": separation(values, necessary, separate),
            "paired": pair,
            "support_gained": len((delivered - original) & support),
            "support_lost": len((original - delivered) & support),
            "required_turn_gained": len((delivered - original) & necessary),
            "required_turn_lost": len((original - delivered) & necessary),
            "negative_delivered": len(delivered & irrelevant),
            "required_clipped": sum(
                len(set(r["clipped"]) & necessary) for r in result["inputs"].values()
            ),
            "support_clipped": sum(
                len(set(r["clipped"]) & support) for r in result["inputs"].values()
            ),
        }
    background = {key: retrieved_background(key, best, links, position) for key in ids}
    diagnostics = evaluate_diagnostics(
        scorer, necessary, support, irrelevant, separate, background, position, labels
    )
    a = results["A"]["scores"]
    leading = leaders(a)
    reverse_seen = {}
    reverse = {}
    for key in reversed(ids):
        group = distinct(
            (key,), prior_background(key, leaders(reverse_seen), best, links, position)
        )
        saved = results["D-current"]["inputs"][key]
        reverse[key] = saved if tuple(saved["input"]) == group else scorer.score(group)
        reverse_seen[key] = a[key]
    reverse_scores = {key: row["score"] for key, row in reverse.items()}
    return {
        "arms": results,
        "diagnostics": diagnostics,
        "labels": {
            "necessary": sorted(necessary),
            "support": sorted(support),
            "irrelevant": sorted(irrelevant),
            "separate": sorted(separate),
        },
        "ledger": {
            "question_id": question.id,
            "question": question.text,
            "prior_available": list(earlier),
            "leading": leading,
            "leading_known_negative": sum(key in irrelevant for key in leading),
            "scope": spec_row["history"],
        },
        "reverse": {
            "changed_inputs": sum(
                tuple(reverse[key]["input"]) != tuple(results["D-current"]["inputs"][key]["input"])
                for key in ids
            ),
            "direct": separation(reverse_scores, necessary, irrelevant),
            "scores": reverse_scores,
        },
        "setup_ms": setup_ms,
    }


def run(model_name, stage):
    path = OUT / "protocol.json"
    protocol = read(path)
    for name, sha in protocol["scripts"].items():
        require(digest(Path(name)) == sha, f"Frozen implementation differs: {name}")
    _, data, catalogue, prior, selection = load_inputs()
    calibration = selection["calibration"]["individual"]
    frozen, inputs = pins()
    require(protocol["input_pins"] == inputs, "Frozen inputs differ")
    specs = protocol["roster"][stage if stage in FOLDS else "dev"]
    if stage == "pilot":
        specs = [next(r for r in specs if r["stratum"] == name) for name in ("small", "crowded")]
    else:
        pilot = read(OUT / f"{model_name}-pilot.json")
        require(
            pilot["complete"]
            and max(row["request_ms"] for case in pilot["cases"] for row in case["arms"].values())
            <= 60_000,
            "Predeclared computational pilot gate failed",
        )
        if stage == "validation":
            require(read(OUT / f"{model_name}-dev.json")["complete"], "Finish development first")
    save = OUT / f"{model_name}-{stage}.json"
    require(not save.exists(), f"Existing results: {save}")
    embedder, embedding = timed(lambda: BatchEncoder(CachedModelBatches(), capacity=96))
    require(embedder.encoder.providers == ["CPUExecutionProvider"], "Embedder must be CPU-only")
    check_ram()
    model, loading = timed(CrossEncoder if model_name == "minilm" else AnswerEncoder)
    check_ram()
    scores = model.logits(
        model.tokenizer.encode("What city is the capital of France?", add_special_tokens=False).ids,
        [
            model.tokenizer.encode(text, add_special_tokens=False).ids
            for text in ("Paris is the capital of France.", "France contains several rivers.")
        ],
    )
    require(scores[0] > scores[1], "Unexpected positive score direction")
    results = {
        "protocol": digest(path),
        "model": model_name,
        "embedding_load": embedding,
        "model_load": loading,
        "sanity_logits": scores,
        "cases": [],
        "complete": False,
    }
    earlier = defaultdict(list)
    reviewed = read_manual()
    for row, messages, question, labels, _ in original_inputs(specs, data, catalogue):
        key = row["family"], row["variant"]
        ref = archive(row["track"], *key, frozen)
        _, trace = read_control(row["track"], *key, prior["prior_criteria"])
        channels = original_channels(trace)
        with open_store(OUT, None, len(messages)) as store:
            store.ingest(messages)
            with store.snapshot() as db:
                (bundles, sources, weights), archive_ms = timed(
                    lambda: compression(db, question, channels, calibration)
                )
        baseline = parity(bundles, sources, ref, question, labels)
        require(len(sources) == row["pool"] > 0, "Pool differs")
        history_ids = tuple(m.id for m in messages)
        earlier_records = []
        past = []
        if row["track"] == "conversational":
            for prefix, record in earlier[row["family"]]:
                if len(prefix) < len(history_ids) and history_ids[: len(prefix)] == prefix:
                    past.append(record["question_id"])
                    earlier_records.extend(record["leading"])
        manual = reviewed.get(key)
        if manual:
            require(
                all(messages[int(i) - 1].id == mid for i, mid in manual["identity"].items()),
                "Manual label source identity differs",
            )
            manual = {
                name: {messages[i - 1].id for i in manual[name]}
                for name in ("direct", "anchors", "other", "separate")
            }
        result = request(
            model,
            row,
            question,
            sources,
            bundles,
            weights,
            channels,
            baseline,
            labels,
            earlier_records,
            manual,
        )
        result["ledger"]["earlier_question_ids"] = past
        earlier[row["family"]].append((history_ids, result["ledger"]))
        result["ledger"]["serialized_bytes"] = len(
            str(
                {
                    "question": question.text,
                    "history_ids": history_ids,
                    "assessments": result["arms"]["A"]["scores"],
                }
            ).encode()
        )
        results["cases"].append(row | result | {"archived_discovery": archive_ms})
        results["peak_bytes"] = peak()
        write_json(save, results)
        print(
            model_name,
            stage,
            len(results["cases"]),
            row["stratum"],
            row["pool"],
            round(max(a["request_ms"] for a in result["arms"].values())),
            results["peak_bytes"],
            flush=True,
        )
    require(len(results["cases"]) == len(specs), "Set A scope incomplete")
    results["complete"] = True
    write_json(save, results)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=("prepare", "pilot", *FOLDS))
    parser.add_argument("--model", choices=("minilm", "qnli"))
    args = parser.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    if args.stage == "prepare":
        prepare()
    else:
        require(args.model is not None, "Specify a single model for this process")
        run(args.model, args.stage)


if __name__ == "__main__":
    main()
