"""Pin fresh Set A cases for the direct-competition pilot and comparison."""

from collections import defaultdict
from hashlib import sha256
from pathlib import Path

from llm_memory_lab.iteration8 import read
from llm_memory_lab.iteration9 import fixed
from llm_memory_lab.iteration10 import load_inputs, require
from llm_memory_lab.iteration10_experiment import roster
from llm_memory_lab.iteration13 import archive, pins

OUT = Path("outputs/iteration24")
I22 = Path("outputs/iteration22")
STRICT = Path("outputs/iteration12/no-memory.json")
CORPORA = ("convomem", "lufy", "rumba")


def order(key):
    return sha256(f"iteration24/{key[0]}/{key[1]}".encode()).hexdigest()


def spec(track, key, freeze):
    r = archive(track, *key, freeze)
    p = r["preparing"]["compress"]
    b = r["packed"]["compress"]
    return {
        "family": key[0],
        "variant": key[1],
        "track": track,
        "fold": r["fold"],
        "corpus": r["corpus"],
        "history": r["history"],
        "pool": p["pre"]["sources"],
        "seeds": p["seeds"],
        "packing_omitted": b["omitted"],
        "strict": r["strict"],
        "available_group_miss": bool(set(p["pre"]["hits"]) - set(b["hits"])),
    }


def choose(rows, count, used):
    picked = []
    for r in rows:
        if r["family"] not in used:
            picked.append(r)
            used.add(r["family"])
            if len(picked) == count:
                break
    require(len(picked) == count, "Insufficient fresh families")
    return picked


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / "roster.json"
    if path.exists():
        return
    p, *_ = load_inputs()
    frozen, _ = pins()
    old = {r["family"] for r in read(I22 / "cohort.json")}
    natural = defaultdict(list)
    for f, v, fold, corpus, track in read(Path("outputs/iteration21/natural-scope.json")):
        if f not in old:
            natural[fold, corpus].append(spec(track, (f, v), frozen))
    used = set(old)
    all_dev = [r for corpus in CORPORA for r in natural["dev", corpus]]

    def identity(r):
        return order((r["family"], r["variant"]))

    small = sorted(
        (r for r in all_dev if r["pool"] > 0),
        key=lambda r: (r["pool"], identity(r)),
    )
    dense = sorted(all_dev, key=lambda r: (abs(r["pool"] - 887), identity(r)))
    crowd = sorted(
        (r for r in all_dev if r["available_group_miss"]),
        key=lambda r: (abs(r["pool"] - 120), identity(r)),
    )
    pilot = [
        choose(rows, 1, used)[0] | {"category": label}
        for label, rows in (("small", small), ("crowded", crowd))
    ]
    if dense[0]["pool"] >= 750:
        stress = choose(dense, 1, used)[0]
    else:
        historical = max(read(I22 / "pilot.json")["rows"], key=lambda row: row["candidates"])
        key = historical["family"], historical["variant"]
        stress = spec(roster(p, "dev")[key]["track"], key, frozen)
        used.add(stress["family"])
    pilot.append(stress | {"category": "dense"})
    folds = {}
    for fold in ("dev", "validation"):
        picked = []
        for corpus in CORPORA:
            rows = sorted(
                (row for row in natural[fold, corpus] if row["family"] not in used),
                key=identity,
            )
            local = []
            local_families = set()
            for field, label in (
                ("available_group_miss", "archived omission"),
                ("packing_omitted", "crowded natural"),
                (None, "natural hash sample"),
                (None, "natural hash sample"),
            ):
                available = [row for row in rows if row not in local]
                preferred = [row for row in available if field and row[field]]
                choices = preferred or available
                if not choices:
                    break
                chosen = min(choices, key=lambda row: row["family"] in local_families)
                local.append(chosen)
                local_families.add(chosen["family"])
                picked.append(chosen | {"category": label if preferred else "natural hash sample"})
            used.update(local_families)
        missing = 12 - len(picked)
        if missing:
            backfill = sorted(natural[fold, "convomem"], key=identity)
            picked += [
                r | {"category": "fresh ConvoMem backfill"} for r in choose(backfill, missing, used)
            ]
        strict = [
            (r["family"], r["variant"])
            for r in read(STRICT)["cases"]
            if r["fold"] == fold and r["strict"] and r["family"] not in used
        ]
        strict = [spec("synthetic", k, frozen) for k in sorted(strict, key=order)]
        picked += [r | {"category": "strict no-memory"} for r in choose(strict, 4, used)]
        reg = roster(p, fold, "synthetic")
        for tag in ("reply", "association", "correction", "capacity"):
            keys = sorted(
                (
                    key
                    for key, unit in reg.items()
                    if key[1] == "base"
                    and key[0] not in used
                    and tag in unit["tags"]
                    and "strict" not in unit["tags"]
                ),
                key=order,
            )
            selected = choose([spec("synthetic", keys[0], frozen)], 1, used)[0]
            picked.append(selected | {"category": f"registered {tag}"})
        require(len(picked) == 20, "Unexpected relevance cohort count")
        folds[fold] = picked
    fixed(path, {"pilot": pilot, "relevance": folds})
    print("Pilot", [(r["category"], r["pool"], r["history"]) for r in pilot], flush=True)
    print("Relevance", {fold: sum(r["pool"] for r in rows) for fold, rows in folds.items()})


if __name__ == "__main__":
    main()
