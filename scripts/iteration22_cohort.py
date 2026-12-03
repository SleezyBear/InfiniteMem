"""Freeze the original Set A relevance and history-growth cohorts."""

from hashlib import sha256
from pathlib import Path

from iteration22_perf import OUT

from llm_memory_lab.iteration8 import read
from llm_memory_lab.iteration9 import fixed
from llm_memory_lab.iteration10 import load_inputs, require
from llm_memory_lab.iteration10_experiment import roster
from llm_memory_lab.iteration13 import archive, pins

STRICT = Path("outputs/iteration12/no-memory.json")
REVIEW = Path("tests/fixtures/iteration21_annotations.json")
POOLED = Path("tests/fixtures/iteration21_pooled_judgments.json")
CORPORA = ("convomem", "lufy", "rumba")
SIZES = (250, 2500, 25000)


def hash_rank(key):
    return sha256(f"iteration22/{key[0]}/{key[1]}".encode()).hexdigest()


def select(fold, previous, frozen):
    registry = roster(previous, fold)
    natural = read(Path(f"outputs/iteration21/{fold}.json"))["rows"]
    i19 = read(Path(f"outputs/iteration19/run-{fold}.json"))["set_a_rows"]
    packed_miss = {
        (r["family"], r["variant"])
        for r in i19
        if r["outcomes"]["A"]["counts"]["pool_groups"]
        > r["outcomes"]["A"]["counts"]["packed_groups"]
    }
    reviewed = {(r["family"], r["variant"]) for r in read(REVIEW) if r["fold"] == fold}
    strict = {
        (r["family"], r["variant"])
        for r in read(STRICT)["cases"]
        if r["strict"] and r["fold"] == fold
    }
    scoped, used = {}, set()

    def take(keys, count, purpose, *, optional=False, same_family=False):
        if not count:
            return 0
        added = 0
        for key in sorted(keys, key=hash_rank):
            if key in scoped or (not same_family and key[0] in used):
                continue
            scoped[key] = purpose
            used.add(key[0])
            added += 1
            if added == count:
                break
        require(optional or added == count, f"Insufficient {purpose} cases in {fold}")
        return added

    for corpus in CORPORA:
        rows = {(r["family"], r["variant"]): r for r in natural if r["corpus"] == corpus}
        weak = {
            key
            for key, r in rows.items()
            if r["available_groups"] and not r["methods"]["fused"]["gold_top"]
        }
        take(reviewed & rows.keys(), 4, "source-reviewed natural")
        omitted = take(packed_miss & rows.keys(), 6, "available but undelivered", optional=True)
        weak_count = take(weak, 5, "evidence below highest fused tier", optional=True)
        remaining = 16 - omitted - weak_count
        drawn = take(rows, remaining, "natural hash sample", optional=True)
        take(rows, remaining - drawn, "natural hash sample", same_family=True)
    take(strict, 12, "strict no-memory")
    for tag in ("reply", "association", "high-overlap", "correction"):
        take(
            (
                key
                for key, r in registry.items()
                if r["track"] == "synthetic"
                and tag in r["tags"]
                and key[1] == "base"
                and key not in strict
            ),
            5,
            f"registered {tag}",
        )
    take(
        (
            key
            for key, r in registry.items()
            if r["track"] == "synthetic" and "capacity" in r["tags"] and key[1] == "base"
        ),
        4,
        "registered capacity",
    )
    take(
        (
            key
            for key, r in registry.items()
            if r["track"] == "synthetic" and key[1].startswith("similar-") and key not in strict
        ),
        4,
        "registered similar history",
    )
    rows = []
    for (family, variant), purpose in scoped.items():
        track = registry[family, variant]["track"]
        row = archive(track, family, variant, frozen)
        compression = row["preparing"]["compress"]
        rows.append(
            {
                "family": family,
                "variant": variant,
                "track": track,
                "fold": fold,
                "corpus": row["corpus"],
                "purpose": purpose,
                "history": row["history"],
                "seeds": compression["seeds"],
                "pool": compression["pre"]["sources"],
            }
        )
    require(len(rows) == 100, "Unexpected fold size")
    return rows


def growth(previous, frozen):
    chosen = {}
    for size in SIZES:
        scope = [
            (key, fold)
            for fold in ("dev", "validation")
            for key in roster(previous, fold, "synthetic")
            if key[1] == f"growth-{size}"
        ]
        counts = []
        for (family, variant), fold in scope:
            row = archive("synthetic", family, variant, frozen)
            prepared = row["preparing"]["compress"]
            counts.append(
                (prepared["pre"]["sources"], hash_rank((family, variant)), family, variant, fold)
            )
        counts.sort()
        typical = counts[len(counts) // 2]
        largest = counts[-1]
        require(largest[2] != typical[2], "Growth cases overlap")
        for label, (pool, _, family, variant, fold) in (
            ("median-pool", typical),
            ("largest-pool", largest),
        ):
            chosen[f"{size}-{label}"] = {
                "size": size,
                "family": family,
                "variant": variant,
                "fold": fold,
                "pool": pool,
            }
    return chosen


def main():
    previous, _, _, _, _ = load_inputs()
    frozen, _ = pins()
    OUT.mkdir(parents=True, exist_ok=True)
    rows = (
        read(OUT / "cohort.json")
        if (OUT / "cohort.json").exists()
        else [row for fold in ("dev", "validation") for row in select(fold, previous, frozen)]
    )
    fixed(OUT / "cohort.json", rows)
    specs = (
        read(OUT / "growth.json") if (OUT / "growth.json").exists() else growth(previous, frozen)
    )
    fixed(OUT / "growth.json", specs)
    for fold in ("dev", "validation"):
        members = [r for r in rows if r["fold"] == fold]
        print(fold, len(members), sum(r["pool"] for r in members), max(r["pool"] for r in members))
    print(specs)


if __name__ == "__main__":
    main()
