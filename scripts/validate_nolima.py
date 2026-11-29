"""Validate the pinned NoLiMa release locally without running upstream code."""

import json
import re
import tarfile
from collections import Counter
from hashlib import file_digest
from pathlib import Path, PurePosixPath

ROOT = Path("datasets/nolima")
PLACEHOLDER = re.compile(r"\{([^{}]+)\}")


def require(ok, identity):
    if not ok:
        raise ValueError(f"Invalid NoLiMa artifact or mapping: {identity}")


def render(template, values, identity):
    require(isinstance(template, str) and bool(template.strip()), identity)
    require(set(PLACEHOLDER.findall(template)) <= values.keys(), identity)
    rendered = PLACEHOLDER.sub(lambda match: values[match[1]], template)
    require(not PLACEHOLDER.search(rendered), identity)
    return rendered


def needles(paths):
    base = json.loads((ROOT / "needlesets/needle_set.json").read_text(encoding="utf-8"))
    original = {row["id"]: row for row in base}
    counts = {}
    families = Counter()
    for path in sorted(paths):
        rows = json.loads(path.read_text(encoding="utf-8"))
        require(isinstance(rows, list) and len(rows) == (4 if "hard" in path.stem else 10), path)
        require(len({row["id"] for row in rows}) == len(rows), path)
        total = 0
        answer_mappings = 0
        for row in rows:
            identity = (path.name, row["id"])
            require(re.fullmatch(r"\d{4}(?:Inv)?", row["id"]), identity)
            families[row["id"].removesuffix("Inv")] += 1
            reference = original[row["id"]]
            characters = row["character_set"]
            require(
                len(characters) == len(set(characters)) == 10
                and all(isinstance(name, str) and name.strip() for name in characters)
                and characters == reference["character_set"]
                and row["needle"] == reference["needle"]
                and "{CHAR}" in row["needle"],
                identity,
            )
            require(
                set(PLACEHOLDER.findall(row["task_template"])) == {"haystack", "question"}
                and bool(row["questions"])
                and bool(row["tests"]),
                identity,
            )
            distractors = row.get("distractors", {})
            expected = row["questions"].keys() if "Distractor" in path.stem else set()
            require(distractors.keys() == expected, identity)
            for test_id, test in row["tests"].items():
                identity = (path.name, row["id"], test_id)
                require(re.fullmatch(r"T\d{2}_C\d{2}", test_id), identity)
                args = test["input_args"]
                require(
                    bool(args) and all(isinstance(arg, str) and arg.strip() for arg in args),
                    identity,
                )
                values = {str(index): value for index, value in enumerate(args, 1)}
                for answer in characters:
                    values["CHAR"] = answer
                    rendered = render(row["needle"], values, identity)
                    require(answer in rendered, identity)
                    for kind, question in row["questions"].items():
                        render(question, values, (*identity, kind))
                        if kind in distractors:
                            render(distractors[kind], values, (*identity, kind))
                        answer_mappings += 1
                total += len(row["questions"])
        counts[path.name] = {
            "rows": len(rows),
            "test_question_mappings": total,
            "character_answer_mappings": answer_mappings,
        }
    return counts, dict(sorted(families.items()))


def haystacks():
    root = ROOT / "haystack"
    identifiers = []
    for directory in ("rand_shuffle", "rand_shuffle_long"):
        for index in range(1, 6):
            path = root / directory / f"rand_book_{index}.txt"
            require(bool(path.read_text(encoding="utf-8").strip()), path)
            identifiers.append(f"{directory}/{path.stem}")
    licenses = set(
        re.findall(
            r"^##### (book_\d+\.txt)", (root / "LICENSES.md").read_text(encoding="utf-8"), re.M
        )
    )
    archive_counts = Counter()
    seen = set()
    with tarfile.open(root / "books.tar.gz", "r:gz") as archive:
        for member in archive:
            path = PurePosixPath(member.name)
            require(
                not path.is_absolute()
                and ".." not in path.parts
                and "\\" not in member.name
                and ":" not in member.name
                and path.parts[0] == "books"
                and path not in seen
                and (member.isfile() or member.isdir()),
                member.name,
            )
            seen.add(path)
            if member.isfile():
                archive_counts[path.parent.name] += 1
                if path.suffix in {".txt", ".epub"}:
                    require(f"{path.stem}.txt" in licenses and member.size > 0, member.name)
    for folder in ("I-raw", "II-clean", "III-filter"):
        require(
            {p.name for p in seen if p.parent.name == folder and p.suffix == ".txt"} == licenses,
            folder,
        )
    return identifiers, dict(archive_counts), len(licenses)


def main():
    manifest = json.loads(Path("docs/datasets.manifest.json").read_text(encoding="utf-8"))
    release = next(row for row in manifest["datasets"] if row["id"] == "nolima")
    files = release["files"]
    require(
        len(files) == 21 and sum(row["bytes"] for row in files) == release["bytes_downloaded"],
        "manifest totals",
    )
    paths = []
    for row in files:
        path = Path(row["path"])
        require(path.stat().st_size == row["bytes"], path)
        with path.open("rb") as source:
            require(file_digest(source, "sha256").hexdigest() == row["sha256"], path)
        if path.suffix == ".json":
            paths.append(path)
    require(len(set(paths)) == 6, "needle file count")
    counts, families = needles(paths)
    ids, archive_counts, books = haystacks()
    print(
        json.dumps(
            {
                "files": len(files),
                "bytes": release["bytes_downloaded"],
                "needle_variants": counts,
                "underlying_families": families,
                "haystacks": ids,
                "licensed_source_books": books,
                "archive_files_by_directory": archive_counts,
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
