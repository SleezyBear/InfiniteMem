"""Freeze and replay the expanded annotation population from archived scores."""

from collections import Counter, defaultdict
from dataclasses import asdict
from operator import itemgetter
from pathlib import Path

from iteration22_perf import archived_pool
from iteration41_prepare import OUT, ROOT, stable_id

from llm_memory_lab.iteration8 import digest, read
from llm_memory_lab.iteration8_checkpoint3 import histories
from llm_memory_lab.iteration9 import fixed
from llm_memory_lab.iteration10 import load_inputs, require
from llm_memory_lab.iteration13 import archive, pins

EXP = OUT / "expanded"
CAP = 6000


def roster(previous, catalogue):
    original = read(OUT / "roster.json")
    units = previous["units"]
    reserved = original["reserved_before_review"]
    avoid = {u["family"] for u in original["set_a"]}
    avoid_clusters = set(reserved["set_a_components"])
    change = read(ROOT / "iteration32" / "replay.json")["rows"]
    start = read(Path("tests/fixtures/iteration21_annotations.json"))
    candidates = {}

    def add(family, variant, source):
        unit = units[family]
        if family not in avoid and unit["cluster"] not in avoid_clusters:
            key = (family, variant)
            row = candidates.setdefault(key, {"family": family, "variant": variant})
            row["track"] = unit["track"]
            row["cluster"] = unit["cluster"]
            row["partition"] = "training" if unit["fold"] == "dev" else "calibration"
            row.setdefault("provenance", []).append(source)

    for row in change:
        if row["states"] or row["source_support_review"]:
            add(row["family"], row["variant"], "iteration32_source_review")
    for row in start:
        add(row["family"], row["variant"], "iteration21_source_review")

    for track, limit in (("convomem", 48), ("conversational", 32)):
        earlier = read(ROOT / "iteration30" / f"{track}.json")["rows"]
        choices = []
        for row in earlier:
            key = row["family"], row["variant"]
            if key in candidates or row["family"] in avoid or row["history"] > 750:
                continue
            if units[row["family"]]["cluster"] in avoid_clusters or not row["groups"]:
                continue
            packed, available = (row["outcomes"][k] for k in ("6000", "unrestricted"))
            missing = set(available["hits"]) - set(packed["hits"])
            choices.append((row, bool(missing)))
        used = Counter()
        for step in range(limit):

            def priority(item):
                row, miss = item
                unit = units[row["family"]]
                stratum = row["corpus"], row["category"], unit["fold"]
                return (
                    used[stratum],
                    miss != (step % 3 != 2),
                    used[unit["cluster"]],
                    stable_id("iteration41-new", row["family"], row["variant"]),
                )

            choice = min(choices, key=priority)
            choices.remove(choice)
            row = choice[0]
            unit = units[row["family"]]
            used[row["corpus"], row["category"], unit["fold"]] += 1
            used[unit["cluster"]] += 1
            add(row["family"], row["variant"], "release_evidence_only")

    # Keep only one registered row per authored decision structure. Route puzzles
    # share a generator, so take only one development and one calibration example.
    authored = {row["id"]: (row, kind) for row, _, _, kind in catalogue}
    synth = read(ROOT / "iteration30" / "synthetic.json")["rows"]
    by_family = defaultdict(list)
    for row in synth:
        if row["history"] <= 500:
            by_family[row["family"]].append(row)
    samples = {}
    for family, versions in sorted(by_family.items()):
        row, kind = authored[family]
        unit = units[family]
        base = next(v for v in versions if v["variant"] == "base")
        if kind == "standalone":
            signature = ("route_template", unit["fold"])
        elif kind == "starter":
            signature = ("authored", family)
        elif row["archetype"].startswith("A:standalone"):
            signature = (row["archetype"], unit["fold"], row["domain"])
        else:
            signature = (row["domain"], unit["stratum"], tuple(map(str, row["structure"])))
        if signature in samples:
            continue
        grow = [
            x
            for x in versions
            if x["variant"] in {"growth-250", "similar-50", "similar-100"}
            and x["outcomes"]["unrestricted"]["chars"] > CAP
        ]
        use_crowding = int(stable_id(family), 16) % 3 != 0 or kind == "starter"
        selected = min(grow, key=itemgetter("history")) if grow and use_crowding else base
        samples[signature] = (selected, kind)

    while len(candidates) < 450:
        # Balance family and assembly conditions before filling the requested count.
        totals = Counter(r.get("sampling_stratum") for r in candidates.values())

        def stratum(item):
            row, kind = item[1]
            unit = units[row["family"]]
            return kind, unit["stratum"], unit["fold"], row["history"] > 20

        signature, (selected, kind) = min(
            samples.items(),
            key=lambda kv: (
                totals[stratum(kv)],
                kv[1][1] != "starter",
                stable_id("iteration41-independent-structure", kv[0]),
            ),
        )
        dimension = stratum((signature, (selected, kind)))
        del samples[signature]
        family, variant = selected["family"], selected["variant"]
        add(family, variant, "authored_fixture_labels")
        candidates[family, variant]["sampling_stratum"] = dimension
    return list(candidates.values()), reserved


def replay(plan, previous, data, catalogue, protocol, scoring):
    config, ancestry = pins()
    requests = defaultdict(set)
    meta = {}
    for row in plan:
        key = row["family"], row["variant"]
        requests[row["track"]].add(key)
        meta[key] = row
    for track, keys in requests.items():
        path = EXP / f"{track}.json"
        if path.exists():
            done = read(path)
            require({(r["family"], r["variant"]) for r in done} == keys, "Replay scope differs")
            continue
        output = []
        for family, variant, messages, question, labels in histories(track, keys, data, catalogue):
            if len(messages) > 1500:
                raise ValueError("A roster case unexpectedly exceeds the archived replay scope")
            record = meta[family, variant].copy()
            reference = archive(track, family, variant, config)
            bundles, pool, scores, channels, baseline = archived_pool(
                track,
                family,
                variant,
                messages,
                question,
                labels,
                reference,
                protocol,
                scoring["calibration"]["individual"],
            )
            record.update(
                {
                    "case_id": stable_id("set-a", track, family, variant),
                    "corpus": reference["corpus"],
                    "question": asdict(question),
                    "turns": [asdict(m) for m in messages],
                    "archive": ancestry,
                    "baseline": [m.id for m in baseline.evidence],
                    "baseline_chars": baseline.characters,
                    "pool": {
                        key: {
                            "sequence": s.sequence,
                            "fused": scores.get(s.sequence),
                            **{name: vals.get(s.sequence) for name, vals in channels.items()},
                        }
                        for key, s in pool.items()
                    },
                    "bundles": [
                        [b.seed.message.id, [[e.source.message.id, e.reason] for e in b.expansions]]
                        for b in bundles
                    ],
                    "evaluation_only": {
                        "groups": [sorted(group) for group in labels.groups],
                        "optional": sorted(labels.optional),
                        "irrelevant": sorted(labels.irrelevant),
                        "dependencies": list(labels.dependencies),
                        "sessions": labels.sessions,
                    },
                    "tags": previous["units"][family].get("tags", []),
                }
            )
            output.append(record)
            if len(output) % 40 == 0:
                print(track, len(output), "/", len(keys), flush=True)
        require({(r["family"], r["variant"]) for r in output} == keys, "Replay incomplete")
        fixed(path, output)


def main():
    EXP.mkdir(exist_ok=True)
    previous, data, catalogue, protocol, scoring = load_inputs()
    plan, reserved = roster(previous, catalogue)
    path = EXP / "roster.json"
    catalogue_plan = {
        "new_questions": plan,
        "reserved": reserved,
        "pilot_roster": digest(OUT / "roster.json"),
        "preparer": read(path)["preparer"] if path.exists() else digest(Path(__file__)),
        "cap": CAP,
        "final_evaluation_materialized": False,
        "scope": "Previously replayed Set A only. Validation fold is development calibration.",
    }
    pin = fixed(path, catalogue_plan)
    fixed(EXP / "replay-implementation.json", {"roster": pin, "sha256": digest(Path(__file__))})
    print("Frozen", Counter(r["track"] for r in plan), pin, flush=True)
    replay(plan, previous, data, catalogue, protocol, scoring)


if __name__ == "__main__":
    main()
